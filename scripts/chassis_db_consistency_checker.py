#!/usr/bin/env python3

"""
chassis_db_consistency_checker

Checks synchronization of VOQ system LAG data between chassis_db and asic_db
on linecards:
- SYSTEM_LAG_ID_TABLE vs ASIC_DB SAI_OBJECT_TYPE_LAG aggregate IDs
- SYSTEM_LAG_MEMBER_TABLE vs ASIC_DB SAI_OBJECT_TYPE_LAG_MEMBER objects
  (including member status vs ingress/egress disable attributes)

Member status: chassis ``enabled`` requires both ASIC ingress and egress disable
flags to be false. Chassis ``disabled`` requires both flags to be true on a local
PORT member. SWSS does not set the disable flags on SYSTEM_PORT (remote) members,
so for those, symmetric flags (both true or both false) match ``disabled``.

Intended to run on line cards (not on the supervisor) of a VOQ chassis device.
On non-VOQ devices and supervisors the result is not_applicable and neither
CHASSIS_APP_DB nor ASIC_DB is read.

Usage:
    python3 chassis_db_consistency_checker [--log-level LEVEL] [--check-lag-members] [--json]

Arguments:
    --log-level LEVEL     Set the logging level (DEBUG, INFO, WARNING, ERROR,
                          CRITICAL). Default is WARNING.
    --check-lag-members   Also check SYSTEM_LAG_MEMBER_TABLE vs ASIC LAG members.
                          Default: SYSTEM_LAG_ID_TABLE only.
    --json                Output structured consistency result as JSON and exit 0.

Return code:
    Without --json: exit 0 when consistent or not applicable (device without
    chassis_db); non-zero when inconsistent or when consistency cannot be
    determined (CRITICAL/ERROR syslog).
    With --json: always exit 0; ``status`` in the payload is one of ``ok``,
    ``inconsistent``, ``error`` or ``not_applicable``.

"""

import subprocess
import json
import logging
import argparse
import sys
from swsscommon.swsscommon import SonicDBConfig
import sonic_py_common.multi_asic as multi_asic
import sonic_py_common.device_info as device_info

RC_OK = 0
RC_ERR = -1

# JSON result status values.
STATUS_OK = "ok"
STATUS_INCONSISTENT = "inconsistent"
STATUS_ERROR = "error"
STATUS_NOT_APPLICABLE = "not_applicable"

REASON_NOT_VOQ_CHASSIS = "Not a voq chassis device"
REASON_NOT_ON_SUPERVISOR = "Not supported on supervisor (VOQ chassis linecards only)"

# Per-ASIC result keys for each kind of inconsistency.
MISSING_IN_ASIC_DB = "missing_in_asic_db"
EXTRA_IN_ASIC_DB = "extra_in_asic_db"
STATUS_MISMATCH = "status_mismatch"
INVALID_PORT_ID = "invalid_port_id"
UNRESOLVED = "unresolved"
INCOMPLETE_ATTRS = "incomplete_attrs"
LAG_MEMBER_ISSUE_TYPES = (
    MISSING_IN_ASIC_DB,
    EXTRA_IN_ASIC_DB,
    STATUS_MISMATCH,
    INVALID_PORT_ID,
    UNRESOLVED,
    INCOMPLETE_ATTRS,
)

ASIC_DB_ID = 1
COUNTERS_DB_ID = 2
DB_NAMES = {ASIC_DB_ID: "ASIC_DB", COUNTERS_DB_ID: "COUNTERS_DB"}

CHASSIS_APP_DB_HOST = "redis_chassis.server"
CHASSIS_APP_DB_PORT = 6380
CHASSIS_APP_DB_ID = 12

SAI_LAG_KEY = "SAI_OBJECT_TYPE_LAG"
SAI_LAG_AGGREGATE_ID_ATTR = "SAI_LAG_ATTR_SYSTEM_PORT_AGGREGATE_ID"

