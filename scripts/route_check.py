#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
What it is:
    The routes flow from APPL-DB to ASIC-DB, via orchagent.
    This tool's job is to verify that all routes added to APPL-DB do
    get into ASIC-DB.


How:
    NOTE: The flow from APPL-DB to ASIC-DB takes non zero milliseconds.
    1) Initiate subscribe for ASIC-DB updates.
    2) Read APPL-DB & ASIC-DB
    3) Get the diff.
    4) If any diff,
        4.1) Collect subscribe messages for a second
        4.2) check diff against the subscribe messages
    5) Rule out local interfaces & default routes
    6) Confirm outstanding diffs against fresh snapshots after two seconds.
       Report only the same prefix/category in both comparisons.
    7) Report routes still held from BGP neighbors that are down
       (stuck_BGP_routes), e.g. when FRR skipped them while clearing the peer.

To verify:
    Run this tool in SONiC switch and watch the result. In case of failure
    checkout the result to validate the failure.
    To simulate failure:
        Stop Orchagent.
        Run this tool, and likely you would see some failures.
        You could potentially remove / add routes in APPL / ASIC DBs with orchagent
        down to ensure failure.
        Analyze the reported failures to match expected.
    You may use the exit code to verify the result as success or not.



"""

from utilities_common.redis_transport import cli_uses_unix_socket
import argparse
from enum import Enum
import ipaddress
import json
import math
import os
import re
import sys
import syslog
import time
import signal
import traceback
import subprocess
import concurrent.futures
import ijson

from ipaddress import ip_network
from swsscommon import swsscommon
from utilities_common import chassis
from sonic_py_common import multi_asic, device_info
from utilities_common.general import load_db_config

APPL_DB_NAME = 'APPL_DB'
ASIC_DB_NAME = 'ASIC_DB'
ASIC_TABLE_NAME = 'ASIC_STATE'
ASIC_KEY_PREFIX = 'SAI_OBJECT_TYPE_ROUTE_ENTRY:'

SUBSCRIBE_WAIT_SECS = 1
ROUTE_CONFIRM_WAIT_SECS = 2

# Max of 2 minutes on normal devices and 5 minutes on virtual chassis
TIMEOUT_SECONDS = 120 if not device_info.is_virtual_chassis() else 360

UNIT_TESTING = 0

os.environ['PYTHONUNBUFFERED'] = 'True'

PREFIX_SEPARATOR = '/'
IPV6_SEPARATOR = ':'

MIN_SCAN_INTERVAL = 10      # Every 10 seconds
MAX_SCAN_INTERVAL = 3600    # An hour

PRINT_MSG_LEN_MAX = 1000
PRINT_MSG_TRUNCATION_SUFFIX = " ... (truncated)"

FRR_CHECK_RETRIES = 3
FRR_WAIT_TIME = 15

# Address families checked for routes held from down BGP neighbors
BGP_AFIS = ("ipv4", "ipv6")
BGP_AF_KEYS = {"ipv4": "ipv4Unicast", "ipv6": "ipv6Unicast"}
BGP_SHOW_TIMEOUT_SECS = 30

# How long to wait for vtysh to exit once we have closed the read end
VTYSH_EXIT_TIMEOUT_SECONDS = 10

# How long to wait for the direct child to be reaped after we SIGKILL it
SIGKILL_REAP_TIMEOUT_SECONDS = 3

REDIS_TIMEOUT_MSECS = 0


class Level(Enum):
    ERR = 'ERR'
    INFO = 'INFO'
    DEBUG = 'DEBUG'

    def __str__(self):
        return self.value


report_level = syslog.LOG_WARNING
write_to_syslog = False


def handler(signum, frame):
    print_message(
        syslog.LOG_ERR,
        "Aborting routeCheck.py upon timeout signal after {} seconds".
        format(TIMEOUT_SECONDS))
    print_message(syslog.LOG_ERR, str(traceback.extract_stack()))
    raise Exception("timeout occurred")


def set_level(lvl, log_to_syslog):
    """
    Sets the log level
    :param lvl: Log level as ERR/INFO/DEBUG; default: syslog.LOG_ERR
    :param log_to_syslog; True - write into syslog. False: skip
    :return None
    """
    global report_level
    global write_to_syslog

    write_to_syslog = log_to_syslog
    if (lvl == Level.INFO):
        report_level = syslog.LOG_INFO

    if (lvl == Level.DEBUG):
        report_level = syslog.LOG_DEBUG


def print_message(lvl, *args, write_to_stdout=True):
    """
    print and log the message for given level.
    :param lvl: Log level for this message as ERR/INFO/DEBUG
    :param args: message as list of strings or convertible to string
    :param write_to_stdout: print the message to stdout if set to true
    :return msg string (may be truncated)
    """
    msg = ""
    truncated = False
    if (lvl <= report_level):
        for arg in args:
            rem_len = PRINT_MSG_LEN_MAX - len(msg)
            if rem_len <= 0:
                truncated = True
                break
            s = str(arg)
            if len(s) > rem_len:
                truncated = True
            msg += s[0:rem_len]

        if truncated and PRINT_MSG_LEN_MAX > len(PRINT_MSG_TRUNCATION_SUFFIX):
            msg = msg[:PRINT_MSG_LEN_MAX - len(PRINT_MSG_TRUNCATION_SUFFIX)] + PRINT_MSG_TRUNCATION_SUFFIX

        if write_to_stdout:
            print(msg)
        if write_to_syslog:
            syslog.syslog(lvl, msg)

    return msg


def add_prefix(ip):
    """
    helper add static prefix based on IP type
    :param ip: IP to add prefix as string.
    :return ip + "/32 or /128"
    """
    if ip.find(IPV6_SEPARATOR) == -1:
        ip = ip + PREFIX_SEPARATOR + "32"
    else:
        ip = ip + PREFIX_SEPARATOR + "128"
    return str(ip_network(ip))


def add_prefix_ifnot(ip):
    """
    helper add static prefix if absent
    :param ip: IP to add prefix as string.
    :return ip with prefix
    """
    return str(ip_network(ip)) if ip.find(PREFIX_SEPARATOR) != -1 else add_prefix(ip)


def is_local(ip):
    """
    helper to check if this IP qualify as link local
    :param ip: IP to check as string
    :return True if link local, else False
    """
    t = ipaddress.ip_address(ip.split("/")[0])
    return t.is_link_local


def is_default_route(ip):
    """
    helper to check if this IP is default route
    :param ip: IP to check as string
    :return True if default, else False
    """
    t = ipaddress.ip_address(ip.split("/")[0])
    return t.is_unspecified and ip.split("/")[1] == "0"


def cmps(s1, s2):
    """
    helper to compare two strings
    :param s1: left string
    :param s2: right string
    :return comparison result as -1/0/1
    """
    if (s1 == s2):
        return 0
    if (s1 < s2):
        return -1
    return 1


def diff_sorted_lists(t1, t2):
    """
    helper to compare two sorted lists.
    :param t1: list 1
    :param t2: list 2
    :return (<t1 entries that are not in t2>, <t2 entries that are not in t1>)
    """
    t1_x = t2_x = 0
    t1_miss = []
    t2_miss = []
    t1_len = len(t1)
    t2_len = len(t2)
    while t1_x < t1_len and t2_x < t2_len:
        d = cmps(t1[t1_x], t2[t2_x])
        if (d == 0):
            t1_x += 1
            t2_x += 1
        elif (d < 0):
            t1_miss.append(t1[t1_x])
            t1_x += 1
        else:
            t2_miss.append(t2[t2_x])
            t2_x += 1

    while t1_x < t1_len:
        t1_miss.append(t1[t1_x])
        t1_x += 1

    while t2_x < t2_len:
        t2_miss.append(t2[t2_x])
        t2_x += 1
    return t1_miss, t2_miss


def checkout_rt_entry(k):
    """
    helper to filter out correct keys and strip out IP alone.
    :param ip: key to check as string
    :return (True, ip) or (False, None)
    """
    if k.startswith(ASIC_KEY_PREFIX):
        e = k.lower()[len(ASIC_KEY_PREFIX) + len('{"dest":"'):].split("\"", 1)[0]
        if not is_local(e):
            return True, e
    return False, None


def get_subscribe_updates(selector, subs):
    """
    helper to collect subscribe messages for a period
    :param selector: Selector object to wait
    :param subs: Subscription object to pop messages
    :return (add, del) messages as sorted
    """
    adds = []
    deletes = []
    deadline = time.monotonic() + SUBSCRIBE_WAIT_SECS

    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        selector.select(math.ceil(remaining * 1000))
        while time.monotonic() < deadline:
            key, op, val = subs.pop()
            if not key:
                break
            res, e = checkout_rt_entry(key)
            if res:
                if op == "SET":
                    adds.append(e)
                elif op == "DEL":
                    deletes.append(e)

    print_message(syslog.LOG_DEBUG, "adds={}".format(adds))
    print_message(syslog.LOG_DEBUG, "dels={}".format(deletes))
    return (sorted(adds), sorted(deletes))


def is_vrf(k):
    return k.startswith("Vrf")


def get_appdb_routes(namespace):
    """
    helper to read route table from APPL-DB.
    :return list of sorted routes with prefix ensured
    """
    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    print_message(syslog.LOG_DEBUG, "APPL DB connected for routes")
    tbl = swsscommon.Table(db, 'ROUTE_TABLE')
    keys = tbl.getKeys()

    valid_rt = []
    for k in keys:
        if (is_vrf(k)):
            k = k.split(":", 1)[1]

        if not is_local(k):
            valid_rt.append(add_prefix_ifnot(k.lower()))

    print_message(syslog.LOG_DEBUG, json.dumps({"ROUTE_TABLE": sorted(valid_rt)}, indent=4))
    return sorted(valid_rt)


def get_asicdb_routes(namespace):
    """
    helper to read present route entries from ASIC-DB and
    as well initiate selector for ASIC-DB:ASIC-state updates.
    :return (selector,  subscriber, <list of sorted routes>)
    """
    db = swsscommon.DBConnector(ASIC_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    subs = swsscommon.SubscriberStateTable(db, ASIC_TABLE_NAME)
    print_message(syslog.LOG_DEBUG, "ASIC DB {} connected".format(namespace))

    rt = []
    while True:
        k, _, _ = subs.pop()
        if not k:
            break
        res, e = checkout_rt_entry(k)
        if res:
            rt.append(e)

    print_message(syslog.LOG_DEBUG, json.dumps({"ASIC_ROUTE_ENTRY": sorted(rt)}, indent=4))

    selector = swsscommon.Select()
    selector.addSelectable(subs)
    return (selector, subs, sorted(rt))


def get_appdb_sids(namespace):
    """
    helper to read SIDs table from APPL-DB.
    :return list of sorted SIDs with prefix ensured
    """
    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    print_message(syslog.LOG_DEBUG, "APPL DB connected for sids")
    tbl = swsscommon.Table(db, 'SRV6_MY_SID_TABLE')
    keys = tbl.getKeys()

    sids = sorted(keys)
    print_message(syslog.LOG_DEBUG, json.dumps({"APPL_MY_SID_TABLE": sids}, indent=4))
    return sids


def get_asicdb_sids(namespace):
    """
    helper to read SIDs table from APPL-DB.
    :return list of sorted SIDs with prefix ensured
    """
    db = swsscommon.DBConnector(ASIC_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    print_message(syslog.LOG_DEBUG, "ASIC DB connected for sids")
    tbl = swsscommon.Table(db, ASIC_TABLE_NAME)
    keys = tbl.getKeys()

    sids = []
    for k in keys:
        content = k.split(":", 1)
        if content[0] != 'SAI_OBJECT_TYPE_MY_SID_ENTRY':
            continue
        sid_info = json.loads(content[1])
        sid_entry = ":".join([
            sid_info.get("locator_block_len", "0"),
            sid_info.get("locator_node_len", "0"),
            sid_info.get("function_len", "0"),
            sid_info.get("args_len", "0"),
            sid_info.get("sid")
        ])

        sids.append(sid_entry)

    sids = sorted(sids)
    print_message(syslog.LOG_DEBUG, json.dumps({"ASIC_MY_SID_TABLE": sids}, indent=4))
    return sids


def is_suppress_fib_pending_enabled(namespace):
    """
    Returns True if FIB suppression is enabled, False otherwise
    """
    cfg_db = multi_asic.connect_config_db_for_ns(namespace, use_tcp=not cli_uses_unix_socket())
    state = cfg_db.get_entry('DEVICE_METADATA', 'localhost').get('suppress-fib-pending')

    return state == 'enabled'


def fetch_routes(ipv6=False, namespace=multi_asic.DEFAULT_NAMESPACE):
    """
    Fetch routes using the given command.
    Uses ijson for streaming JSON parsing to handle large route tables efficiently.
    Parses each prefix entry as soon as it becomes available instead of waiting for the entire JSON.
    """
    missing_routes = []
    failing_routes = []

    asic_id = []
    if namespace is not multi_asic.DEFAULT_NAMESPACE:
        asic_id = ['-n', str(multi_asic.get_asic_id_from_name(namespace))]

    if ipv6:
        cmd = ["sudo", "vtysh"] + asic_id + ["-c", "show ipv6 route json"]
    else:
        cmd = ["sudo", "vtysh"] + asic_id + ["-c", "show ip route json"]

    def process_route_entry(prefix, route_entry):
        """Process a single route entry and add to missing_routes if needed."""
        if route_entry.get('protocol') in ('connected', 'kernel', 'static'):
            return
        if route_entry.get('vrfName') != 'default':
            return
        # skip if this bgp source prefix is not selected as best
        if not route_entry.get('selected', False):
            return
        if not route_entry.get('offloaded', False):
            missing_routes.append({'prefix': prefix, 'protocol': route_entry.get('protocol', '')})
        if route_entry.get('failed', False):
            failing_routes.append(prefix)

    try:
        # Deliberately not used as a context manager: Popen.__exit__ ends in an
        # unbounded wait(), which is the hang this whole change removes. Every
        # wait() below is bounded.
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
        completed = False
        return_code = None
        try:
            # Use ijson to parse the JSON stream incrementally
            # kvitems('') iterates over key-value pairs at the root level
            # This gives us each prefix and its route entries as they become available
            for prefix, route_entries in ijson.kvitems(proc.stdout, ''):
                # Process each route entry for this prefix
                if isinstance(route_entries, list):
                    for route_entry in route_entries:
                        process_route_entry(prefix, route_entry)
                else:
                    # Handle case where route_entries is not a list (shouldn't happen with valid FRR output)
                    print_message(syslog.LOG_WARNING, f"Unexpected route entry format for prefix {prefix}")
            completed = True

        except Exception as e:
            # Parse errors are logged and swallowed, exactly as before: this
            # returns whatever it managed to parse.
            print_message(syslog.LOG_WARNING, f"Error while parsing vtysh JSON stream: {e}")
        finally:
            # Closing the read end is what releases the chain, and it has to
            # happen before any wait(). An abandoned read leaves vtysh blocked
            # in write() with megabytes still queued; closing makes that write
            # fail with EPIPE, so vtysh, the /usr/bin/vtysh wrapper and the
            # docker exec client all unwind and the exec session is released.
            # Waiting first is the deadlock this change removes.
            # A finally (not a flag) so KeyboardInterrupt takes this path too.
            if proc.stdout:
                proc.stdout.close()
            try:
                # In the same finally so the child is reaped even while a
                # KeyboardInterrupt is propagating, which would otherwise skip
                # this and leave the direct child a zombie. Bounded: nothing
                # left to wait on, and fetch_routes runs on a worker thread the
                # SIGALRM watchdog cannot interrupt, so it must not block here.
                return_code = proc.wait(timeout=VTYSH_EXIT_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                # Closing only releases a process that goes on to write. One
                # hung without writing needs the signal, and route_check runs
                # on a timer, so walking away would leak a child per timeout.
                #
                # This reaches the direct child only: sudo does not propagate
                # SIGKILL, so the /usr/bin/vtysh wrapper and the docker exec
                # client below it are not covered. Reaching those would need
                # the process group, which this function deliberately does not
                # use - os.killpg() cannot signal the root-owned processes sudo
                # spawns unless route_check is root, and kill(-pgid) reports
                # success as long as it reached sudo, so the failure is silent.
                # Whatever it does not cover still unwinds by itself the moment
                # it writes into the pipe we closed above.
                print_message(syslog.LOG_ERR,
                              f"vtysh (pid {proc.pid}) did not exit; killing the direct child")
                proc.kill()
                try:
                    # Leave return_code as None: the exit code from here on is
                    # our own SIGKILL, not something vtysh should be judged by.
                    proc.wait(timeout=SIGKILL_REAP_TIMEOUT_SECONDS)
                except subprocess.TimeoutExpired:
                    print_message(syslog.LOG_ERR,
                                  f"vtysh (pid {proc.pid}) survived SIGKILL; abandoning")
            # Never return from here: a return inside finally would swallow an
            # in-flight KeyboardInterrupt.

        # After an abandoned read vtysh dies of SIGPIPE, which sudo reports as
        # 141. That is this function's own doing, not a vtysh failure.
        if completed and return_code not in (None, 0):
            print_message(syslog.LOG_WARNING, f"Subprocess exited with non-zero return code: {return_code}")

    except FileNotFoundError:
        print_message(syslog.LOG_ERR, f"Error: Command '{cmd[0]}' not found.")
    except Exception as e:
        print_message(syslog.LOG_ERR, f"An error occurred: {e}")

    return missing_routes, failing_routes


def get_frr_routes_parallel(namespace):
    """
    Read routes from zebra through CLI command for IPv4 and IPv6 in parallel
    :return combined IPv4 and IPv6 routes dictionary.
    """
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_v4 = executor.submit(fetch_routes, ipv6=False, namespace=namespace)
        future_v6 = executor.submit(fetch_routes, ipv6=True, namespace=namespace)

        # Wait for both results to complete
        v4_routes = future_v4.result()
        v6_routes = future_v6.result()

    # Combine both IPv4 and IPv6 routes
    v4_miss_rt, v4_fail_rt = v4_routes
    v6_miss_rt, v6_fail_rt = v6_routes
    v4_miss_rt += v6_miss_rt
    v4_fail_rt += v6_fail_rt
    print_message(syslog.LOG_DEBUG, "FRR Missing Routes: namespace={}, routes={}".format(namespace, v4_miss_rt))
    print_message(syslog.LOG_DEBUG, "FRR Failed Routes: namespace={}, routes={}".format(namespace, v4_fail_rt))
    return v4_miss_rt, v4_fail_rt


def get_interfaces(namespace):
    """
    helper to read interface table from APPL-DB.
    :return sorted list of IP addresses with added prefix
    """
    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    print_message(syslog.LOG_DEBUG, "APPL DB connected for interfaces")
    tbl = swsscommon.Table(db, 'INTF_TABLE')
    keys = tbl.getKeys()

    intf = []
    for k in keys:
        lst = re.split(':', k.lower(), maxsplit=1)
        if len(lst) == 1:
            # No IP address in key; ignore
            continue

        ip = add_prefix(lst[1].split("/", -1)[0])
        if not is_local(ip):
            intf.append(ip)

    print_message(syslog.LOG_DEBUG, json.dumps({"APPL_DB_INTF": sorted(intf)}, indent=4))
    return sorted(intf)


def is_point_to_point_prefix(prefix):
    """
    check if a given prefix is a p2p /31 ipv4 prefix or a /126 ipv6 prefix
    :return sorted list of local p2p IP prefixes
    """
    try:
        network = ipaddress.ip_network(prefix, strict=False)
        if isinstance(network, ipaddress.IPv4Network) and network.prefixlen == 31:
            return True
        if isinstance(network, ipaddress.IPv6Network) and network.prefixlen == 126:
            return True
        return False
    except ValueError:
        return False


def get_local_p2p_ips(namespace):
    """
    helper to read p2p local IPs from interface table in APPL-DB.
    :return sorted list of local p2p IP addresses
    """
    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    print_message(syslog.LOG_DEBUG, "APPL DB connected for interfaces")
    tbl = swsscommon.Table(db, 'INTF_TABLE')
    keys = tbl.getKeys()

    intf = []
    for k in keys:
        lst = re.split(':', k.lower(), maxsplit=1)
        if len(lst) == 1:
            # No IP address in key; ignore
            continue

        ip = lst[1]

        if is_point_to_point_prefix(ip):
            intf.append(ip)

    print_message(syslog.LOG_DEBUG, json.dumps({"APPL_DB_INTF": sorted(intf)}, indent=4))
    return sorted(intf)


def filter_out_local_p2p_ips(namespace, keys):
    """
    helper to filter out local p2p IPs
    :param keys: APPL-DB:ROUTE_TABLE Routes to check.
    :return keys filtered out of local
    """
    rt = []
    if_tbl_ips = set(get_local_p2p_ips(namespace))

    for k in keys:
        if k in if_tbl_ips:
            continue
        rt.append(k)

    return rt


def filter_out_local_interfaces(namespace, keys):
    """
    helper to filter out local interfaces
    :param keys: APPL-DB:ROUTE_TABLE Routes to check.
    :return keys filtered out of local
    """
    rt = []
    local_if_lst = {'eth0', 'eth1', 'docker0'}  # eth1 is added to skip route installed in AAPL_DB on packet-chassis
    local_if_lo = [r'tun0', r'lo', r'Loopback\d+']

    chassis_local_intfs = chassis.get_chassis_local_interfaces()
    local_if_lst.update(set(chassis_local_intfs))

    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    tbl = swsscommon.Table(db, 'ROUTE_TABLE')

    for k in keys:
        e = dict(tbl.get(k)[1])

        ifname = e.get('ifname', '')
        if ifname in local_if_lst:
            continue

        if any([re.match(x, ifname) for x in local_if_lo]):
            nh = e.get('nexthop')
            if not nh or ipaddress.ip_address(nh).is_unspecified:
                continue

        rt.append(k)

    return rt


def filter_out_voq_neigh_routes(namespace, keys):
    """
    helper to filter out voq neigh routes. These are the
    routes statically added for the voq neighbors. We skip
    writing route entries in asic db for these. We filter
    out reporting error on all the host routes written on
    inband interface prefixed with "Ethernte-IB"
    :param namespace: Asic namespace, keys: APPL-DB:ROUTE_TABLE Routes to check.
    :return keys filtered out for voq neigh routes
    """
    rt = []
    local_if_re = [r'Ethernet-IB\d+']

    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    tbl = swsscommon.Table(db, 'ROUTE_TABLE')

    for k in keys:
        prefix = k.split("/")
        e = dict(tbl.get(k)[1])
        if not e:
            # Prefix might have been added. So try w/o it.
            e = dict(tbl.get(prefix[0])[1])
        if not e or \
            all([not (re.match(x, e['ifname']) and
                ((prefix[1] == "32" and e['nexthop'] == "0.0.0.0") or
                (prefix[1] == "128" and e['nexthop'] == "::"))) for x in local_if_re]):
            rt.append(k)

    return rt


def filter_out_default_routes(lst):
    """
    helper to filter out default routes
    :param lst: list to filter
    :return filtered list.
    """
    upd = []

    for rt in lst:
        if not is_default_route(rt):
            upd.append(rt)

    return upd


def filter_out_vnet_routes(namespace, routes):
    """
    Helper to filter out VNET routes
    :param routes: list of routes to filter
    :return filtered list of routes.
    """
    db = swsscommon.DBConnector('APPL_DB', REDIS_TIMEOUT_MSECS, False, namespace)

    vnet_route_table = swsscommon.Table(db, 'VNET_ROUTE_TABLE')
    vnet_route_tunnel_table = swsscommon.Table(db, 'VNET_ROUTE_TUNNEL_TABLE')

    vnet_routes_db_keys = vnet_route_table.getKeys() + vnet_route_tunnel_table.getKeys()

    vnet_routes = []

    for vnet_route_db_key in vnet_routes_db_keys:
        vnet_route_attrs = vnet_route_db_key.split(':', 1)
        vnet_route = add_prefix_ifnot(vnet_route_attrs[1].lower())
        vnet_routes.append(vnet_route)

    updated_routes = []

    for route in routes:
        if not (route in vnet_routes):
            updated_routes.append(route)

    return updated_routes


def is_dualtor(config_db):
    device_metadata = config_db.get_table('DEVICE_METADATA')
    subtype = device_metadata['localhost'].get('subtype', '')
    return subtype.lower() == 'dualtor'


def filter_out_standalone_tunnel_routes(namespace, routes):

    config_db = multi_asic.connect_config_db_for_ns(namespace, use_tcp=not cli_uses_unix_socket())

    if not is_dualtor(config_db):
        return routes

    app_db = swsscommon.DBConnector('APPL_DB', REDIS_TIMEOUT_MSECS, False, namespace)
    neigh_table = swsscommon.Table(app_db, 'NEIGH_TABLE')
    neigh_keys = neigh_table.getKeys()
    standalone_tunnel_route_ips = []
    updated_routes = []

    for neigh in neigh_keys:
        _, mac = neigh_table.hget(neigh, 'neigh')
        if mac == '00:00:00:00:00:00':
            # remove preceding 'VlanXXXX' to get just the neighbor IP
            neigh_ip = ':'.join(neigh.split(':')[1:])
            standalone_tunnel_route_ips.append(neigh_ip)

    if not standalone_tunnel_route_ips:
        return routes

    for route in routes:
        ip, subnet = route.split('/')
        ip_version = ipaddress.ip_address(ip).version

        # we want to keep the route if it is not a standalone tunnel route.
        # if the route subnet contains more than one address, it is not a
        # standalone tunnel route
        if (ip not in standalone_tunnel_route_ips) or \
           ((ip_version == 6 and subnet != '128') or (ip_version == 4 and subnet != '32')):
            updated_routes.append(route)

    return updated_routes


def is_feature_bgp_enabled(namespace):
    """
    Check if bgp feature is enabled or disabled.
    Return True if enabled else False.
    """
    cfg_db = multi_asic.connect_config_db_for_ns(namespace, use_tcp=not cli_uses_unix_socket())
    feature_table = cfg_db.get_table("FEATURE")
    bgp_enabled = False
    if 'bgp' in feature_table:
        if feature_table['bgp']["state"] == "enabled":
            bgp_enabled = True
    return bgp_enabled


def check_frr_pending_routes(namespace):
    """
    Check FRR routes for offload flag presence by executing "show ip route json".
    Returns lists of routes that are persistently non-offloaded across all retry
    iterations (intersection logic).

    Intersection approach: only routes that appear as stuck in *every* poll
    are returned for mitigation.  A route that clears between iterations is
    converging normally and should not be mitigated.
    """
    acc_miss = []
    acc_fail = []

    for i in range(FRR_CHECK_RETRIES):
        curr_miss, curr_fail = get_frr_routes_parallel(namespace)

        if i == 0:
            acc_miss = curr_miss
            acc_fail = curr_fail
        else:
            curr_miss_set = {entry['prefix'] for entry in curr_miss}
            curr_fail_set = set(curr_fail)
            acc_miss = [entry for entry in acc_miss if entry['prefix'] in curr_miss_set]
            acc_fail = [prefix for prefix in acc_fail if prefix in curr_fail_set]

        if not acc_miss and not acc_fail:
            break

        if i < FRR_CHECK_RETRIES - 1:
            time.sleep(FRR_WAIT_TIME)

    missed_rt = acc_miss
    failed_rt = acc_fail

    excluded_miss = {entry['prefix'] for entry in curr_miss} - {entry['prefix'] for entry in acc_miss}
    excluded_fail = set(curr_fail) - set(acc_fail)
    if excluded_miss or excluded_fail:
        print_message(syslog.LOG_DEBUG,
                      f"Routes pending in final poll but excluded by intersection "
                      f"(not mitigated): missed={excluded_miss} failed={excluded_fail}")

    print_message(syslog.LOG_DEBUG, f"FRR missed routes: {missed_rt}")
    print_message(syslog.LOG_DEBUG, f"FRR failed routes: {failed_rt}")
    return missed_rt, failed_rt


def mitigate_installed_not_offloaded_frr_routes(namespace, missed_frr_rt, rt_appl):
    """
    Mitigate installed but not offloaded FRR routes.

    In case route exists in APPL_DB, this function will manually send a notification to fpmsyncd
    to trigger the flow that sends offload flag to zebra.

    It is designed to mitigate a problem when orchagent fails to send notification about installed route to fpmsyncd
    or fpmsyncd not being able to read the notification or in case zebra fails to receive offload update due to variety of reasons.
    All of the above mentioned cases must be considered as a bug, but even in that case we will report an error in the log but
    given that this script ensures the route is installed in the hardware it will automitigate such a bug.
    """
    db = swsscommon.DBConnector('APPL_STATE_DB', REDIS_TIMEOUT_MSECS, False, namespace, True)
    response_producer = swsscommon.NotificationProducer(db, f'{APPL_DB_NAME}_{swsscommon.APP_ROUTE_TABLE_NAME}_RESPONSE_CHANNEL')
    for entry in [entry for entry in missed_frr_rt if entry['prefix'] in rt_appl]:
        fvs = swsscommon.FieldValuePairs([('err_str', 'SWSS_RC_SUCCESS'), ('protocol', entry['protocol'])])
        response_producer.send('SWSS_RC_SUCCESS', entry['prefix'], fvs)

        print_message(syslog.LOG_ERR, f'Mitigated route {entry["prefix"]}', write_to_stdout=False)


def get_soc_ips(config_db):
    mux_table = config_db.get_table('MUX_CABLE')
    soc_ips = []
    for _, mux_entry in mux_table.items():
        if mux_entry.get("cable_type", "") == "active-active":
            if "soc_ipv4" in mux_entry and mux_entry["soc_ipv4"]:
                soc_ips.append(mux_entry["soc_ipv4"])

            if "soc_ipv6" in mux_entry and mux_entry["soc_ipv6"]:
                soc_ips.append(mux_entry["soc_ipv6"])

    return soc_ips


def filter_out_soc_ip_routes(namespace, routes):
    """
    Ignore ASIC only routes for SOC IPs

    For active-active cables, we want the tunnel route for SOC IPs
    to only be programmed to the ASIC and not to the kernel. This is to allow
    gRPC connections coming from ycabled to always use the direct link (since this
    will use the kernel routing table), but still provide connectivity to any external
    traffic in case of a link issue (since this traffic will be forwarded by the ASIC).
    """
    config_db = multi_asic.connect_config_db_for_ns(namespace, use_tcp=not cli_uses_unix_socket())

    if not is_dualtor(config_db):
        return routes

    soc_ips = get_soc_ips(config_db)

    if not soc_ips:
        return routes

    updated_routes = []
    for route in routes:
        if route not in soc_ips:
            updated_routes.append(route)

    return updated_routes


def get_vlan_neighbors(namespace):
    """Return a list of VLAN neighbors."""
    db = swsscommon.DBConnector(APPL_DB_NAME, REDIS_TIMEOUT_MSECS, False, namespace)
    print_message(syslog.LOG_DEBUG, "APPL DB connected for neighbors")
    tbl = swsscommon.Table(db, 'NEIGH_TABLE')
    neigh_entries = tbl.getKeys()

    valid_neighs = []
    for neigh_entry in neigh_entries:
        if ':' in neigh_entry:
            device, prefix = neigh_entry.split(':', 1)
            if device.startswith("Vlan"):
                valid_neighs.append(add_prefix_ifnot(prefix.lower()))

    print_message(syslog.LOG_DEBUG, "Vlan neighbors:",  json.dumps(valid_neighs, indent=4))
    return valid_neighs


def filter_out_vlan_neigh_route_miss(namespace, rt_appl_miss, rt_asic_miss):
    """Ignore any route miss for vlan neighbor IPs."""

    def _filter_out_neigh_route(routes, neighs):
        updated_routes = []
        ignored_routes = []
        for route in routes:
            if route in neighs:
                ignored_routes.append(route)
            else:
                updated_routes.append(route)
        return updated_routes, ignored_routes

    config_db = multi_asic.connect_config_db_for_ns(namespace, use_tcp=not cli_uses_unix_socket())

    if is_dualtor(config_db):
        vlan_neighs = set(get_vlan_neighbors(namespace))
        rt_appl_miss, ignored_rt_appl_miss = _filter_out_neigh_route(rt_appl_miss, vlan_neighs)
        print_message(syslog.LOG_DEBUG, "Ignored appl route miss:",  json.dumps(ignored_rt_appl_miss, indent=4))
        rt_asic_miss, ignored_rt_asic_miss = _filter_out_neigh_route(rt_asic_miss, vlan_neighs)
        print_message(syslog.LOG_DEBUG, "Ignored asic route miss:",  json.dumps(ignored_rt_asic_miss, indent=4))

    return rt_appl_miss, rt_asic_miss


def get_route_db_mismatches(namespace):
    """
    Process a Single Namespace:
    The heart of this script which runs the checks.
    Read APPL-DB & ASIC-DB, the relevant tables for route checking.
    Checkout routes in ASIC-DB to match APPL-DB, discounting local &
    default routes. In case of missed / unexpected entries in ASIC,
    it might be due to update latency between APPL & ASIC DBs. So collect
    ASIC-DB subscribe updates for a second, and checkout if you see SET
    command for missing ones & DEL command for unexpectes ones in ASIC.

    If there are still some unjustifiable diffs, between APPL & ASIC DB,
    related to routes report failure, else all good.

    :return Mismatches, subscriber additions/deletions, and APPL-DB routes.
    """

    results = {}
    adds = []
    deletes = []
    intf_appl_miss = []
    rt_appl_miss = []
    rt_asic_miss = []
    selector, subs, rt_asic = get_asicdb_routes(namespace)

    rt_appl = get_appdb_routes(namespace)
    intf_appl = get_interfaces(namespace)

    # Diff APPL-DB routes & ASIC-DB routes
    rt_appl_miss, rt_asic_miss = diff_sorted_lists(rt_appl, rt_asic)

    # Check missed ASIC routes against APPL-DB INTF_TABLE
    _, rt_asic_miss = diff_sorted_lists(intf_appl, rt_asic_miss)
    rt_asic_miss = filter_out_default_routes(rt_asic_miss)
    rt_asic_miss = filter_out_vnet_routes(namespace, rt_asic_miss)
    rt_asic_miss = filter_out_standalone_tunnel_routes(namespace, rt_asic_miss)
    rt_asic_miss = filter_out_soc_ip_routes(namespace, rt_asic_miss)

    # Check APPL-DB INTF_TABLE with ASIC table route entries
    intf_appl_miss, _ = diff_sorted_lists(intf_appl, rt_asic)

    if rt_appl_miss:
        rt_appl_miss = filter_out_local_interfaces(namespace, rt_appl_miss)

    if rt_appl_miss:
        rt_appl_miss = filter_out_voq_neigh_routes(namespace, rt_appl_miss)

    # NOTE: On dualtor environment, ignore any route miss for the
    # neighbors learned from the vlan subnet.
    if rt_appl_miss or rt_asic_miss:
        rt_appl_miss, rt_asic_miss = filter_out_vlan_neigh_route_miss(namespace, rt_appl_miss, rt_asic_miss)

    if rt_appl_miss or rt_asic_miss:
        # Look for subscribe updates for a second
        adds, deletes = get_subscribe_updates(selector, subs)

    # Release the subscriber. If we keep the subscriber open then route updates will accumulate in the subscriber queue
    # causing high client memory usage in redis.
    del subs
    del selector

    # Drop all those for which SET received
    rt_appl_miss, _ = diff_sorted_lists(rt_appl_miss, adds)

    # Drop all those for which DEL received
    rt_asic_miss, _ = diff_sorted_lists(rt_asic_miss, deletes)

    # Filter local p2p IPs if any that are reported as missing in APPL_DB
    if rt_appl_miss:
        rt_appl_miss = filter_out_local_p2p_ips(namespace, rt_appl_miss)

    if rt_appl_miss:
        results["missed_ROUTE_TABLE_routes"] = rt_appl_miss

    if intf_appl_miss:
        results["missed_INTF_TABLE_entries"] = intf_appl_miss

    if rt_asic_miss:
        results["Unaccounted_ROUTE_ENTRY_TABLE_entries"] = rt_asic_miss

    return results, adds, deletes, rt_appl


def get_bgp_json(namespace, command):
    """Run a read-only vtysh command and return its JSON output."""
    asic_id = []
    if namespace != multi_asic.DEFAULT_NAMESPACE:
        asic_id = ['-n', str(multi_asic.get_asic_id_from_name(namespace))]
    output = subprocess.check_output(["sudo", "vtysh"] + asic_id + ["-c", command],
                                     text=True, timeout=BGP_SHOW_TIMEOUT_SECS)
    return json.loads(output)


def is_down_bgp_peer(peer_info):
    """
    True if the peer is down and FRR has finished clearing it.
    Peers still clearing, being deleted, or kept by graceful restart
    (NSF passive) legitimately hold routes and are skipped.
    """
    state = peer_info.get("state")
    return (isinstance(state, str)
            and state not in ("Established", "Clearing", "Deleted")
            and peer_info.get("peerState") != "NSF passive")


def get_retained_prefixes(peer_routes):
    """
    Return prefixes that still have an ordinary path from the peer.
    Paths marked stale (graceful restart), history (dampening) or
    removed (deletion in progress) are expected and ignored.
    """
    routes = peer_routes.get("routes")
    if not isinstance(routes, dict):
        # e.g. {"warning": "No such neighbor ..."}; report it, don't treat it as "no routes"
        raise ValueError("unexpected peer route JSON: {}".format(peer_routes))
    retained = []
    for prefix, paths in routes.items():
        if not isinstance(paths, list) or not all(isinstance(path, dict) for path in paths):
            continue
        if any(not any(path.get(flag) for flag in ("stale", "history", "removed")) for path in paths):
            retained.append(prefix)
    return retained


def check_stuck_bgp_routes(namespace):
    """
    Find routes still held from BGP neighbors that are down.
    Only down peers that still report received prefixes (pfxRcd) are
    queried for their routes, so a healthy device costs one summary per AFI.
    """
    stuck = []
    try:
        for afi in BGP_AFIS:
            summary = get_bgp_json(namespace, "show bgp {} unicast summary json".format(afi))
            peers = summary.get(BGP_AF_KEYS[afi], summary).get("peers", {})
            for peer, info in sorted(peers.items()):
                if not is_down_bgp_peer(info) or not info.get("pfxRcd"):
                    continue
                peer_routes = get_bgp_json(
                    namespace, "show bgp {} unicast neighbors {} routes json".format(afi, peer))
                for prefix in get_retained_prefixes(peer_routes):
                    stuck.append({"prefix": prefix, "peer": peer, "afi": afi, "state": info["state"]})
    except (subprocess.SubprocessError, OSError, ValueError, AttributeError) as e:
        # A failed read must not be reported as stuck routes
        print_message(syslog.LOG_WARNING,
                      "Failed to check BGP routes from down neighbors in namespace {}: {}".format(namespace, e))
        return []

    if stuck:
        # Syslog only: monit alerts carry the first 512 bytes of stdout, which
        # must stay "Route mismatch counts: ..." for the alert matchers.
        print_message(syslog.LOG_ERR,
                      "BGP routes held from down neighbors in namespace {}: {}".format(namespace, stuck),
                      write_to_stdout=False)
    return stuck


def check_routes_for_namespace(namespace):
    """Confirm database mismatches without repeating FRR actions."""
    rt_frr_miss, rt_frr_failed = check_frr_pending_routes(namespace)
    results, adds, deletes, rt_appl = get_route_db_mismatches(namespace)
    latest_db_results = results

    if results:
        print_message(syslog.LOG_INFO,
                      "Confirming route database mismatches for namespace {}".format(namespace))
        time.sleep(ROUTE_CONFIRM_WAIT_SECS)
        confirmed, adds, deletes, rt_appl = get_route_db_mismatches(namespace)
        latest_db_results = confirmed
        results = {
            category: sorted(set(prefixes).intersection(confirmed.get(category, [])))
            for category, prefixes in results.items()
        }
        results = {category: prefixes for category, prefixes in results.items() if prefixes}

    has_route_mismatch = (
        "missed_ROUTE_TABLE_routes" in latest_db_results or
        "Unaccounted_ROUTE_ENTRY_TABLE_entries" in latest_db_results
    )

    if rt_frr_miss:
        results["missed_FRR_routes"] = rt_frr_miss

    if rt_frr_failed:
        results["failed_FRR_routes"] = rt_frr_failed

    rt_bgp_stuck = check_stuck_bgp_routes(namespace)
    if rt_bgp_stuck:
        results["stuck_BGP_routes"] = rt_bgp_stuck

    if results:
        if rt_frr_miss and not has_route_mismatch:
            print_message(syslog.LOG_ERR, "Some routes are not set offloaded in FRR{} \
                          but all routes in APPL_DB and ASIC_DB are in sync".format(namespace))
            if is_suppress_fib_pending_enabled(namespace):
                mitigate_installed_not_offloaded_frr_routes(namespace, rt_frr_miss, rt_appl)
        if rt_frr_failed:
            print_message(syslog.LOG_ERR, "Some routes have failed state in FRR {} \
                          : {}".format(namespace, rt_frr_failed))

    return results, adds, deletes


def summarize_results(results):
    """
    Summarize mismatch results by counting entries per namespace/category.
    :param results: dict of {namespace: {category: [entries]}}
    :return dict of {namespace: {category: count}}
    """
    return {ns: {k: len(v) for k, v in entries.items()}
            for ns, entries in results.items()}


def check_routes(namespace):
    """
    Main function to parallelize route checks across all namespaces.
    """
    namespace_list = []
    if namespace is not multi_asic.DEFAULT_NAMESPACE and namespace in multi_asic.get_namespace_list():
        namespace_list.append(namespace)
    else:
        namespace_list = multi_asic.get_namespace_list()
        print_message(syslog.LOG_INFO, "Checking routes for namespaces: ", namespace_list)

    results = {}
    all_adds = {}
    all_deletes = {}

    # Use ThreadPoolExecutor to parallelize the check for each namespace
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {executor.submit(check_routes_for_namespace, ns): ns for ns in namespace_list}

        for future in concurrent.futures.as_completed(futures):
            ns = futures[future]
            all_adds[ns] = []
            all_deletes[ns] = []
            try:
                result, adds, deletes = future.result()
                if result:
                    results[ns] = result
                    all_adds[ns] = adds
                    all_deletes[ns] = deletes
            except Exception as e:
                print_message(syslog.LOG_ERR, "Error processing namespace {}: {}".format(ns, e))
                return -1, results

    if results:
        print_message(syslog.LOG_WARNING, "Route mismatch counts: ",
                      json.dumps(summarize_results(results), separators=(",", ":")))
        print_message(syslog.LOG_WARNING, "Failure results: {",  json.dumps(results, indent=4), "}")
        print_message(syslog.LOG_WARNING, "Failed. Look at reported mismatches above")
        print_message(syslog.LOG_WARNING, "add: ", json.dumps(all_adds, indent=4))
        print_message(syslog.LOG_WARNING, "del: ", json.dumps(all_deletes, indent=4))
        return -1, results
    else:
        print_message(syslog.LOG_INFO, "All good!")
        return 0, None


def check_sids_for_namespace(namespace):
    """
    Process a Single Namespace for SIDs consistency check:
    Read APPL-DB & ASIC-DB, the relevant tables for SID checking.
    Checkout SIDs in ASIC-DB to match APPL-DB. Compared to check_routes,
    this function does not wait for subscriber updates, as SIDs are not
    expected to change frequently.

    :return (0, None) on success, else (-1, results) where results holds
    the unjustifiable entries.
    """

    results = {}
    sid_appl_miss = []
    sid_asic_miss = []

    sids_asic = get_asicdb_sids(namespace)

    sids_appl = get_appdb_sids(namespace)

    # Diff APPL-DB SIDs & ASIC-DB SIDs
    sid_appl_miss, sid_asic_miss = diff_sorted_lists(sids_appl, sids_asic)

    if sid_appl_miss:
        results["missed_APPL_MY_SID_TABLE_entries"] = sid_appl_miss

    if sid_asic_miss:
        results["missed_ASIC_MY_SID_TABLE_entries"] = sid_asic_miss

    return results


def check_sids(namespace):
    """
    Main function to parallelize SID checks across all namespaces.
    """
    namespace_list = []
    if namespace is not multi_asic.DEFAULT_NAMESPACE and namespace in multi_asic.get_namespace_list():
        namespace_list.append(namespace)
    else:
        namespace_list = multi_asic.get_namespace_list()
        print_message(syslog.LOG_INFO, "Checking SIDs for namespaces: ", namespace_list)

    results = {}

    # Use ThreadPoolExecutor to parallelize the check for each namespace
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {executor.submit(check_sids_for_namespace, ns): ns for ns in namespace_list}

        for future in concurrent.futures.as_completed(futures):
            ns = futures[future]
            try:
                result = future.result()
                if result:
                    results[ns] = result
            except Exception as e:
                print_message(syslog.LOG_ERR, "Error processing namespace {}: {}".format(ns, e))
                return -1, results

    if results:
        print_message(syslog.LOG_WARNING, "SID mismatch counts: ",
                      json.dumps(summarize_results(results), separators=(",", ":")))
        print_message(syslog.LOG_WARNING, "SIDs Check Failure results: {",  json.dumps(results, indent=4), "}")
        return -1, results
    else:
        print_message(syslog.LOG_INFO, "All good!")
        return 0, None


def main():
    """
    main entry point, which mainly parses the args and call check_routes
    In case of single run, it returns on one call or stays in forever loop
    with given interval in-between calls to check_route
    :return Same return value as returned by check_route.
    """
    global TIMEOUT_SECONDS
    interval = 0
    parser = argparse.ArgumentParser(
        description="Verify routes between APPL-DB & ASIC-DB are in sync")
    parser.add_argument('-m',
                        "--mode",
                        type=Level,
                        choices=list(Level),
                        default='ERR')
    parser.add_argument("-i",
                        "--interval",
                        type=int,
                        default=0,
                        help="Scan interval in seconds")
    parser.add_argument("-s",
                        "--log_to_syslog",
                        action="store_true",
                        default=True,
                        help="Write message to syslog")
    parser.add_argument('-n', '--namespace',
                        default=multi_asic.DEFAULT_NAMESPACE,
                        help='Verify routes for this specific namespace')
    parser.add_argument('-t',
                        '--timeout',
                        type=int,
                        default=TIMEOUT_SECONDS,
                        help='Timeout in secs')
    args = parser.parse_args()

    namespace = args.namespace

    TIMEOUT_SECONDS = args.timeout

    if namespace is not multi_asic.DEFAULT_NAMESPACE and not multi_asic.is_multi_asic():
        print_message(syslog.LOG_ERR, "Namespace option is not valid for a single-ASIC device")
        return -1, None

    if namespace is not multi_asic.DEFAULT_NAMESPACE and namespace not in multi_asic.get_namespace_list():
        print_message(syslog.LOG_ERR, "Namespace option is not valid. Choose one of {}".format(multi_asic.get_namespace_list()))
        return -1, None

    set_level(args.mode, args.log_to_syslog)

    if args.interval:
        if (args.interval < MIN_SCAN_INTERVAL):
            interval = MIN_SCAN_INTERVAL
        elif (args.interval > MAX_SCAN_INTERVAL):
            interval = MAX_SCAN_INTERVAL
        else:
            interval = args.interval
        if UNIT_TESTING:
            interval = 1

    signal.signal(signal.SIGALRM, handler)
    load_db_config()

    if not is_feature_bgp_enabled(namespace):
        print_message(syslog.LOG_INFO, "BGP feature is disabled, exiting without checking routes!!")
        return 0, None

    while True:
        signal.alarm(TIMEOUT_SECONDS)
        ret1, res1 = check_routes(namespace)
        print_message(syslog.LOG_DEBUG, "check_routes: ret={}, res={}".format(ret1, res1))
        ret2, res2 = check_sids(namespace)
        print_message(syslog.LOG_DEBUG, "check_sids: ret={}, res={}".format(ret2, res2))
        signal.alarm(0)
        if ret1 < 0 or ret2 < 0:
            ret = -1
        else:
            ret = 0

        if res1 is not None or res2 is not None:
            res = dict()
            res.update(res1 if res1 else {})
            res.update(res2 if res2 else {})
        else:
            res = None

        if interval:
            time.sleep(interval)
            if UNIT_TESTING:
                return ret, res
        else:
            return ret, res


if __name__ == "__main__":
    sys.exit(main()[0])
