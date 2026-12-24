import os
import re
import json
import jsonpointer
import subprocess
from sonic_py_common import device_info
from .gu_common import GenericConfigUpdaterError, genericUpdaterLogging
from swsscommon import swsscommon

logger = genericUpdaterLogging.get_logger(title="Field Operation Validator")

# Default FEC modes when STATE_DB does not advertise supported_fecs for a port.
# Kept local to avoid pulling utilities_common into the GCU wheel.
# NOTE: A duplicate of this list exists in utilities_common/constants.py.
# If you update this list, update that copy too.
DEFAULT_SUPPORTED_FECS_LIST = ['rs', 'fc', 'none', 'auto']

STATE_DB_NAME = 'STATE_DB'
REDIS_TIMEOUT_MSECS = 0
SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
GCU_TABLE_MOD_CONF_FILE = f"{SCRIPT_DIR}/gcu_field_operation_validators.conf.json"
GET_HWSKU_CMD = "sonic-cfggen -d --redis-unix-socket -v DEVICE_METADATA.localhost.hwsku"


def get_asic_name():
    asic = "unknown"

    if os.path.exists(GCU_TABLE_MOD_CONF_FILE):
        with open(GCU_TABLE_MOD_CONF_FILE, "r") as s:
            gcu_field_operation_conf = json.load(s)
    else:
        raise GenericConfigUpdaterError("GCU table modification validators config file not found")

    asic_mapping = gcu_field_operation_conf["helper_data"]["rdma_config_update_validator"]
    asic_type = device_info.get_sonic_version_info()['asic_type'] 

    if asic_type in ('cisco-8000', 'cisco'):
        asic = asic_type
    if asic_type == 'marvell-teralynx':
        asic = "marvell-teralynx"
    elif asic_type == 'mellanox' or asic_type == 'vs' or asic_type == 'broadcom':
        proc = subprocess.Popen(GET_HWSKU_CMD, shell=True, universal_newlines=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        output, err = proc.communicate()
        if proc.returncode:
            raise GenericConfigUpdaterError(f"sonic-cfggen failed to read HWSKU (rc={proc.returncode}): {err.strip()}")
        hwsku = output.strip()
        if not hwsku:
            raise GenericConfigUpdaterError("sonic-cfggen returned an empty HWSKU")
        if asic_type == 'mellanox' or asic_type == 'vs':
            spc1_hwskus = asic_mapping["mellanox_asics"]["spc1"]
            spc2_hwskus = asic_mapping["mellanox_asics"]["spc2"]
            spc3_hwskus = asic_mapping["mellanox_asics"]["spc3"]
            spc4_hwskus = asic_mapping["mellanox_asics"]["spc4"]
            spc5_hwskus = asic_mapping["mellanox_asics"]["spc5"]
            spc6_hwskus = asic_mapping["mellanox_asics"]["spc6"]
            if hwsku.lower() in [spc1_hwsku.lower() for spc1_hwsku in spc1_hwskus]:
                asic = "spc1"
                return asic
            if hwsku.lower() in [spc2_hwsku.lower() for spc2_hwsku in spc2_hwskus]:
                asic = "spc2"
                return asic
            if hwsku.lower() in [spc3_hwsku.lower() for spc3_hwsku in spc3_hwskus]:
                asic = "spc3"
                return asic
            if hwsku.lower() in [spc4_hwsku.lower() for spc4_hwsku in spc4_hwskus]:
                asic = "spc4"
                return asic
            if hwsku.lower() in [spc5_hwsku.lower() for spc5_hwsku in spc5_hwskus]:
                asic = "spc5"
                return asic
            if hwsku.lower() in [spc6_hwsku.lower() for spc6_hwsku in spc6_hwskus]:
                asic = "spc6"
                return asic
        if asic_type == 'broadcom' or asic_type == 'vs':
            broadcom_asics = asic_mapping["broadcom_asics"]
            for asic_shorthand, hwskus in broadcom_asics.items():
                if asic != "unknown":
                    break
                for hwsku_cur in hwskus:
                    if hwsku_cur.lower() in hwsku.lower():
                        asic = asic_shorthand
                        break

    return asic


def fields_match_exact(cleaned_patch_field, gcu_field):
    return cleaned_patch_field == gcu_field


def fields_match_endswith(cleaned_patch_field, gcu_field):
    """
    Checks if cleaned_patch_field ends with gcu_field
    """
    field = cleaned_patch_field.split('/')[-1]
    return field == gcu_field


# If exact_field_match is True, then each field in GCU_TABLE_MOD_CONF_FILE must match exactly with
# the corresponding cleaned field from the patch.
# If exact_field_match is False, then each field in GCU_TABLE_MOD_CONF_FILE must appear at the end of
# the corresponding cleaned fields from the patch.
# remove_port controls the behavior of the _get_fields_in_patch function.
def rdma_config_update_validator_common(scope, patch_element, exact_field_match=False, remove_port=False):
    asic = get_asic_name()
    if asic == "unknown":
        return False
    version_info = device_info.get_sonic_version_info()
    build_version = version_info.get('build_version')
    version_substrings = build_version.split('.')
    branch_version = None

    for substring in version_substrings:
        if substring.isdigit() and re.match(r'^\d{8}$', substring):
            branch_version = substring

    path = patch_element["path"]
    table = jsonpointer.JsonPointer(path).parts[0]

    # Helper function to return relevant cleaned paths, considers case where the jsonpatch value is a dict
    # If remove_port is True, then for paths like /PFC_WD/Ethernet112/action, remove Ethernet112 from
    # the path so that we can clearly determine the relevant field (i.e. action, not Ethernet112)
    def _get_fields_in_patch():
        cleaned_fields = []

        field_elements = jsonpointer.JsonPointer(path).parts[1:]
        if remove_port:
            cleaned_field_elements = [elem for elem in field_elements if not any(char.isdigit() for char in elem)]
        else:
            cleaned_field_elements = field_elements
        cleaned_field = '/'.join(cleaned_field_elements).lower()


        if 'value' in patch_element.keys() and isinstance(patch_element['value'], dict):
            for key in patch_element['value']:
                if len(cleaned_field) > 0:
                    cleaned_fields.append(cleaned_field + '/' + key.lower())
                else:
                    cleaned_fields.append(key)
        else:
            cleaned_fields.append(cleaned_field)

        return cleaned_fields

    if os.path.exists(GCU_TABLE_MOD_CONF_FILE):
        with open(GCU_TABLE_MOD_CONF_FILE, "r") as s:
            gcu_field_operation_conf = json.load(s)
    else:
        raise GenericConfigUpdaterError("GCU table modification validators config file not found")

    tables = gcu_field_operation_conf["tables"]
    scenarios = tables[table]["validator_data"]["rdma_config_update_validator"]
    cleaned_patch_fields = _get_fields_in_patch()
    fields_match = fields_match_exact if exact_field_match else fields_match_endswith
    for cleaned_patch_field in cleaned_patch_fields:
        scenario = None
        for key in scenarios.keys():
            for gcu_field in scenarios[key]["fields"]:
                if fields_match(cleaned_patch_field, gcu_field):
                    scenario = scenarios[key]
                    break
            if scenario:
                break

        if scenario is None:
            return False

        if not scenario["platforms"].get(asic):  # None or empty string
            return False

        if patch_element['op'] not in scenario["operations"]:
            return False

        if branch_version is not None:
            if asic in scenario["platforms"]:
                if branch_version < scenario["platforms"][asic]:
                    return False
            else:
                return False

    return True


def rdma_config_update_validator(scope, patch_element):
    return rdma_config_update_validator_common(scope, patch_element, exact_field_match=True, remove_port=True)


def buffer_profile_config_update_validator(scope, patch_element):
    """
    Enhanced buffer profile validator that handles both field-level and object-level operations.
    - Field-level operations (e.g., /BUFFER_PROFILE/profile/dynamic_th) follow existing rules
    - Object-level operations (e.g., /BUFFER_PROFILE/profile) allow remove operations
    """
    path = patch_element["path"]
    path_parts = jsonpointer.JsonPointer(path).parts

    # Determine if this is an object-level operation (entire profile) or field-level operation
    # Object-level: /BUFFER_PROFILE/profile_name (2 parts)
    # Field-level: /BUFFER_PROFILE/profile_name/field_name (3+ parts)
    is_object_level = len(path_parts) == 2  # table + profile_name only

    if is_object_level:
        # For object-level operations, we're more permissive
        # Allow add/remove/replace operations for entire profile objects
        allowed_object_operations = ['add', 'remove', 'replace']

        if patch_element['op'] in allowed_object_operations:
            return True  # Allow object-level operations
        else:
            return False  # Disallow unsupported operations

    # For field-level operations, use the existing validation logic
    return rdma_config_update_validator_common(scope, patch_element)


def read_statedb_entry(scope, table, key, field):
    state_db = swsscommon.DBConnector(STATE_DB_NAME, REDIS_TIMEOUT_MSECS, False, scope)
    tbl = swsscommon.Table(state_db, table)
    return tbl.hget(key, field)[1]


def get_breakout_speeds(port):
    """Speeds (in Mbps, as ints) that ``port`` can take via ANY of its
    supported breakout modes, derived from platform.json.

    The GCU validates a PORT ``speed`` change before the patch is applied, so
    STATE_DB still reflects the port's CURRENT lane width. A parent port at
    full lane width never advertises a reduced-lane breakout speed in its
    STATE_DB ``supported_speeds`` (e.g. an 8-lane 800G port lists only
    400000,800000, never the 2-lane 200000 a 4x200G breakout needs), so
    validating a breakout purely against STATE_DB rejects every legitimate
    breakout. platform.json's ``breakout_modes`` is the authoritative source
    for what speeds a port can actually reach.

    Returns an empty set when platform.json (or this port's breakout info) is
    unavailable, so the caller can fall back to the STATE_DB check on legacy
    platforms that ship only a port_config.ini.
    """
    speeds = set()
    try:
        platform_json = device_info.get_path_to_port_config_file()
    except Exception:
        return speeds
    if not platform_json or not platform_json.endswith('.json') or not os.path.isfile(platform_json):
        return speeds
    try:
        with open(platform_json) as f:
            interfaces = json.load(f).get('interfaces', {})
    except Exception:
        return speeds
    if port not in interfaces:
        return speeds
    # Imported lazily: portconfig pulls in sonic-config-engine, which need not
    # be on the import path for non-port GCU operations.
    try:
        from portconfig import get_child_ports
    except Exception:
        return speeds
    for mode in interfaces[port].get('breakout_modes', {}):
        try:
            for child_cfg in get_child_ports(port, mode, platform_json).values():
                speeds.add(int(child_cfg['speed']))
        except Exception as e:
            # platform.json is authored by the platform vendor and should never
            # contain a mode portconfig can't parse; if one does, surface it
            # loudly but keep deriving speeds from the remaining modes so a
            # single bad entry can't reject every legitimate breakout.
            logger.log_error(
                "skipping unparseable breakout mode '{}' for port {} in {}: {}"
                .format(mode, port, platform_json, e))
            continue
    return speeds


def port_config_update_validator(scope, patch_element):

    def _validate_field(field, port, value):
        if field == "fec":
            # For chassis, skip fec validation as desired fec is not in supported_fecs of StateDB.
            if device_info.is_chassis():
                return True
            supported_fecs_str = read_statedb_entry(scope, "PORT_TABLE", port, "supported_fecs")
            if supported_fecs_str:
                if supported_fecs_str != 'N/A':
                    supported_fecs_list = [element.strip() for element in supported_fecs_str.split(',')]
                else:
                    supported_fecs_list = []
            else:
                supported_fecs_list = DEFAULT_SUPPORTED_FECS_LIST
            if value.strip() not in supported_fecs_list:
                return False
            return True
        if field == "speed":
            # For chassis, skip speed validation as desired speed is not in supported_speeds of StateDB.
            if device_info.is_chassis():
                return True
            try:
                target_speed = int(value)
            except (TypeError, ValueError):
                return False
            # Allowed speeds come from two sources, unioned:
            #  * platform.json breakout modes — the speeds the port can reach
            #    via a breakout (covers the reduced-lane speeds STATE_DB can't
            #    yet know about pre-apply), and
            #  * STATE_DB supported_speeds — the SAI-reported speeds at the
            #    port's current lane width (and the only source on legacy
            #    platforms with no platform.json).
            allowed_speeds = get_breakout_speeds(port)
            supported_speeds_str = read_statedb_entry(scope, "PORT_TABLE", port, "supported_speeds") or ''
            try:
                allowed_speeds.update(int(s) for s in supported_speeds_str.split(',') if s)
            except ValueError:
                return False
            # With no speed info from either source (e.g. a legacy platform
            # whose STATE_DB doesn't advertise supported_speeds), don't block.
            if allowed_speeds and target_speed not in allowed_speeds:
                return False
            return True
        return False
    
    def _parse_port_from_path(path):
        match = re.search(r"Ethernet\d+", path)
        if match:
            port = match.group(0)
            return port
        return None
    
    if patch_element["op"] == "remove":
        return True
    
    # for PORT speed and fec configs, need to ensure value is allowed based on StateDB
    patch_element_str = json.dumps(patch_element)
    path = patch_element["path"]
    value = patch_element.get("value")
    fields = ['fec', 'speed']
    for field in fields:
        if field in patch_element_str:
            if path.endswith(field):
                port = _parse_port_from_path(path)
                if not _validate_field(field, port, value):
                    return False
            elif isinstance(value, dict):
                if field in value.keys():
                    port = _parse_port_from_path(path)
                    value = value[field]
                    if not _validate_field(field, port, value):
                        return False
                else:
                    for port_name, port_info in value.items():
                        if isinstance(port_info, dict):
                            port = port_name
                            if field in port_info.keys():
                                value = port_info[field]
                                if not _validate_field(field, port, value):
                                    return False
                            else:
                                continue
    return True