CHASSIS_LAG_MEMBER_TABLE_PREFIX = "SYSTEM_LAG_MEMBER_TABLE|"


class ConsistencyCheckError(Exception):
    """A database read failed, so consistency cannot be determined."""


def run_redis_dump(cmd_args):
    """Run redis-dump and return its parsed JSON output, or None on failure.

    An empty dict means no key matched the requested pattern.
    """
    try:
        result = subprocess.run(cmd_args, capture_output=True, text=True)
        logging.debug(f"Command: {cmd_args} output: {result.stdout}")
        if result.returncode != 0:
            logging.error(f"Command failed: {result.stderr}")
            return None
        return json.loads(result.stdout)
    except Exception as e:
        logging.error(f"Error running redis-dump: {e}")
        return None


def extract_lag_ids_from_asic_db(db_output):
    """Extract SAI LAG system port aggregate IDs from ASIC_DB redis-dump output."""
    lag_ids = set()
    for key, info in db_output.items():
        if SAI_LAG_KEY in key:
            lag_id = info.get('value', {}).get(SAI_LAG_AGGREGATE_ID_ATTR, None)
            if lag_id is None:
                logging.error(f"{key} has bad lag_id")
                continue
            lag_ids.add(str(lag_id))
    logging.debug(f"Extracted LAG IDs from ASIC DB: {lag_ids}")
    return lag_ids


def extract_table_ids_from_chassis_db(table_output):
    """Extract IDs from a table output (dict of key: id)."""
    return {str(lag_id) for lag_id in table_output.values() if lag_id is not None}


def run_redis_dump_asic_namespace(asic_netns, db_id, key_pattern):
    """Run redis-dump against a local ASIC redis instance over its Unix socket.

    Raises ConsistencyCheckError when redis-dump fails.
    """
    db_name = DB_NAMES[db_id]
    if asic_netns != multi_asic.DEFAULT_NAMESPACE:
        SonicDBConfig.load_sonic_global_db_config()
    socket = SonicDBConfig.getDbSock(db_name, asic_netns)
    database = SonicDBConfig.getDbId(db_name, asic_netns)
    cmd = ["redis-dump", "-s", socket, "-d", str(database), "-k", key_pattern, "-y"]
    output = run_redis_dump(cmd)
    if output is None:
        raise ConsistencyCheckError(
            f"Unable to read {key_pattern} from {_asic_display_name(asic_netns)} "
            f"{DB_NAMES.get(db_id, db_id)}"
        )
    return output


def run_redis_dump_chassis_app(key_pattern):
    """Run redis-dump against CHASSIS_APP_DB on redis_chassis.

    Raises ConsistencyCheckError when redis-dump fails.
    """
    cmd = [
        "redis-dump",
        "-H", CHASSIS_APP_DB_HOST,
        "-p", str(CHASSIS_APP_DB_PORT),
        "-d", str(CHASSIS_APP_DB_ID),
        "-k", key_pattern,
        "-y",
    ]
    output = run_redis_dump(cmd)
    if output is None:
        raise ConsistencyCheckError(
            f"Unable to read {key_pattern.rstrip('*')} from CHASSIS_APP_DB"
        )
    return output


def oid_from_asic_state_key(redis_key):
    if ":oid:" not in redis_key:
        return None
    return "oid:" + redis_key.rsplit(":oid:", 1)[1]


def _is_sai_bool_true(value):
    return str(value).lower() == "true"


def _asic_display_name(asic_namespace):
    if asic_namespace == multi_asic.DEFAULT_NAMESPACE:
        return "localhost"
    return asic_namespace


def bidirectional_set_diff(left, right):
    """Return items in left but not right, then items in right but not left."""
    missing_in_right = left - right
    extra_in_right = right - left
    return missing_in_right, extra_in_right


def format_bidirectional_diff(missing_in_right, extra_in_right):
    return {
        MISSING_IN_ASIC_DB: sorted(missing_in_right),
        EXTRA_IN_ASIC_DB: sorted(extra_in_right),
    }


