#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dualtor_neighbor_check.py

This tool is designed to verify that, for dualtor SONiC, the neighbors learnt from
mux ports should have correct neighbor/route entry in ASIC.
"""
import argparse
import enum
import functools
import hashlib
import ipaddress
import json
import logging
import shlex
import sys
import syslog
import subprocess
import tabulate
import time

from natsort import natsorted

from swsscommon import swsscommon
try:
    from swsssdk import port_util
except ImportError:
    from sonic_py_common import port_util


DB_READ_SCRIPT = """
-- this script is to read required tables from db:
-- APPL_DB:
--   - MUX_CABLE_TABLE
--   - HW_MUX_CABLE_TABLE
--   - NEIGH_TABLE
-- STATE_DB:
--   - MUX_CABLE_TABLE
-- ASIC_DB:
--   - ASIC_STATE (route entries, neighbor entries and their NO_HOST_ROUTE attribute, nexthop entries)
--
-- KEYS - None
-- ARGV[1] - APPL_DB db index
-- ARGV[2] - APPL_DB separator
-- ARGV[3] - APPL_DB neighbor table name
-- ARGV[4] - APPL_DB mux cable table name
-- ARGV[5] - APPL_DB hardware mux cable table name
-- ARGV[6] - STATE_DB db index
-- ARGV[7] - STATE_DB separator
-- ARGV[8] - STATE_DB mux cable table name
-- ARGV[9] - ASIC_DB db index
-- ARGV[10] - ASIC_DB separator
-- ARGV[11] - ASIC_DB asic state table name

local APPL_DB                   = 0
local APPL_DB_SEPARATOR         = ':'
local neighbor_table_name       = 'NEIGH_TABLE'
local mux_state_table_name      = 'MUX_CABLE_TABLE'
local hw_mux_state_table_name   = 'HW_MUX_CABLE_TABLE'
local STATE_DB                  = 6
local STATE_DB_SEPARATOR        = '|'
local state_mux_cable_table_name = 'MUX_CABLE_TABLE'
local ASIC_DB                   = 1
local ASIC_DB_SEPARATOR         = ':'
local asic_state_table_name     = 'ASIC_STATE'
local asic_route_key_prefix     = 'SAI_OBJECT_TYPE_ROUTE_ENTRY'
local asic_neigh_key_prefix     = 'SAI_OBJECT_TYPE_NEIGHBOR_ENTRY'
local asic_fdb_key_prefix       = 'SAI_OBJECT_TYPE_FDB_ENTRY'

if table.getn(ARGV) == 10 then
    APPL_DB                 = ARGV[1]
    APPL_DB_SEPARATOR       = ARGV[2]
    neighbor_table_name     = ARGV[3]
    mux_state_table_name    = ARGV[4]
    hw_mux_state_table_name = ARGV[5]
    STATE_DB                = ARGV[6]
    STATE_DB_SEPARATOR      = ARGV[7]
    state_mux_cable_table_name = ARGV[8]
    ASIC_DB                 = ARGV[9]
    ASIC_DB_SEPARATOR       = ARGV[10]
    asic_state_table_name   = ARGV[11]
end

local neighbors             = {}
local mux_states            = {}
local hw_mux_states         = {}
local port_neighbor_modes   = {}
local asic_fdb              = {}
local asic_route_table      = {}
local asic_neighbor_table   = {}
local asic_no_host_route_neighbor_table = {}
local asic_nexthop_table    = {}

-- read from STATE_DB
redis.call('SELECT', STATE_DB)

-- read neighbor_mode for each port from MUX_CABLE_TABLE
local state_mux_cable_keys = redis.call('KEYS', state_mux_cable_table_name .. STATE_DB_SEPARATOR .. '*')
for i, state_mux_cable_key in ipairs(state_mux_cable_keys) do
    local port_name = string.sub(state_mux_cable_key, string.len(state_mux_cable_table_name .. STATE_DB_SEPARATOR) + 1)
    local mode = redis.call('HGET', state_mux_cable_key, 'neighbor_mode')
    if mode ~= nil then
        port_neighbor_modes[port_name] = mode
    end
end

-- read from APPL_DB
redis.call('SELECT', APPL_DB)

-- read neighbors learnt from Vlan devices
local neighbor_table_vlan_prefix = neighbor_table_name .. APPL_DB_SEPARATOR .. 'Vlan'
local neighbor_keys = redis.call('KEYS', neighbor_table_vlan_prefix .. '*')
for i, neighbor_key in ipairs(neighbor_keys) do
    local second_separator_index = string.find(neighbor_key, APPL_DB_SEPARATOR, string.len(neighbor_table_vlan_prefix), true)
    if second_separator_index ~= nil then
        local neighbor_ip = string.sub(neighbor_key, second_separator_index + 1)
        local mac = string.lower(redis.call('HGET', neighbor_key, 'neigh'))
        neighbors[neighbor_ip] = mac
    end
end

-- read mux states
local mux_state_table_prefix = mux_state_table_name .. APPL_DB_SEPARATOR
local mux_cables = redis.call('KEYS', mux_state_table_prefix .. '*')
for i, mux_cable_key in ipairs(mux_cables) do
    local port_name = string.sub(mux_cable_key, string.len(mux_state_table_prefix) + 1)
    local mux_state = redis.call('HGET', mux_cable_key, 'state')
    if mux_state ~= nil then
        mux_states[port_name] = mux_state
    end
end

local hw_mux_state_table_prefix = hw_mux_state_table_name .. APPL_DB_SEPARATOR
local hw_mux_cables = redis.call('KEYS', hw_mux_state_table_prefix .. '*')
for i, hw_mux_cable_key in ipairs(hw_mux_cables) do
    local port_name = string.sub(hw_mux_cable_key, string.len(hw_mux_state_table_prefix) + 1)
    local mux_state = redis.call('HGET', hw_mux_cable_key, 'state')
    if mux_state ~= nil then
        hw_mux_states[port_name] = mux_state
    end