def bidirectional_diff_has_mismatch(diff):
    return diff[MISSING_IN_ASIC_DB] or diff[EXTRA_IN_ASIC_DB]


def get_chassis_lag_db_table():
    """Fetch SYSTEM_LAG_ID_TABLE from CHASSIS_APP_DB as a dict of alias -> lag_id.

    The dict is empty when no LAGs are configured. Raises ConsistencyCheckError
    when the table cannot be read or is malformed.
    """
    chassis_db_raw = run_redis_dump_chassis_app("SYSTEM_LAG_ID_TABLE")
    entry = chassis_db_raw.get("SYSTEM_LAG_ID_TABLE")
    if entry is None:
        return {}
    chassis_db_table = entry.get("value", {})
    if not isinstance(chassis_db_table, dict):
        raise ConsistencyCheckError("Invalid SYSTEM_LAG_ID_TABLE value in CHASSIS_APP_DB")
    return chassis_db_table


def get_chassis_lag_member_table():
    """Fetch and return the SYSTEM_LAG_MEMBER_TABLE from chassis_db."""
    chassis_db_raw = run_redis_dump_chassis_app("SYSTEM_LAG_MEMBER_TABLE*")
    return parse_chassis_lag_member_dump(chassis_db_raw)


def parse_chassis_lag_member_dump(dump_output):
    """Parse redis-dump output for SYSTEM_LAG_MEMBER_TABLE entries."""
    # redis-dump may return one SYSTEM_LAG_MEMBER_TABLE blob or per-member keys.
    member_table = {}
    single_table = dump_output.get("SYSTEM_LAG_MEMBER_TABLE", {}).get("value", {})
    if isinstance(single_table, dict):
        member_table.update(single_table)

    for redis_key, info in dump_output.items():
        if not redis_key.startswith(CHASSIS_LAG_MEMBER_TABLE_PREFIX):
            continue
        member_key = redis_key[len(CHASSIS_LAG_MEMBER_TABLE_PREFIX):]
        member_table[member_key] = info.get("value", {})
    return member_table


def parse_chassis_lag_members(member_table):
    """Return map of lag_member_key -> expected status from chassis table."""
    members = {}
    for member_key, fields in member_table.items():
        if not isinstance(fields, dict):
            members[member_key] = "enabled"
            continue
        status = fields.get("status", "enabled")
        members[member_key] = status if status else "enabled"
    return members


def build_lag_oid_to_alias(lag_db_output, lag_id_table):
    lag_id_to_alias = {str(lag_id): alias for alias, lag_id in lag_id_table.items() if lag_id is not None}
    lag_oid_to_alias = {}
    for key, info in lag_db_output.items():
        if SAI_LAG_KEY not in key:
            continue
        lag_oid = oid_from_asic_state_key(key)
        aggregate_id = info.get("value", {}).get(SAI_LAG_AGGREGATE_ID_ATTR)
        if lag_oid and aggregate_id is not None and str(aggregate_id) in lag_id_to_alias:
            lag_oid_to_alias[lag_oid] = lag_id_to_alias[str(aggregate_id)]
    return lag_oid_to_alias


def build_lag_oid_to_aggregate_id(lag_db_output):
    """Map SAI LAG OID strings to SAI_LAG_ATTR_SYSTEM_PORT_AGGREGATE_ID values."""
    lag_oid_to_aggregate_id = {}
    for key, info in lag_db_output.items():
        if SAI_LAG_KEY not in key:
            continue
        lag_oid = oid_from_asic_state_key(key)
        aggregate_id = info.get("value", {}).get(SAI_LAG_AGGREGATE_ID_ATTR)
        if lag_oid and aggregate_id is not None:
            lag_oid_to_aggregate_id[lag_oid] = str(aggregate_id)
    return lag_oid_to_aggregate_id


def normalize_member_port_alias(lag_alias, port_alias):
    """Return port_alias in chassis system-port format (slot|core|port), or None.

    COUNTERS maps may return short aliases (Ethernet0); those take the slot and
    core from lag_alias. Returns None when neither alias has them.
    """
    if "|" in port_alias:
        return port_alias
    lag_parts = lag_alias.split("|")
    if len(lag_parts) < 2:
        return None
    return f"{lag_parts[0]}|{lag_parts[1]}|{port_alias}"


def build_port_oid_to_alias(asic_netns):
    """Map SAI port OID strings to port/system-port aliases via COUNTERS maps."""
    # ASIC_STATE_DB stores OIDs; COUNTERS_DB name maps provide alias <-> OID lookup.
    oid_to_alias = {}
    for map_name in ("COUNTERS_SYSTEM_PORT_NAME_MAP", "COUNTERS_PORT_NAME_MAP"):
        raw = run_redis_dump_asic_namespace(asic_netns, COUNTERS_DB_ID, map_name)
        name_map = raw.get(map_name, {}).get("value", {})
        for alias, oid in name_map.items():
            if oid:
                oid_to_alias[oid] = alias
    return oid_to_alias


def build_valid_port_oids(port_db_output):
    valid_port_oids = set()
    for key in port_db_output:
        if "SAI_OBJECT_TYPE_PORT" not in key and "SAI_OBJECT_TYPE_SYSTEM_PORT" not in key:
            continue
        port_oid = oid_from_asic_state_key(key)
        if port_oid:
            valid_port_oids.add(port_oid)
    return valid_port_oids


def extract_asic_lag_members(
    lag_member_db_output,
    lag_oid_to_alias,
    oid_to_alias,
    valid_port_oids,
    lag_oid_to_aggregate_id=None,
    system_port_oids=None,
):
    """Classify ASIC_DB LAG members against the chassis member key space.

    valid_port_oids holds every PORT and SYSTEM_PORT OID in ASIC_DB;
    system_port_oids is the SYSTEM_PORT subset.

    Returns a 4-tuple:
        members: dict of chassis member key (lag_alias:slot|core|port) ->
            {"ingress_disable", "egress_disable", "port_id", "system_port"}.
        unresolved: list of members whose LAG or port OID cannot be mapped to
            a chassis member key.
        invalid_port_id: list of {"member", "port_id"} whose PORT_ID is not a
            PORT or SYSTEM_PORT object in ASIC_DB.
        incomplete_attrs: list of members missing the LAG_ID or PORT_ID attribute.
    """
    members = {}
    unresolved = []
    invalid_port_id = []
    incomplete_attrs = []
    lag_oid_to_aggregate_id = lag_oid_to_aggregate_id or {}
    system_port_oids = system_port_oids or set()

    for key, info in lag_member_db_output.items():
        if "SAI_OBJECT_TYPE_LAG_MEMBER" not in key:
            continue
        value = info.get("value", {})
        lag_oid = value.get("SAI_LAG_MEMBER_ATTR_LAG_ID")
        port_oid = value.get("SAI_LAG_MEMBER_ATTR_PORT_ID")
        if lag_oid is None or port_oid is None:
            incomplete_attrs.append({
                "lag_member_oid": oid_from_asic_state_key(key) or key,
                "lag_oid": lag_oid,
                "port_oid": port_oid,
            })
            logging.error(f"{key} has incomplete lag member attributes")
            continue

        unresolved_entry = {
            "lag_oid": lag_oid,
            "port_oid": port_oid,
            "system_port_aggregate_id": lag_oid_to_aggregate_id.get(lag_oid),
        }
        lag_alias = lag_oid_to_alias.get(lag_oid)
        port_alias = oid_to_alias.get(port_oid)
        if not lag_alias or not port_alias:
            # OID present in ASIC_DB but not mappable to a chassis lag:port key.
            unresolved.append(unresolved_entry)
            continue

        qualified_port_alias = normalize_member_port_alias(lag_alias, port_alias)
        if qualified_port_alias is None:
            logging.error(
                f"Cannot build chassis member key for LAG {lag_alias} port {port_alias}"
            )
            unresolved.append(unresolved_entry)
            continue

        member_key = f"{lag_alias}:{qualified_port_alias}"
        if port_oid not in valid_port_oids:
            invalid_port_id.append({
                "member": member_key,
                "port_id": port_oid,
            })
            continue

        members[member_key] = {
            "ingress_disable": value.get("SAI_LAG_MEMBER_ATTR_INGRESS_DISABLE", "false"),
            "egress_disable": value.get("SAI_LAG_MEMBER_ATTR_EGRESS_DISABLE", "false"),
            "port_id": port_oid,
            "system_port": port_oid in system_port_oids,
        }

    return members, unresolved, invalid_port_id, incomplete_attrs