end

-- read from ASIC_DB
redis.call('SELECT', ASIC_DB)

-- read ASIC fdb entries
local fdb_prefix = asic_state_table_name .. ASIC_DB_SEPARATOR .. asic_fdb_key_prefix
local fdb_entries = redis.call('KEYS', fdb_prefix .. '*')
for i, fdb_entry in ipairs(fdb_entries) do
    local bridge_port_id = redis.call('HGET', fdb_entry, 'SAI_FDB_ENTRY_ATTR_BRIDGE_PORT_ID')
    local fdb_details = cjson.decode(string.sub(fdb_entry, string.len(fdb_prefix) + 2))
    local mac = string.lower(fdb_details['mac'])
    asic_fdb[mac] = bridge_port_id
end

-- read ASIC route table with nexthop information
local route_prefix = asic_state_table_name .. ASIC_DB_SEPARATOR .. asic_route_key_prefix
local route_entries = redis.call('KEYS', route_prefix .. '*')
for i, route_entry in ipairs(route_entries) do
    local route_details = string.sub(route_entry, string.len(route_prefix) + 2)
    local nexthop_id = redis.call('HGET', route_entry, 'SAI_ROUTE_ENTRY_ATTR_NEXT_HOP_ID')
    local route_info = {}
    route_info['route_details'] = route_details
    route_info['nexthop_id'] = nexthop_id
    table.insert(asic_route_table, route_info)
end

-- read ASIC neigh table
local neighbor_prefix = asic_state_table_name .. ASIC_DB_SEPARATOR .. asic_neigh_key_prefix
local neighbor_entries = redis.call('KEYS', neighbor_prefix .. '*')
for i, neighbor_entry in ipairs(neighbor_entries) do
    local neighbor_details = string.sub(neighbor_entry, string.len(neighbor_prefix) + 2)
    table.insert(asic_neighbor_table, neighbor_details)

    -- a neighbor programmed with NO_HOST_ROUTE installs no host route, its prefix route forwards the traffic
    if redis.call('HGET', neighbor_entry, 'SAI_NEIGHBOR_ENTRY_ATTR_NO_HOST_ROUTE') == 'true' then
        table.insert(asic_no_host_route_neighbor_table, neighbor_details)
    end
end

-- read ASIC nexthop table
local nexthop_prefix = asic_state_table_name .. ASIC_DB_SEPARATOR .. 'SAI_OBJECT_TYPE_NEXT_HOP:'
local nexthop_entries = redis.call('KEYS', nexthop_prefix .. '*')
for i, nexthop_entry in ipairs(nexthop_entries) do
    local nexthop_id = string.sub(nexthop_entry, string.len(nexthop_prefix) + 1)
    local nexthop_type = redis.call('HGET', nexthop_entry, 'SAI_NEXT_HOP_ATTR_TYPE')
    local nexthop_info = {}
    nexthop_info['nexthop_id'] = nexthop_id
    nexthop_info['nexthop_type'] = nexthop_type

    -- Get tunnel ID if it's a tunnel nexthop
    if nexthop_type == 'SAI_NEXT_HOP_TYPE_TUNNEL_ENCAP' then
        nexthop_info['tunnel_id'] = redis.call('HGET', nexthop_entry, 'SAI_NEXT_HOP_ATTR_TUNNEL_ID')
    end

    asic_nexthop_table[nexthop_id] = nexthop_info
end

local result = {}
result['neighbors']         = neighbors
result['mux_states']        = mux_states
result['hw_mux_states']     = hw_mux_states
result['port_neighbor_modes'] = port_neighbor_modes
result['asic_fdb']          = asic_fdb
result['asic_route_table']  = asic_route_table
result['asic_neigh_table']  = asic_neighbor_table
result['asic_no_host_route_neigh_table'] = asic_no_host_route_neighbor_table
result['asic_nexthop_table'] = asic_nexthop_table

return redis.status_reply(cjson.encode(result))
"""

RECHECK_READ_SCRIPT = """
-- ARGV contains an IP count, that many suspect IPs, then their MACs.
local suspect_ip_count = tonumber(ARGV[1])
local suspect_ips = {}
for i = 2, suspect_ip_count + 1 do
    suspect_ips[ARGV[i]] = true
end
local suspect_macs = {}
for i = suspect_ip_count + 2, #ARGV do
    suspect_macs[string.lower(ARGV[i])] = true
end

local neighbors = {}
local asic_fdb = {}

redis.call('SELECT', 0)
local neighbor_prefix = 'NEIGH_TABLE:Vlan'
local neighbor_keys = redis.call('KEYS', neighbor_prefix .. '*')
for _, neighbor_key in ipairs(neighbor_keys) do
    local separator_index = string.find(neighbor_key, ':', string.len(neighbor_prefix) + 1, true)
    if separator_index then
        local neighbor_ip = string.sub(neighbor_key, separator_index + 1)
        if suspect_ips[neighbor_ip] then
            local mac = redis.call('HGET', neighbor_key, 'neigh')
            if mac then
                neighbors[neighbor_ip] = string.lower(mac)
            end
        end
    end
end

redis.call('SELECT', 1)
local fdb_prefix = 'ASIC_STATE:SAI_OBJECT_TYPE_FDB_ENTRY:'
local fdb_keys = redis.call('KEYS', fdb_prefix .. '*')
for _, fdb_key in ipairs(fdb_keys) do
    local fdb_details = cjson.decode(string.sub(fdb_key, string.len(fdb_prefix) + 1))
    local mac = string.lower(fdb_details['mac'])
    if suspect_macs[mac] then
        local bridge_port_id = redis.call('HGET', fdb_key, 'SAI_FDB_ENTRY_ATTR_BRIDGE_PORT_ID')
        if bridge_port_id then
            asic_fdb[mac] = bridge_port_id
        end
    end