def member_disable_matches_status(ingress_disable, egress_disable, expected_status, system_port=False):
    """Return True when ASIC disable flags match the chassis member status.

    For ``enabled``, both ingress and egress disable must be false.

    For ``disabled`` on a local PORT member, both flags must be true. SWSS does
    not set the disable attrs on SYSTEM_PORT members, so for those symmetric
    flags (both true or both false) are a match.
    """
    ingress_disabled = _is_sai_bool_true(ingress_disable)
    egress_disabled = _is_sai_bool_true(egress_disable)
    if expected_status == "disabled":
        if system_port:
            return ingress_disabled == egress_disabled
        return ingress_disabled and egress_disabled
    return not ingress_disabled and not egress_disabled


def find_member_status_mismatches(chassis_members, asic_members):
    mismatches = []
    for member_key in chassis_members.keys() & asic_members.keys():
        expected_status = chassis_members[member_key]
        asic_info = asic_members[member_key]
        ingress_disable = asic_info["ingress_disable"]
        egress_disable = asic_info["egress_disable"]
        if member_disable_matches_status(
            ingress_disable, egress_disable, expected_status, asic_info.get("system_port", False)
        ):
            continue
        mismatches.append({
            "member": member_key,
            "chassis_status": expected_status,
            "ingress_disable": ingress_disable,
            "egress_disable": egress_disable,
        })
    return mismatches


def member_diff_has_mismatch(member_result):
    return any(member_result[issue_type] for issue_type in LAG_MEMBER_ISSUE_TYPES)


def _empty_lag_members_result():
    return {
        "member_count": 0,
        **{issue_type: [] for issue_type in LAG_MEMBER_ISSUE_TYPES},
    }


def check_asic_namespace(
    asic_namespace,
    lag_ids_in_chassis_db,
    lag_id_table,
    chassis_members=None,
    check_members=False,
):
    """Check lag ID and optionally lag member consistency for one ASIC namespace.

    Raises ConsistencyCheckError when an ASIC_DB or COUNTERS_DB read fails.
    """
    lag_db_output = run_redis_dump_asic_namespace(asic_namespace, ASIC_DB_ID, "*SAI_OBJECT_TYPE_LAG:*")
    lag_ids_in_asic_db = extract_lag_ids_from_asic_db(lag_db_output)
    lag_id_missing, lag_id_extra = bidirectional_set_diff(lag_ids_in_chassis_db, lag_ids_in_asic_db)

    lag_ids_result = {
        "lag_id_count": len(lag_ids_in_asic_db),
        **format_bidirectional_diff(lag_id_missing, lag_id_extra),
    }
    if not check_members:
        return {"lag_ids": lag_ids_result}

    chassis_members = chassis_members or {}
    lag_member_db_output = run_redis_dump_asic_namespace(
        asic_namespace, ASIC_DB_ID, "*SAI_OBJECT_TYPE_LAG_MEMBER:*"
    )
    port_db_output = run_redis_dump_asic_namespace(asic_namespace, ASIC_DB_ID, "*SAI_OBJECT_TYPE_PORT:*")
    system_port_db_output = run_redis_dump_asic_namespace(
        asic_namespace, ASIC_DB_ID, "*SAI_OBJECT_TYPE_SYSTEM_PORT:*"
    )

    lag_oid_to_alias = build_lag_oid_to_alias(lag_db_output, lag_id_table)
    lag_oid_to_aggregate_id = build_lag_oid_to_aggregate_id(lag_db_output)
    oid_to_alias = build_port_oid_to_alias(asic_namespace)
    system_port_oids = build_valid_port_oids(system_port_db_output)
    valid_port_oids = build_valid_port_oids(port_db_output) | system_port_oids

    asic_members, unresolved, invalid_port_id, incomplete_attrs = extract_asic_lag_members(
        lag_member_db_output,
        lag_oid_to_alias,
        oid_to_alias,
        valid_port_oids,
        lag_oid_to_aggregate_id,
        system_port_oids,
    )
    member_missing, member_extra = bidirectional_set_diff(
        set(chassis_members.keys()), set(asic_members.keys())
    )
    # Invalid PORT_ID is reported separately; do not also count those keys as missing/extra.
    invalid_member_keys = {item["member"] for item in invalid_port_id}
    member_missing -= invalid_member_keys
    member_extra -= invalid_member_keys
    status_mismatch = find_member_status_mismatches(chassis_members, asic_members)

    return {
        "lag_ids": lag_ids_result,
        "lag_members": {
            "member_count": len(asic_members),
            **format_bidirectional_diff(member_missing, member_extra),
            STATUS_MISMATCH: status_mismatch,
            INVALID_PORT_ID: invalid_port_id,
            UNRESOLVED: unresolved,
            INCOMPLETE_ATTRS: incomplete_attrs,
        },
    }


def _result_without_asics(status, reason, lag_id_only=False):
    return {
        "status": status,
        "reason": reason,
        "lag_id_only": lag_id_only,
        "chassis_lag_id_count": 0,
        "chassis_lag_member_count": 0,
        "asics": {},
    }


def get_system_lag_consistency_result(check_members=False):
    """Return structured system LAG consistency result for CLI or automation.

    Default checks SYSTEM_LAG_ID_TABLE only. Pass check_members=True for the
    additional SYSTEM_LAG_MEMBER_TABLE check.
    """
    # Internal flag is check_members; JSON/CLI surface the inverse as lag_id_only.
    lag_id_only = not check_members

    if not device_info.is_voq_chassis():
        return _result_without_asics(STATUS_NOT_APPLICABLE, REASON_NOT_VOQ_CHASSIS, lag_id_only)

    if device_info.is_supervisor():
        return _result_without_asics(STATUS_NOT_APPLICABLE, REASON_NOT_ON_SUPERVISOR, lag_id_only)

    try:
        chassis_db_lag_table = get_chassis_lag_db_table()
        chassis_members = {}
        if check_members:
            chassis_members = parse_chassis_lag_members(get_chassis_lag_member_table())
        lag_ids_in_chassis_db = extract_table_ids_from_chassis_db(chassis_db_lag_table)
        logging.debug(f"LAG IDs in chassis_db: {lag_ids_in_chassis_db}")
        logging.debug(f"LAG members in chassis_db: {chassis_members}")

        asics = {}
        for asic_namespace in multi_asic.get_namespace_list():
            asic_name = _asic_display_name(asic_namespace)
            asics[asic_name] = check_asic_namespace(
                asic_namespace,
                lag_ids_in_chassis_db,
                chassis_db_lag_table,
                chassis_members,
                check_members=check_members,
            )
    except ConsistencyCheckError as e:
        return _result_without_asics(STATUS_ERROR, str(e), lag_id_only)

    any_mismatch = any(
        bidirectional_diff_has_mismatch(asic_info["lag_ids"])
        or (check_members and member_diff_has_mismatch(asic_info["lag_members"]))
        for asic_info in asics.values()
    )

    return {
        "status": STATUS_INCONSISTENT if any_mismatch else STATUS_OK,
        "lag_id_only": lag_id_only,
        "chassis_lag_id_count": len(lag_ids_in_chassis_db),
        "chassis_lag_member_count": len(chassis_members),
        "asics": asics,
    }