end

return redis.status_reply(cjson.encode({neighbors=neighbors, asic_fdb=asic_fdb}))
"""

# Allow kernel ARP/ND and orchagent to converge before validating the
# one-time automatic neighbor flush mitigation.
POST_FLUSH_CHECK_DELAY_SEC = 10

DB_READ_SCRIPT_CONFIG_DB_KEY = "_DUALTOR_NEIGHBOR_CHECK_SCRIPT_SHA1"
RECHECK_READ_SCRIPT_CONFIG_DB_KEY = "_DUALTOR_NEIGHBOR_CHECK_RECHECK_SCRIPT_SHA1"
# redis identifies a loaded script by the sha1 of the script body (EVALSHA), sha1 is not used for security here
# nosemgrep: python.lang.security.insecure-hash-algorithms.insecure-hash-algorithm-sha1
DB_READ_SCRIPT_SHA1 = hashlib.sha1(DB_READ_SCRIPT.encode(), usedforsecurity=False).hexdigest()
# nosemgrep: python.lang.security.insecure-hash-algorithms.insecure-hash-algorithm-sha1
RECHECK_READ_SCRIPT_SHA1 = hashlib.sha1(RECHECK_READ_SCRIPT.encode(), usedforsecurity=False).hexdigest()
DEFAULT_NAMESPACE = ""
REDIS_TIMEOUT_MSECS = 0
ZERO_MAC = "00:00:00:00:00:00"
NEIGHBOR_ATTRIBUTES_HOST_ROUTE = ["NEIGHBOR", "MAC", "PORT", "MUX_STATE", "IN_MUX_TOGGLE", "NEIGHBOR_IN_ASIC",
                                  "TUNNEL_IN_ASIC", "HWSTATUS"]
NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE = ["NEIGHBOR", "MAC", "PORT", "MUX_STATE", "IN_MUX_TOGGLE", "NEIGHBOR_IN_ASIC",
                                    "PREFIX_ROUTE", "NEXTHOP_TYPE", "HWSTATUS"]
NOT_AVAILABLE = "N/A"
BOUNCING = "bouncing"
DEFAULT_RECHECK_DELAY_MS = 300


class LogOutput(enum.Enum):
    """Enum to represent log output."""
    SYSLOG = "SYSLOG"
    STDOUT = "STDOUT"

    def __str__(self):
        return self.value


class SyslogLevel(enum.IntEnum):
    """Enum to represent syslog level."""
    ERROR = 3
    NOTICE = 5
    INFO = 6
    DEBUG = 7

    def __str__(self):
        return self.name


SYSLOG_LEVEL = SyslogLevel.INFO
WRITE_LOG_ERROR = None
WRITE_LOG_WARN = None
WRITE_LOG_INFO = None
WRITE_LOG_DEBUG = None


def parse_args():
    parser = argparse.ArgumentParser(
        description="Verify neighbors state is consistent with mux state."
    )
    parser.add_argument(
        "-o",
        "--log-output",
        type=LogOutput,
        choices=list(LogOutput),
        default=LogOutput.STDOUT,
        help="log output"
    )
    parser.add_argument(
        "-s",
        "--syslog-level",
        choices=["ERROR", "NOTICE", "INFO", "DEBUG"],
        default=None,
        help="syslog level"
    )
    parser.add_argument(
        "-l",
        "--log-level",
        choices=["ERROR", "WARNING", "INFO", "DEBUG"],
        default=None,
        help="stdout log level"
    )
    parser.add_argument(
        "--recheck-delay-ms",
        type=int,
        default=DEFAULT_RECHECK_DELAY_MS,
        help=("Milliseconds to wait before re-reading APPL_DB/ASIC_DB to filter out "
              "transient FDB/NEIGH races on suspect inconsistent neighbors. "
              "Set to 0 to disable. Default: %d." % DEFAULT_RECHECK_DELAY_MS),
    )
    args = parser.parse_args()

    if args.log_output == LogOutput.STDOUT:
        if args.log_level is None:
            args.log_level = logging.WARNING
        else:
            args.log_level = logging.getLevelName(args.log_level)

        if args.syslog_level is not None:
            parser.error("Received syslog level with log output to stdout.")
    if args.log_output == LogOutput.SYSLOG:
        if args.syslog_level is None:
            args.syslog_level = SyslogLevel.NOTICE
        else:
            args.syslog_level = SyslogLevel[args.syslog_level]

        if args.log_level is not None:
            parser.error("Received stdout log level with log output to syslog.")

    if args.recheck_delay_ms < 0:
        parser.error("--recheck-delay-ms must be non-negative.")

    return args


def write_syslog(level, message, *args):
    if level > SYSLOG_LEVEL:
        return
    if args:
        message %= args
    if level == SyslogLevel.ERROR:
        syslog.syslog(syslog.LOG_ERR, message)
    elif level == SyslogLevel.NOTICE:
        syslog.syslog(syslog.LOG_NOTICE, message)
    elif level == SyslogLevel.INFO:
        syslog.syslog(syslog.LOG_INFO, message)
    elif level == SyslogLevel.DEBUG:
        syslog.syslog(syslog.LOG_DEBUG, message)
    else:
        syslog.syslog(syslog.LOG_DEBUG, message)


def config_logging(args):
    """Configures logging based on arguments."""
    global SYSLOG_LEVEL
    global WRITE_LOG_ERROR
    global WRITE_LOG_WARN
    global WRITE_LOG_INFO
    global WRITE_LOG_DEBUG
    if args.log_output == LogOutput.STDOUT:
        logging.basicConfig(
            stream=sys.stdout,
            level=args.log_level,
            format="%(message)s"
        )
        WRITE_LOG_ERROR = logging.error
        WRITE_LOG_WARN = logging.warning
        WRITE_LOG_INFO = logging.info
        WRITE_LOG_DEBUG = logging.debug
    elif args.log_output == LogOutput.SYSLOG:
        SYSLOG_LEVEL = args.syslog_level
        WRITE_LOG_ERROR = functools.partial(write_syslog, SyslogLevel.ERROR)
        WRITE_LOG_WARN = functools.partial(write_syslog, SyslogLevel.NOTICE)
        WRITE_LOG_INFO = functools.partial(write_syslog, SyslogLevel.INFO)
        WRITE_LOG_DEBUG = functools.partial(write_syslog, SyslogLevel.DEBUG)


def run_command(cmd):
    """Runs a command and returns its output."""
    WRITE_LOG_DEBUG("Running command: %s", cmd)
    try:
        p = subprocess.Popen(shlex.split(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (output, _) = p.communicate()
    except Exception as details:
        raise RuntimeError("Failed to run command: %s", details)
    WRITE_LOG_DEBUG("Command output: %s", output)
    WRITE_LOG_DEBUG("Command return code: %s", p.returncode)
    if p.returncode != 0:
        raise RuntimeError("Command failed with return code %s: %s" % (p.returncode, output))
    return output.decode()


def redis_cli(redis_cmd):
    """Call a redis command with return error check."""
    run_cmd = "sudo sonic-db-cli --unixsocket APPL_DB %s" % redis_cmd
    result = run_command(run_cmd).strip()
    if "error" in result or "ERR" in result:
        raise RuntimeError("Redis command '%s' failed: %s" % (redis_cmd, result))
    return result


def flush_neighbor(neighbor_ip):
    """Flush a kernel neighbor entry by IP address."""
    ip = ipaddress.ip_address(neighbor_ip)
    ip_version = "4" if ip.version == 4 else "6"
    run_command("sudo ip -%s neigh flush to %s" % (ip_version, ip.compressed))


def flush_inconsistent_neighbors(failed_neighbors):
    """Flush kernel neighbor entries for failed neighbors."""
    attempted_neighbors = set()
    flushed_neighbors = set()

    for neighbor in failed_neighbors:
        # Inconsistency can affect both host-route and prefix-route neighbors.
        neighbor_ip = neighbor["NEIGHBOR"]
        if neighbor_ip in attempted_neighbors:
            continue

        attempted_neighbors.add(neighbor_ip)
        WRITE_LOG_WARN("Flushing inconsistent neighbor entry: %s", neighbor_ip)
        try:
            flush_neighbor(neighbor_ip)
        except (RuntimeError, ValueError) as err:
            WRITE_LOG_ERROR("Failed to flush inconsistent neighbor entry %s: %s", neighbor_ip, err)
            continue
        flushed_neighbors.add(neighbor_ip)

    return len(flushed_neighbors)


def load_db_read_script(appl_db, script, cache_key, expected_sha1):
    """Load a Redis read script if needed and cache its SHA1 in APPL_DB."""
    def _load_script():
        redis_load_cmd = "SCRIPT LOAD \"%s\"" % script
        script_sha1 = redis_cli(redis_load_cmd).strip()
        WRITE_LOG_INFO("loaded script sha1: %s", script_sha1)
        appl_db.set(cache_key, script_sha1)
        return script_sha1

    def _is_script_existed(script_sha1):
        redis_script_exists_cmd = "SCRIPT EXISTS %s" % script_sha1
        cmd_output = redis_cli(redis_script_exists_cmd).strip()
        return "1" in cmd_output

    script_sha1 = appl_db.get(cache_key)
    # NOTE: the cached sha1 could belong to a previous version of this script that is
    # still loaded in redis after this tool is updated, so only reuse the sha1 of this script.
    if ((script_sha1 != expected_sha1) or (not _is_script_existed(script_sha1))):
        script_sha1 = _load_script()
    return script_sha1


def read_tables_from_db(appl_db):
    """Reads required tables from db."""
    db_read_script_sha1 = load_db_read_script(
        appl_db, DB_READ_SCRIPT, DB_READ_SCRIPT_CONFIG_DB_KEY, DB_READ_SCRIPT_SHA1
    )

    redis_run_cmd = "EVALSHA %s 0" % db_read_script_sha1
    result = redis_cli(redis_run_cmd).strip()
    tables = json.loads(result)

    neighbors = tables["neighbors"]
    mux_states = tables["mux_states"]
    hw_mux_states = tables["hw_mux_states"]
    port_neighbor_modes = tables.get("port_neighbor_modes", {})
    asic_fdb = {k: v.lstrip("oid:0x") for k, v in tables["asic_fdb"].items()}
    asic_route_table = tables["asic_route_table"]
    asic_neigh_table = tables["asic_neigh_table"]
    asic_nexthop_table = tables["asic_nexthop_table"]
    asic_no_host_route_neigh_table = tables.get("asic_no_host_route_neigh_table", [])
    WRITE_LOG_DEBUG("neighbors: %s", json.dumps(neighbors, indent=4))
    WRITE_LOG_DEBUG("mux states: %s", json.dumps(mux_states, indent=4))
    WRITE_LOG_DEBUG("hw mux states: %s", json.dumps(hw_mux_states, indent=4))
    WRITE_LOG_DEBUG("port_neighbor_modes: %s", json.dumps(port_neighbor_modes, indent=4))
    WRITE_LOG_DEBUG("ASIC FDB: %s", json.dumps(asic_fdb, indent=4))
    WRITE_LOG_DEBUG("ASIC route table: %s", json.dumps(asic_route_table, indent=4))
    WRITE_LOG_DEBUG("ASIC neigh table: %s", json.dumps(asic_neigh_table, indent=4))
    WRITE_LOG_DEBUG("ASIC nexthop table: %s", json.dumps(asic_nexthop_table, indent=4))
    WRITE_LOG_DEBUG("ASIC no host route neigh table: %s", json.dumps(asic_no_host_route_neigh_table, indent=4))
    return neighbors, mux_states, hw_mux_states, port_neighbor_modes, asic_fdb, asic_route_table, \
        asic_neigh_table, asic_nexthop_table, asic_no_host_route_neigh_table


def read_recheck_tables_from_db(appl_db, suspect_ips, suspect_macs):
    """Read suspect NEIGH/FDB bindings without the mux or ASIC L3 tables."""
    script_sha1 = load_db_read_script(
        appl_db, RECHECK_READ_SCRIPT, RECHECK_READ_SCRIPT_CONFIG_DB_KEY, RECHECK_READ_SCRIPT_SHA1
    )
    script_args = [str(len(suspect_ips))] + list(suspect_ips) + list(suspect_macs)
    redis_run_cmd = "EVALSHA %s 0 %s" % (script_sha1, " ".join(shlex.quote(arg) for arg in script_args))
    tables = json.loads(redis_cli(redis_run_cmd))

    for table_name in ("neighbors", "asic_fdb"):
        if tables[table_name] == []:
            tables[table_name] = {}
        if not isinstance(tables[table_name], dict):
            raise TypeError("Invalid %s table in recheck response" % table_name)

    neighbors = tables["neighbors"]
    asic_fdb = {mac: bridge_port.lstrip("oid:0x") for mac, bridge_port in tables["asic_fdb"].items()}
    WRITE_LOG_DEBUG("recheck neighbors: %s", json.dumps(neighbors, indent=4))
    WRITE_LOG_DEBUG("recheck ASIC FDB: %s", json.dumps(asic_fdb, indent=4))
    return neighbors, asic_fdb


def get_if_br_oid_to_port_name_map():
    """Return port bridge oid to port name map."""
    db = swsscommon.SonicV2Connector(use_unix_socket_path=True)
    try:
        port_name_map = port_util.get_interface_oid_map(db)[1]
    except IndexError:
        port_name_map = {}
    if_br_oid_map = port_util.get_bridge_port_map(db)
    if_br_oid_to_port_name_map = {}
    for if_br_oid, if_oid in if_br_oid_map.items():
        if if_oid in port_name_map:
            if_br_oid_to_port_name_map[if_br_oid] = port_name_map[if_oid]
    return if_br_oid_to_port_name_map


def is_dualtor(config_db):
    """Check if it is a dualtor device."""
    device_metadata = config_db.get_table('DEVICE_METADATA')
    return ("localhost" in device_metadata and
            "subtype" in device_metadata['localhost'] and
            device_metadata['localhost']['subtype'].lower() == 'dualtor')


def get_mux_cable_config(config_db):
    """Return mux cable config from CONFIG_DB."""
    return config_db.get_table("MUX_CABLE")


def get_mux_server_to_port_map(mux_cables):
    """Return mux server ip to port name map."""
    mux_server_to_port_map = {}
    for port, mux_details in mux_cables.items():
        if "server_ipv4" in mux_details:
            server_ipv4 = str(ipaddress.ip_interface(mux_details["server_ipv4"]).ip)
            mux_server_to_port_map[server_ipv4] = port
        if "server_ipv6" in mux_details:
            server_ipv6 = str(ipaddress.ip_interface(mux_details["server_ipv6"]).ip)
            mux_server_to_port_map[server_ipv6] = port
    return mux_server_to_port_map


def get_mac_to_port_name_map(asic_fdb, if_oid_to_port_name_map):
    """Return mac to port name map."""
    mac_to_port_name_map = {}
    for mac, port_br_oid in asic_fdb.items():
        if port_br_oid in if_oid_to_port_name_map:
            mac_to_port_name_map[mac] = if_oid_to_port_name_map[port_br_oid]
    return mac_to_port_name_map


def check_neighbor_consistency(neighbors, mux_states, hw_mux_states, mac_to_port_name_map,
                               asic_route_table, asic_neigh_table, asic_nexthop_table,
                               mux_server_to_port_map, port_neighbor_modes,
                               asic_no_host_route_neigh_table=None):
    """Checks if neighbors are consistent with mux states."""

    # Parse route table to get route destinations and their nexthop types
    route_to_nexthop_map = {}
    asic_route_destinations = set()

    for route_info in asic_route_table:
        try:
            route_details = json.loads(route_info["route_details"])
        except TypeError:
            continue
        route_dest = route_details["dest"].split("/")[0]
        asic_route_destinations.add(route_dest)

        nexthop_id = route_info["nexthop_id"]

        nexthop_type = NOT_AVAILABLE
        if nexthop_id in asic_nexthop_table:
            nexthop_info = asic_nexthop_table[nexthop_id]
            if nexthop_info["nexthop_type"] == "SAI_NEXT_HOP_TYPE_TUNNEL_ENCAP":
                nexthop_type = "TUNNEL"
            elif nexthop_info["nexthop_type"] == "SAI_NEXT_HOP_TYPE_IP":
                nexthop_type = "NEIGHBOR"
            else:
                nexthop_type = nexthop_info["nexthop_type"]

        route_to_nexthop_map[route_dest] = nexthop_type

    asic_neighs = set(json.loads(_)["ip"] for _ in asic_neigh_table)
    asic_no_host_route_neighs = set(json.loads(_)["ip"] for _ in (asic_no_host_route_neigh_table or []))

    check_results = []

    for neighbor_ip in natsorted(list(neighbors.keys())):
        mac = neighbors[neighbor_ip]

        is_zero_mac = (mac == ZERO_MAC)

        # Determine port and neighbor_mode for this neighbor
        port_name = None
        neighbor_mode = None

        if not is_zero_mac and mac in mac_to_port_name_map:
            port_name = mac_to_port_name_map[mac]
            # NOTE: mux server ips are always fixed to the mux port
            if neighbor_ip in mux_server_to_port_map:
                port_name = mux_server_to_port_map[neighbor_ip]
            # Get neighbor_mode for this port
            neighbor_mode = port_neighbor_modes.get(port_name, None)

            # Skip this neighbor if neighbor_mode is not set for the port
            if not neighbor_mode:
                WRITE_LOG_WARN("neighbor %s on port %s: neighbor_mode not configured in STATE_DB MUX_CABLE_TABLE",
                               neighbor_ip, port_name)
                continue

        if mac not in mac_to_port_name_map and not is_zero_mac:
            # for neighbors withou port default to host route mode
            neighbor_mode = "host-route"
            neighbor_attrs = NEIGHBOR_ATTRIBUTES_HOST_ROUTE
            check_result = {attr: NOT_AVAILABLE for attr in neighbor_attrs}
            check_result["NEIGHBOR"] = neighbor_ip
            check_result["MAC"] = mac
            check_result["_NEIGHBOR_MODE"] = neighbor_mode  # Internal field for grouping
            check_results.append(check_result)
            WRITE_LOG_WARN("neighbor %s port not found: neighbor_mode default to %s", neighbor_ip, neighbor_mode)
            continue

        # Determine which attributes to use based on neighbor_mode
        if neighbor_mode == "prefix-route":
            neighbor_attrs = NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE
        elif neighbor_mode == "host-route":
            neighbor_attrs = NEIGHBOR_ATTRIBUTES_HOST_ROUTE
        elif is_zero_mac:
            # NOTE: zero-mac neighbors have no port to look up neighbor_mode, so check them
            # as they are programmed in ASIC: a neighbor entry with NO_HOST_ROUTE is prefix-route.
            if neighbor_ip in asic_no_host_route_neighs:
                neighbor_attrs = NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE
                neighbor_mode = "prefix-route"
            else:
                neighbor_attrs = NEIGHBOR_ATTRIBUTES_HOST_ROUTE
                neighbor_mode = "host-route"
        else:
            WRITE_LOG_DEBUG("Skipping neighbor %s: unable to determine neighbor_mode (mac=%s, port=%s, mode=%s)",
                            neighbor_ip, mac, port_name if port_name else "N/A", neighbor_mode)
            continue

        check_result = {attr: NOT_AVAILABLE for attr in neighbor_attrs}
        check_result["NEIGHBOR"] = neighbor_ip
        check_result["MAC"] = mac
        check_result["_NEIGHBOR_MODE"] = neighbor_mode  # Internal field for grouping

        check_result["NEIGHBOR_IN_ASIC"] = neighbor_ip in asic_neighs

        if neighbor_mode == "prefix-route":
            check_result["PREFIX_ROUTE"] = neighbor_ip in asic_route_destinations
            check_result["NEXTHOP_TYPE"] = route_to_nexthop_map.get(neighbor_ip, NOT_AVAILABLE)
        else:
            check_result["TUNNEL_IN_ASIC"] = neighbor_ip in asic_route_destinations

        if is_zero_mac:
            # NOTE: for zero-mac neighbors, two situations:
            # 1. new neighbor just learnt, no neighbor entry in ASIC, tunnel route present in ASIC.
            # 2. neighbor expired, neighbor entry still present in ASIC:
            #    - host-route: the neighbor entry still installs the host route, no tunnel route in ASIC.
            #    - prefix-route: the neighbor entry is programmed with NO_HOST_ROUTE and installs no
            #      host route, so the prefix route must still be present in ASIC to forward the traffic.
            if neighbor_mode == "prefix-route":
                check_result["HWSTATUS"] = check_result["PREFIX_ROUTE"]
            else:
                check_result["HWSTATUS"] = check_result["NEIGHBOR_IN_ASIC"] or check_result["TUNNEL_IN_ASIC"]
        else:
            if port_name and port_name in mux_states:
                mux_state = mux_states[port_name]
                hw_mux_state = hw_mux_states[port_name]
                check_result["PORT"] = port_name
                check_result["MUX_STATE"] = mux_state
                check_result["IN_MUX_TOGGLE"] = mux_state != hw_mux_state

                if neighbor_mode == "prefix-route":
                    if mux_state == "active":
                        # For active mux state, neighbor should be in ASIC and route should point to neighbor nexthop
                        expected_nexthop = "NEIGHBOR"
                        check_result["HWSTATUS"] = (check_result["NEIGHBOR_IN_ASIC"] and
                                                    check_result["PREFIX_ROUTE"] and
                                                    check_result["NEXTHOP_TYPE"] == expected_nexthop)
                    elif mux_state == "standby":
                        # For standby mux state, route should point to tunnel nexthop
                        expected_nexthop = "TUNNEL"
                        check_result["HWSTATUS"] = (check_result["PREFIX_ROUTE"] and
                                                    check_result["NEXTHOP_TYPE"] == expected_nexthop)
                    else:
                        # skip as unknown mux state
                        continue
                else:
                    if mux_state == "active":
                        check_result["HWSTATUS"] = (check_result["NEIGHBOR_IN_ASIC"] and
                                                    (not check_result["TUNNEL_IN_ASIC"]))
                    elif mux_state == "standby":
                        check_result["HWSTATUS"] = ((not check_result["NEIGHBOR_IN_ASIC"]) and
                                                    check_result["TUNNEL_IN_ASIC"])
                    else:
                        # skip as unknown mux state
                        continue

        check_results.append(check_result)

    return check_results


def identify_suspect_neighbors(check_results):
    """Return list of (neighbor_ip, mac, port) tuples for rows that would currently be
    flagged as inconsistent and are eligible for a recheck.

    Eligibility: non-zero MAC, port resolved (not N/A), mux not mid-toggle, HWSTATUS False.
    Zero-MAC and in-toggle rows are intentionally excluded — they are handled (or
    suppressed) by existing logic and rechecking them adds no signal.
    """
    suspects = []
    for r in check_results:
        if r.get("MAC") == ZERO_MAC:
            continue
        if r.get("PORT", NOT_AVAILABLE) == NOT_AVAILABLE:
            continue
        if r.get("IN_MUX_TOGGLE") is True:
            continue
        if r.get("HWSTATUS") is False:
            suspects.append((r["NEIGHBOR"], r["MAC"], r["PORT"]))
    return suspects


def detect_bouncing(suspects, first_neighbors, first_mac_to_port,
                    second_neighbors, second_mac_to_port):
    """Return the set of neighbor IPs whose IP->MAC binding or MAC->port binding
    changed between two reads of APPL_DB:NEIGH_TABLE / ASIC_DB FDB.

    These are transient FDB / NEIGH races (a MAC moving between ports while
    orchagent / dualtor_neighbor_check is reading) — the inconsistency is not a
    real failure of mux/neighbor programming, just a snapshot caught mid-move.
    """
    bouncing = set()
    for ip, mac, _port in suspects:
        new_mac = second_neighbors.get(ip)
        if new_mac is None or new_mac != mac:
            # IP disappeared from NEIGH_TABLE or its MAC changed -> bouncing.
            bouncing.add(ip)
            continue

        first_port = first_mac_to_port.get(mac)
        new_port = second_mac_to_port.get(mac)
        if new_port != first_port:
            # MAC moved (or disappeared from) FDB between reads -> bouncing.
            bouncing.add(ip)
            continue
    return bouncing


def recheck_bouncing_neighbors(check_results, first_neighbors, first_mac_to_port,
                               appl_db, if_oid_to_port_name_map, delay_ms):
    """Re-read APPL_DB / ASIC_DB after `delay_ms` and identify suspect inconsistent
    neighbors that are actually mid-bounce (transient FDB / NEIGH race).

    Returns the set of bouncing neighbor IPs (subset of the suspect IPs). Empty
    when delay_ms <= 0, when there are no suspects, or when none of the suspects
    changed binding between reads.
    """
    if delay_ms <= 0:
        return set()

    suspects = identify_suspect_neighbors(check_results)
    if not suspects:
        return set()

    WRITE_LOG_INFO("Found %d suspect inconsistent neighbor(s); re-reading after %d ms "
                   "to filter transient FDB/NEIGH races.", len(suspects), delay_ms)
    time.sleep(delay_ms / 1000.0)

    suspect_ips = [ip for ip, _mac, _port in suspects]
    suspect_macs = sorted({mac for _ip, mac, _port in suspects})
    second_neighbors, second_asic_fdb = read_recheck_tables_from_db(appl_db, suspect_ips, suspect_macs)
    second_mac_to_port = get_mac_to_port_name_map(second_asic_fdb, if_oid_to_port_name_map)

    bouncing_ips = detect_bouncing(suspects, first_neighbors, first_mac_to_port,
                                   second_neighbors, second_mac_to_port)
    if bouncing_ips:
        WRITE_LOG_WARN("Detected %d transient (bouncing) neighbor(s); these will be "
                       "logged but not reported as inconsistent: %s",
                       len(bouncing_ips), sorted(bouncing_ips))
    return bouncing_ips


def parse_check_results(check_results, bouncing_ips=None):
    """Parse the check results to see if there are neighbors that are inconsistent with mux state."""
    failed_neighbors = []
    bool_to_yes_no = ("no", "yes")
    bool_to_consistency = ("inconsistent", "consistent")
    bouncing_ips = bouncing_ips or set()

    # Group check results by neighbor_mode
    prefix_route_results = []
    host_route_results = []

    for check_result in check_results:
        port = check_result["PORT"]
        is_zero_mac = check_result["MAC"] == ZERO_MAC
        neighbor_mode = check_result.get("_NEIGHBOR_MODE", "host-route")
        is_bouncing = (not is_zero_mac) and (
            check_result.get("_BOUNCING", False) or check_result["NEIGHBOR"] in bouncing_ips
        )

        if port == NOT_AVAILABLE and not is_zero_mac:
            host_route_results.append(check_result)
            continue

        in_toggle = check_result["IN_MUX_TOGGLE"]
        hwstatus = check_result["HWSTATUS"]
        if not is_zero_mac:
            check_result["IN_MUX_TOGGLE"] = bool_to_yes_no[in_toggle]
        check_result["NEIGHBOR_IN_ASIC"] = bool_to_yes_no[check_result["NEIGHBOR_IN_ASIC"]]

        if neighbor_mode == "prefix-route":
            check_result["PREFIX_ROUTE"] = bool_to_yes_no[check_result["PREFIX_ROUTE"]]
            prefix_route_results.append(check_result)
        else:
            check_result["TUNNEL_IN_ASIC"] = bool_to_yes_no[check_result["TUNNEL_IN_ASIC"]]
            host_route_results.append(check_result)

        if is_bouncing and not hwstatus:
            check_result["HWSTATUS"] = BOUNCING
        else:
            check_result["HWSTATUS"] = bool_to_consistency[hwstatus]
        if (not hwstatus):
            if is_zero_mac:
                failed_neighbors.append(check_result)
            elif not in_toggle and not is_bouncing:
                failed_neighbors.append(check_result)

    # Display prefix-route neighbors if any
    if prefix_route_results:
        WRITE_LOG_WARN("=" * 80)
        WRITE_LOG_WARN("Neighbors in PREFIX-ROUTE mode:")
        WRITE_LOG_WARN("=" * 80)
        output_lines = tabulate.tabulate(
            [[result[attr] for attr in NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE] for result in prefix_route_results],
            headers=NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE,
            tablefmt="simple"
        )
        for output_line in output_lines.split("\n"):
            WRITE_LOG_WARN(output_line)
        WRITE_LOG_WARN("")

    # Display host-route neighbors if any
    if host_route_results:
        WRITE_LOG_WARN("=" * 80)
        WRITE_LOG_WARN("Neighbors in HOST-ROUTE mode:")
        WRITE_LOG_WARN("=" * 80)
        output_lines = tabulate.tabulate(
            [[result[attr] for attr in NEIGHBOR_ATTRIBUTES_HOST_ROUTE] for result in host_route_results],
            headers=NEIGHBOR_ATTRIBUTES_HOST_ROUTE,
            tablefmt="simple"
        )
        for output_line in output_lines.split("\n"):
            WRITE_LOG_WARN(output_line)
        WRITE_LOG_WARN("")

    if failed_neighbors:
        WRITE_LOG_ERROR("Found neighbors that are inconsistent with mux states: %s", [_["NEIGHBOR"] for _ in failed_neighbors])

        # Group failed neighbors by mode for error output
        failed_prefix = [n for n in failed_neighbors if n.get("_NEIGHBOR_MODE") == "prefix-route"]
        failed_host = [n for n in failed_neighbors if n.get("_NEIGHBOR_MODE") != "prefix-route"]

        if failed_prefix:
            WRITE_LOG_ERROR("Failed PREFIX-ROUTE neighbors:")
            err_output_lines = tabulate.tabulate(
                [[neighbor[attr] for attr in NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE] for neighbor in failed_prefix],
                headers=NEIGHBOR_ATTRIBUTES_PREFIX_ROUTE,
                tablefmt="simple"
            )
            for output_line in err_output_lines.split("\n"):
                WRITE_LOG_ERROR(output_line)

        if failed_host:
            WRITE_LOG_ERROR("Failed HOST-ROUTE neighbors:")
            err_output_lines = tabulate.tabulate(
                [[neighbor[attr] for attr in NEIGHBOR_ATTRIBUTES_HOST_ROUTE] for neighbor in failed_host],
                headers=NEIGHBOR_ATTRIBUTES_HOST_ROUTE,
                tablefmt="simple"
            )
            for output_line in err_output_lines.split("\n"):
                WRITE_LOG_ERROR(output_line)
        return False, failed_neighbors
    return True, failed_neighbors


def run_neighbor_check(appl_db, mux_server_to_port_map, if_oid_to_port_name_map,
                       recheck_delay_ms=DEFAULT_RECHECK_DELAY_MS):
    """Run the dualtor neighbor consistency check once."""
    neighbors, mux_states, hw_mux_states, port_neighbor_modes, asic_fdb, asic_route_table, asic_neigh_table, \
        asic_nexthop_table, asic_no_host_route_neigh_table = read_tables_from_db(appl_db)
    mac_to_port_name_map = get_mac_to_port_name_map(asic_fdb, if_oid_to_port_name_map)

    check_results = check_neighbor_consistency(
        neighbors,
        mux_states,
        hw_mux_states,
        mac_to_port_name_map,
        asic_route_table,
        asic_neigh_table,
        asic_nexthop_table,
        mux_server_to_port_map,
        port_neighbor_modes,
        asic_no_host_route_neigh_table
    )

    bouncing_ips = recheck_bouncing_neighbors(
        check_results,
        neighbors,
        mac_to_port_name_map,
        appl_db,
        if_oid_to_port_name_map,
        recheck_delay_ms,
    )
    for check_result in check_results:
        if check_result["NEIGHBOR"] in bouncing_ips:
            check_result["_BOUNCING"] = True

    return check_results


def main():
    """Main entry point for dualtor neighbor consistency check."""
    args = parse_args()
    config_logging(args)

    config_db = swsscommon.ConfigDBConnector(use_unix_socket_path=True)
    config_db.connect()
    appl_db = swsscommon.DBConnector(
        "APPL_DB", REDIS_TIMEOUT_MSECS, False, DEFAULT_NAMESPACE, True
    )

    mux_cables = get_mux_cable_config(config_db)

    if not is_dualtor(config_db) or not mux_cables:
        WRITE_LOG_DEBUG("Not a valid dualtor setup, skip the check.")
        return 0

    mux_server_to_port_map = get_mux_server_to_port_map(mux_cables)
    if_oid_to_port_name_map = get_if_br_oid_to_port_name_map()

    check_results = run_neighbor_check(
        appl_db, mux_server_to_port_map, if_oid_to_port_name_map, args.recheck_delay_ms
    )
    res, failed_neighbors = parse_check_results(check_results)

    if not res:
        flush_count = flush_inconsistent_neighbors(failed_neighbors)
        if flush_count:
            WRITE_LOG_WARN("Flushed %d inconsistent neighbor entries.", flush_count)
            WRITE_LOG_WARN(
                "Waiting %d seconds before rerunning dualtor neighbor check.",
                POST_FLUSH_CHECK_DELAY_SEC
            )
            time.sleep(POST_FLUSH_CHECK_DELAY_SEC)
            check_results = run_neighbor_check(
                appl_db, mux_server_to_port_map, if_oid_to_port_name_map, args.recheck_delay_ms
            )
            res, _ = parse_check_results(check_results)
            if not res:
                WRITE_LOG_ERROR("ALERT: post-flush dualtor neighbor check still found inconsistent neighbors.")
        else:
            WRITE_LOG_ERROR("ALERT: no inconsistent neighbor entries were flushed.")

    return 0 if res else 1


if __name__ == "__main__":
    sys.exit(main())