def _log_consistency_result(result):
    """Log consistency result to syslog and return exit code."""
    if result["status"] == STATUS_NOT_APPLICABLE:
        if result["reason"] == REASON_NOT_VOQ_CHASSIS:
            logging.info("Not a voq chassis device. Exiting.....")
        else:
            logging.info("Not supported on supervisor. Exiting....")
        return RC_OK

    if result["status"] == STATUS_ERROR:
        logging.error(result["reason"])
        return RC_ERR

    lag_id_only = result.get("lag_id_only", False)
    mismatches_found = False
    lag_id_summary = {}
    lag_member_summary = {}

    for asic, asic_info in result["asics"].items():
        lag_ids = asic_info["lag_ids"]
        lag_members = asic_info.get("lag_members", _empty_lag_members_result())
        lag_id_summary[asic] = lag_ids
        if not lag_id_only:
            lag_member_summary[asic] = lag_members

        lag_id_mismatch = bidirectional_diff_has_mismatch(lag_ids)
        member_mismatch = not lag_id_only and member_diff_has_mismatch(lag_members)
        if not lag_id_mismatch and not member_mismatch:
            continue

        mismatches_found = True
        missing_in_asic = lag_ids[MISSING_IN_ASIC_DB]
        extra_in_asic = lag_ids[EXTRA_IN_ASIC_DB]
        if missing_in_asic:
            logging.critical(f"LAG IDs in chassis_db missing in {asic} ASIC_DB: {missing_in_asic}")
        if extra_in_asic:
            logging.critical(f"LAG IDs in {asic} ASIC_DB missing from chassis_db: {extra_in_asic}")

        if not lag_id_only:
            member_missing = lag_members[MISSING_IN_ASIC_DB]
            member_extra = lag_members[EXTRA_IN_ASIC_DB]
            if member_missing:
                logging.critical(f"LAG members in chassis_db missing in {asic} ASIC_DB: {member_missing}")
            if member_extra:
                logging.critical(f"LAG members in {asic} ASIC_DB missing from chassis_db: {member_extra}")
            for item in lag_members[STATUS_MISMATCH]:
                logging.critical(f"LAG member status mismatch in {asic}: {item}")
            for item in lag_members[INVALID_PORT_ID]:
                logging.critical(f"LAG member invalid PORT_ID in {asic}: {item}")
            for item in lag_members[UNRESOLVED]:
                logging.critical(f"LAG member could not be resolved to chassis key in {asic}: {item}")
            for item in lag_members[INCOMPLETE_ATTRS]:
                logging.critical(f"LAG member with incomplete attributes in {asic}: {item}")

    if mismatches_found:
        summary = {"lag_ids": lag_id_summary}
        if not lag_id_only:
            summary["lag_members"] = lag_member_summary
        logging.critical(f"Summary of mismatches:\n{json.dumps(summary, indent=4)}")
        return RC_ERR

    logging.info("All ASICs are in sync with chassis_db")
    return RC_OK


def main():
    parser = argparse.ArgumentParser(
        description="Check VOQ system LAG sync between chassis_db and asic_db"
    )
    parser.add_argument('--log-level', default='WARNING', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                        help='Set the logging level')
    parser.add_argument(
        '--check-lag-members',
        action='store_true',
        help='Check SYSTEM_LAG_MEMBER_TABLE as well as SYSTEM_LAG_ID_TABLE',
    )
    parser.add_argument('--json', action='store_true',
                        help='Output structured consistency result as JSON and exit 0')
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level))

    # Default: LAG IDs only
    check_members = args.check_lag_members
    result = get_system_lag_consistency_result(check_members=check_members)

    if args.json:
        print(json.dumps(result, indent=2))
        return RC_OK

    return _log_consistency_result(result)


if __name__ == "__main__":
    sys.exit(main())
