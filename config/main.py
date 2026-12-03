#!/usr/sbin/env python

import builtins
import click
from collections import namedtuple
from contextlib import contextmanager, ExitStack
import datetime
import ipaddress
import json
import netaddr
import netifaces
import os
import re
import socket
import stat
import subprocess
import sys
import time
import itertools
import copy
import tempfile
import sonic_yang
from functools import wraps

import jsonpatch
from jsonpatch import JsonPatchConflict
from jsonpointer import JsonPointer, JsonPointerException
from collections import OrderedDict
from generic_config_updater.generic_updater import GenericUpdater, ConfigFormat
from generic_config_updater.gu_common import HOST_NAMESPACE, GenericConfigUpdaterError
from generic_config_updater.main import (
    apply_patch_from_file as _gcu_apply_patch_from_file
)
from minigraph import parse_device_desc_xml, minigraph_encoder
from natsort import natsorted
from portconfig import get_child_ports
from socket import AF_INET, AF_INET6
from sonic_py_common import device_info, multi_asic
from sonic_py_common.general import getstatusoutput_noshell
from sonic_py_common.interface import get_interface_table_name, get_port_table_name, get_intf_longname
from utilities_common import util_base
from swsscommon import swsscommon
from swsscommon.swsscommon import SonicV2Connector, ConfigDBConnector, ConfigDBPipeConnector, \
                                isInterfaceNameValid, IFACE_NAME_MAX_LEN
from utilities_common.db import Db
from utilities_common.intf_filter import expand_single_intf_filter
from utilities_common import bgp_util
import utilities_common.cli as clicommon
from utilities_common.helper import get_port_pbh_binding, get_port_acl_binding, update_config
from utilities_common.general import load_db_config, load_module_from_source
from utilities_common.json_utils import load_json_with_duplicate_check
from utilities_common.generation_transaction import (
    GenerationCleanupError,
    GenerationRecoveryError,
    GenerationTransaction,
)
from .validated_config_db_connector import ValidatedConfigDBConnector
import utilities_common.multi_asic as multi_asic_util
from utilities_common.flock import try_lock
from utilities_common import hft as hft_common
from utilities_common import port_mirror
from utilities_common.mirror import connect_mirror_session_state_db, is_mirror_session_label_capable

from .utils import log

from . import aaa
from . import bmc
from . import chassis_modules
from . import liquid_cool
from . import console
from . import feature
from . import fabric
from . import flow_counters
from . import hft
from . import kdump
from . import kube
from . import muxcable
from . import nat
from . import sed
from . import vlan
from . import vxlan
from . import plugins
from .config_mgmt import ConfigMgmtDPB, ConfigMgmt, YANG_DIR
from . import mclag
from . import syslog
from . import switchport
from . import dns
from . import bgp_cli
from . import stp
from . import evpn_mh
from . import llr
from . import bridge_port_protection

# mock masic APIs for unit test
try:
    if os.environ["UTILITIES_UNIT_TESTING"] == "1" or os.environ["UTILITIES_UNIT_TESTING"] == "2":
        modules_path = os.path.join(os.path.dirname(__file__), "..")
        tests_path = os.path.join(modules_path, "tests")
        sys.path.insert(0, modules_path)
        sys.path.insert(0, tests_path)
        import mock_tables.dbconnector
    if os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] == "multi_asic":
        import mock_tables.mock_multi_asic
        mock_tables.dbconnector.load_namespace_config()
except KeyError:
    pass


class GoldenNativeCommittedCleanupError(click.ClickException):
    exit_code = 3


def _translate_golden_native_cleanup_error(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except GenerationCleanupError as error:
            raise GoldenNativeCommittedCleanupError(
                "Golden-native configuration committed successfully, but "
                "transaction-evidence cleanup failed: {}".format(error)
            ) from error

    return wrapper


CONTEXT_SETTINGS = dict(help_option_names=['-h', '--help', '-?'])

SONIC_GENERATED_SERVICE_PATH = '/etc/sonic/generated_services.conf'
SONIC_CFGGEN_PATH = '/usr/local/bin/sonic-cfggen'
VLAN_SUB_INTERFACE_SEPARATOR = '.'
ASIC_CONF_FILENAME = 'asic.conf'
DEFAULT_CONFIG_DB_FILE = '/etc/sonic/config_db.json'
DEFAULT_CONFIG_YANG_FILE = '/etc/sonic/config_yang.json'
NAMESPACE_PREFIX = 'asic'
INTF_KEY = "interfaces"
DEFAULT_GOLDEN_CONFIG_DB_FILE = '/etc/sonic/golden_config_db.json'
SONIC_DEVICE_PATH = '/usr/share/sonic/device'
CHASSIS_DB_CONFIG_FILE = '/etc/sonic/chassisdb.conf'

INIT_CFG_FILE = '/etc/sonic/init_cfg.json'

DEFAULT_NAMESPACE = ''
DB_MIGRATION_SOURCE_AUTO = 'auto'
DB_MIGRATION_SOURCE_GOLDEN = 'golden'
GoldenNativeSupport = namedtuple(
    'GoldenNativeSupport',
    [
        'profile',
        'platform',
        'hwsku',
        'hostname',
        'mac',
        'trusted_device_type',
        'num_asics',
        'namespaces',
        'switch_type',
        'is_supervisor',
        'is_chassis',
        'is_dpu',
        'is_smartswitch',
        'has_chassis_scope'
    ]
)
CFG_LOOPBACK_PREFIX = "Loopback"
CFG_LOOPBACK_PREFIX_LEN = len(CFG_LOOPBACK_PREFIX)
CFG_LOOPBACK_NAME_TOTAL_LEN_MAX = 11
CFG_LOOPBACK_ID_MAX_VAL = 999
CFG_LOOPBACK_NO="<0-999>"

CFG_PORTCHANNEL_PREFIX = "PortChannel"
CFG_PORTCHANNEL_PREFIX_LEN = 11
CFG_PORTCHANNEL_MAX_VAL = 9999
CFG_PORTCHANNEL_NO="<0-9999>"

PORT_MTU = "mtu"
PORT_SPEED = "speed"
PORT_TPID = "tpid"
DEFAULT_TPID = "0x8100"
PORT_MODE = "switchport_mode"

DOM_CONFIG_SUPPORTED_SUBPORTS = ['0', '1']

VNET_NAME_MAX_LEN = 15
GUID_MAX_LEN = 255

asic_type = None


SAMPLE_RATE_MIN = 2
SAMPLE_RATE_MAX = 0xFFFFFFFF  # uint32 max
TRUNCATE_SIZE_MIN = 64
TRUNCATE_SIZE_MAX = 9216


DSCP_RANGE = click.IntRange(min=0, max=63)
TTL_RANGE = click.IntRange(min=0, max=255)
QUEUE_RANGE = click.IntRange(min=0, max=255)
GRE_TYPE_RANGE = click.IntRange(min=0, max=65535)
ADHOC_VALIDATION = True

if os.environ.get("UTILITIES_UNIT_TESTING", "0") in ("1", "2"):
    temp_system_reload_lockfile = tempfile.NamedTemporaryFile()
    SYSTEM_RELOAD_LOCK = temp_system_reload_lockfile.name
    temp_sampling_lockfile = tempfile.NamedTemporaryFile()
    SAMPLING_CONFIG_LOCK = temp_sampling_lockfile.name
else:
    SYSTEM_RELOAD_LOCK = "/etc/sonic/reload.lock"
    SAMPLING_CONFIG_LOCK = "/etc/sonic/sampling.lock"

# Load sonic-cfggen from source since /usr/local/bin/sonic-cfggen does not have .py extension.
sonic_cfggen = load_module_from_source('sonic_cfggen', '/usr/local/bin/sonic-cfggen')

#
# Helper functions
#


# get_all_running_config is imported from generic_config_updater.main


# Sort nested dict
def sort_dict(data):
    """ Sort of 1st level and 2nd level dict of data naturally by its key
        data: data to be sorted
    """
    if type(data) is not dict:
        return data

    for table in data:
        if type(data[table]) is dict:
            data[table] = OrderedDict(natsorted(data[table].items()))
    return OrderedDict(natsorted(data.items()))

# Read given JSON file
def read_json_file(fileName):
    try:
        with open(fileName) as f:
            result = json.load(f)
    except Exception as e:
        raise Exception(str(e))
    return result

# write given JSON file
def write_json_file(json_input, fileName):
    try:
        with open(fileName, 'w') as f:
            json.dump(json_input, f, indent=4)
    except Exception as e:
        raise Exception(str(e))


def _get_breakout_options(ctx, param, incomplete):
    """ Provides dynamic mode option as per user argument i.e. interface name """
    all_mode_options = []
    interface_name = ctx.params["interface_name"]

    breakout_cfg_file = device_info.get_path_to_port_config_file()

    if not os.path.isfile(breakout_cfg_file) or not breakout_cfg_file.endswith('.json'):
        return []
    else:
        breakout_file_input = read_json_file(breakout_cfg_file)
        if interface_name in breakout_file_input[INTF_KEY]:
            breakout_mode_options = [mode for i, v in breakout_file_input[INTF_KEY].items() if i == interface_name \
                                          for mode in v["breakout_modes"].keys()]
            all_mode_options = [str(c) for c in breakout_mode_options if incomplete in c]
        return all_mode_options

def _validate_interface_mode(ctx, breakout_cfg_file, interface_name, target_brkout_mode, cur_brkout_mode):
    """ Validate Parent interface and user selected mode before starting deletion or addition process """
    breakout_file_input = read_json_file(breakout_cfg_file)["interfaces"]

    if interface_name not in breakout_file_input:
        click.secho("[ERROR] {} is not a Parent port. So, Breakout Mode is not available on this port".format(interface_name), fg='red')
        return False

    # Check whether target breakout mode is available for the user-selected interface or not
    if target_brkout_mode not in breakout_file_input[interface_name]["breakout_modes"].keys():
        click.secho('[ERROR] Target mode {} is not available for the port {}'. format(target_brkout_mode, interface_name), fg='red')
        return False

    # Get config db context
    config_db = ctx.obj['config_db']
    port_dict = config_db.get_table('PORT')

    # Check whether there is any port in config db.
    if not port_dict:
        click.echo("port_dict is None!")
        return False

    # Check whether the  user-selected interface is part of  'port' table in config db.
    if interface_name not in port_dict:
        click.secho("[ERROR] {} is not in port_dict".format(interface_name))
        return False
    click.echo("\nRunning Breakout Mode : {} \nTarget Breakout Mode : {}".format(cur_brkout_mode, target_brkout_mode))
    if (cur_brkout_mode == target_brkout_mode):
        click.secho("[WARNING] No action will be taken as current and desired Breakout Mode are same.", fg='magenta')
        sys.exit(0)
    return True

def load_ConfigMgmt(verbose):
    """ Load config for the commands which are capable of change in config DB. """
    try:
        cm = ConfigMgmtDPB(debug=verbose)
        return cm
    except Exception as e:
        raise Exception("Failed to load the config. Error: {}".format(str(e)))

def breakout_warnUser_extraTables(cm, final_delPorts, confirm=True):
    """
    Function to warn user about extra tables while Dynamic Port Breakout(DPB).
    confirm: re-confirm from user to proceed.
    Config Tables Without Yang model considered extra tables.
    cm =  instance of config MGMT class.
    """
    try:
        # check if any extra tables exist
        eTables = cm.tablesWithOutYang()
        if len(eTables):
            # find relevant tables in extra tables, i.e. one which can have deleted
            # ports
            tables = cm.configWithKeys(configIn=eTables, keys=final_delPorts)
            click.secho("Below Config can not be verified, It may cause harm "\
                "to the system\n {}".format(json.dumps(tables, indent=2)))
            click.confirm('Do you wish to Continue?', abort=True)
    except Exception as e:
        raise Exception("Failed in breakout_warnUser_extraTables. Error: {}".format(str(e)))
    return

def breakout_Ports(cm, delPorts=list(), portJson=dict(), force=False, \
    loadDefConfig=False, verbose=False):

    deps, ret = cm.breakOutPort(delPorts=delPorts,  portJson=portJson, \
                    force=force, loadDefConfig=loadDefConfig)
    # check if DPB failed
    if ret == False:
        if not force and deps:
            click.echo("Dependencies Exist. No further action will be taken")
            click.echo("*** Printing dependencies ***")
            for dep in deps:
                click.echo(dep)
            sys.exit(1)
        else:
            click.echo("[ERROR] Port breakout Failed!!! Opting Out")
            raise click.Abort()
        return

#
# Helper functions
#


def _get_device_type():
    """
    Get device type

    TODO: move to sonic-py-common
    """

    command = [SONIC_CFGGEN_PATH, "-m", "-v", "DEVICE_METADATA.localhost.type"]
    proc = subprocess.Popen(command, text=True, stdout=subprocess.PIPE)
    device_type, err = proc.communicate()
    if err:
        click.echo("Could not get the device type from minigraph, setting device type to Unknown")
        device_type = 'Unknown'
    else:
        device_type = device_type.strip()

    return device_type

def interface_alias_to_name(config_db, interface_alias):
    """Return default interface name if alias name is given as argument
    """
    vlan_id = ""
    sub_intf_sep_idx = -1
    if interface_alias is not None:
        sub_intf_sep_idx = interface_alias.find(VLAN_SUB_INTERFACE_SEPARATOR)
        if sub_intf_sep_idx != -1:
            vlan_id = interface_alias[sub_intf_sep_idx + 1:]
            # interface_alias holds the parent port name so the subsequent logic still applies
            interface_alias = interface_alias[:sub_intf_sep_idx]

    # If the input parameter config_db is None, derive it from interface.
    # In single ASIC platform, get_port_namespace() returns DEFAULT_NAMESPACE.
    if config_db is None:
        namespace = get_port_namespace(interface_alias)
        if namespace is None:
            return None
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)

    config_db.connect()
    port_dict = config_db.get_table('PORT')

    if interface_alias is not None:
        if not port_dict:
            click.echo("port_dict is None!")
            raise click.Abort()
        for port_name in port_dict:
            if interface_alias == port_dict[port_name]['alias']:
                return port_name if sub_intf_sep_idx == -1 else port_name + VLAN_SUB_INTERFACE_SEPARATOR + vlan_id

    # Interface alias not in port_dict, just return interface_alias, e.g.,
    # portchannel is passed in as argument, which does not have an alias
    return interface_alias if sub_intf_sep_idx == -1 else interface_alias + VLAN_SUB_INTERFACE_SEPARATOR + vlan_id

def interface_name_is_valid(config_db, interface_name):
    """Check if the interface name is valid
    """
    # If the input parameter config_db is None, derive it from interface.
    # In single ASIC platform, get_port_namespace() returns DEFAULT_NAMESPACE.
    if config_db is None:
        namespace = get_port_namespace(interface_name)
        if namespace is None:
            return False
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)

    config_db.connect()
    port_dict = config_db.get_table('PORT')
    port_channel_dict = config_db.get_table('PORTCHANNEL')
    sub_port_intf_dict = config_db.get_table('VLAN_SUB_INTERFACE')
    loopback_dict = config_db.get_table('LOOPBACK_INTERFACE')

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)

    if interface_name is not None:
        if not port_dict:
            click.echo("port_dict is None!")
            raise click.Abort()
        for port_name in port_dict:
            if interface_name == port_name:
                return True
        if port_channel_dict:
            for port_channel_name in port_channel_dict:
                if interface_name == port_channel_name:
                    return True
        if sub_port_intf_dict:
            for sub_port_intf_name in sub_port_intf_dict:
                if interface_name == sub_port_intf_name:
                    return True
        if loopback_dict:
            for loopback_name in loopback_dict:
                if interface_name == loopback_name:
                    return True
    return False

def interface_name_to_alias(config_db, interface_name):
    """Return alias interface name if default name is given as argument
    """
    # If the input parameter config_db is None, derive it from interface.
    # In single ASIC platform, get_port_namespace() returns DEFAULT_NAMESPACE.
    if config_db is None:
        namespace = get_port_namespace(interface_name)
        if namespace is None:
            return None
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)

    config_db.connect()
    port_dict = config_db.get_table('PORT')

    if interface_name is not None:
        if not port_dict:
            click.echo("port_dict is None!")
            raise click.Abort()
        for port_name in port_dict:
            if interface_name == port_name:
                return port_dict[port_name]['alias']

    return None

def get_interface_ipaddresses(config_db, interface_name):
    """Get IP addresses attached to interface
    """
    ipaddresses = set()
    table_name = get_interface_table_name(interface_name)
    if not table_name:
        return ipaddresses

    keys = config_db.get_keys(table_name)
    for key in keys:
        if isinstance(key, tuple) and len(key) == 2:
            iface, interface_ip = key
            if iface == interface_name:
                ipaddresses.add(ipaddress.ip_interface(interface_ip))

    return ipaddresses

def is_vrf_exists(config_db, vrf_name):
    """Check if VRF exists
    """
    keys = config_db.get_keys("VRF")
    if vrf_name in keys:
        return True
    elif vrf_name == "mgmt" or vrf_name == "management":
        entry = config_db.get_entry("MGMT_VRF_CONFIG", "vrf_global")
        if entry and entry.get("mgmtVrfEnabled") == "true":
            return True

    return False


def is_vnet_exists(config_db, vnet_name):
    """Check if VNET exists
    """
    keys = config_db.get_keys("VNET")
    if keys:
        if vnet_name in keys:
            return True

    return False


def is_specific_vnet_route_exists(config_db, vnet_name, prefix):
    """Check if VNET ROUTE WITH PREFIX exists
    """
    keys = config_db.get_keys("VNET_ROUTE_TUNNEL")
    if keys:
        for k in keys:
            if k[0] == vnet_name and k[1] == prefix:
                return True

    return False


def is_vnet_route_exists(config_db, vnet_name):
    """Check if VNET ROUTE exists
    """
    keys = config_db.get_keys("VNET_ROUTE_TUNNEL")
    if keys:
        for k in keys:
            if k[0] == vnet_name:
                return True

    return False


def vnet_name_is_valid(ctx, vnet_name):
    """Check if the vnet name is valid
    """
    if not vnet_name.startswith("Vnet"):
        ctx.fail("'vnet_name' must begin with 'Vnet'.")
    if len(vnet_name) > VNET_NAME_MAX_LEN:
        ctx.fail("'vnet_name' length should not exceed {} characters".format(VNET_NAME_MAX_LEN))


def is_interface_bind_to_vrf(config_db, interface_name):
    """Get interface if bind to vrf or not
    """
    table_name = get_interface_table_name(interface_name)
    if table_name == "":
        return False
    entry = config_db.get_entry(table_name, interface_name)
    if entry and (entry.get("vrf_name") or entry.get("vnet_name")):
        return True
    return False

def is_portchannel_name_valid(portchannel_name):
    """Port channel name validation
    """

    # Return True if Portchannel name is PortChannelXXXX (XXXX can be 0-9999)
    if portchannel_name[:CFG_PORTCHANNEL_PREFIX_LEN] != CFG_PORTCHANNEL_PREFIX:
        return False
    if (portchannel_name[CFG_PORTCHANNEL_PREFIX_LEN:].isdigit() is False or
          int(portchannel_name[CFG_PORTCHANNEL_PREFIX_LEN:]) > CFG_PORTCHANNEL_MAX_VAL) :
        return False
    if not isInterfaceNameValid(portchannel_name):
        return False
    return True

def is_portchannel_present_in_db(db, portchannel_name):
    """Check if Portchannel is present in Config DB
    """

    # Return True if Portchannel name exists in the CONFIG_DB
    portchannel_list = db.get_table(CFG_PORTCHANNEL_PREFIX)
    if portchannel_list is None:
        return False
    if portchannel_name in portchannel_list:
        return True
    return False

def is_port_member_of_this_portchannel(db, port_name, portchannel_name):
    """Check if a port is member of given portchannel
    """
    portchannel_list = db.get_table(CFG_PORTCHANNEL_PREFIX)
    if portchannel_list is None:
        return False

    for k, v in db.get_table('PORTCHANNEL_MEMBER'):
        if (k == portchannel_name) and (v == port_name):
            return True

    return False

# Return the namespace where an interface belongs
# The port name input could be in default mode or in alias mode.
def get_port_namespace(port):
    # If it is a non multi-asic platform, or if the interface is management interface
    # return DEFAULT_NAMESPACE
    if not multi_asic.is_multi_asic() or port == 'eth0':
        return DEFAULT_NAMESPACE

    # Get the table to check for interface presence.
    # Physical port aliases do not look like "Ethernet*" so in alias mode we
    # need to fall back to scanning PORT aliases across namespaces.
    table_name = get_port_table_name(port)
    if table_name == "":
        if clicommon.get_interface_naming_mode() == "alias":
            table_name = 'PORT'
        else:
            return None

    ns_list = multi_asic.get_all_namespaces()
    namespaces = ns_list['front_ns'] + ns_list['back_ns']
    for namespace in namespaces:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
        config_db.connect()

        # Physical ports should resolve by either canonical name or alias, regardless
        # of the CLI naming mode. Other interface types (for example PortChannel)
        # are stored by name and should use direct lookup.
        if table_name == 'PORT':
            port_dict = config_db.get_table(table_name)
            if port_dict:
                for port_name in port_dict:
                    if port == port_name:
                        return namespace
                    if clicommon.get_interface_naming_mode() == "alias" and port == port_dict[port_name].get('alias'):
                        return namespace
        else:
            entry = config_db.get_entry(table_name, port)
            if entry:
                return namespace

    return None


def _load_other_namespace_ports(namespace):
    """Build a port-to-namespace map for all namespaces other than provided namespace."""
    other_ns_ports = {}
    if not multi_asic.is_multi_asic():
        return other_ns_ports
    ns_list = multi_asic.get_all_namespaces()
    for ns in ns_list['front_ns'] + ns_list['back_ns']:
        if ns == namespace:
            continue
        ns_db = ConfigDBConnector(use_unix_socket_path=True, namespace=ns)
        ns_db.connect()
        for port in ns_db.get_table('PORT'):
            other_ns_ports[port] = ns
        for pc in ns_db.get_table('PORTCHANNEL'):
            other_ns_ports[pc] = ns
    return other_ns_ports


def get_interface_names_in_namespace(ctx, interface_name):
    """Return existing interfaces selected by filter in the provided namespace."""
    config_db = ctx.obj.get('config_db')
    namespace = ctx.obj.get('namespace', DEFAULT_NAMESPACE)
    cross_ns_intfs = []
    invalid_intfs = []
    valid_intfs = []
    seen_intfs = set()
    other_ns_ports = None

    # Expand all possible comma seperated input interface(s).
    for intf_filter in interface_name.split(','):
        intf_filter = intf_filter.strip()
        try:
            intf_fs, is_range = expand_single_intf_filter(intf_filter)
        except ValueError as e:
            log.log_warning("Invalid interface filter '{}' in namespace '{}': {}".format(
                intf_filter, namespace, str(e)))
            ctx.fail(str(e))

        missing_intfs = []
        valid_in_filter = []
        cross_ns_in_filter = []
        for intf in intf_fs:
            if intf in seen_intfs:
                continue
            seen_intfs.add(intf)
            # Check if interface is in target namespace.
            if interface_name_is_valid(config_db, intf):
                valid_in_filter.append(intf)
            else:
                if other_ns_ports is None:
                    # Lazy init on first miss to skip unneccessary config_db connections
                    # when all input interfaces are valid.
                    other_ns_ports = _load_other_namespace_ports(namespace)
                # Case when interface is present in other namespace.
                if intf in other_ns_ports:
                    cross_ns_in_filter.append((intf, other_ns_ports[intf]))
                # Sparse gap in range which is not present in any namespace.
                # This interfaces are tolerated if range has other valid hits.
                elif is_range:
                    missing_intfs.append(intf)
                else:
                    invalid_intfs.append(intf)

        cross_ns_intfs.extend(cross_ns_in_filter)

        # Range that matched nothing — promote missing to invalid for proper error reporting.
        if is_range and not valid_in_filter and not cross_ns_in_filter:
            invalid_intfs.extend(missing_intfs)
            missing_intfs = []

        valid_intfs.extend(valid_in_filter)

        if missing_intfs:
            log.log_info("Interface range '{}' in namespace '{}' skipped missing interface(s): {}".format(
                intf_filter, namespace, ', '.join(missing_intfs)))

        if valid_in_filter:
            log.log_info("Interface filter '{}' in namespace '{}' resolved to existing interface(s): {}".format(
                intf_filter, namespace, ', '.join(valid_in_filter)))

    # Fail with clear error if valid interfaces existed on different namespace.
    if cross_ns_intfs:
        by_ns = {}
        for intf, ns in cross_ns_intfs:
            by_ns.setdefault(ns, []).append(intf)
        parts = []
        for ns, intfs in by_ns.items():
            parts.append("Interface(s) {} exist(s) on namespace '{}'".format(', '.join(intfs), ns))
        msg = "Interface(s) not in provided namespace '{}'. {}".format(namespace, '. '.join(parts))
        log.log_warning(msg)
        ctx.fail(msg)

    # Fail when input includes interface(s) that don't exist on any namespace.
    if invalid_intfs:
        log.log_warning("Invalid interface(s) in namespace '{}': {}".format(
            namespace, ', '.join(invalid_intfs)))
        ctx.fail("Provided interface(s) : '{}' are invalid in namespace '{}'".format(
            ', '.join(invalid_intfs), namespace))

    return valid_intfs


def del_interface_bind_to_vrf(config_db, vrf_name):
    """del interface bind to vrf
    """
    tables = ['INTERFACE', 'PORTCHANNEL_INTERFACE', 'VLAN_INTERFACE', 'LOOPBACK_INTERFACE', 'VLAN_SUB_INTERFACE']
    for table_name in tables:
        interface_dict = config_db.get_table(table_name)
        if interface_dict:
            for interface_name in interface_dict:
                if 'vrf_name' in interface_dict[interface_name] and vrf_name == interface_dict[interface_name]['vrf_name']:
                    interface_ipaddresses = get_interface_ipaddresses(config_db, interface_name)
                    for ipaddress in interface_ipaddresses:
                        remove_router_interface_ip_address(config_db, interface_name, ipaddress)
                    config_db.set_entry(table_name, interface_name, None)


def del_interface_bind_to_vnet(config_db, vnet_name):
    """del interface bind to vnet
    """
    tables = ['INTERFACE', 'PORTCHANNEL_INTERFACE', 'VLAN_INTERFACE', 'LOOPBACK_INTERFACE', 'VLAN_SUB_INTERFACE']
    for table_name in tables:
        interface_dict = config_db.get_table(table_name)
        if interface_dict:
            for interface_name in interface_dict:
                if ('vnet_name' in interface_dict[interface_name] and
                        vnet_name == interface_dict[interface_name]['vnet_name']):
                    interface_ipaddresses = get_interface_ipaddresses(config_db, interface_name)
                    for ip in interface_ipaddresses:
                        remove_router_interface_ip_address(config_db, interface_name, ip)
                    config_db.set_entry(table_name, interface_name, None)


def del_route_bind_to_vnet(config_db, vnet_name):
    """del all routes bind to vnet
    """
    tables = ['VNET_ROUTE_TUNNEL', 'VNET_ROUTE']
    for table_name in tables:
        table_dict = config_db.get_table(table_name)
        if table_dict:
            for key in table_dict:
                if key[0] == vnet_name:
                    config_db.set_entry(table_name, key, None)


def set_interface_naming_mode(mode):
    """Modify SONIC_CLI_IFACE_MODE env variable in user .bashrc
    """
    user = os.getenv('SUDO_USER')
    bashrc_ifacemode_line = "export SONIC_CLI_IFACE_MODE={}".format(mode)

    # In case of multi-asic, we can check for the alias mode support in any of
    # the namespaces as this setting of alias mode should be identical everywhere.
    # Here by default we set the namespaces to be a list just having '' which
    # represents the linux host. In case of multi-asic, we take the first namespace
    # created for the front facing ASIC.

    namespaces = [DEFAULT_NAMESPACE]
    if multi_asic.is_multi_asic():
        namespaces = multi_asic.get_all_namespaces()['front_ns']

    # Ensure all interfaces have an 'alias' key in PORT dict
    config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespaces[0])
    config_db.connect()
    port_dict = config_db.get_table('PORT')

    if not port_dict:
        click.echo("port_dict is None!")
        raise click.Abort()

    for port_name in port_dict:
        try:
            if port_dict[port_name]['alias']:
                pass
        except KeyError:
            click.echo("Platform does not support alias mapping")
            raise click.Abort()

    if not user:
        user = os.getenv('USER')

    if user != "root":
        bashrc = "/home/{}/.bashrc".format(user)
    else:
        click.get_current_context().fail("Cannot set interface naming mode for root user!")

    f = open(bashrc, 'r')
    filedata = f.read()
    f.close()

    if "SONIC_CLI_IFACE_MODE" not in filedata:
        newdata = filedata + bashrc_ifacemode_line
        newdata += "\n"
    else:
        newdata = re.sub(r"export SONIC_CLI_IFACE_MODE=\w+",
                         bashrc_ifacemode_line, filedata)
    f = open(bashrc, 'w')
    f.write(newdata)
    f.close()
    click.echo("Please logout and log back in for changes take effect.")

def get_intf_ipv6_link_local_mode(ctx, interface_name, table_name):
    config_db = ctx.obj["config_db"]
    intf = config_db.get_table(table_name)
    if interface_name in intf:
        if 'ipv6_use_link_local_only' in intf[interface_name]:
            return intf[interface_name]['ipv6_use_link_local_only']
        else:
            return "disable"
    else:
        return ""

def _is_neighbor_ipaddress(config_db, ipaddress):
    """Returns True if a neighbor has the IP address <ipaddress>, False if not
    """
    entry = config_db.get_entry('BGP_NEIGHBOR', ipaddress)
    return True if entry else False


def _is_neighbor_interface(config_db, interface_name):
    """Return whether an exact interface name is a configured BGP neighbor."""
    if not config_db.get_entry('BGP_NEIGHBOR', interface_name):
        return False

    interface_tables = (
        'INTERFACE',
        'PORTCHANNEL_INTERFACE',
        'VLAN_INTERFACE',
        'VLAN_SUB_INTERFACE',
    )
    for table in interface_tables:
        for key in config_db.get_keys(table):
            name = key[0] if isinstance(key, tuple) else key
            if name == interface_name:
                return True

    return False


def _get_all_neighbor_ipaddresses(config_db):
    """Returns list of strings containing IP addresses of all BGP neighbors
    """
    addrs = []
    bgp_sessions = config_db.get_table('BGP_NEIGHBOR')
    for addr, session in bgp_sessions.items():
        addrs.append(addr)
    return addrs

def _get_neighbor_ipaddress_list_by_hostname(config_db, hostname):
    """Returns list of strings, each containing an IP address of neighbor with
       hostname <hostname>. Returns empty list if <hostname> not a neighbor
    """
    addrs = []
    bgp_sessions = config_db.get_table('BGP_NEIGHBOR')
    for addr, session in bgp_sessions.items():
        if 'name' in session and session['name'] == hostname:
            addrs.append(addr)
    return addrs

def _change_bgp_session_status_by_addr(config_db, ipaddress, status, verbose):
    """Start up or shut down BGP session by IP address
    """
    verb = 'Starting' if status == 'up' else 'Shutting'
    click.echo("{} {} BGP session with neighbor {}...".format(verb, status, ipaddress))

    config_db.mod_entry('bgp_neighbor', ipaddress, {'admin_status': status})

def _change_bgp_session_status(config_db, ipaddr_or_hostname, status, verbose):
    """Start up or shut down BGP session by IP address, interface name or hostname
    """
    neighbor_keys = []

    # If we were passed an IP address, convert it to lowercase because IPv6 addresses were
    # stored in ConfigDB with all lowercase alphabet characters during minigraph parsing
    if _is_neighbor_interface(config_db, ipaddr_or_hostname):
        neighbor_keys.append(ipaddr_or_hostname)
    elif _is_neighbor_ipaddress(config_db, ipaddr_or_hostname.lower()):
        neighbor_keys.append(ipaddr_or_hostname.lower())
    else:
        # If <ipaddr_or_hostname> is not the IP address of a neighbor, check to see if it's a hostname
        neighbor_keys = _get_neighbor_ipaddress_list_by_hostname(config_db, ipaddr_or_hostname)

    if not neighbor_keys:
        return False

    for ip_addr in neighbor_keys:
        _change_bgp_session_status_by_addr(config_db, ip_addr, status, verbose)

    return True

def _validate_bgp_neighbor(config_db, neighbor_ip_or_hostname):
    """validates whether the given ip or host name is a BGP neighbor
    """
    ip_addrs = []
    if _is_neighbor_ipaddress(config_db, neighbor_ip_or_hostname.lower()):
        ip_addrs.append(neighbor_ip_or_hostname.lower())
    else:
        ip_addrs = _get_neighbor_ipaddress_list_by_hostname(config_db, neighbor_ip_or_hostname.upper())

    return ip_addrs

def _remove_bgp_neighbor_config(config_db, neighbor_ip_or_hostname):
    """Removes BGP configuration of the given neighbor
    """
    ip_addrs = _validate_bgp_neighbor(config_db, neighbor_ip_or_hostname)

    if not ip_addrs:
        return False

    for ip_addr in ip_addrs:
        config_db.mod_entry('bgp_neighbor', ip_addr, None)
        click.echo("Removed configuration of BGP neighbor {}".format(ip_addr))

    return True

def _change_hostname(hostname):
    current_hostname = os.uname()[1]
    if current_hostname != hostname:
        with open('/etc/hostname', 'w') as f:
            f.write(str(hostname) + '\n')
        clicommon.run_command(['hostname', '-F', '/etc/hostname'], display_cmd=True)
        clicommon.run_command(['sed', '-i', r"/\s{}$/d".format(current_hostname), '/etc/hosts'], display_cmd=True)
        with open('/etc/hosts', 'a') as f:
            f.write("127.0.0.1 " + str(hostname) + '\n')

def _clear_cbf():
    CBF_TABLE_NAMES = [
            'DSCP_TO_FC_MAP',
            'EXP_TO_FC_MAP']

    namespace_list = [DEFAULT_NAMESPACE]
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()

    for ns in namespace_list:
        if ns is DEFAULT_NAMESPACE:
            config_db = ConfigDBConnector()
        else:
            config_db = ConfigDBConnector(
                use_unix_socket_path=True, namespace=ns
            )
        config_db.connect()
        for cbf_table in CBF_TABLE_NAMES:
            config_db.delete_table(cbf_table)

#API to validate the interface passed for storm-control configuration
def storm_control_interface_validate(port_name):
    if clicommon.get_interface_naming_mode() == "alias":
        port_name = interface_alias_to_name(None, port_name)
        if port_name is None:
            click.echo("'port_name' is None!")
            return False

    if (port_name.startswith("Ethernet")):
        if interface_name_is_valid(None, port_name) is False:
            click.echo("Interface name %s is invalid. Please enter a valid interface name" %(port_name))
            return False
    else:
        click.echo("Storm-control is supported only on Ethernet interfaces. Not supported on %s" %(port_name))
        return False

    return True

def is_storm_control_supported(storm_type, namespace):
    asic_id = multi_asic.get_asic_index_from_namespace(namespace)
    #state_db[asic_id] = swsscommon.DBConnector("STATE_DB", REDIS_TIMEOUT_MSECS, True, namespace)
    #supported = state_db[asic_id].get_entry('BUM_STORM_CAPABILITY', storm_type)
    state_db = SonicV2Connector(host='127.0.0.1')
    state_db.connect(state_db.STATE_DB, False)
    entry_name="BUM_STORM_CAPABILITY|"+storm_type
    supported = state_db.get(state_db.STATE_DB, entry_name,"supported")
    return supported

#API to configure the PORT_STORM_CONTROL table
def storm_control_set_entry(port_name, kbps, storm_type, namespace):

    if storm_control_interface_validate(port_name) is False:
        return False

    if is_storm_control_supported(storm_type, namespace) == 0:
        click.echo("Storm-control is not supported on this namespace {}".format(namespace))
        return False

    #Validate kbps value
    config_db = ValidatedConfigDBConnector(ConfigDBConnector())
    config_db.connect()
    key = port_name + '|' + storm_type
    entry = config_db.get_entry('PORT_STORM_CONTROL', key)

    if len(entry) == 0:
        try:
            config_db.set_entry('PORT_STORM_CONTROL', key, {'kbps':kbps})
        except ValueError as e:
            ctx = click.get_current_context()
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        kbps_value = int(entry.get('kbps',0))
        if kbps_value != kbps:
            try:
                config_db.mod_entry('PORT_STORM_CONTROL', key, {'kbps':kbps})
            except ValueError as e:
                ctx = click.get_current_context()
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))

    return True

#API to remove an entry from PORT_STORM_CONTROL table
def storm_control_delete_entry(port_name, storm_type):

    if storm_control_interface_validate(port_name) is False:
        return False

    config_db = ValidatedConfigDBConnector(ConfigDBConnector())
    config_db.connect()
    key = port_name + '|' + storm_type
    entry = config_db.get_entry('PORT_STORM_CONTROL', key)

    if len(entry) == 0:
        click.echo("%s storm-control not enabled on interface %s" %(storm_type, port_name))
        return False
    else:
        try:
            config_db.set_entry('PORT_STORM_CONTROL', key, None)
        except JsonPatchConflict as e:
            ctx = click.get_current_context()
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))

    return True


def _wait_until_clear(tables, interval=0.5, timeout=30, verbose=False):
    if timeout == 0:
        return True
    start = time.time()
    empty = False
    app_db = SonicV2Connector(host='127.0.0.1')
    app_db.connect(app_db.APPL_DB)

    while not empty and time.time() - start < timeout:
        non_empty_table_count = 0
        for table in tables:
            keys = app_db.keys(app_db.APPL_DB, table)
            if keys:
                non_empty_table_count += 1
                if verbose:
                    click.echo("Some entries matching {} still exist: {}".format(table, keys[0]))
                time.sleep(interval)
        empty = (non_empty_table_count == 0)

    if not empty:
        click.echo("Operation not completed successfully, please save and reload configuration.")
    return empty


def _clear_qos(delay=False, verbose=False):
    status = True
    QOS_TABLE_NAMES = [
            'PORT_QOS_MAP',
            'QUEUE',
            'TC_TO_PRIORITY_GROUP_MAP',
            'MAP_PFC_PRIORITY_TO_QUEUE',
            'TC_TO_QUEUE_MAP',
            'DSCP_TO_TC_MAP',
            'MPLS_TC_TO_TC_MAP',
            'SCHEDULER',
            'PFC_PRIORITY_TO_PRIORITY_GROUP_MAP',
            'WRED_PROFILE',
            'CABLE_LENGTH',
            'BUFFER_PG',
            'BUFFER_QUEUE',
            'BUFFER_PORT_INGRESS_PROFILE_LIST',
            'BUFFER_PORT_EGRESS_PROFILE_LIST',
            'BUFFER_PROFILE',
            'BUFFER_POOL',
            'DEFAULT_LOSSLESS_BUFFER_PARAMETER',
            'LOSSLESS_TRAFFIC_PATTERN']

    namespace_list = [DEFAULT_NAMESPACE]
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()

    for ns in namespace_list:
        if ns is DEFAULT_NAMESPACE:
            config_db = ConfigDBConnector()
        else:
            config_db = ConfigDBConnector(
                use_unix_socket_path=True, namespace=ns
            )
        config_db.connect()
        for qos_table in QOS_TABLE_NAMES:
            config_db.delete_table(qos_table)
    if delay:
        device_metadata = config_db.get_entry('DEVICE_METADATA', 'localhost')
        # Traditional buffer manager do not remove buffer tables in any case, no need to wait.
        timeout = 120 if device_metadata and device_metadata.get('buffer_model') == 'dynamic' else 0
        status = _wait_until_clear(["BUFFER_*_TABLE:*", "BUFFER_*_SET"], interval=0.5, timeout=timeout, verbose=verbose)
    return status

def _get_sonic_generated_services(num_asic):
    if not os.path.isfile(SONIC_GENERATED_SERVICE_PATH):
        return None
    generated_services_list = []
    generated_multi_instance_services = []
    with open(SONIC_GENERATED_SERVICE_PATH) as generated_service_file:
        for line in generated_service_file:
            if '@' in line:
                line = line.replace('@', '')
                if num_asic > 1:
                    generated_multi_instance_services.append(line.rstrip('\n'))
                else:
                    generated_services_list.append(line.rstrip('\n'))
            else:
                generated_services_list.append(line.rstrip('\n'))
    return generated_services_list, generated_multi_instance_services

# Callback for confirmation prompt. Aborts if user enters "n"
def _abort_if_false(ctx, param, value):
    if not value:
        ctx.abort()


def _get_disabled_services_list(config_db):
    disabled_services_list = []

    feature_table = config_db.get_table('FEATURE')
    if feature_table is not None:
        for feature_name in feature_table:
            if not feature_name:
                log.log_warning("Feature is None")
                continue

            state = feature_table[feature_name]['state']
            if not state:
                log.log_warning("Enable state of feature '{}' is None".format(feature_name))
                continue

            if state == "disabled":
                disabled_services_list.append(feature_name)
    else:
        log.log_warning("Unable to retrieve FEATURE table")

    return disabled_services_list


def _monit_service_exists(service):
    """Return True if monit knows about the given service."""
    try:
        subprocess.check_call(
            ['sudo', 'monit', 'status', service],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        return True
    except subprocess.CalledProcessError:
        return False


def _get_monit_services_by_prefix(prefix):
    """Return list of monit service names that start with the given prefix."""
    try:
        output = subprocess.check_output(
            ['sudo', 'monit', 'summary'],
            stderr=subprocess.DEVNULL,
            text=True
        )
        services = []
        for line in output.splitlines():
            stripped = line.strip()
            if stripped.startswith(prefix):
                services.append(stripped.split()[0])
        return services
    except subprocess.CalledProcessError:
        return []


def _stop_services():
    try:
        subprocess.check_call(['sudo', 'monit', 'status'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        click.echo("Disabling container, routeCheck and memory monitoring ...")
        clicommon.run_command(['sudo', 'monit', 'unmonitor', 'container_checker'])
        if _monit_service_exists('routeCheck'):
            clicommon.run_command(['sudo', 'monit', 'unmonitor', 'routeCheck'])
        for svc in _get_monit_services_by_prefix('container_memory_'):
            clicommon.run_command(['sudo', 'monit', 'unmonitor', svc])
    except subprocess.CalledProcessError as err:
        pass

    # Get the list of dependencies for sonic.target to fetch timer units
    for service in _get_sonic_services():
        if service.endswith('.timer'):
            # Stop the timer unit
            clicommon.run_command(['sudo', 'systemctl', 'stop', service], display_cmd=True)

    click.echo("Stopping SONiC target ...")
    clicommon.run_command(['sudo', 'systemctl', 'stop', 'sonic.target', '--job-mode', 'replace-irreversibly'])


def _get_sonic_services(reverse=False):
    cmd = ['systemctl', 'list-dependencies', '--plain', 'sonic.target']
    if reverse:
        cmd.append('--reverse')
        cmd.append('--type=service')

    out, _ = clicommon.run_command(cmd, return_cmd=True)
    out = out.strip().split('\n')[1:]
    return (unit.strip() for unit in out)


def _reset_failed_services():
    services = set(_get_sonic_services())
    services.update(set(_get_sonic_services(True)))

    for service in services:
        clicommon.run_command(['systemctl', 'reset-failed', str(service)])


def get_service_finish_timestamp(service):
    out, _ = clicommon.run_command(['sudo',
                                    'systemctl',
                                    'show',
                                    '--no-pager',
                                    service,
                                    '-p',
                                    'ExecMainExitTimestamp',
                                    '--value'],
                                   return_cmd=True)
    return out.strip(' \t\n\r')


def wait_service_restart_finish(service, last_timestamp, timeout=30):
    start_time = time.time()
    elapsed_time = 0
    while elapsed_time < timeout:
        current_timestamp = get_service_finish_timestamp(service)
        if current_timestamp and (current_timestamp != last_timestamp):
            return

        time.sleep(1)
        elapsed_time = time.time() - start_time

    log.log_warning("Service: {} does not restart in {} seconds, stop waiting".format(service, timeout))


def _wait_for_monit_service_monitored(service, timeout=10):
    """Poll monit status until the service leaves 'Not monitored' state.
    Because monit monitor <service> is asynchronous — it returns before the action
    completes.
    """
    start_time = time.time()
    while time.time() - start_time < timeout:
        output, ret = clicommon.run_command(
            ['sudo', 'monit', 'status', service], return_cmd=True
        )
        if ret == 0:
            for line in output.splitlines():
                if 'monitoring status' in line.lower():
                    if 'not monitored' not in line.lower():
                        return
                    break
        time.sleep(0.1)
    log.log_error("Monit monitor action for '{}' did not complete within {} seconds".format(service, timeout))


def get_device_name():
    """
    Return the device/model id from /host/machine.conf onie_platform line.
    Hardware SKU string, e.g. armhf-nokia_ixs7215_52x-r0.
    """
    machine_conf = "/host/machine.conf"
    try:
        with open(machine_conf) as f:
            for line in f:
                if line.startswith("onie_platform="):
                    return line.strip().split("=", 1)[1]
    except Exception:
        return None


def get_mgmt_interface():
    """
    Parse /etc/sonic/config_db.json to find the management interface name (e.g., eth0).
    """
    try:
        with open('/etc/sonic/config_db.json') as f:
            config = json.load(f)
        mgmt_entries = config.get("MGMT_INTERFACE", {})
        if not mgmt_entries:
            return None
        # Example key: "eth0|10.3.141.10/24"
        return list(mgmt_entries.keys())[0].split('|')[0]
    except Exception:
        # Valid - no mgmt interface in config_db.json
        return None


def reset_mgmt_interface_if_usb_not_running():
    """
    If the management interface is a USB device and not RUNNING,
    bring it down and up with delay to trigger re-negotiation.
    Failures are logged and ignored so reload is not aborted.
    """
    iface = get_mgmt_interface()
    if not iface:
        return
    if 'usb' not in os.path.realpath(f"/sys/class/net/{iface}/device"):
        return
    try:
        with open(f"/sys/class/net/{iface}/operstate") as f:
            operstate = f.read().strip()
        if operstate == "up":
            return  # Already RUNNING
    except Exception:
        pass  # Continue to attempt reset

    click.echo("Reset USB-based mgmt interface for re-negotiation")
    try:
        subprocess.run(["ip", "link", "set", iface, "down"], check=True)
        time.sleep(1.0)
        subprocess.run(["ip", "link", "set", iface, "up"], check=True)
    except (subprocess.CalledProcessError, OSError) as err:
        log.log_warning("USB mgmt interface reset failed for {}: {}".format(iface, err))


def _restart_services():
    last_interface_config_timestamp = get_service_finish_timestamp('interfaces-config')
    last_networking_timestamp = get_service_finish_timestamp('networking')

    click.echo("Restarting SONiC target ...")
    clicommon.run_command(['sudo', 'systemctl', 'restart', 'sonic.target'])

    # These service will restart eth0 and cause device lost network for 10 seconds
    # When enable TACACS, every remote user commands will authorize by TACACS service via network
    # If load_minigraph exit before eth0 restart, commands after load_minigraph may failed
    wait_service_restart_finish('interfaces-config', last_interface_config_timestamp)
    wait_service_restart_finish('networking', last_networking_timestamp)
    try:
        subprocess.check_call(['sudo', 'monit', 'status'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        click.echo("Enabling container, routeCheck and memory monitoring ...")
        has_route_check = _monit_service_exists('routeCheck')
        if has_route_check:
            clicommon.run_command(['sudo', 'monit', 'monitor', 'routeCheck'])
        clicommon.run_command(['sudo', 'monit', 'monitor', 'container_checker'])
        memory_services = _get_monit_services_by_prefix('container_memory_')
        for svc in memory_services:
            clicommon.run_command(['sudo', 'monit', 'monitor', svc])
        log.log_notice("Waiting for monit monitor actions to complete ...")
        if has_route_check:
            _wait_for_monit_service_monitored('routeCheck')
        _wait_for_monit_service_monitored('container_checker')
        for svc in memory_services:
            _wait_for_monit_service_monitored(svc)
    except subprocess.CalledProcessError as err:
        pass
    # Reload Monit configuration to pick up new hostname in case it changed
    click.echo("Reloading Monit configuration ...")
    clicommon.run_command(['sudo', 'monit', 'reload'])

    device_model = get_device_name()
    if device_model == "armhf-nokia_ixs7215_52x-r0":
        click.echo("ARMHF/Nokia-7215: force restart swss and syncd")
        time.sleep(15)
        clicommon.run_command(['sudo', 'systemctl', 'stop', 'swss'])
        clicommon.run_command(['sudo', 'systemctl', 'stop', 'syncd'])
        time.sleep(1)
        clicommon.run_command(['sudo', 'systemctl', 'reset-failed', 'swss'])
        clicommon.run_command(['sudo', 'systemctl', 'reset-failed', 'syncd'])
        clicommon.run_command(['sudo', 'systemctl', 'restart', 'swss'])

    reset_mgmt_interface_if_usb_not_running()

def _per_namespace_swss_ready(service_name):
    out, _ = clicommon.run_command(
        ['systemctl', 'show', str(service_name), '--property', 'LoadState', '--value'], return_cmd=True)
    if out.strip() in ("not-found", "masked"):
        # swss not present on this platform (e.g. BMC): nothing to wait for.
        return True
    out, _ = clicommon.run_command(['systemctl', 'show', str(service_name), '--property', 'ActiveState', '--value'], return_cmd=True)
    if out.strip() != "active":
        return False
    out, _ = clicommon.run_command(['systemctl', 'show', str(service_name), '--property', 'ActiveEnterTimestampMonotonic', '--value'], return_cmd=True)
    swss_up_time = float(out.strip())/1000000
    now =  time.monotonic()
    if (now - swss_up_time > 120):
        return True
    else:
        return False

def _swss_ready():
    list_of_swss = []
    num_asics = multi_asic.get_num_asics()
    if num_asics == 1:
        list_of_swss.append("swss.service")
    else:
        for asic in range(num_asics):
            service = "swss@{}.service".format(asic)
            list_of_swss.append(service)

    for service_name in list_of_swss:
        if _per_namespace_swss_ready(service_name) == False:
            return False

    return True

def _is_system_starting():
    out, _ = clicommon.run_command(['sudo', 'systemctl', 'is-system-running'], return_cmd=True)
    return out.strip() == "starting"

def interface_is_in_vlan(vlan_member_table, interface_name):
    """ Check if an interface is in a vlan """
    for _, intf in vlan_member_table:
        if intf == interface_name:
            return True

    return False

def interface_is_in_portchannel(portchannel_member_table, interface_name):
    """ Check if an interface is part of portchannel """
    for _, intf in portchannel_member_table:
        if intf == interface_name:
            return True

    return False

def check_mirror_direction_config(v, direction):
    """ Check if port is already configured for mirror in same direction """
    if direction:
        direction = direction.upper()
        if ('direction' in v and v['direction'] == 'BOTH') or (direction == 'BOTH'):
            return True
        if 'direction' in v and v['direction'] == direction:
            return True
    else:
        return True


def split_mirror_ports(port_list):
    """Return normalized mirror port tokens from a comma-separated string."""
    if not port_list:
        return []

    return [port.strip() for port in port_list.split(",") if port.strip()]


def normalize_mirror_src_port(config_db, src_port):
    """Return canonical source-port list for ConfigDB storage."""
    if not src_port:
        return None

    normalized_ports = []
    for port in split_mirror_ports(src_port):
        if clicommon.get_interface_naming_mode() == "alias":
            port = interface_alias_to_name(config_db, port)
        normalized_ports.append(port)

    return ",".join(normalized_ports)


def mirror_entry_has_port(entry, port_name):
    """Check whether a mirror session entry contains a specific source port."""
    return port_name in split_mirror_ports(entry.get('src_port', ''))


def interface_has_mirror_config(ctx, mirror_table, dst_port, src_port, direction):
    """ Check if dst/src port is already configured with mirroring in same direction """
    for _, v in mirror_table.items():
        if src_port:
            for port in split_mirror_ports(src_port):
                if 'dst_port' in v and v['dst_port'] == port:
                    ctx.fail("Source Interface {} already has mirror config".format(port))
                if mirror_entry_has_port(v, port):
                    if check_mirror_direction_config(v, direction):
                        ctx.fail("Source Interface {} already has mirror config in same direction".format(port))
        if dst_port:
            if ('dst_port' in v and v['dst_port'] == dst_port) or mirror_entry_has_port(v, dst_port):
                ctx.fail("Destination Interface {} already has mirror config".format(dst_port))

    return False


def is_port_mirror_capability_supported(direction, namespace=None):
    """ Check if port mirror capability is supported for the given direction.

    PORT_INGRESS_MIRROR_CAPABLE / PORT_EGRESS_MIRROR_CAPABLE only apply to SPAN
    (port mirror) sessions. Callers should not invoke this for ERSPAN sessions.
    Absent STATE_DB keys (None) are treated as supported for backward compatibility
    with platforms that do not populate the SWITCH_CAPABILITY table.
    """
    state_db = SonicV2Connector(use_unix_socket_path=True, namespace=namespace)
    state_db.connect(state_db.STATE_DB, False)
    entry_name = "SWITCH_CAPABILITY|switch"

    directions_to_check = []
    if not direction or direction in ['rx', 'both']:
        directions_to_check.append("PORT_INGRESS_MIRROR_CAPABLE")
    if not direction or direction in ['tx', 'both']:
        directions_to_check.append("PORT_EGRESS_MIRROR_CAPABLE")

    for capability_key in directions_to_check:
        value = state_db.get(state_db.STATE_DB, entry_name, capability_key)
        # Treat absent key (None) as supported; only reject explicit "false"
        if value is not None and value != "true":
            return False

    return True


def mirror_session_exists(config_db, session_name):
    """Check whether a mirror session name already exists in the given ConfigDB."""
    return bool(config_db.get_entry('MIRROR_SESSION', session_name))


def validate_mirror_session_label(ctx, param, label):
    """Validate an optional mirror-session label."""
    if label is None:
        return None

    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,31}', label):
        raise click.BadParameter(
            "must be 1 to 31 characters using only letters, digits, '_' or '-'",
            ctx=ctx,
            param=param
        )

    return label


def validate_mirror_session_label_uniqueness(ctx, config_db, label):
    """Validate mirror-session label uniqueness in one ASIC namespace."""
    if label is None:
        return

    for session_name, session in config_db.get_table('MIRROR_SESSION').items():
        if session.get('label') == label:
            ctx.fail("label {} is already used by {}".format(label, session_name))


def validate_mirror_session_label_capability(ctx, state_db):
    """Validate mirror-session label support on the target ASIC namespace."""
    if state_db is None:
        return

    if not is_mirror_session_label_capable(state_db):
        ctx.fail("Mirror session label is not supported")


def log_mirror_session_created(session_name, session_info):
    details = ",".join("{}={}".format(key, value) for key, value in session_info.items())
    log.log_notice("Created mirror session {}: {}".format(session_name, details))


def log_mirror_session_removed(session_name):
    log.log_notice("Removed mirror session {}".format(session_name))


def validate_mirror_session_config(config_db, session_name, dst_port, src_port, direction,
                                   namespace=None, front_asic_configdbs=None):
    """ Check if SPAN mirror-session config is valid """
    ctx = click.get_current_context()
    if mirror_session_exists(config_db, session_name):
        click.echo("Error: {} already exists".format(session_name))
        return False
    if front_asic_configdbs:
        for front_asic_configdb in front_asic_configdbs.values():
            if front_asic_configdb is config_db:
                continue
            if mirror_session_exists(front_asic_configdb, session_name):
                click.echo("Error: {} already exists".format(session_name))
                return False

    vlan_member_table = config_db.get_table('VLAN_MEMBER')
    mirror_table = config_db.get_table('MIRROR_SESSION')
    portchannel_member_table = config_db.get_table('PORTCHANNEL_MEMBER')
    normalized_src_port = src_port

    # Determine namespaces to validate: always include None (single-ASIC/back-compat),
    # and for multi-ASIC include namespaces for dst/src ports if present.
    namespace_set = set()

    if dst_port:
        if not interface_name_is_valid(config_db, dst_port):
            ctx.fail("Destination Interface {} is invalid".format(dst_port))

        if is_portchannel_present_in_db(config_db, dst_port):
            ctx.fail("Destination Interface {} is not supported".format(dst_port))

        if interface_is_in_vlan(vlan_member_table, dst_port):
            ctx.fail("Destination Interface {} has vlan config".format(dst_port))

        if interface_is_in_portchannel(portchannel_member_table, dst_port):
            ctx.fail("Destination Interface {} has portchannel config".format(dst_port))

        if clicommon.is_port_router_interface(config_db, dst_port):
            ctx.fail("Destination Interface {} is a L3 interface".format(dst_port))

        namespace_set.add(get_port_namespace(dst_port))

    if src_port:
        for port in split_mirror_ports(src_port):
            if not interface_name_is_valid(config_db, port):
                ctx.fail("Source Interface {} is invalid".format(port))
        normalized_src_port = normalize_mirror_src_port(config_db, src_port)
        for port in split_mirror_ports(normalized_src_port):
            if dst_port and dst_port == port:
                ctx.fail("Destination Interface can't be same as Source Interface")

            namespace_set.add(get_port_namespace(port))

    if interface_has_mirror_config(ctx, mirror_table, dst_port, normalized_src_port, direction):
        return False

    if direction:
        if direction not in ['rx', 'tx', 'both']:
            ctx.fail("Direction {} is invalid".format(direction))

    # Check port mirror capability before allowing configuration.
    # ERSPAN sessions (dst_port=None) use src/dst IPs, not ports; the
    # PORT_INGRESS/EGRESS_MIRROR_CAPABLE flags only apply to SPAN sessions.
    is_erspan = dst_port is None
    if not is_erspan:
        for ns in namespace_set:
            if not is_port_mirror_capability_supported(direction, namespace=ns):
                ctx.fail("Port mirror direction '{}' is not supported by the ASIC".format(
                    direction if direction else 'both'))

    return True

def cli_sroute_to_config(ctx, command_str, strict_nh = True):
    if len(command_str) < 2 or len(command_str) > 10:
        ctx.fail("argument is not in pattern prefix [vrf <vrf_name>] <A.B.C.D/M> nexthop [vrf <vrf_name>] \
                 <A.B.C.D>|<dev <dev_name>>|<A.B.C.D dev <dev_name>>!")
    if "prefix" not in command_str:
        ctx.fail("argument is incomplete, prefix not found!")
    if "nexthop" not in command_str and strict_nh:
        ctx.fail("argument is incomplete, nexthop not found!")

    nexthop_str = None
    config_entry = {}
    vrf_name = ""
    config_db = ctx.obj['config_db']

    if "nexthop" in command_str:
        idx = command_str.index("nexthop")
        prefix_str = command_str[:idx]
        nexthop_str = command_str[idx:]
    else:
        prefix_str = command_str[:]

    if prefix_str:
        if 'prefix' in prefix_str and 'vrf' in prefix_str:
            # prefix_str: ['prefix', 'vrf', Vrf-name, ip]
            vrf_name = prefix_str[2]
            if not is_vrf_exists(config_db, vrf_name):
                ctx.fail("VRF %s does not exist!"%(vrf_name))
            ip_prefix = prefix_str[3]
        elif 'prefix' in prefix_str:
            # prefix_str: ['prefix', ip]
            ip_prefix = prefix_str[1]
            vrf_name = "default"
        else:
            ctx.fail("prefix is not in pattern!")

    if nexthop_str:
        idx = 1
        if 'vrf' in nexthop_str:
            # extract nexthop vrf
            for vrf in nexthop_str[2].split(','):
                if not is_vrf_exists(config_db, vrf):
                    ctx.fail("Nexthop VRF %s does not exist!" % (vrf))
            config_entry["nexthop-vrf"] = nexthop_str[2]
            idx = 3

        if nexthop_str[idx] == 'dev':
            # no nexthop IPs but interface name
            config_entry["ifname"] = nexthop_str[idx + 1]
        else:
            # nexthop IPs present, extract them first
            config_entry["nexthop"] = nexthop_str[idx]
            if len(nexthop_str) > idx + 1:
                if nexthop_str[idx + 1] == 'dev' and len(nexthop_str) > idx + 2:
                    # extract interface name
                    config_entry["ifname"] = nexthop_str[idx + 2]
                else:
                    ctx.fail("nexthop is not in pattern!")

    try:
        ipaddress.ip_network(ip_prefix)
        if 'nexthop' in config_entry:
            nh_list = config_entry['nexthop'].split(',')
            for nh in nh_list:
                ipaddress.ip_address(nh)
    except ValueError:
        ctx.fail("ip address is not valid.")

    if 'ifname' in config_entry:
        ifname_list = config_entry['ifname'].split(',')
        for ifname in ifname_list:
            if ifname.startswith('PortChannel'):
                if ifname not in config_db.get_keys('PORTCHANNEL'):
                    ctx.fail("portchannel does not exist.")
            elif ifname.startswith("Vlan"):
                if ifname not in config_db.get_keys('VLAN_INTERFACE'):
                    ctx.fail("vlan interface does not exist.")
            elif ifname not in config_db.get_keys('INTERFACE') and \
                ifname not in config_db.get_keys('VLAN_SUB_INTERFACE') and \
                    ifname != 'null':
                ctx.fail("interface {} does not exist.".format(ifname))

    if not vrf_name == "":
        key = vrf_name + "|" + ip_prefix
    else:
        key = ip_prefix

    return key, config_entry, vrf_name

def update_sonic_environment():
    """Prepare sonic environment variable using SONiC environment template file.
    """
    SONIC_ENV_TEMPLATE_FILE = os.path.join('/', "usr", "share", "sonic", "templates", "sonic-environment.j2")
    SONIC_VERSION_YML_FILE = os.path.join('/', "etc", "sonic", "sonic_version.yml")
    SONIC_ENV_FILE = os.path.join('/', "etc", "sonic", "sonic-environment")

    if os.path.isfile(SONIC_ENV_TEMPLATE_FILE) and os.path.isfile(SONIC_VERSION_YML_FILE):
        clicommon.run_command(
            [SONIC_CFGGEN_PATH, '-d', '-y', SONIC_VERSION_YML_FILE, '-t', '{},{}'.format(SONIC_ENV_TEMPLATE_FILE, SONIC_ENV_FILE)],
        display_cmd=True
        )

def remove_router_interface_ip_address(config_db, interface_name, ipaddress_to_remove):
    table_name = get_interface_table_name(interface_name)
    keys = config_db.get_keys(table_name)

    for key in keys:
        if not isinstance(key, tuple) or len(key) != 2:
            continue

        iface, ipaddress_string = key
        if iface != interface_name:
            continue

        if ipaddress.ip_interface(ipaddress_string) == ipaddress_to_remove:
            config_db.set_entry(table_name, (interface_name, ipaddress_string), None)

def validate_ipv4_address(ctx, param, ip_addr):
    """Helper function to validate ipv4 address
    """
    try:
        ip_n = ipaddress.ip_network(ip_addr, False)
        if ip_n.version != 4:
            raise click.UsageError("{} is not a valid IPv4 address".format(ip_addr))
        return ip_addr
    except ValueError as e:
        raise click.UsageError(str(e))

def validate_gre_type(ctx, _, value):
    """A validator for validating input gre_type
    """
    if value is None:
        return None
    try:
        base = 10
        if value.lower().startswith('0x'):
            base = 16
        gre_type_value = int(value, base)
        if gre_type_value < GRE_TYPE_RANGE.min or gre_type_value > GRE_TYPE_RANGE.max:
            raise click.UsageError("{} is not a valid GRE type".format(value))
        return gre_type_value
    except ValueError:
        raise click.UsageError("{} is not a valid GRE type".format(value))


def multiasic_save_to_singlefile(db, filename):
    """A function to save all asic's config to single file
    """
    all_current_config = {}
    cfgdb_clients = db.cfgdb_clients

    for ns, config_db in cfgdb_clients.items():
        current_config = config_db.get_config()
        sonic_cfggen.FormatConverter.to_serialized(current_config)
        asic_name = "localhost" if ns == DEFAULT_NAMESPACE else ns
        all_current_config[asic_name] = sort_dict(current_config)
    click.echo("Integrate each ASIC's config into a single JSON file {}.".format(filename))
    with open(filename, 'w') as file:
        json.dump(all_current_config, file, indent=4)
        file.flush()
        os.fsync(file.fileno())


def _validate_multiasic_scope_configs(config, namespaces=None):
    if not isinstance(config, dict):
        raise ValueError("top-level value must be a JSON object")

    namespaces = list(
        multi_asic.get_namespace_list() if namespaces is None else namespaces
    )
    expected_namespaces = [
        "asic{}".format(index) for index in range(len(namespaces))
    ]
    if namespaces != expected_namespaces:
        raise ValueError(
            "Golden-native multi-ASIC namespaces must be zero-based and "
            "contiguous: expected {}, discovered {}".format(
                ", ".join(expected_namespaces),
                ", ".join(namespaces)
            )
        )

    expected_scopes = [HOST_NAMESPACE, *namespaces]
    missing_scopes = [
        scope for scope in expected_scopes if scope not in config
    ]
    extra_scopes = [
        scope for scope in config if scope not in expected_scopes
    ]
    if missing_scopes or extra_scopes:
        details = []
        if missing_scopes:
            details.append("missing scopes: {}".format(', '.join(missing_scopes)))
        if extra_scopes:
            details.append("extra scopes: {}".format(', '.join(extra_scopes)))
        raise ValueError('; '.join(details))

    scope_configs = []
    for scope in expected_scopes:
        scope_config = config[scope]
        if not isinstance(scope_config, dict):
            raise ValueError(
                "scope '{}' must contain a JSON object".format(scope)
            )
        if not scope_config:
            raise ValueError("scope '{}' must not be empty".format(scope))

        namespace = DEFAULT_NAMESPACE if scope == HOST_NAMESPACE else scope
        scope_configs.append((namespace, scope_config))

    return scope_configs


def multiasic_validate_single_file(filename):
    ns_list = [DEFAULT_NAMESPACE, *multi_asic.get_namespace_list()]
    file_input = read_json_file(filename)
    file_ns_list = [DEFAULT_NAMESPACE if key == HOST_NAMESPACE else key for key in file_input]
    if set(ns_list) != set(file_ns_list):
        click.echo(
            "Input file {} must contain all asics config. ns_list: {} file ns_list: {}".format(
                filename, ns_list, file_ns_list)
        )
        raise click.Abort()


def load_sysinfo_if_missing(asic_config):
    device_metadata = asic_config.get('DEVICE_METADATA', {})
    platform = device_metadata.get("localhost", {}).get("platform")
    mac = device_metadata.get("localhost", {}).get("mac")
    if not platform:
        log.log_warning("platform is missing from Input file")
        return True
    elif not mac:
        log.log_warning("mac is missing from Input file")
        return True
    else:
        return False


def flush_configdb(namespace=DEFAULT_NAMESPACE):
    if namespace == DEFAULT_NAMESPACE:
        config_db = ConfigDBConnector()
    else:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)

    config_db.connect()
    client = config_db.get_redis_client(config_db.CONFIG_DB)
    client.flushdb()
    return client, config_db


def delete_transceiver_tables():
    tables = ["TRANSCEIVER_INFO", "TRANSCEIVER_STATUS", "TRANSCEIVER_PM",
              "TRANSCEIVER_FIRMWARE_INFO", "TRANSCEIVER_DOM_SENSOR", "TRANSCEIVER_DOM_THRESHOLD"]
    state_db_del_pattern = "|*"

    # delete TRANSCEIVER tables from State DB
    state_db = SonicV2Connector(use_unix_socket_path=True)
    state_db.connect(state_db.STATE_DB, False)
    for table in tables:
        state_db.delete_all_by_pattern(state_db.STATE_DB, table + state_db_del_pattern)


def delete_bgp_peer_table():
    # Delete all entries in BGP_PEER_CONFIGURED_TABLE in state db.
    state_db = SonicV2Connector(use_unix_socket_path=True)
    state_db.connect(state_db.STATE_DB, False)
    state_db.delete_all_by_pattern(state_db.STATE_DB, "BGP_PEER_CONFIGURED_TABLE|*")


def migrate_db_to_lastest(
        namespace=DEFAULT_NAMESPACE,
        config_source=DB_MIGRATION_SOURCE_AUTO,
        config_source_file=None,
        init_config_file=None):
    # Migrate DB contents to latest version
    db_migrator = '/usr/local/bin/db_migrator.py'
    if os.path.isfile(db_migrator) and os.access(db_migrator, os.X_OK):
        command = [db_migrator, '-o', 'migrate']
        if namespace == DEFAULT_NAMESPACE:
            pass
        else:
            command += ['-n', namespace]

        if config_source != DB_MIGRATION_SOURCE_AUTO:
            command += ['--config-source', config_source]
            if config_source_file:
                command += ['--config-source-file', config_source_file]
        if init_config_file:
            command += ['--init-config-file', init_config_file]

        clicommon.run_command(command, display_cmd=True)


def _golden_native_persistent_config_files(namespaces):
    config_root, config_extension = os.path.splitext(DEFAULT_CONFIG_DB_FILE)
    namespace_files = [
        "{}{}{}".format(
            config_root,
            namespace[len(NAMESPACE_PREFIX):],
            config_extension
        )
        for namespace in namespaces
    ]
    return tuple([DEFAULT_CONFIG_DB_FILE, *namespace_files])


def _new_golden_native_generation_transaction(support):
    return GenerationTransaction.for_golden_native_host(
        support.namespaces,
        persistent_files=_golden_native_persistent_config_files(
            support.namespaces
        )
    )


@contextmanager
def _generation_transaction_context(
        generation_transaction,
        service_quiescence=None,
        service_recovery=None):
    if generation_transaction is None:
        yield service_recovery
        return

    recovery_cleanup_warnings = \
        GenerationTransaction.recover_stale_transactions(
            evidence_parent=generation_transaction.evidence_parent,
            database_adapter=generation_transaction.database_adapter,
            service_quiescence=service_quiescence,
            service_recovery=service_recovery,
        )

    def recover_generation_services():
        if service_recovery is None:
            return
        service_recovery()
        generation_transaction.mark_service_recovery_complete()

    transaction_service_recovery = \
        recover_generation_services if service_recovery is not None else None
    generation_transaction.begin(
        service_quiescence=service_quiescence,
        service_recovery=transaction_service_recovery,
    )

    try:
        yield transaction_service_recovery
    except BaseException as error:
        generation_transaction.rollback(
            original_error=error,
            service_quiescence=service_quiescence,
            service_recovery=transaction_service_recovery
        )
        raise
    else:
        try:
            generation_transaction.commit()
            if recovery_cleanup_warnings:
                raise GenerationCleanupError(
                    "Recovered interrupted generation state, but stale "
                    "transaction evidence cleanup failed: {}".format(
                        "; ".join(recovery_cleanup_warnings)
                    )
                )
        except GenerationCleanupError:
            raise
        except BaseException as error:
            generation_transaction.rollback(
                original_error=error,
                service_quiescence=service_quiescence,
                service_recovery=service_recovery
            )
            raise


def _mark_generation_persistent_files(generation_transaction):
    if generation_transaction is None:
        return
    for path in generation_transaction.persistent_files:
        generation_transaction.mark_persistent_file_touched(path)


def _mark_generation_scope_for_mutation(
        generation_transaction,
        namespace):
    if generation_transaction is None:
        return
    generation_transaction.mark_scope_touched(namespace)
    generation_transaction.mark_shared_databases_touched()
    _mark_generation_persistent_files(generation_transaction)


def _mark_all_generation_targets(generation_transaction):
    if generation_transaction is None:
        return
    for namespace in generation_transaction.namespaces:
        generation_transaction.mark_scope_touched(namespace)
    generation_transaction.mark_shared_databases_touched()
    _mark_generation_persistent_files(generation_transaction)


def _new_generation_service_control(pre_restart=None):
    state = {
        "quiesced": False,
        "recovery_required": True,
    }

    def quiesce_services():
        if state["quiesced"]:
            return
        state["recovery_required"] = True
        log.log_notice(
            "'reload' quiescing services for generation transaction..."
        )
        _stop_services()
        state["quiesced"] = True

    def recover_services():
        if not state["recovery_required"]:
            return

        failures = []
        try:
            _reset_failed_services()
        except BaseException as error:
            failures.append(("reset failed services", error))

        if pre_restart is not None:
            try:
                pre_restart()
            except BaseException as error:
                failures.append(("prepare service environment", error))

        log.log_notice(
            "'reload' recovering services after generation transaction..."
        )
        state["quiesced"] = False
        try:
            _restart_services()
        except BaseException as error:
            failures.append(("restart services", error))
        else:
            state["recovery_required"] = False

        if len(failures) == 1:
            raise failures[0][1]
        if failures:
            raise RuntimeError(
                "Generation service recovery failed: {}".format(
                    "; ".join(
                        "{}: {}: {}".format(
                            label, type(error).__name__, error
                        )
                        for label, error in failures
                    )
                )
            )

    return quiesce_services, recover_services


def _prepare_generation_config_files(generation_transaction):
    prepared_files = []
    try:
        for namespace, destination in zip(
                generation_transaction.namespaces,
                generation_transaction.persistent_files):
            parent = os.path.dirname(destination) or "."
            descriptor, prepared_path = tempfile.mkstemp(
                prefix=".{}.generation.".format(
                    os.path.basename(destination)
                ),
                dir=parent
            )
            os.close(descriptor)
            prepared_files.append((destination, prepared_path))

            command = [SONIC_CFGGEN_PATH]
            if namespace != DEFAULT_NAMESPACE:
                command.extend(["-n", namespace])
            command.extend(["-d", "--print-data"])

            with open(prepared_path, "w") as output:
                result = subprocess.run(
                    command,
                    stdout=output,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=False
                )
                output.flush()
                os.fsync(output.fileno())
            if result.returncode != 0:
                raise RuntimeError(
                    "Failed to prepare persistent CONFIG_DB for {}: {}".format(
                        namespace or HOST_NAMESPACE,
                        result.stderr.strip() or "sonic-cfggen failed"
                    )
                )

            with open(prepared_path) as source:
                prepared_config = load_json_with_duplicate_check(source)
            if not isinstance(prepared_config, dict):
                raise RuntimeError(
                    "Prepared CONFIG_DB for {} is not a JSON object".format(
                        namespace or HOST_NAMESPACE
                    )
                )
            with open(prepared_path, "w") as output:
                json.dump(sort_dict(prepared_config), output, indent=4)
                output.flush()
                os.fsync(output.fileno())

        return prepared_files
    except BaseException:
        for _, prepared_path in prepared_files:
            try:
                os.remove(prepared_path)
            except OSError:
                pass
        raise


def _persist_generation_config_files(generation_transaction):
    if generation_transaction is None:
        raise RuntimeError(
            "Generation persistence requires an active transaction"
        )
    if (
            len(generation_transaction.namespaces) !=
            len(generation_transaction.persistent_files)):
        raise RuntimeError(
            "Generation namespace and persistent-file counts differ"
        )
    prepared_files = _prepare_generation_config_files(
        generation_transaction
    )
    generation_transaction.publish_persistent_files(prepared_files)


def _run_golden_native_namespace_config(
        namespace, filename, init_config_filename, write):
    command = [SONIC_CFGGEN_PATH, "-n", namespace]
    if os.path.isfile(init_config_filename):
        command.extend(["-j", init_config_filename])
    command.extend(["-j", filename])
    command.append("--write-to-db" if write else "--print-data")
    result = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        check=False
    )
    if result.returncode != 0:
        raise RuntimeError(
            "{} namespace preload failed for {}: {}".format(
                "Writing" if write else "Validating",
                namespace,
                result.stderr.strip() or "sonic-cfggen failed"
            )
        )


def _validate_golden_native_namespace_preloads(
        preload_namespace_configs, support):
    validated = []
    seen = set()
    for namespace, filename in preload_namespace_configs:
        if namespace in seen:
            raise click.UsageError(
                "Duplicate --preload-namespace-config for {}".format(
                    namespace)
            )
        if namespace not in support.namespaces:
            raise click.UsageError(
                "Unknown preload namespace {!r}; expected one of {}".format(
                    namespace, ", ".join(support.namespaces)
                )
            )
        if not os.path.isfile(filename) or not os.access(filename, os.R_OK):
            raise click.UsageError(
                "Namespace preload file is not readable: {}".format(
                    filename)
            )
        seen.add(namespace)
        validated.append((namespace, filename))
    return tuple(validated)


@contextmanager
def _snapshot_golden_native_namespace_preloads(preload_namespace_configs):
    with ExitStack() as stack:
        snapshots = []
        for namespace, filename in preload_namespace_configs:
            snapshot = stack.enter_context(
                _snapshot_golden_native_file(
                    filename,
                    "{} preload config".format(namespace),
                    "{}.preload.".format(namespace)
                )
            )
            snapshots.append((namespace, snapshot))
        yield tuple(snapshots)


def _preload_golden_native_namespaces(
        preload_namespace_configs,
        init_config_filename,
        generation_transaction):
    for namespace, filename in preload_namespace_configs:
        _run_golden_native_namespace_config(
            namespace,
            filename,
            init_config_filename,
            write=False
        )
    for namespace, filename in preload_namespace_configs:
        _mark_generation_scope_for_mutation(
            generation_transaction, namespace
        )
        _run_golden_native_namespace_config(
            namespace,
            filename,
            init_config_filename,
            write=True
        )


def _set_generation_config_db_initialized(generation_transaction):
    for namespace in generation_transaction.namespaces:
        _mark_generation_scope_for_mutation(
            generation_transaction, namespace
        )
        command = ["sonic-db-cli"]
        if namespace != DEFAULT_NAMESPACE:
            command.extend(["-n", namespace])
        command.extend([
            "CONFIG_DB",
            "SET",
            "CONFIG_DB_INITIALIZED",
            "1"
        ])
        clicommon.run_command(command, display_cmd=True)


def multiasic_write_to_db(filename, load_sysinfo,
                          migration_config_source=DB_MIGRATION_SOURCE_AUTO,
                          init_config_file=INIT_CFG_FILE,
                          generation_transaction=None):
    file_input = read_json_file(filename)
    for ns in [DEFAULT_NAMESPACE, *multi_asic.get_namespace_list()]:
        asic_name = HOST_NAMESPACE if ns == DEFAULT_NAMESPACE else ns
        asic_config = file_input[asic_name]

        asic_load_sysinfo = True if load_sysinfo else False
        if not asic_load_sysinfo:
            asic_load_sysinfo = load_sysinfo_if_missing(asic_config)

        if asic_load_sysinfo:
            cfg_hwsku = asic_config.get("DEVICE_METADATA", {}).\
                get("localhost", {}).get("hwsku")
            if not cfg_hwsku:
                click.secho("Could not get the HWSKU from config file,  Exiting!", fg='magenta')
                sys.exit(1)

        _mark_generation_scope_for_mutation(generation_transaction, ns)
        client, _ = flush_configdb(ns)

        if asic_load_sysinfo:
            if ns == DEFAULT_NAMESPACE:
                command = [str(SONIC_CFGGEN_PATH), '-H', '-k', str(cfg_hwsku), '--write-to-db']
            else:
                command = [str(SONIC_CFGGEN_PATH), '-H', '-k', str(cfg_hwsku), '-n', str(ns), '--write-to-db']
            clicommon.run_command(command, display_cmd=True)

        if ns == DEFAULT_NAMESPACE:
            config_db = ConfigDBPipeConnector(use_unix_socket_path=True)
        else:
            config_db = ConfigDBPipeConnector(use_unix_socket_path=True, namespace=ns)

        config_db.connect(False)
        sonic_cfggen.FormatConverter.to_deserialized(asic_config)
        data = sonic_cfggen.FormatConverter.output_to_db(asic_config)
        config_db.mod_config(sonic_cfggen.FormatConverter.output_to_db(data))
        client.set(config_db.INIT_INDICATOR, 1)

        migration_config_source_file = (
            filename if migration_config_source == DB_MIGRATION_SOURCE_GOLDEN else None
        )
        migrate_db_to_lastest(
            ns,
            migration_config_source,
            migration_config_source_file,
            init_config_file
        )


def _config_scopes_yang_validation(filename, scope_configs):
    for config_to_check in scope_configs:
        sy = sonic_yang.SonicYang(YANG_DIR)
        sy.loadYangModel()
        if config_to_check:
            try:
                sy.loadData(configdbJson=config_to_check)
                sy.validate_data_tree()
            except sonic_yang.SonicYangException as e:
                click.secho("{} fails YANG validation! Error: {}".format(filename, str(e)),
                            fg='magenta')
                raise click.Abort()

        sy.tablesWithOutYang.pop('bgpraw', None)
        if len(sy.tablesWithOutYang):
            click.secho("Config tables are missing yang models: {}".format(str(sy.tablesWithOutYang.keys())),
                        fg='magenta')
            raise click.Abort()
    return True


def config_file_yang_validation(filename):
    config = read_json_file(filename)

    # Check if the config is not a dictionary
    if not isinstance(config, dict):
        return False

    scope_configs = [config]
    asic_list = [HOST_NAMESPACE]
    if multi_asic.is_multi_asic():
        asic_list.extend(multi_asic.get_namespace_list())
    if multi_asic.is_multi_asic() and HOST_NAMESPACE in config:
        scope_configs = [config.get(scope) for scope in asic_list]

    return _config_scopes_yang_validation(filename, scope_configs)


def check_dhcpv4_relay_dependencies(db, object_name, object_type):
    """Checks if to be deleted interface/VRF is used in DHCPV4_RELAY table."""
    # Check if has_sonic_dhcpv4_relay flag is enabled
    feature_table = db.get_table("DEVICE_METADATA")
    dhcp_relay_feature = feature_table.get("localhost", {})
    if dhcp_relay_feature.get("has_sonic_dhcpv4_relay") != "True":
        return

    for relay_vlan, data in db.get_table('DHCPV4_RELAY').items():
        if object_type == 'interface':
            source_intf = data.get('source_interface')
            if source_intf == object_name:
                raise ValueError(f"Interface '{object_name}' is in use by {relay_vlan}")

        elif object_type == 'vrf':
            server_vrf = data.get('server_vrf')
            if server_vrf == object_name:
                raise ValueError(f"VRF '{object_name}' is in use for dhcp_relay configurations for {relay_vlan}")
        else:
            raise ValueError("Unsupported object_type: {}".format(object_type))


# This is our main entrypoint - the main 'config' command
@click.group(cls=clicommon.AbbreviationGroup, context_settings=CONTEXT_SETTINGS)
@click.pass_context
def config(ctx):
    """SONiC command line - 'config' command"""
    #
    # Load asic_type for further use
    #
    global asic_type

    try:
        version_info = device_info.get_sonic_version_info()
        if version_info:
            asic_type = version_info['asic_type']
        else:
            asic_type = None
    except (KeyError, TypeError) as e:
        print("Caught an exception: " + str(e))
        raise click.Abort()

    if asic_type in ('cisco-8000', 'cisco'):
        from sonic_platform.cli.cisco import cisco
        platform.add_command(cisco)

    # Load database config files
    load_db_config()

    if os.geteuid() != 0:
        sys.exit("Root privileges are required for this operation")

    ctx.obj = Db()


# Add groups from other modules
config.add_command(aaa.aaa)
config.add_command(aaa.tacacs)
config.add_command(aaa.radius)
config.add_command(bmc.bmc)
config.add_command(chassis_modules.chassis)
config.add_command(liquid_cool.liquid_cool)
config.add_command(console.console)
config.add_command(fabric.fabric)
config.add_command(feature.feature)
config.add_command(flow_counters.flowcnt_route)
if hft_common.is_supported_platform():
    config.add_command(hft.hft)
config.add_command(kdump.kdump)
config.add_command(kube.kubernetes)
config.add_command(muxcable.muxcable)
config.add_command(nat.nat)
config.add_command(vlan.vlan)
config.add_command(vxlan.vxlan)
config.add_command(evpn_mh.evpn_mh)

# add stp commands
config.add_command(stp.spanning_tree)

# add llr commands
config.add_command(llr.llr)

# add mclag commands
config.add_command(mclag.mclag)
config.add_command(mclag.mclag_member)
config.add_command(mclag.mclag_unique_ip)

# syslog module
config.add_command(syslog.syslog)

# SED module
config.add_command(sed.sed)

# DNS module
config.add_command(dns.dns)

# Switchport module
config.add_command(switchport.switchport)

@config.command()
@click.option('-y', '--yes', is_flag=True, callback=_abort_if_false,
                expose_value=False, prompt='Existing files will be overwritten, continue?')
@click.argument('filename', required=False)
@clicommon.pass_db
def save(db, filename):
    """Export current config DB to a file on disk.\n
       <filename> : Names of configuration file(s) to save, separated by comma with no spaces in between
    """
    num_asic = multi_asic.get_num_asics()
    cfg_files = []

    num_cfg_file = 1
    if multi_asic.is_multi_asic():
        num_cfg_file += num_asic

    # If the user give the filename[s], extract the file names.
    if filename is not None:
        cfg_files = filename.split(',')

        # If only one filename is provided in multi-ASIC mode,
        # save all ASIC configurations to that single file.
        if len(cfg_files) == 1 and multi_asic.is_multi_asic():
            filename = cfg_files[0]
            multiasic_save_to_singlefile(db, filename)
            return
        elif len(cfg_files) != num_cfg_file:
            click.echo("Input {} config file(s) separated by comma for multiple files ".format(num_cfg_file))
            return

    # In case of multi-asic mode we have additional config_db{NS}.json files for
    # various namespaces created per ASIC. {NS} is the namespace index.
    for inst in range(-1, num_cfg_file-1):
        #inst = -1, refers to the linux host where there is no namespace.
        if inst == -1:
            namespace = None
        else:
            namespace = "{}{}".format(NAMESPACE_PREFIX, inst)

        # Get the file from user input, else take the default file /etc/sonic/config_db{NS_id}.json
        if cfg_files:
            file = cfg_files[inst+1]
        else:
            if namespace is None:
                file = DEFAULT_CONFIG_DB_FILE
            else:
                file = "/etc/sonic/config_db{}.json".format(inst)

        if namespace is None:
            command = "{} -d --print-data > {}".format(SONIC_CFGGEN_PATH, file)
        else:
            command = "{} -n {} -d --print-data > {}".format(SONIC_CFGGEN_PATH, namespace, file)

        log.log_info("'save' executing...")
        clicommon.run_command(command, display_cmd=True, shell=True)

        config_db = sort_dict(read_json_file(file))
        with open(file, 'w') as config_db_file:
            json.dump(config_db, config_db_file, indent=4)
            config_db_file.flush()
            os.fsync(config_db_file.fileno())

@config.command()
@click.option('-y', '--yes', is_flag=True)
@click.argument('filename', required=False)
def load(filename, yes):
    """Import a previous saved config DB dump file.
       <filename> : Names of configuration file(s) to load, separated by comma with no spaces in between
    """
    if filename is None:
        message = 'Load config from the default config file(s) ?'
    else:
        message = 'Load config from the file(s) {} ?'.format(filename)

    if not yes:
        click.confirm(message, abort=True)

    num_asic = multi_asic.get_num_asics()
    cfg_files = []

    num_cfg_file = 1
    if multi_asic.is_multi_asic():
        num_cfg_file += num_asic

    # If the user give the filename[s], extract the file names.
    if filename is not None:
        cfg_files = filename.split(',')

        if len(cfg_files) != num_cfg_file:
            click.echo("Input {} config file(s) separated by comma for multiple files ".format(num_cfg_file))
            return

    # In case of multi-asic mode we have additional config_db{NS}.json files for
    # various namespaces created per ASIC. {NS} is the namespace index.
    for inst in range(-1, num_cfg_file-1):
        #inst = -1, refers to the linux host where there is no namespace.
        if inst == -1:
            namespace = None
        else:
            namespace = "{}{}".format(NAMESPACE_PREFIX, inst)

        # Get the file from user input, else take the default file /etc/sonic/config_db{NS_id}.json
        if cfg_files:
            file = cfg_files[inst+1]
        else:
            if namespace is None:
                file = DEFAULT_CONFIG_DB_FILE
            else:
                file = "/etc/sonic/config_db{}.json".format(inst)

        # if any of the config files in linux host OR namespace is not present, return
        if not os.path.exists(file):
            click.echo("The config_db file {} doesn't exist".format(file))
            return

        if namespace is None:
            command = [str(SONIC_CFGGEN_PATH), '-j', file, '--write-to-db']
        else:
            command = [str(SONIC_CFGGEN_PATH), '-n', str(namespace), '-j', file, '--write-to-db']

        log.log_info("'load' executing...")
        clicommon.run_command(command, display_cmd=True)

def print_dry_run_message(dry_run):
    if dry_run:
        click.secho("** DRY RUN EXECUTION **", fg="yellow", underline=True)


@config.command('apply-patch')
@click.argument('patch-file-path', type=str, required=True)
@click.option('-f', '--format', type=click.Choice([e.name for e in ConfigFormat]),
               default=ConfigFormat.CONFIGDB.name,
               help='format of config of the patch is either ConfigDb(ABNF) or SonicYang',
               show_default=True)
@click.option('-d', '--dry-run', is_flag=True, default=False, help='test out the command without affecting config state')
@click.option('-p', '--parallel', is_flag=True, default=False, help='applying the change to all ASICs parallelly')
@click.option('-n', '--ignore-non-yang-tables', is_flag=True, default=False, help='ignore validation for tables without YANG models', hidden=True)
@click.option('-i', '--ignore-path', multiple=True, help='ignore validation for config specified by given path which is a JsonPointer', hidden=True)
@click.option('-v', '--verbose', is_flag=True, default=False, help='print additional details of what the operation is doing')
@click.option(
    '-t',
    '--path-trace',
    type=click.Path(writable=True),
    help='filename to write decision path trace for patch generation as JSON',
    hidden=True,
)

@click.pass_context
def apply_patch(
    ctx,
    patch_file_path,
    format,
    dry_run,
    parallel,
    ignore_non_yang_tables,
    ignore_path,
    verbose,
    path_trace,
):
    """Apply given patch of updates to Config. A patch is a JsonPatch which follows rfc6902.
       This command can be used do partial updates to the config with minimum disruption to running processes.
       It allows addition as well as deletion of configs. The patch file represents a diff of ConfigDb(ABNF)
       format or SonicYang format.

       <patch-file-path>: Path to the patch file on the file-system."""

    print_dry_run_message(dry_run)

    trace_io = None
    try:
        if path_trace:
            trace_io = open(path_trace, 'w')
        _gcu_apply_patch_from_file(
            patch_file_path,
            config_format_name=format,
            verbose=verbose,
            dry_run=dry_run,
            parallel=parallel,
            ignore_non_yang_tables=ignore_non_yang_tables,
            ignore_path=ignore_path,
            trace_io=trace_io,
        )

        log.log_notice("Patch applied successfully.")
        click.secho("Patch applied successfully.", fg="cyan", underline=True)
    except Exception as ex:
        click.secho("Failed to apply patch due to: {}".format(ex), fg="red", underline=True, err=True)
        ctx.fail(ex)
    finally:
        if trace_io:
            trace_io.close()

@config.command()
@click.argument('target-file-path', type=str, required=True)
@click.option('-f', '--format', type=click.Choice([e.name for e in ConfigFormat]),
               default=ConfigFormat.CONFIGDB.name,
               help='format of target config is either ConfigDb(ABNF) or SonicYang',
               show_default=True)
@click.option('-d', '--dry-run', is_flag=True, default=False, help='test out the command without affecting config state')
@click.option('-n', '--ignore-non-yang-tables', is_flag=True, default=False, help='ignore validation for tables without YANG models', hidden=True)
@click.option('-i', '--ignore-path', multiple=True, help='ignore validation for config specified by given path which is a JsonPointer', hidden=True)
@click.option('-v', '--verbose', is_flag=True, default=False, help='print additional details of what the operation is doing')
@click.option(
    '-t',
    '--path-trace',
    type=click.Path(writable=True),
    help='filename to output decision path trace for patch generation as JSON',
    hidden=True,
)
@click.pass_context
def replace(ctx, target_file_path, format, dry_run, ignore_non_yang_tables, ignore_path, verbose, path_trace):
    """Replace the whole config with the specified config. The config is replaced with minimum disruption e.g.
       if ACL config is different between current and target config only ACL config is updated, and other config/services
       such as DHCP will not be affected.

       **WARNING** The target config file should be the whole config, not just the part intended to be updated.

       <target-file-path>: Path to the target file on the file-system."""
    try:
        print_dry_run_message(dry_run)

        with open(target_file_path, 'r') as fh:
            target_config_as_text = fh.read()
            target_config = json.loads(target_config_as_text)

        config_format = ConfigFormat[format.upper()]

        trace_io = None
        if path_trace is not None:
            trace_io = open(path_trace, 'w')

        GenericUpdater().replace(
            target_config,
            config_format,
            verbose,
            dry_run,
            ignore_non_yang_tables,
            ignore_path,
            trace_io=trace_io,
        )

        if trace_io is not None:
            trace_io.close()

        click.secho("Config replaced successfully.", fg="cyan", underline=True)
    except Exception as ex:
        click.secho("Failed to replace config", fg="red", underline=True, err=True)
        ctx.fail(ex)

@config.command()
@click.argument('checkpoint-name', type=str, required=True)
@click.option('-d', '--dry-run', is_flag=True, default=False, help='test out the command without affecting config state')
@click.option('-n', '--ignore-non-yang-tables', is_flag=True, default=False, help='ignore validation for tables without YANG models', hidden=True)
@click.option('-i', '--ignore-path', multiple=True, help='ignore validation for config specified by given path which is a JsonPointer', hidden=True)
@click.option('-v', '--verbose', is_flag=True, default=False, help='print additional details of what the operation is doing')
@click.pass_context
def rollback(ctx, checkpoint_name, dry_run, ignore_non_yang_tables, ignore_path, verbose):
    """Rollback the whole config to the specified checkpoint. The config is rolled back with minimum disruption e.g.
       if ACL config is different between current and checkpoint config only ACL config is updated, and other config/services
       such as DHCP will not be affected.

       <checkpoint-name>: The checkpoint name, use `config list-checkpoints` command to see available checkpoints."""
    try:
        print_dry_run_message(dry_run)

        GenericUpdater().rollback(checkpoint_name, verbose, dry_run, ignore_non_yang_tables, ignore_path)

        click.secho("Config rolled back successfully.", fg="cyan", underline=True)
    except Exception as ex:
        click.secho("Failed to rollback config", fg="red", underline=True, err=True)
        ctx.fail(ex)

@config.command()
@click.argument('checkpoint-name', type=str, required=True)
@click.option('-v', '--verbose', is_flag=True, default=False, help='print additional details of what the operation is doing')
@click.pass_context
def checkpoint(ctx, checkpoint_name, verbose):
    """Take a checkpoint of the whole current config with the specified checkpoint name.

       <checkpoint-name>: The checkpoint name, use `config list-checkpoints` command to see available checkpoints."""
    try:
        GenericUpdater().checkpoint(checkpoint_name, verbose)

        click.secho("Checkpoint created successfully.", fg="cyan", underline=True)
    except Exception as ex:
        click.secho("Failed to create a config checkpoint", fg="red", underline=True, err=True)
        ctx.fail(ex)

@config.command('delete-checkpoint')
@click.argument('checkpoint-name', type=str, required=True)
@click.option('-v', '--verbose', is_flag=True, default=False, help='print additional details of what the operation is doing')
@click.pass_context
def delete_checkpoint(ctx, checkpoint_name, verbose):
    """Delete a checkpoint with the specified checkpoint name.

       <checkpoint-name>: The checkpoint name, use `config list-checkpoints` command to see available checkpoints."""
    try:
        GenericUpdater().delete_checkpoint(checkpoint_name, verbose)

        click.secho("Checkpoint deleted successfully.", fg="cyan", underline=True)
    except Exception as ex:
        click.secho("Failed to delete config checkpoint", fg="red", underline=True, err=True)
        ctx.fail(ex)

@config.command('list-checkpoints')
@click.option('-t', '--time', is_flag=True, default=False,
              help='Add extra last modified time information for each checkpoint')
@click.option('-v', '--verbose', is_flag=True, default=False, help='print additional details of what the operation is doing')
@click.pass_context
def list_checkpoints(ctx, time, verbose):
    """List the config checkpoints available."""
    try:
        checkpoints_list = GenericUpdater().list_checkpoints(time, verbose)
        formatted_output = json.dumps(checkpoints_list, indent=4)
        click.echo(formatted_output)
    except Exception as ex:
        click.secho("Failed to list config checkpoints", fg="red", underline=True, err=True)
        ctx.fail(ex)

@config.command()
@click.option('-y', '--yes', is_flag=True)
@click.option('-l', '--load-sysinfo', is_flag=True, help='load system default information (mac, portmap etc) first.')
@click.option('-n', '--no_service_restart', default=False, is_flag=True, help='Do not restart docker services')
@click.option('-f', '--force', default=False, is_flag=True, help='Force config reload without system checks')
@click.option('-t', '--file_format', default='config_db',type=click.Choice(['config_yang', 'config_db']),show_default=True,help='specify the file format')
@click.option('-b', '--bypass-lock', default=False, is_flag=True, help='Do reload without acquiring lock')
@click.argument('filename', required=False)
@clicommon.pass_db
@try_lock(SYSTEM_RELOAD_LOCK, timeout=0)
def reload(db, filename, yes, load_sysinfo, no_service_restart, force, file_format, bypass_lock,
           migration_config_source=DB_MIGRATION_SOURCE_AUTO,
           init_config_file=INIT_CFG_FILE,
           generation_transaction=None,
           persist_generation=False):
    """Clear current configuration and import a previous saved config DB dump file.
       <filename> : Names of configuration file(s) to load, separated by comma with no spaces in between
    """
    CONFIG_RELOAD_NOT_READY = 1
    if not force and not no_service_restart:
        if _is_system_starting():
            click.echo("System is not up. Retry later or use -f to avoid system checks")
            sys.exit(CONFIG_RELOAD_NOT_READY)

        if not _swss_ready():
            click.echo("SwSS container is not ready. Retry later or use -f to avoid system checks")
            sys.exit(CONFIG_RELOAD_NOT_READY)

    if filename is None:
        message = 'Clear current config and reload config in {} format from the default config file(s) ?'.format(file_format)
    else:
        message = 'Clear current config and reload config in {} from the file(s) {} ?'.format(file_format, filename)

    if not yes:
        click.confirm(message, abort=True)

    argv_str = ' '.join(['config', *sys.argv[1:]])
    log.log_notice(f"'reload' executing with command: {argv_str}")

    num_asic = multi_asic.get_num_asics()
    cfg_files = []

    num_cfg_file = 1
    # single config_yang file for the multi asic device
    if multi_asic.is_multi_asic() and file_format == 'config_db':
        num_cfg_file += num_asic

    multiasic_single_file_mode = False
    # If the user give the filename[s], extract the file names.
    if filename is not None:
        # strip whitespaces and filter out empty strings
        cfg_files = [s.strip() for s in filename.split(',') if s.strip()]

        if len(cfg_files) == 1 and multi_asic.is_multi_asic():
            multiasic_validate_single_file(cfg_files[0])
            multiasic_single_file_mode = True
        elif len(cfg_files) != num_cfg_file:
            click.echo("Input {} config file(s) separated by comma for multiple files ".format(num_cfg_file))
            return

    if filename is None and file_format == 'config_db':
        if not force:
            cfg_files_to_validate = [DEFAULT_CONFIG_DB_FILE]
            if multi_asic.is_multi_asic():
                default_cfg_file_root, default_cfg_file_ext = os.path.splitext(
                    DEFAULT_CONFIG_DB_FILE
                )
                cfg_files_to_validate.extend([
                    "{}{}{}".format(
                        default_cfg_file_root,
                        inst,
                        default_cfg_file_ext,
                    )
                    for inst in range(num_asic)
                ])

            for cfg_file in cfg_files_to_validate:
                if not os.path.exists(cfg_file):
                    click.echo(
                        "The config file {} doesn't exist".format(cfg_file)
                    )
                    raise click.Abort()
                if not os.access(cfg_file, os.R_OK):
                    click.echo(
                        "The config file {} is not readable".format(cfg_file)
                    )
                    raise click.Abort()
                try:
                    if not config_file_yang_validation(cfg_file):
                        click.secho(
                            "Invalid config file:'{}'!".format(cfg_file),
                            fg='magenta'
                        )
                        raise click.Abort()
                except click.Abort:
                    raise
                except Exception as e:
                    click.echo(
                        "Failed to read config file {}: {}".format(
                            cfg_file, str(e)
                        )
                    )
                    raise click.Abort()
    elif filename is not None and filename != "/dev/stdin":
        if multi_asic.is_multi_asic():
            for cfg_file in cfg_files:
                if cfg_file is not None:
                    config_file_yang_validation(cfg_file)
        else:
            config_file_yang_validation(filename)

    #Stop services before config push
    if not no_service_restart:
        try:
            _db = swsscommon.DBConnector('STATE_DB', 0)
            boot_type = None
            # fast-reboot sets both FAST_RESTART_ENABLE_TABLE and WARM_RESTART_ENABLE_TABLE;
            # check fast first so the label is correct when both flags are set.
            if swsscommon.RestartWaiter.isFastBootInProgress(_db):
                boot_type = 'fast-reboot'
            elif swsscommon.RestartWaiter.isWarmBootInProgress(_db):
                boot_type = 'warm-boot'
            if boot_type:
                click.echo(f"A {boot_type} is still in progress. Please wait for finalization to complete.")
                sys.exit(CONFIG_RELOAD_NOT_READY)
        except SystemExit:
            raise
        except Exception:
            pass

    if generation_transaction is not None and no_service_restart:
        raise click.UsageError(
            "--no_service_restart is unsafe for generation transactions "
            "because Redis writers must be quiesced"
        )

    service_quiescence = None
    service_recovery = None
    if generation_transaction is not None:
        service_quiescence, service_recovery = \
            _new_generation_service_control(
                pre_restart=update_sonic_environment
            )

    with _generation_transaction_context(
            generation_transaction,
            service_quiescence=service_quiescence,
            service_recovery=service_recovery) as generation_service_recovery:
        if generation_transaction is None and not no_service_restart:
            _mark_all_generation_targets(generation_transaction)
            log.log_notice("'reload' stopping services...")
            _stop_services()
        elif generation_transaction is not None:
            _mark_all_generation_targets(generation_transaction)

        if multiasic_single_file_mode:
            multiasic_write_to_db(
                cfg_files[0],
                load_sysinfo,
                migration_config_source,
                init_config_file,
                generation_transaction
            )
        else:
            # In Single ASIC platforms we have single DB service. In multi-ASIC platforms we have a global DB
            # service running in the host + DB services running in each ASIC namespace created per ASIC.
            # In the below logic, we get all namespaces in this platform and add an empty namespace ''
            # denoting the current namespace which we are in ( the linux host )
            for inst in range(-1, num_cfg_file-1):
                # Get the namespace name, for linux host it is DEFAULT_NAMESPACE
                if inst == -1:
                    namespace = DEFAULT_NAMESPACE
                else:
                    namespace = "{}{}".format(NAMESPACE_PREFIX, inst)

                # Get the file from user input, else take the default file /etc/sonic/config_db{NS_id}.json
                if cfg_files:
                    file = cfg_files[inst+1]
                    # Save to tmpfile in case of stdin input which can only be read once
                    if file == "/dev/stdin":
                        file_input = read_json_file(file)
                        (_, tmpfname) = tempfile.mkstemp(dir="/tmp", suffix="_configReloadStdin")
                        write_json_file(file_input, tmpfname)
                        file = tmpfname
                else:
                    if file_format == 'config_db':
                        if namespace is DEFAULT_NAMESPACE:
                            file = DEFAULT_CONFIG_DB_FILE
                        else:
                            file = "/etc/sonic/config_db{}.json".format(inst)
                    else:
                        file = DEFAULT_CONFIG_YANG_FILE

                # Check the file exists before proceeding.
                if not os.path.exists(file):
                    click.echo("The config file {} doesn't exist".format(file))
                    continue

                if file_format == 'config_db':
                    file_input = read_json_file(file)
                    if not load_sysinfo:
                        load_sysinfo = load_sysinfo_if_missing(file_input)

                if load_sysinfo:
                    try:
                        command = [SONIC_CFGGEN_PATH, "-j", file, '-v', "DEVICE_METADATA.localhost.hwsku"]
                        proc = subprocess.Popen(command, text=True, stdout=subprocess.PIPE)
                        output, err = proc.communicate()

                    except FileNotFoundError as e:
                        click.echo("{}".format(str(e)), err=True)
                        raise click.Abort()
                    except Exception as e:
                        click.echo("{}\n{}".format(type(e), str(e)), err=True)
                        raise click.Abort()

                    if not output:
                        click.secho("Could not get the HWSKU from config file,  Exiting!!!", fg='magenta')
                        sys.exit(1)

                    cfg_hwsku = output.strip()

                _mark_generation_scope_for_mutation(
                    generation_transaction, namespace
                )
                client, config_db = flush_configdb(namespace)
                delete_transceiver_tables()
                delete_bgp_peer_table()

                if load_sysinfo:
                    if namespace is DEFAULT_NAMESPACE:
                        command = [
                            str(SONIC_CFGGEN_PATH), '-H', '-k', str(cfg_hwsku), '--write-to-db']
                    else:
                        command = [
                            str(SONIC_CFGGEN_PATH), '-H', '-k', str(cfg_hwsku), '-n', str(namespace), '--write-to-db']
                    clicommon.run_command(command, display_cmd=True)

                # For the database service running in linux host we use the file user gives as input
                # or by default DEFAULT_CONFIG_DB_FILE. In the case of database service running in namespace,
                # the default config_db<namespaceID>.json format is used.

                config_gen_opts = []

                if os.path.isfile(init_config_file):
                    config_gen_opts += ['-j', str(init_config_file)]

                if file_format == 'config_db':
                    config_gen_opts += ['-j', str(file)]
                else:
                    config_gen_opts += ['-Y', str(file)]

                if namespace is not DEFAULT_NAMESPACE:
                    config_gen_opts += ['-n', str(namespace)]

                command = [SONIC_CFGGEN_PATH] + config_gen_opts + ['--write-to-db']

                clicommon.run_command(command, display_cmd=True)
                client.set(config_db.INIT_INDICATOR, 1)

                if os.path.exists(file) and file.endswith("_configReloadStdin"):
                    # Remove tmpfile
                    try:
                        os.remove(file)
                    except OSError as e:
                        click.echo("An error occurred while removing the temporary file: {}".format(str(e)), err=True)

                # Migrate DB contents to latest version
                migration_config_source_file = (
                    file if migration_config_source == DB_MIGRATION_SOURCE_GOLDEN else None
                )
                migrate_db_to_lastest(
                    namespace,
                    migration_config_source,
                    migration_config_source_file,
                    init_config_file
                )

        # Non-transactional reloads retain the legacy environment update
        # ordering. Generation transactions update it immediately before
        # every service restart, including rollback recovery.
        if generation_transaction is None:
            update_sonic_environment()

        if persist_generation:
            _persist_generation_config_files(generation_transaction)

        # We first run "systemctl reset-failed" to remove the "failed"
        # status from all services before we attempt to restart them
        if generation_transaction is not None:
            generation_service_recovery()
        elif not no_service_restart:
            _reset_failed_services()
            log.log_notice("'reload' restarting services...")
            _restart_services()


def _read_config_dict(filename, description, display_filename=None):
    display_filename = display_filename or filename
    if not os.path.isfile(filename):
        click.secho(
            "Cannot find {} '{}'!".format(description, display_filename),
            fg='magenta'
        )
        raise click.Abort()

    try:
        with open(filename) as config_file:
            config_data = load_json_with_duplicate_check(config_file)
    except Exception as e:
        click.secho(
            "Failed to read {} '{}': {}".format(
                description, display_filename, str(e)
            ),
            fg='magenta'
        )
        raise click.Abort()

    if not isinstance(config_data, dict):
        click.secho(
            "{} '{}' must contain a JSON object.".format(
                description.capitalize(), display_filename
            ),
            fg='magenta'
        )
        raise click.Abort()

    return config_data


def _find_missing_config_paths(required_config, candidate_config, path=''):
    missing_paths = []
    if not isinstance(required_config, dict):
        return missing_paths

    if not isinstance(candidate_config, dict):
        return [path or '<root>']

    for key, value in required_config.items():
        child_path = '{}.{}'.format(path, key) if path else key
        if key not in candidate_config:
            missing_paths.append(child_path)
        elif isinstance(value, dict):
            missing_paths.extend(_find_missing_config_paths(value, candidate_config[key], child_path))

    return missing_paths


def _read_hardware_config(hwsku, namespace=DEFAULT_NAMESPACE):
    command = [SONIC_CFGGEN_PATH, '-H', '-k', hwsku]
    if namespace != DEFAULT_NAMESPACE:
        command.extend(['-n', namespace])
    command.append('--print-data')
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )
    except (OSError, subprocess.CalledProcessError) as e:
        stderr = getattr(e, 'stderr', '') or ''
        click.secho(
            "Failed to generate HWSKU configuration for '{}': {}".format(
                hwsku, stderr.strip() or str(e)
            ),
            fg='magenta'
        )
        raise click.Abort()

    try:
        hardware_config = json.loads(result.stdout)
    except (TypeError, ValueError) as e:
        click.secho(
            "Failed to parse HWSKU configuration for '{}': {}".format(hwsku, str(e)),
            fg='magenta'
        )
        raise click.Abort()

    if not isinstance(hardware_config, dict):
        click.secho(
            "HWSKU configuration for '{}' must contain a JSON object.".format(hwsku),
            fg='magenta'
        )
        raise click.Abort()

    return hardware_config


def _read_trusted_golden_native_device_metadata():
    config_db = ConfigDBConnector(use_unix_socket_path=True)
    config_db.connect()
    metadata = config_db.get_entry('DEVICE_METADATA', 'localhost')
    if metadata is None:
        return {}
    if not isinstance(metadata, dict):
        raise ValueError("trusted DEVICE_METADATA.localhost must be an object")
    return metadata


def _golden_native_chassis_scope_present(platform):
    return (
        os.path.isfile(CHASSIS_DB_CONFIG_FILE) or
        os.path.isfile(os.path.join(SONIC_DEVICE_PATH, platform, 'chassisdb.conf'))
    )


def _normalize_golden_native_switch_type(switch_type):
    if switch_type is None:
        return 'npu'
    if not isinstance(switch_type, str):
        raise ValueError("switch_type must be a string")
    return switch_type.strip().lower() or 'npu'


def _resolve_golden_native_profile(
        switch_type, is_supervisor, is_chassis, is_dpu, is_smartswitch,
        has_chassis_scope):
    chassis_scope = is_chassis or has_chassis_scope

    if is_dpu:
        if switch_type != 'dpu':
            raise ValueError(
                "DPU role requires trusted switch_type 'dpu', not '{}'".format(
                    switch_type
                )
            )
        if is_supervisor or chassis_scope:
            raise ValueError("DPU role conflicts with chassis role signals")
        return 'dpu'

    if is_smartswitch:
        if switch_type != 'npu':
            raise ValueError(
                "SmartSwitch host requires trusted switch_type 'npu', not '{}'".format(
                    switch_type
                )
            )
        if is_supervisor or chassis_scope:
            raise ValueError(
                "SmartSwitch host role conflicts with chassis role signals"
            )
        return 'smartswitch_host'

    if is_supervisor:
        if not chassis_scope:
            raise ValueError(
                "supervisor role requires trusted chassis scope"
            )
        if switch_type not in ('npu', 'fabric'):
            raise ValueError(
                "supervisor role conflicts with trusted switch_type '{}'".format(
                    switch_type
                )
            )
        return 'supervisor'

    if switch_type == 'fabric':
        if not chassis_scope:
            raise ValueError(
                "fabric switch_type requires trusted chassis scope"
            )
        return 'fabric_card'

    if switch_type == 'voq':
        if not chassis_scope:
            raise ValueError(
                "voq switch_type requires trusted chassis scope"
            )
        return 'voq_linecard'

    if switch_type == 'chassis-packet':
        if not chassis_scope:
            raise ValueError(
                "chassis-packet switch_type requires trusted chassis scope"
            )
        return 'packet_linecard'

    if switch_type != 'npu':
        raise ValueError(
            "unsupported trusted switch_type '{}'".format(switch_type)
        )

    if chassis_scope:
        raise ValueError(
            "chassis scope with switch_type 'npu' is ambiguous without a "
            "supervisor role signal"
        )

    return 'standalone_npu'


def _validate_golden_native_platform_support():
    trusted_identity = _read_trusted_golden_native_identity()

    try:
        platform = trusted_identity['platform']
        hwsku = trusted_identity.get('hwsku')
        num_asics = int(device_info.get_num_npus())
        device_multi_npu = bool(device_info.is_multi_npu())
        multi_asic_runtime = bool(multi_asic.is_multi_asic())
        namespaces = list(multi_asic.get_namespace_list())
        is_supervisor = bool(device_info.is_supervisor())
        is_chassis = bool(device_info.is_chassis())
        is_dpu = bool(device_info.is_dpu())
        is_smartswitch = bool(device_info.is_smartswitch())
        has_chassis_scope = _golden_native_chassis_scope_present(platform)
        trusted_metadata = _read_trusted_golden_native_device_metadata()
        trusted_device_type = trusted_metadata.get('type')
        if (
                not isinstance(trusted_device_type, str) or
                not trusted_device_type.strip()):
            raise ValueError(
                "trusted DEVICE_METADATA.localhost.type must be a "
                "non-empty string"
            )
        normalized_switch_type = _normalize_golden_native_switch_type(
            trusted_metadata.get('switch_type')
        )
        profile = _resolve_golden_native_profile(
            normalized_switch_type,
            is_supervisor,
            is_chassis,
            is_dpu,
            is_smartswitch,
            has_chassis_scope
        )
    except Exception as e:
        click.secho(
            "Failed to determine whether golden-native configuration is supported: {}".format(e),
            fg='red'
        )
        raise click.Abort()

    if profile != 'standalone_npu':
        click.secho(
            "Golden-native configuration supports only standalone or "
            "single-host namespace NPU systems; trusted profile '{}' is "
            "unsupported.".format(profile),
            fg='red'
        )
        raise click.Abort()

    if not isinstance(platform, str) or not platform.strip():
        click.secho("Golden-native configuration requires a trusted local platform.", fg='red')
        raise click.Abort()
    if not isinstance(hwsku, str) or not hwsku.strip():
        click.secho("Golden-native configuration requires a trusted local HWSKU.", fg='red')
        raise click.Abort()
    if num_asics < 1:
        click.secho(
            "Golden-native configuration requires a positive trusted ASIC count.",
            fg='red'
        )
        raise click.Abort()

    expected_multi_asic = num_asics > 1
    if device_multi_npu != expected_multi_asic or multi_asic_runtime != expected_multi_asic:
        click.secho(
            "Golden-native configuration rejected inconsistent trusted ASIC-count metadata.",
            fg='red'
        )
        raise click.Abort()

    if num_asics == 1:
        if namespaces != [DEFAULT_NAMESPACE]:
            click.secho(
                "Golden-native configuration rejected unexpected single-ASIC namespaces: {}.".format(
                    namespaces
                ),
                fg='red'
            )
            raise click.Abort()
        validated_namespaces = []
    else:
        valid_namespaces = (
            len(namespaces) == num_asics and
            len(namespaces) == len(set(namespaces)) and
            not any(
                not isinstance(namespace, str) or
                re.fullmatch(r'asic[0-9]+', namespace) is None
                for namespace in namespaces
            )
        )
        sorted_namespaces = sorted(
            namespaces,
            key=lambda namespace: int(namespace[len(NAMESPACE_PREFIX):])
        ) if valid_namespaces else []
        expected_namespaces = [
            "{}{}".format(NAMESPACE_PREFIX, index)
            for index in range(num_asics)
        ]
        if (
                not valid_namespaces or
                namespaces != sorted_namespaces or
                namespaces != expected_namespaces):
            click.secho(
                "Golden-native configuration requires zero-based contiguous "
                "namespaces {} for {} ASICs; discovered {}.".format(
                    expected_namespaces, num_asics, namespaces
                ),
                fg='red'
            )
            raise click.Abort()
        validated_namespaces = namespaces

    return GoldenNativeSupport(
        profile=profile,
        platform=platform,
        hwsku=hwsku,
        hostname=trusted_identity['hostname'],
        mac=trusted_identity['mac'],
        trusted_device_type=trusted_device_type,
        num_asics=num_asics,
        namespaces=tuple(validated_namespaces),
        switch_type=normalized_switch_type,
        is_supervisor=is_supervisor,
        is_chassis=is_chassis,
        is_dpu=is_dpu,
        is_smartswitch=is_smartswitch,
        has_chassis_scope=has_chassis_scope
    )


@contextmanager
def _snapshot_golden_native_file(filename, description, prefix):
    source_fd = None
    snapshot_fd = None
    snapshot_name = None
    try:
        source_fd = os.open(
            filename,
            os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
        )
        if not stat.S_ISREG(os.fstat(source_fd).st_mode):
            raise ValueError("source is not a regular file")

        snapshot_fd, snapshot_name = tempfile.mkstemp(
            dir='/tmp',
            prefix=prefix,
            suffix='.json'
        )
        os.fchmod(snapshot_fd, 0o600)

        with os.fdopen(source_fd, 'rb') as source:
            source_fd = None
            with os.fdopen(snapshot_fd, 'wb') as snapshot:
                snapshot_fd = None
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    snapshot.write(chunk)
                snapshot.flush()
                os.fsync(snapshot.fileno())
    except Exception as e:
        if source_fd is not None:
            os.close(source_fd)
        if snapshot_fd is not None:
            os.close(snapshot_fd)
        if snapshot_name is not None:
            try:
                os.remove(snapshot_name)
            except OSError:
                pass
        click.secho(
            "Failed to snapshot {} '{}': {}".format(description, filename, str(e)),
            fg='magenta'
        )
        raise click.Abort()

    try:
        yield snapshot_name
    finally:
        try:
            os.remove(snapshot_name)
        except OSError:
            pass


@contextmanager
def _snapshot_golden_native_config(filename):
    with _snapshot_golden_native_file(
            filename, "golden config", "golden_config.") as snapshot_name:
        yield snapshot_name


@contextmanager
def _snapshot_golden_native_init_config(filename):
    with _snapshot_golden_native_file(
            filename, "init config", "init_cfg.") as snapshot_name:
        yield snapshot_name


def _read_trusted_golden_native_identity():
    try:
        trusted_hostname = device_info.get_hostname() or socket.gethostname()
        identity = {
            'platform': device_info.get_platform(config_db=None),
            'hwsku': device_info.get_hwsku(),
            'hostname': trusted_hostname,
            'mac': device_info.get_system_mac(hostname=trusted_hostname)
        }
    except Exception as e:
        click.secho(
            "Failed to read trusted local device identity: {}".format(str(e)),
            fg='magenta'
        )
        raise click.Abort()

    missing_identity = [
        field for field in ('platform', 'hostname', 'mac')
        if not identity.get(field)
    ]
    if missing_identity:
        click.secho(
            "Unable to determine trusted local device identity fields: {}".format(
                ', '.join(missing_identity)
            ),
            fg='magenta'
        )
        raise click.Abort()

    return identity


def _normalize_golden_native_identity(field, value):
    normalized = str(value).strip()
    if field == 'mac':
        return normalized.replace('-', ':').lower()
    return normalized


def _golden_native_metadata_value_is_missing(metadata, field):
    if field not in metadata or metadata[field] is None:
        return True
    return isinstance(metadata[field], str) and not metadata[field].strip()


def _golden_native_scope_is_asic_bearing(support, namespace):
    if namespace != DEFAULT_NAMESPACE:
        return True
    if support.num_asics != 1:
        return False
    return not (
        support.profile == 'supervisor' and
        support.switch_type == 'npu'
    )


def _get_golden_native_scope_configs(
        golden_config, display_filename, support):
    is_multi_asic = support.num_asics > 1
    if is_multi_asic:
        try:
            return _validate_multiasic_scope_configs(
                golden_config,
                support.namespaces
            )
        except ValueError as e:
            click.secho(
                "Invalid multi-ASIC golden config '{}': {}".format(
                    display_filename, str(e)
                ),
                fg='magenta'
            )
            raise click.Abort()

    return [(DEFAULT_NAMESPACE, golden_config)]


def _normalize_golden_native_candidate_switch_type(
        metadata, scope_name, support, asic_bearing):
    switch_type_present = 'switch_type' in metadata
    switch_type = metadata.get('switch_type')
    if switch_type_present and not isinstance(switch_type, str):
        click.secho(
            "Golden config scope '{}' switch_type must be a string.".format(
                scope_name
            ),
            fg='magenta'
        )
        raise click.Abort()
    try:
        normalized_switch_type = _normalize_golden_native_switch_type(
            switch_type
        )
    except ValueError as e:
        click.secho(
            "Golden config scope '{}' {}.".format(scope_name, str(e)),
            fg='magenta'
        )
        raise click.Abort()

    has_explicit_switch_type = (
        switch_type_present and bool(switch_type.strip())
    )
    if not has_explicit_switch_type:
        metadata.pop('switch_type', None)
    else:
        metadata['switch_type'] = normalized_switch_type

    if (
            (asic_bearing or has_explicit_switch_type) and
            normalized_switch_type != support.switch_type):
        click.secho(
            "Golden config scope '{}' switch_type '{}' does not match trusted "
            "profile '{}' switch_type '{}'.".format(
                scope_name,
                normalized_switch_type,
                support.profile,
                support.switch_type
            ),
            fg='magenta'
        )
        raise click.Abort()


def _normalize_golden_native_candidate_asic_name(
        metadata, scope_name, namespace):
    if namespace == DEFAULT_NAMESPACE or 'asic_name' not in metadata:
        return

    asic_name = metadata['asic_name']
    if not isinstance(asic_name, str):
        click.secho(
            "Golden config scope '{}' asic_name must be a string when "
            "present.".format(scope_name),
            fg='magenta'
        )
        raise click.Abort()

    metadata['asic_name'] = asic_name.strip().lower()


def _get_golden_native_scope_metadata(scope_config, scope_name):
    device_metadata = scope_config.get('DEVICE_METADATA')
    if device_metadata is None:
        return {}
    if not isinstance(device_metadata, dict):
        click.secho(
            "Golden config scope '{}' table DEVICE_METADATA must contain a "
            "JSON object.".format(scope_name),
            fg='magenta'
        )
        raise click.Abort()

    metadata = device_metadata.get('localhost')
    if metadata is None:
        return {}
    if not isinstance(metadata, dict):
        click.secho(
            "Golden config scope '{}' DEVICE_METADATA.localhost must contain "
            "a JSON object.".format(scope_name),
            fg='magenta'
        )
        raise click.Abort()
    return metadata


def _validate_golden_native_candidate_device_type(
        metadata, scope_name, support):
    if _golden_native_metadata_value_is_missing(metadata, 'type'):
        click.secho(
            "Golden config is missing required metadata: "
            "{}.DEVICE_METADATA.localhost.type".format(scope_name),
            fg='magenta'
        )
        raise click.Abort()

    candidate_device_type = metadata['type']
    if candidate_device_type != support.trusted_device_type:
        click.secho(
            "Golden config scope '{}' device type {!r} does not match "
            "trusted local device type {!r}.".format(
                scope_name,
                candidate_device_type,
                support.trusted_device_type
            ),
            fg='magenta'
        )
        raise click.Abort()


@contextmanager
def _normalized_golden_native_config_snapshot(
        filename, display_filename, support):
    snapshot_fd = None
    snapshot_name = None
    try:
        golden_config = _read_config_dict(
            filename, "golden config", display_filename
        )
        scope_configs = _get_golden_native_scope_configs(
            golden_config, display_filename, support
        )
        for namespace, scope_config in scope_configs:
            scope_name = (
                HOST_NAMESPACE
                if namespace == DEFAULT_NAMESPACE
                else namespace
            )
            metadata = _get_golden_native_scope_metadata(
                scope_config, scope_name
            )
            if namespace == DEFAULT_NAMESPACE:
                _validate_golden_native_candidate_device_type(
                    metadata, scope_name, support
                )
            if metadata:
                _normalize_golden_native_candidate_switch_type(
                    metadata,
                    scope_name,
                    support,
                    _golden_native_scope_is_asic_bearing(
                        support, namespace
                    )
                )
                _normalize_golden_native_candidate_asic_name(
                    metadata, scope_name, namespace
                )

        snapshot_fd, snapshot_name = tempfile.mkstemp(
            dir='/tmp',
            prefix='golden_config.normalized.',
            suffix='.json'
        )
        os.fchmod(snapshot_fd, 0o600)
        with os.fdopen(snapshot_fd, 'w') as snapshot:
            snapshot_fd = None
            json.dump(golden_config, snapshot)
            snapshot.flush()
            os.fsync(snapshot.fileno())

    except click.Abort:
        if snapshot_fd is not None:
            os.close(snapshot_fd)
        if snapshot_name is not None:
            try:
                os.remove(snapshot_name)
            except OSError:
                pass
        raise
    except Exception as e:
        if snapshot_fd is not None:
            os.close(snapshot_fd)
        if snapshot_name is not None:
            try:
                os.remove(snapshot_name)
            except OSError:
                pass
        click.secho(
            "Failed to prepare normalized golden config '{}': {}".format(
                display_filename, str(e)
            ),
            fg='magenta'
        )
        raise click.Abort()

    try:
        yield snapshot_name
    finally:
        try:
            os.remove(snapshot_name)
        except OSError:
            pass


def _validate_golden_native_config(
        filename, display_filename=None, init_config_filename=INIT_CFG_FILE,
        init_display_filename=None, support=None):
    if support is None:
        click.secho(
            "Golden-native validation requires resolved trusted platform "
            "support.",
            fg='magenta'
        )
        raise click.Abort()

    display_filename = display_filename or filename
    init_config = _read_config_dict(
        init_config_filename,
        "init config",
        init_display_filename or init_config_filename
    )
    golden_config = _read_config_dict(
        filename, "golden config", display_filename
    )

    scope_configs = _get_golden_native_scope_configs(
        golden_config, display_filename, support
    )

    if not _config_scopes_yang_validation(
            filename, [scope_config for _, scope_config in scope_configs]):
        click.secho(
            "Invalid golden config file '{}'!".format(display_filename),
            fg='magenta'
        )
        raise click.Abort()

    for namespace, scope_config in scope_configs:
        scope_name = HOST_NAMESPACE if namespace == DEFAULT_NAMESPACE else namespace
        table_hard_dependency_check(scope_config)

        metadata = _get_golden_native_scope_metadata(
            scope_config, scope_name
        )
        asic_bearing = _golden_native_scope_is_asic_bearing(
            support, namespace
        )
        required_metadata = ['type']
        if namespace == DEFAULT_NAMESPACE:
            required_metadata.extend([
                'platform',
                'mac',
                'hostname',
                'hwsku'
            ])
        else:
            required_metadata.append('asic_name')
            if asic_bearing:
                required_metadata.append('hwsku')
        missing_metadata = [
            '{}.DEVICE_METADATA.localhost.{}'.format(scope_name, field)
            for field in required_metadata
            if _golden_native_metadata_value_is_missing(metadata, field)
        ]
        if missing_metadata:
            click.secho(
                "Golden config is missing required metadata: {}".format(
                    ', '.join(missing_metadata)
                ),
                fg='magenta'
            )
            raise click.Abort()

        identity_mismatches = []
        expected_identity = {}
        if namespace == DEFAULT_NAMESPACE:
            expected_identity = {
                'platform': support.platform,
                'hostname': support.hostname,
                'mac': support.mac,
                'hwsku': support.hwsku
            }
        for field, trusted_value in expected_identity.items():
            if (_normalize_golden_native_identity(field, metadata[field])
                    != _normalize_golden_native_identity(field, trusted_value)):
                identity_mismatches.append(
                    '{}.DEVICE_METADATA.localhost.{} expected {!r}, got {!r}'.format(
                        scope_name, field, trusted_value, metadata[field]
                    )
                )
        if identity_mismatches:
            click.secho(
                "Golden config does not match trusted local device identity: {}".format(
                    '; '.join(identity_mismatches)
                ),
                fg='magenta'
            )
            raise click.Abort()

        if namespace != DEFAULT_NAMESPACE:
            if metadata.get('asic_name') != namespace:
                click.secho(
                    "Golden config scope '{}' must set "
                    "DEVICE_METADATA.localhost.asic_name to '{}'.".format(
                        scope_name, namespace
                    ),
                    fg='magenta'
                )
                raise click.Abort()

        if support.profile == 'dpu':
            if (
                    metadata.get('type') != 'SmartSwitchDPU' or
                    metadata.get('subtype') != 'SmartSwitch'):
                click.secho(
                    "Golden config scope '{}' DPU metadata must set type to "
                    "'SmartSwitchDPU' and subtype to 'SmartSwitch'.".format(
                        scope_name
                    ),
                    fg='magenta'
                )
                raise click.Abort()
        elif support.profile == 'smartswitch_host':
            if (
                    metadata.get('type') == 'SmartSwitchDPU' or
                    metadata.get('subtype') != 'SmartSwitch'):
                click.secho(
                    "Golden config scope '{}' SmartSwitch host metadata must "
                    "set subtype to 'SmartSwitch' and must not set type to "
                    "'SmartSwitchDPU'.".format(scope_name),
                    fg='magenta'
                )
                raise click.Abort()
        elif (
                metadata.get('type') == 'SmartSwitchDPU' or
                metadata.get('subtype') == 'SmartSwitch'):
            click.secho(
                "Golden config scope '{}' DPU metadata does not match trusted "
                "profile '{}'.".format(scope_name, support.profile),
                fg='magenta'
            )
            raise click.Abort()

        required_tables = []
        if support.profile == 'voq_linecard' and asic_bearing:
            required_tables = ['PORT', 'SYSTEM_PORT']
        elif (
                support.profile == 'smartswitch_host' and
                namespace == DEFAULT_NAMESPACE):
            required_tables = ['DPUS', 'CHASSIS_MODULE', 'DPU']
        elif support.profile == 'supervisor':
            required_tables = ['PORT']
        elif support.profile == 'dpu' and asic_bearing:
            required_tables = ['PORT']
        for table_name in required_tables:
            if (
                    not isinstance(scope_config.get(table_name), dict) or
                    not scope_config[table_name]):
                click.secho(
                    "Golden config scope '{}' profile '{}' requires non-empty "
                    "table '{}'.".format(
                        scope_name, support.profile, table_name
                    ),
                    fg='magenta'
                )
                raise click.Abort()

        if asic_bearing:
            hardware_config = _read_hardware_config(
                metadata['hwsku'], namespace
            )
            missing_hardware_paths = _find_missing_config_paths(
                hardware_config, scope_config
            )
            if missing_hardware_paths:
                displayed_paths = missing_hardware_paths[:10]
                if len(missing_hardware_paths) > len(displayed_paths):
                    displayed_paths.append(
                        '... and {} more'.format(
                            len(missing_hardware_paths) - len(displayed_paths)
                        )
                    )
                click.secho(
                    "Golden config scope '{}' does not completely cover HWSKU "
                    "config: {}".format(
                        scope_name, ', '.join(displayed_paths)
                    ),
                    fg='magenta'
                )
                raise click.Abort()

        missing_init_paths = _find_missing_config_paths(
            init_config, scope_config
        )
        if missing_init_paths:
            displayed_paths = missing_init_paths[:10]
            if len(missing_init_paths) > len(displayed_paths):
                displayed_paths.append(
                    '... and {} more'.format(
                        len(missing_init_paths) - len(displayed_paths)
                    )
                )
            click.secho(
                "Golden config scope '{}' does not completely cover init "
                "config: {}".format(
                    scope_name, ', '.join(displayed_paths)
                ),
                fg='magenta'
            )
            raise click.Abort()

    return scope_configs


def _invoke_golden_native_reload(
        ctx, filename, no_service_restart, force,
        init_config_filename=INIT_CFG_FILE,
        generation_transaction=None,
        persist_generation=False):
    return ctx.invoke(
        config.commands['reload'],
        filename=filename,
        yes=True,
        load_sysinfo=False,
        no_service_restart=no_service_restart,
        force=force,
        file_format='config_db',
        bypass_lock=True,
        migration_config_source=DB_MIGRATION_SOURCE_GOLDEN,
        init_config_file=init_config_filename,
        generation_transaction=generation_transaction,
        persist_generation=persist_generation
    )


@config.command("recover_golden_native_transactions", hidden=True)
@click.option(
    "--boot",
    "boot_mode",
    is_flag=True,
    help="Restore interrupted state without starting normal services",
)
@_translate_golden_native_cleanup_error
@try_lock(SYSTEM_RELOAD_LOCK, timeout=0)
def recover_golden_native_transactions(boot_mode):
    """Recover interrupted golden-native generation transactions."""
    service_quiescence = None
    service_recovery = None
    if not boot_mode:
        service_quiescence, service_recovery = \
            _new_generation_service_control()

    try:
        cleanup_warnings = \
            GenerationTransaction.recover_stale_transactions(
                service_quiescence=service_quiescence,
                service_recovery=service_recovery,
            )
    except GenerationRecoveryError as error:
        raise click.ClickException(
            "Golden-native transaction recovery failed: {}".format(error)
        ) from error

    if cleanup_warnings:
        raise GenerationCleanupError("; ".join(cleanup_warnings))

    click.echo("Golden-native transaction recovery succeeded.")


@config.command("load_golden_config")
@click.option('-y', '--yes', is_flag=True, help='Confirm golden-native configuration reload')
@click.option('-n', '--no_service_restart', default=False, is_flag=True,
              help='Accepted only with --check-only; mutations restart services')
@click.option('-f', '--force', default=False, is_flag=True,
              help='Force config reload without system checks')
@click.option('--check-only', default=False, is_flag=True,
              help='Validate the complete golden config without changing CONFIG_DB')
@click.option('--migrate-only', default=False, is_flag=True,
              help='Validate, migrate, and transactionally persist CONFIG_DB')
@click.option('--persist', default=False, is_flag=True,
              help='Transactionally persist every CONFIG_DB file before commit')
@click.option(
    '--preload-namespace-config',
    'preload_namespace_configs',
    nargs=2,
    multiple=True,
    hidden=True
)
@click.option('-b', '--bypass-lock', default=False, is_flag=True,
              help='Do golden-native validation/reload without acquiring lock')
@click.argument('filename', required=False, default=DEFAULT_GOLDEN_CONFIG_DB_FILE)
@_translate_golden_native_cleanup_error
@click.pass_context
@try_lock(SYSTEM_RELOAD_LOCK, timeout=0)
def load_golden_config(ctx, filename, yes, no_service_restart, force,
                       check_only, migrate_only, persist,
                       preload_namespace_configs, bypass_lock):
    """Validate and reload a complete golden CONFIG_DB without minigraph."""
    argv_str = ' '.join(['config', *sys.argv[1:]])
    log.log_notice(f"'load_golden_config' executing with command: {argv_str}")

    if check_only and migrate_only:
        raise click.UsageError(
            "--check-only and --migrate-only cannot be used together"
        )
    if check_only and persist:
        raise click.UsageError(
            "--check-only and --persist cannot be used together"
        )
    if preload_namespace_configs and not migrate_only:
        raise click.UsageError(
            "--preload-namespace-config requires --migrate-only"
        )
    if no_service_restart and not check_only:
        raise click.UsageError(
            "--no_service_restart is unsafe for golden-native mutations "
            "because Redis writers must be quiesced"
        )

    support = _validate_golden_native_platform_support()
    validated_preloads = _validate_golden_native_namespace_preloads(
        preload_namespace_configs, support
    )

    with _snapshot_golden_native_config(filename) as snapshot_name, \
            _snapshot_golden_native_init_config(INIT_CFG_FILE) as init_snapshot_name, \
            _normalized_golden_native_config_snapshot(
                snapshot_name, filename, support
            ) as normalized_snapshot_name, \
            _snapshot_golden_native_namespace_preloads(
                validated_preloads
            ) as preload_snapshots:
        scope_configs = _validate_golden_native_config(
            normalized_snapshot_name,
            filename,
            init_snapshot_name,
            INIT_CFG_FILE,
            support
        )

        if check_only:
            click.echo("Golden config validation succeeded.")
            return

        if not yes:
            if migrate_only:
                click.confirm(
                    "Migrate CONFIG_DB from complete golden config {} ?".format(filename),
                    abort=True
                )
            else:
                click.confirm(
                    "Clear current config and reload complete golden config from {} ?".format(filename),
                    abort=True
                )

        generation_transaction = \
            _new_golden_native_generation_transaction(support)

        if migrate_only:
            migration_result = None
            service_quiescence, service_recovery = \
                _new_generation_service_control(
                    pre_restart=update_sonic_environment
                )
            with _generation_transaction_context(
                    generation_transaction,
                    service_quiescence=service_quiescence,
                    service_recovery=service_recovery) as \
                    generation_service_recovery:
                _preload_golden_native_namespaces(
                    preload_snapshots,
                    init_snapshot_name,
                    generation_transaction
                )
                for namespace, _ in scope_configs:
                    _mark_generation_scope_for_mutation(
                        generation_transaction, namespace
                    )
                    migration_result = migrate_db_to_lastest(
                        namespace,
                        DB_MIGRATION_SOURCE_GOLDEN,
                        normalized_snapshot_name,
                        init_snapshot_name
                    )
                _set_generation_config_db_initialized(
                    generation_transaction
                )
                _persist_generation_config_files(
                    generation_transaction
                )
                generation_service_recovery()
            return migration_result

        return _invoke_golden_native_reload(
            ctx,
            normalized_snapshot_name,
            no_service_restart,
            force,
            init_snapshot_name,
            generation_transaction,
            persist
        )


@config.command("load_mgmt_config")
@click.option('-y', '--yes', is_flag=True, callback=_abort_if_false,
                expose_value=False, prompt='Reload mgmt config?')
@click.argument('filename', default='/etc/sonic/device_desc.xml', type=click.Path(exists=True))
def load_mgmt_config(filename):
    """Reconfigure hostname and mgmt interface based on device description file."""
    log.log_info("'load_mgmt_config' executing...")
    command = [SONIC_CFGGEN_PATH, '-M', str(filename), '--write-to-db']
    clicommon.run_command(command, display_cmd=True)
    #FIXME: After config DB daemon for hostname and mgmt interface is implemented, we'll no longer need to do manual configuration here
    config_data = parse_device_desc_xml(filename)
    hostname = config_data['DEVICE_METADATA']['localhost']['hostname']
    _change_hostname(hostname)
    for key in list(config_data['MGMT_INTERFACE'].keys()):
        # key: (eth0, ipprefix)
        # value: { gwaddr: ip }
        mgmt_conf = netaddr.IPNetwork(key[1])
        gw_addr = config_data['MGMT_INTERFACE'][key]['gwaddr']
        if mgmt_conf.version == 4:
            command = ['ifconfig', 'eth0', str(mgmt_conf.ip), 'netmask', str(mgmt_conf.netmask)]
            clicommon.run_command(command, display_cmd=True)
        else:
            command = ['ifconfig', 'eth0', 'add', str(mgmt_conf)]
            # Ignore error for IPv6 configuration command due to it not allows config the same IP twice
            clicommon.run_command(command, display_cmd=True, ignore_error=True)
        command = ['ip'] + (["-6"] if mgmt_conf.version == 6 else []) + ['route', 'add', 'default', 'via', str(gw_addr), 'dev', 'eth0', 'table', 'default']
        clicommon.run_command(command, display_cmd=True, ignore_error=True)
        command = ['ip'] + (["-6"] if mgmt_conf.version == 6 else []) + ['rule', 'add', 'from', str(mgmt_conf.ip), 'table', 'default']
        clicommon.run_command(command, display_cmd=True, ignore_error=True)
    if len(config_data['MGMT_INTERFACE'].keys()) > 0:
        filepath = '/var/run/dhclient.eth0.pid'
        if os.path.isfile(filepath):
            out0, rc0 = clicommon.run_command(['cat', filepath], display_cmd=True, return_cmd=True)
            if rc0 != 0:
                sys.exit('Exit: {}. Command: cat {} failed.'.format(rc0, filepath))

            out1, rc1 = clicommon.run_command(['kill', str(out0).strip('\n')], display_cmd=True, return_cmd=True)
            if rc1 != 0:
                sys.exit('Exit: {}. Command: kill {} failed.'.format(rc1, out0))
            clicommon.run_command(['rm', '-f', filepath], display_cmd=True, return_cmd=True)
    click.echo("Please note loaded setting will be lost after system reboot. To preserve setting, run `config save`.")

@config.command("load_minigraph")
@click.option('-y', '--yes', is_flag=True, callback=_abort_if_false,
                expose_value=False, prompt='Reload config from minigraph?')
@click.option('-n', '--no_service_restart', default=False, is_flag=True, help='Do not restart docker services')
@click.option('-t', '--traffic_shift_away', default=False, is_flag=True, help='Keep device in maintenance with TSA')
@click.option('-o', '--override_config', default=False, is_flag=True, help='Enable config override. Proceed with default path.')
@click.option('-p', '--golden_config_path', help='Provide golden config path to override. Use with --override_config')
@click.option('-b', '--bypass-lock', default=False, is_flag=True, help='Do load minigraph without acquiring lock')
@clicommon.pass_db
@try_lock(SYSTEM_RELOAD_LOCK, timeout=0)
def load_minigraph(db, no_service_restart, traffic_shift_away, override_config, golden_config_path, bypass_lock):
    """Deprecated compatibility path: reconfigure based on minigraph."""
    argv_str = ' '.join(['config', *sys.argv[1:]])
    log.log_notice(f"'load_minigraph' executing with command: {argv_str}")
    log.log_warning(
        "'load_minigraph' is deprecated; use 'load_golden_config' for complete golden configuration"
    )

    # check if golden_config exists if override flag is set
    if override_config:
        if golden_config_path is None:
            golden_config_path = DEFAULT_GOLDEN_CONFIG_DB_FILE
        if not os.path.isfile(golden_config_path):
            click.secho("Cannot find '{}'!".format(golden_config_path),
                        fg='magenta')
            raise click.Abort()

        if not config_file_yang_validation(golden_config_path):
            click.secho("Invalid golden config file:'{}'!".format(golden_config_path),
                        fg='magenta')
            raise click.Abort()

        config_to_check = read_json_file(golden_config_path)
        # Dependency check golden config json
        asic_list = [HOST_NAMESPACE]
        if multi_asic.is_multi_asic():
            asic_list.extend(multi_asic.get_namespace_list())
        for scope in asic_list:
            host_config = config_to_check.get(scope) if multi_asic.is_multi_asic() else config_to_check
            if host_config:
                table_hard_dependency_check(host_config)

    # Stop services before config push
    if not no_service_restart:
        log.log_notice("'load_minigraph' stopping services...")
        delete_transceiver_tables()
        delete_bgp_peer_table()
        _stop_services()

    # For Single Asic platform the namespace list has the empty string
    # for mulit Asic platform the empty string to generate the config
    # for host
    namespace_list = [DEFAULT_NAMESPACE]
    num_npus = multi_asic.get_num_asics()
    if num_npus > 1:
        namespace_list += multi_asic.get_namespaces_from_linux()

    for namespace in namespace_list:
        if namespace is DEFAULT_NAMESPACE:
            config_db = ConfigDBConnector()
            cfggen_namespace_option = []
            ns_cmd_prefix = ""
        else:
            config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
            cfggen_namespace_option = ['-n', str(namespace)]
            ns_cmd_prefix = "sudo ip netns exec {} ".format(namespace)
        config_db.connect()
        client = config_db.get_redis_client(config_db.CONFIG_DB)
        client.flushdb()
        if os.path.isfile('/etc/sonic/init_cfg.json'):
            command = [SONIC_CFGGEN_PATH, '-H', '-m', '-j', '/etc/sonic/init_cfg.json'] + cfggen_namespace_option + ['--write-to-db']
        else:
            command = [SONIC_CFGGEN_PATH, '-H', '-m', '--write-to-db'] + cfggen_namespace_option
        clicommon.run_command(command, display_cmd=True)
        client.set(config_db.INIT_INDICATOR, 1)

    # Update SONiC environment file
    update_sonic_environment()

    if os.path.isfile('/etc/sonic/acl.json'):
        clicommon.run_command(['acl-loader', 'update', 'full', '/etc/sonic/acl.json', '--skip_action_validation'], display_cmd=True)

    # Load port_config.json
    try:
        load_port_config(db.cfgdb, '/etc/sonic/port_config.json')
    except Exception as e:
        click.secho("Failed to load port_config.json, Error: {}".format(str(e)), fg='magenta')

    # generate QoS and Buffer configs
    clicommon.run_command(['config', 'qos', 'reload', '--no-dynamic-buffer', '--no-delay'], display_cmd=True)

    # get the device type
    device_type = _get_device_type()
    if device_type != 'MgmtToRRouter' and device_type != 'MgmtTsToR' and device_type != 'BmcMgmtToRRouter' and device_type != 'EPMS':
        # default behavior to call pfcwd start_default for all platforms
        default_pfcwd_status = 'enable'
        if override_config and config_to_check:
            # If pfcwd is disabled in the golden config, skip starting pfcwd
            # This is needed for platform which doesn't support lossless traffic.
            override_metadata = config_to_check.get('DEVICE_METADATA', {}).get('localhost', {})
            if 'default_pfcwd_status' in override_metadata:
                default_pfcwd_status = override_metadata['default_pfcwd_status'].lower()
        if default_pfcwd_status == 'enable':
            clicommon.run_command(['pfcwd', 'start_default'], display_cmd=True)

    # Write latest db version string into db
    db_migrator = '/usr/local/bin/db_migrator.py'
    if os.path.isfile(db_migrator) and os.access(db_migrator, os.X_OK):
        for namespace in namespace_list:
            if namespace is DEFAULT_NAMESPACE:
                cfggen_namespace_option = []
            else:
                cfggen_namespace_option = ['-n', str(namespace)]
            clicommon.run_command([db_migrator, '-o', 'set_version'] + cfggen_namespace_option)

    # Keep device isolated with TSA
    if traffic_shift_away:
        clicommon.run_command(["TSA"], display_cmd=True)
        if override_config:
            log.log_warning("Golden configuration may override System Maintenance state. Please execute TSC to check the current System mode")
            click.secho("[WARNING] Golden configuration may override Traffic-shift-away state. Please execute TSC to check the current System mode")

    # Load golden_config_db.json
    if override_config:
        override_config_by(golden_config_path)

    # Invoke platform script if available before starting the services
    platform_path, _ = device_info.get_paths_to_platform_and_hwsku_dirs()
    platform_mg_plugin = platform_path + '/plugins/platform_mg_post_check'
    if os.path.isfile(platform_mg_plugin):
        click.echo("Running Platform plugin ............!")
        proc = subprocess.Popen([platform_mg_plugin], text=True, stdout=subprocess.PIPE)
        proc.communicate()
        if proc.returncode != 0:
            click.echo("Platform plugin failed! retruncode {}".format(proc.returncode))
            raise click.Abort()

    # We first run "systemctl reset-failed" to remove the "failed"
    # status from all services before we attempt to restart them
    if not no_service_restart:
        _reset_failed_services()
        #FIXME: After config DB daemon is implemented, we'll no longer need to restart every service.
        log.log_notice("'load_minigraph' restarting services...")
        _restart_services()
    click.echo("Please note setting loaded from minigraph will be lost after system reboot. To preserve setting, run `config save`.")

def load_port_config(config_db, port_config_path):
    if not os.path.isfile(port_config_path):
        return

    try:
        # Load port_config.json
        port_config_input = read_json_file(port_config_path)
    except Exception:
        raise Exception("Bad format: json file broken")

    # Validate if the input is an array
    if not isinstance(port_config_input, list):
        raise Exception("Bad format: port_config is not an array")

    if len(port_config_input) == 0 or 'PORT' not in port_config_input[0]:
        raise Exception("Bad format: PORT table not exists")

    port_config = port_config_input[0]['PORT']

    # Ensure all ports are exist
    port_table = {}
    for port_name in port_config.keys():
        port_entry = config_db.get_entry('PORT', port_name)
        if not port_entry:
            raise Exception("Port {} is not defined in current device".format(port_name))
        port_table[port_name] = port_entry

    # Update port state
    for port_name in port_config.keys():
        if 'admin_status' not in port_config[port_name]:
            continue
        if 'admin_status' in port_table[port_name]:
            if port_table[port_name]['admin_status'] == port_config[port_name]['admin_status']:
                continue
            clicommon.run_command(['config', 'interface',
                'startup' if port_config[port_name]['admin_status'] == 'up' else 'shutdown',
                port_name], display_cmd=True)
    return


def override_config_by(golden_config_path):
    # Override configDB with golden config
    clicommon.run_command(['config', 'override-config-table', str(golden_config_path)], display_cmd=True)
    return


# This function is to generate sysinfo if that is missing in config_input.
# It will keep the same with sysinfo in cur_config if sysinfo exists.
# Otherwise it will modify config_input with generated sysinfo.
def generate_sysinfo(cur_config, config_input, ns=None):
    # Generate required sysinfo for Golden Config.
    device_metadata = config_input.get('DEVICE_METADATA')

    if not device_metadata or 'localhost' not in device_metadata:
        return

    mac = None
    platform = None
    asic_id = None
    cur_device_metadata = cur_config.get('DEVICE_METADATA')

    # Reuse the existing configuration's MAC address, platform, and asic_id
    # if available; generate these values only if they are missing.
    if cur_device_metadata is not None:
        mac = cur_device_metadata.get('localhost', {}).get('mac')
        platform = cur_device_metadata.get('localhost', {}).get('platform')
        if ns != DEFAULT_NAMESPACE and ns != HOST_NAMESPACE:
            asic_id = cur_device_metadata.get('localhost', {}).get('asic_id')

    if not mac:
        if ns:
            asic_role = device_metadata.get('localhost', {}).get('sub_role')
            switch_type = device_metadata.get('localhost', {}).get('switch_type')

            if ((switch_type is not None and switch_type.lower() == "chassis-packet") or
                    (asic_role is not None and asic_role.lower() == "backend")):
                mac = device_info.get_system_mac(namespace=ns)
            else:
                mac = device_info.get_system_mac()
        else:
            mac = device_info.get_system_mac()

    if not platform:
        platform = device_info.get_platform()

    if not asic_id and ns != DEFAULT_NAMESPACE and ns != HOST_NAMESPACE:
        asic_name = multi_asic.get_asic_id_from_name(ns)
        asic_id = multi_asic.get_asic_device_id(asic_name)

    # Only backfill sysinfo fields if not explicitly provided in golden config
    if 'mac' not in device_metadata['localhost']:
        device_metadata['localhost']['mac'] = mac.rstrip('\n')
    if 'platform' not in device_metadata['localhost']:
        device_metadata['localhost']['platform'] = platform.rstrip('\n')
    if ns != DEFAULT_NAMESPACE and ns != HOST_NAMESPACE and asic_id:
        if 'asic_id' not in device_metadata['localhost']:
            device_metadata['localhost']['asic_id'] = asic_id.rstrip('\n')

    return


#
# 'override-config-table' command ('config override-config-table ...')
#
@config.command('override-config-table')
@click.argument('input-config-db', required=True)
@click.option(
    '--dry-run', is_flag=True, default=False,
    help='test out the command without affecting config state'
)
@clicommon.pass_db
def override_config_table(db, input_config_db, dry_run):
    """Override current configDB with input config."""

    try:
        # Load golden config json
        config_input = read_json_file(input_config_db)
    except Exception as e:
        click.secho("Bad format: json file broken. {}".format(str(e)),
                    fg='magenta')
        sys.exit(1)

    # Validate if the input is dict
    if not isinstance(config_input, dict):
        click.secho("Bad format: input_config_db is not a dict",
                    fg='magenta')
        sys.exit(1)

    cfgdb_clients = db.cfgdb_clients

    for ns, config_db in cfgdb_clients.items():
        # Read config from configDB
        current_config = config_db.get_config()
        # Serialize to the same format as json input
        sonic_cfggen.FormatConverter.to_serialized(current_config)
        ns_config_input = None
        if multi_asic.is_multi_asic() and len(config_input):
            # Golden Config will use "localhost" to represent host name
            if ns == DEFAULT_NAMESPACE:
                if HOST_NAMESPACE in config_input.keys():
                    ns_config_input = config_input[HOST_NAMESPACE]
                else:
                    click.secho("Wrong config format! 'localhost' not found in host config! cannot override.. abort")
                    sys.exit(1)
            else:
                if ns in config_input.keys():
                    ns_config_input = config_input[ns]
                else:
                    click.echo("Override config not present for {}".format(ns))
                    continue
        if not ns_config_input:
            # if ns_config_input is not defined, define it
            # it could be single-asic dut, or config_input is empty
            ns_config_input = config_input
        # Generate sysinfo if missing in ns_config_input
        generate_sysinfo(current_config, ns_config_input, ns)
        # Use deepcopy by default to avoid modifying input config
        updated_config = update_config(current_config, ns_config_input)

        # Enable YANG hard dependency check to exit early if not satisfied
        table_hard_dependency_check(updated_config)

        yang_enabled = device_info.is_yang_config_validation_enabled(config_db)
        if yang_enabled:
            # The ConfigMgmt will load YANG and running
            # config during initialization.
            try:
                cm = ConfigMgmt(configdb=config_db)
                cm.validateConfigData()
            except Exception as ex:
                click.secho("Failed to validate running config. Error: {}".format(ex), fg="magenta")
                sys.exit(1)

            # Validate input config
            validate_config_by_cm(cm, ns_config_input, "config_input")
            # Validate updated whole config
            validate_config_by_cm(cm, updated_config, "updated_config")
        else:
            cm = None
            try:
                # YANG validate of config minigraph generated
                cm = ConfigMgmt(configdb=config_db)
                cm.validateConfigData()
            except Exception as ex:
                log.log_warning("Failed to validate running config. Alerting: {}".format(ex))

            # YANG validate config of minigraph generated overridden by golden config
            if cm:
                validate_config_by_cm_alerting(cm, updated_config, "updated_config")

        if dry_run:
            print(json.dumps(updated_config, sort_keys=True,
                             indent=4, cls=minigraph_encoder))
        else:
            override_config_db(config_db, ns_config_input)


def validate_config_by_cm(cm, config_json, jname):
    tmp_config_json = copy.deepcopy(config_json)
    try:
        cm.loadData(tmp_config_json)
        cm.validateConfigData()
    except Exception as ex:
        click.secho("Failed to validate {}. Error: {}".format(jname, ex), fg="magenta")
        sys.exit(1)


def validate_config_by_cm_alerting(cm, config_json, jname):
    tmp_config_json = copy.deepcopy(config_json)
    try:
        cm.loadData(tmp_config_json)
        cm.validateConfigData()
    except Exception as ex:
        log.log_warning("Failed to validate {}. Alerting: {}".format(jname, ex))


def override_config_db(config_db, config_input):
    # Deserialized golden config to DB recognized format
    sonic_cfggen.FormatConverter.to_deserialized(config_input)
    # Delete table from DB then mod_config to apply golden config
    click.echo("Removing configDB overridden table first ...")
    for table in config_input:
        config_db.delete_table(table)
    click.echo("Overriding input config to configDB ...")
    data = sonic_cfggen.FormatConverter.output_to_db(config_input)
    config_db.mod_config(data)
    click.echo("Overriding completed. No service is restarted.")


def table_hard_dependency_check(config_json):
    aaa_table_hard_dependency_check(config_json)


def aaa_table_hard_dependency_check(config_json):
    AAA_TABLE = config_json.get("AAA", {})
    TACPLUS_TABLE = config_json.get("TACPLUS", {})

    aaa_authentication_login = AAA_TABLE.get("authentication", {}).get("login", "")
    tacacs_enable = "tacacs+" in aaa_authentication_login.split(",")
    tacplus_passkey = TACPLUS_TABLE.get("global", {}).get("passkey", "")
    if tacacs_enable and len(tacplus_passkey) == 0:
        click.secho("Authentication with 'tacacs+' is not allowed when passkey not exists.", fg="magenta")
        sys.exit(1)


#
# 'hostname' command
#
@config.command('hostname')
@click.argument('new_hostname', metavar='<new_hostname>', required=True)
def hostname(new_hostname):
    """Change device hostname without impacting the traffic."""
    config_db = ValidatedConfigDBConnector(ConfigDBConnector())
    config_db.connect()
    try:
        config_db.mod_entry(swsscommon.CFG_DEVICE_METADATA_TABLE_NAME, 'localhost',
                            {'hostname': new_hostname})
    except ValueError as e:
        ctx = click.get_current_context()
        ctx.fail("Failed to write new hostname to ConfigDB. Error: {}".format(e))


    click.echo('Please note loaded setting will be lost after system reboot. To'
               ' preserve setting, run `config save`.')

#
# 'synchronous_mode' command ('config synchronous_mode ...')
#
@config.command('synchronous_mode')
@click.argument('sync_mode', metavar='<enable|disable>', required=True)
def synchronous_mode(sync_mode):
    """ Enable or disable synchronous mode between orchagent and syncd \n
        swss restart required to apply the configuration \n
        Options to restart swss and apply the configuration: \n
            1. config save -y \n
               config reload -y \n
            2. systemctl restart swss
    """
    if ADHOC_VALIDATION:
        if sync_mode != 'enable' and sync_mode != 'disable':
            raise click.BadParameter("Error: Invalid argument %s, expect either enable or disable" % sync_mode)

    config_db = ValidatedConfigDBConnector(ConfigDBConnector())
    config_db.connect()
    try:
        config_db.mod_entry('DEVICE_METADATA' , 'localhost', {"synchronous_mode" : sync_mode})
    except ValueError as e:
        ctx = click.get_current_context()
        ctx.fail("Invalid argument %s, expect either enable or disable" % sync_mode)

    click.echo("""Wrote %s synchronous mode into CONFIG_DB, swss restart required to apply the configuration: \n
    Option 1. config save -y \n
              config reload -y \n
    Option 2. systemctl restart swss""" % sync_mode)


#
# 'suppress-fib-pending' command ('config suppress-fib-pending ...')
#
@config.command('suppress-fib-pending')
@click.argument('state', metavar='<enabled|disabled>', required=True, type=click.Choice(['enabled', 'disabled']))
@clicommon.pass_db
def suppress_pending_fib(db, state):
    ''' Enable or disable pending FIB suppression. Once enabled,
        BGP will not advertise routes that are not yet installed in the hardware '''

    namespace_list = [multi_asic.DEFAULT_NAMESPACE]

    # For multi-asic system apply configuration to all asics
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()

    changed = False
    for ns in namespace_list:
        config_db = db.cfgdb_clients[ns]
        entry = config_db.get_entry('DEVICE_METADATA', 'localhost')
        if entry.get('suppress-fib-pending') == state:
            continue
        config_db.mod_entry('DEVICE_METADATA', 'localhost', {"suppress-fib-pending": state})
        changed = True

    if changed:
        click.echo(f"""suppress-fib-pending set to '{state}' in CONFIG_DB. This does NOT take effect until a config reload.
Persist and apply with:
    config save -y
    config reload -y""")
    else:
        click.echo(f"suppress-fib-pending is already '{state}'; no change made.")

#
# 'yang_config_validation' command ('config yang_config_validation ...')
#
@config.command('yang_config_validation')
@click.argument('yang_config_validation', metavar='<enable|disable>', required=True)
def yang_config_validation(yang_config_validation):
    if ADHOC_VALIDATION:
        if yang_config_validation != 'enable' and yang_config_validation != 'disable':
            raise click.BadParameter("Error: Invalid argument %s, expect either enable or disable" % yang_config_validation)

    config_db = ValidatedConfigDBConnector(ConfigDBConnector())
    config_db.connect()
    try:
        config_db.mod_entry('DEVICE_METADATA', 'localhost', {"yang_config_validation": yang_config_validation})
    except ValueError as e:
        ctx = click.get_current_context()
        ctx.fail("Invalid argument %s, expect either enable or disable" % yang_config_validation)

    click.echo("""Wrote %s yang config validation into CONFIG_DB""" % yang_config_validation)

#
# 'portchannel' group ('config portchannel ...')
#
@config.group(cls=clicommon.AbbreviationGroup)
# TODO add "hidden=True if this is a single ASIC platform, once we have click 7.0 in all branches.
@click.option('-n', '--namespace', help='Namespace name',
             required=True if multi_asic.is_multi_asic() else False, type=click.Choice(multi_asic.get_namespace_list()))
@click.pass_context
@clicommon.pass_db
def portchannel(db, ctx, namespace):
    # Set namespace to default_namespace if it is None.
    if namespace is None:
        namespace = DEFAULT_NAMESPACE

    config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=str(namespace))
    config_db.connect()
    ctx.obj = {'db': config_db, 'namespace': str(namespace), 'db_wrap': db}


portchannel.add_command(bridge_port_protection.protection)


@portchannel.command('add')
@click.argument('portchannel_name', metavar='<portchannel_name>', required=True)
@click.option('--min-links', default=1, type=click.IntRange(1, 1024))
@click.option('--fallback', default='false')
@click.option('--fast-rate', default='false',
              type=click.Choice(['true', 'false'],
                                case_sensitive=False))
@click.pass_context
def add_portchannel(ctx, portchannel_name, min_links, fallback, fast_rate):
    """Add port channel"""

    fvs = {
        'admin_status': 'up',
        'mtu': '9100',
        'lacp_key': 'auto',
        'fast_rate': fast_rate.lower(),
    }

    if min_links != 0:
        fvs['min_links'] = str(min_links)
    if fallback != 'false':
        fvs['fallback'] = 'true'

    db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        if is_portchannel_name_valid(portchannel_name) != True:
            ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}' "
                     "and its length should not exceed {} characters"
                     .format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO, IFACE_NAME_MAX_LEN))
        if is_portchannel_present_in_db(db, portchannel_name):
            ctx.fail("{} already exists!".format(portchannel_name)) # TODO: MISSING CONSTRAINT IN YANG MODEL

    try:
        db.set_entry('PORTCHANNEL', portchannel_name, fvs)
    except ValueError:
        ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'".format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))

@portchannel.command('del')
@click.argument('portchannel_name', metavar='<portchannel_name>', required=True)
@click.pass_context
def remove_portchannel(ctx, portchannel_name):
    """Remove port channel"""

    db = ValidatedConfigDBConnector(ctx.obj['db'])
    # Test key presence: a defaults-only protection row decodes to {}.
    # Enforce this dependency with both ad-hoc and YANG validation modes.
    if portchannel_name in db.get_table(bridge_port_protection.TABLE):
        ctx.fail("{} has bridge-port protection configured. Remove protection "
                 "configuration before deleting the PortChannel."
                 .format(portchannel_name))
    if ADHOC_VALIDATION:
        if not is_portchannel_name_valid(portchannel_name):
            ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                     .format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))

        # Don't proceed if the port channel does not exist
        if is_portchannel_present_in_db(db, portchannel_name) is False:
            ctx.fail("{} is not present.".format(portchannel_name))

        # Dont let to remove port channel if vlan membership exists
        for k,v in db.get_table('VLAN_MEMBER'): # TODO: MISSING CONSTRAINT IN YANG MODEL
            if v == portchannel_name:
                ctx.fail("{} has vlan {} configured, remove vlan membership to proceed".format(portchannel_name, str(k)))

        if len([(k, v) for k, v in db.get_table('PORTCHANNEL_MEMBER') if k == portchannel_name]) != 0: # TODO: MISSING CONSTRAINT IN YANG MODEL
            ctx.fail("Portchannel {} contains members. Remove members before deleting Portchannel!"
                     .format(portchannel_name))

        # Dont proceed if the port channel is used in dhcpv4_relay
        try:
            check_dhcpv4_relay_dependencies(db, portchannel_name, 'interface')
        except ValueError as e:
            ctx.fail(str(e))

    try:
        db.set_entry('PORTCHANNEL', portchannel_name, None)
    except JsonPatchConflict:
        ctx.fail("{} is not present.".format(portchannel_name))


@portchannel.group(cls=clicommon.AbbreviationGroup, name='member')
@click.pass_context
def portchannel_member(ctx):
    pass

@portchannel_member.command('add')
@click.argument('portchannel_name', metavar='<portchannel_name>', required=True)
@click.argument('port_name', metavar='<port_name>', required=True)
@click.pass_context
def add_portchannel_member(ctx, portchannel_name, port_name):
    """Add member to port channel"""
    db = ValidatedConfigDBConnector(ctx.obj['db'])

    if ADHOC_VALIDATION:
        if clicommon.is_port_mirror_dst_port(db, port_name):
            ctx.fail("{} is configured as mirror destination port".format(port_name)) # TODO: MISSING CONSTRAINT IN YANG MODEL

        # Check if the member interface given by user is valid in the namespace.
        if port_name.startswith("Ethernet") is False or interface_name_is_valid(db, port_name) is False:
            ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

        # Dont proceed if the port channel name is not valid
        if is_portchannel_name_valid(portchannel_name) is False:
            ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                     .format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))

        # Dont proceed if the port channel does not exist
        if is_portchannel_present_in_db(db, portchannel_name) is False:
            ctx.fail("{} is not present.".format(portchannel_name))

        # Don't allow a port to be member of port channel if it is configured with an IP address
        for key,value in db.get_table('INTERFACE').items():
            if type(key) == tuple:
                continue
            if key == port_name:
                ctx.fail(" {} has ip address configured".format(port_name))  # TODO: MISSING CONSTRAINT IN YANG MODEL
                return

        for key in db.get_keys('VLAN_SUB_INTERFACE'):
            if type(key) == tuple:
                continue
            intf = key.split(VLAN_SUB_INTERFACE_SEPARATOR)[0]
            parent_intf = get_intf_longname(intf)
            if parent_intf == port_name:
                ctx.fail(" {} has subinterfaces configured".format(port_name))  # TODO: MISSING CONSTRAINT IN YANG MODEL

        # Dont allow a port to be member of port channel if it is configured as a VLAN member
        for k,v in db.get_table('VLAN_MEMBER'):
            if v == port_name:
                ctx.fail("%s Interface configured as VLAN_MEMBER under vlan : %s" %(port_name,str(k)))   # TODO: MISSING CONSTRAINT IN YANG MODEL
                return

        # Dont allow a port to be member of port channel if it is already member of a port channel
        for k,v in db.get_table('PORTCHANNEL_MEMBER'):
            if v == port_name:
                ctx.fail("{} Interface is already member of {} ".format(v,k))    # TODO: MISSING CONSTRAINT IN YANG MODEL

        # Dont allow a port to be member of port channel if its speed does not match with existing members
        for k,v in db.get_table('PORTCHANNEL_MEMBER'):
            if k == portchannel_name:
                member_port_entry = db.get_entry('PORT', v)
                port_entry = db.get_entry('PORT', port_name)

                if member_port_entry is not None and port_entry is not None:
                    member_port_speed = member_port_entry.get(PORT_SPEED)

                    port_speed = port_entry.get(PORT_SPEED) # TODO: MISSING CONSTRAINT IN YANG MODEL
                    if member_port_speed != port_speed:
                        ctx.fail("Port speed of {} is different than the other members of the portchannel {}"
                                 .format(port_name, portchannel_name))

        # Dont allow a port to be member of port channel if its MTU does not match with portchannel
        portchannel_entry =  db.get_entry('PORTCHANNEL', portchannel_name)
        if portchannel_entry and portchannel_entry.get(PORT_MTU) is not None :
            port_entry = db.get_entry('PORT', port_name)

            if port_entry and port_entry.get(PORT_MTU) is not None:
                port_mtu = port_entry.get(PORT_MTU)

                portchannel_mtu = portchannel_entry.get(PORT_MTU) # TODO: MISSING CONSTRAINT IN YANG MODEL
                if portchannel_mtu != port_mtu:
                    ctx.fail("Port MTU of {} is different than the {} MTU size"
                             .format(port_name, portchannel_name))

        # Dont allow a port to be member of port channel if its TPID is not at default 0x8100
        # If TPID is supported at LAG level, when member is added, the LAG's TPID is applied to the
        # new member by SAI.
        port_entry = db.get_entry('PORT', port_name)
        if port_entry and port_entry.get(PORT_TPID) is not None:
            port_tpid = port_entry.get(PORT_TPID) # TODO: MISSING CONSTRAINT IN YANG MODEL
            if port_tpid != DEFAULT_TPID:
                ctx.fail("Port TPID of {}: {} is not at default 0x8100".format(port_name, port_tpid))

        # Don't allow a port to be a member of portchannel if already has ACL bindings
        try:
            acl_bindings = get_port_acl_binding(ctx.obj['db_wrap'], port_name, ctx.obj['namespace']) # TODO: MISSING CONSTRAINT IN YANG MODEL
            if acl_bindings:
                ctx.fail("Port {} is already bound to following ACL_TABLES: {}".format(port_name, acl_bindings))
        except Exception as e:
            ctx.fail(str(e))

        # Don't allow a port to be a member of portchannel if already has PBH bindings
        try:
            pbh_bindings = get_port_pbh_binding(ctx.obj['db_wrap'], port_name, DEFAULT_NAMESPACE) # TODO: MISSING CONSTRAINT IN YANG MODEL
            if pbh_bindings:
                ctx.fail("Port {} is already bound to following PBH_TABLES: {}".format(port_name, pbh_bindings))
        except Exception as e:
            ctx.fail(str(e))

    try:
        db.set_entry('PORTCHANNEL_MEMBER', (portchannel_name, port_name),
                {'NULL': 'NULL'})
    except ValueError:
        ctx.fail("Portchannel or interface name is invalid or nonexistent")

@portchannel_member.command('del')
@click.argument('portchannel_name', metavar='<portchannel_name>', required=True)
@click.argument('port_name', metavar='<port_name>', required=True)
@click.pass_context
def del_portchannel_member(ctx, portchannel_name, port_name):
    """Remove member from portchannel"""
    # Dont proceed if the port channel name is not valid
    if is_portchannel_name_valid(portchannel_name) is False:
        ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                 .format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))

    db = ValidatedConfigDBConnector(ctx.obj['db'])

    if ADHOC_VALIDATION:
        # Check if the member interface given by user is valid in the namespace.
        if interface_name_is_valid(db, port_name) is False:
            ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

        # Dont proceed if the port channel does not exist
        if is_portchannel_present_in_db(db, portchannel_name) is False:
            ctx.fail("{} is not present.".format(portchannel_name))

        # Dont proceed if the the port is not an existing member of the port channel
        if not is_port_member_of_this_portchannel(db, port_name, portchannel_name):
            ctx.fail("{} is not a member of portchannel {}".format(port_name, portchannel_name))

    try:
        db.set_entry('PORTCHANNEL_MEMBER', portchannel_name + '|' + port_name, None)
    except JsonPatchConflict:
        ctx.fail("Invalid or nonexistent portchannel or interface. Please ensure existence of portchannel member.")

@portchannel.group(cls=clicommon.AbbreviationGroup, name='retry-count')
@click.pass_context
def portchannel_retry_count(ctx):
    teamdctl_command = ["teamdctl"]
    if ctx.obj["namespace"] != DEFAULT_NAMESPACE:
        teamdctl_command += ["-n", ctx.obj['namespace'].removeprefix("asic")]
    ctx.obj["teamdctl_command"] = teamdctl_command

def check_if_retry_count_is_enabled(ctx, portchannel_name):
    try:
        cmd = ctx.obj["teamdctl_command"] + [portchannel_name, "state", "item", "get",
                                             "runner.enable_retry_count_feature"]
        proc = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        output, err = proc.communicate(timeout=10)
        if proc.returncode != 0:
            ctx.fail("Unable to determine if the retry count feature is enabled or not: {}".format(err.strip()))
        return output.strip() == "true"
    except subprocess.TimeoutExpired as e:
        proc.kill()
        proc.communicate()
        ctx.fail("Unable to determine if the retry count feature is enabled or not: {}".format(e))

@portchannel_retry_count.command('get')
@click.argument('portchannel_name', metavar='<portchannel_name>', required=True)
@click.pass_context
def get_portchannel_retry_count(ctx, portchannel_name):
    """Get the retry count for a port channel"""
    db = ValidatedConfigDBConnector(ctx.obj['db'])

    # Don't proceed if the port channel name is not valid
    if is_portchannel_name_valid(portchannel_name) is False:
        ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                .format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))

    # Don't proceed if the port channel does not exist
    if is_portchannel_present_in_db(db, portchannel_name) is False:
        ctx.fail("{} is not present.".format(portchannel_name))

    try:
        is_retry_count_enabled = check_if_retry_count_is_enabled(ctx, portchannel_name)
        if not is_retry_count_enabled:
            ctx.fail("Retry count feature is not enabled!")

        cmd = ctx.obj["teamdctl_command"] + [portchannel_name, "state", "item", "get",
                                             "runner.retry_count"]
        proc = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        output, err = proc.communicate(timeout=10)
        if proc.returncode != 0:
            ctx.fail("Unable to get the retry count: {}".format(err.strip()))
        click.echo(output.strip())
    except FileNotFoundError:
        ctx.fail("Unable to get the retry count: teamdctl could not be run")
    except subprocess.TimeoutExpired as e:
        proc.kill()
        proc.communicate()
        ctx.fail("Unable to get the retry count: {}".format(e))
    except Exception as e:
        ctx.fail("Unable to get the retry count: {}".format(e))

@portchannel_retry_count.command('set')
@click.argument('portchannel_name', metavar='<portchannel_name>', required=True)
@click.argument('retry_count', metavar='<retry_count>', required=True, type=click.IntRange(3,10))
@click.pass_context
def set_portchannel_retry_count(ctx, portchannel_name, retry_count):
    """Set the retry count for a port channel"""
    db = ValidatedConfigDBConnector(ctx.obj['db'])

    # Don't proceed if the port channel name is not valid
    if is_portchannel_name_valid(portchannel_name) is False:
        ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                .format(portchannel_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))

    # Don't proceed if the port channel does not exist
    if is_portchannel_present_in_db(db, portchannel_name) is False:
        ctx.fail("{} is not present.".format(portchannel_name))

    try:
        is_retry_count_enabled = check_if_retry_count_is_enabled(ctx, portchannel_name)
        if not is_retry_count_enabled:
            ctx.fail("Retry count feature is not enabled!")

        cmd = ctx.obj["teamdctl_command"] + [portchannel_name, "state", "item", "set",
                                             "runner.retry_count", str(retry_count)]
        proc = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        output, err = proc.communicate(timeout=10)
        if proc.returncode != 0:
            ctx.fail("Unable to set the retry count: {}".format(err.strip()))
    except FileNotFoundError:
        ctx.fail("Unable to set the retry count: teamdctl could not be run")
    except subprocess.TimeoutExpired as e:
        proc.kill()
        proc.communicate()
        ctx.fail("Unable to set the retry count: {}".format(e))
    except Exception as e:
        ctx.fail("Unable to set the retry count: {}".format(e))


#
# 'mirror_session' group ('config mirror_session ...')
#
@config.group(cls=clicommon.AbbreviationGroup, name='mirror_session')
def mirror_session():
    pass


# Sampled source bindings: config mirror_session sample add/remove/enable/disable
def validate_sample_rate(ctx, param, value):
    return click.IntRange(SAMPLE_RATE_MIN, SAMPLE_RATE_MAX).convert(value, param, ctx)


def validate_truncate_size(ctx, param, value):
    if value is None:
        return None
    return click.IntRange(TRUNCATE_SIZE_MIN, TRUNCATE_SIZE_MAX).convert(value, param, ctx)


def mirror_sample_source_database(ctx, databases, port, removing=False):
    """Resolve a sampled source; require a front-panel port or PortChannel on add/enable."""
    candidates = []
    front = {ns: db for ns, db in databases.items() if ns} or databases
    for namespace, database in front.items():
        ports = database.get_table('PORT')
        channels = database.get_table('PORTCHANNEL')
        stored_source = removing and any(
            port_mirror.binding_key(key)[0] == port
            for key in database.get_keys(port_mirror.SAMPLE_TABLE))
        if port in ports or port in channels or stored_source:
            candidates.append((namespace, database, port, ports.get(port)))
        elif clicommon.get_interface_naming_mode() == 'alias':
            candidates.extend((namespace, database, name, entry) for name, entry in ports.items()
                              if entry.get('alias') == port)
    if len(candidates) != 1:
        ctx.fail(f'Source interface {port} must identify one physical port or PortChannel '
                 'in a front-end ASIC namespace.')
    namespace, database, name, port_entry = candidates[0]
    # Disable/remove must still be able to clean up existing bindings on internal ports.
    if not removing and port_entry is not None:
        if not multi_asic.is_front_panel_port(name, port_entry.get(multi_asic.PORT_ROLE)):
            ctx.fail(f'Source interface {name} is not a front-panel port.')
    return namespace, database, name


def validate_mirror_sample_capabilities(ctx, namespace, directions, truncate_size):
    """Allow absent discovery fields, but report STATE_DB access failures."""
    try:
        state_db = SonicV2Connector(use_unix_socket_path=True, namespace=namespace)
        state_db.connect(state_db.STATE_DB, False)
        fields = [('rx', 'PORT_INGRESS_SAMPLE_MIRROR_CAPABLE'),
                  ('tx', 'PORT_EGRESS_SAMPLE_MIRROR_CAPABLE')]
        unsupported = [direction for direction, field in fields
                       if direction in directions and
                       state_db.get(state_db.STATE_DB, 'SWITCH_CAPABILITY|switch', field) == 'false']
        truncation_unsupported = truncate_size is not None and state_db.get(
            state_db.STATE_DB, 'SWITCH_CAPABILITY|switch', 'SAMPLEPACKET_TRUNCATION_CAPABLE') == 'false'
    except Exception as error:
        ctx.fail(f'Unable to read sampled mirror capabilities: {error}')
    if unsupported:
        ctx.fail(f"Sampled mirror direction '{unsupported[0]}' is not supported by the ASIC")
    if truncation_unsupported:
        ctx.fail('Sampled mirror truncation is not supported by the ASIC')


def resolve_mirror_sample_sources(ctx, databases, ports, removing=False):
    """Resolve a comma-separated list and reject duplicate canonical sources."""
    names = [name.strip() for name in ports.split(',')]
    if not builtins.all(names):
        ctx.fail('Source port list must not contain empty entries.')
    sources = []
    seen = set()
    for name in names:
        namespace, database, port = mirror_sample_source_database(ctx, databases, name, removing=removing)
        key = (namespace, port)
        if key in seen:
            ctx.fail(f'Source interface {port} occurs more than once in the port list.')
        seen.add(key)
        sources.append((namespace, database, port))
    return sources


def validate_mirror_sample_source_overlap(ctx, database, port, directions, pending_keys=()):
    """Prevent a logical LAG and its members from owning the same attachment."""
    members = [port_mirror.binding_key(key) for key in database.get_keys('PORTCHANNEL_MEMBER')]
    physical_ports = {member for lag, member in members if lag == port} or {port}
    for key in list(database.get_keys(port_mirror.SAMPLE_TABLE)) + list(pending_keys):
        source, direction = port_mirror.binding_key(key)
        if direction not in directions:
            continue
        existing_ports = {member for lag, member in members if lag == source} or {source}
        if source == port or physical_ports & existing_ports:
            ctx.fail(f'Sampled mirror binding {source}|{direction} already owns this source/direction. '
                     'Remove the existing binding first.')


def apply_mirror_sample_bindings(ctx, database, namespace, entries, update=False):
    """Submit all requested bindings in this namespace as one validated patch."""
    try:
        if device_info.is_yang_config_validation_enabled(database):
            current = database.get_table(port_mirror.SAMPLE_TABLE)
            target = dict(current)
            operations = []
            if not current and any(value is not None for _, value in entries):
                operations.append({'op': 'add', 'path': '/' + port_mirror.SAMPLE_TABLE, 'value': {}})
            for key, value in entries:
                path = JsonPointer.from_parts([port_mirror.SAMPLE_TABLE, '|'.join(key)]).path
                if update:
                    for field, field_value in value.items():
                        field_path = JsonPointer.from_parts(
                            [port_mirror.SAMPLE_TABLE, '|'.join(key), field]).path
                        operations.append({'op': 'add', 'path': field_path, 'value': field_value})
                elif value is None:
                    target.pop(key, None)
                    target.pop('|'.join(key), None)
                    operations.append({'op': 'remove', 'path': path})
                else:
                    target[key] = value
                    operations.append({'op': 'add', 'path': path, 'value': value})
            if not target:
                operations = [{'op': 'remove', 'path': '/' + port_mirror.SAMPLE_TABLE}]
            GenericUpdater(scope=namespace).apply_patch(
                patch=jsonpatch.JsonPatch(operations), config_format=ConfigFormat.CONFIGDB,
                verbose=False, dry_run=False, ignore_non_yang_tables=False,
                ignore_paths=None, sort=True)
        else:
            # All requested keys and references have been checked before this loop.
            for key, value in entries:
                if update:
                    database.mod_entry(port_mirror.SAMPLE_TABLE, key, value)
                else:
                    database.set_entry(port_mirror.SAMPLE_TABLE, key, value)
    except (ValueError, jsonpatch.JsonPatchException, GenericConfigUpdaterError) as error:
        ctx.fail(f'Invalid ConfigDB. Error: {error}')


@mirror_session.group(cls=clicommon.AbbreviationGroup, name='sample')
def sample():
    """Configure per-port sampled ERSPAN bindings."""


@sample.command('add')
@click.argument('session_name', metavar='<session_name>')
@click.argument('port', metavar='<source_ports>')
@click.argument('direction', type=click.Choice(['rx', 'tx', 'both']))
@click.option('--sample_rate', required=True, type=int, callback=validate_sample_rate,
              help='Sample one in every N packets.')
@click.option('--truncate_size', type=int, callback=validate_truncate_size, default=None,
              help='Truncation size in bytes.')
@click.option('--disabled', is_flag=True, help='Create a disabled binding (admin_state=down).')
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def sample_add(ctx, session_name, port, direction, sample_rate, truncate_size, disabled):
    """Add sampled ERSPAN bindings for one or more source ports."""
    databases = port_mirror.config_databases()
    sources = resolve_mirror_sample_sources(ctx, databases, port)
    port_mirror.reject_sample_bindings_with_sflow_global(
        ctx, {namespace: database for namespace, database, _ in sources})
    directions = ['rx', 'tx'] if direction == 'both' else [direction]
    value = {'mirror_session': session_name, 'sample_rate': str(sample_rate),
             'admin_state': 'down' if disabled else 'up'}
    if truncate_size is not None:
        value['truncate_size'] = str(truncate_size)
    grouped = {}
    for namespace, database, source in sources:
        if namespace not in grouped:
            session = database.get_entry('MIRROR_SESSION', session_name)
            if not session:
                ctx.fail(f'Mirror session {session_name} does not exist in the source namespace.')
            if session.get('type', 'ERSPAN') != 'ERSPAN':
                ctx.fail('A sampled binding must reference an ERSPAN session.')
            if 'src_port' in session:
                ctx.fail('A sampled export session must not configure src_port.')
            validate_mirror_sample_capabilities(ctx, namespace, directions, truncate_size)
            grouped[namespace] = []
        entries = grouped[namespace]
        validate_mirror_sample_source_overlap(ctx, database, source, directions, [key for key, _ in entries])
        entries.extend(((source, d), dict(value)) for d in directions)
    # Validate every source, including cross-namespace requests, before writes.
    for namespace, entries in grouped.items():
        apply_mirror_sample_bindings(ctx, databases[namespace], namespace, entries)


@sample.command('remove')
@click.argument('session_name', metavar='<session_name>')
@click.argument('port', metavar='<source_ports>')
@click.argument('direction', type=click.Choice(['rx', 'tx', 'both']))
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def sample_remove(ctx, session_name, port, direction):
    """Remove sampled ERSPAN bindings for one or more source ports."""
    databases = port_mirror.config_databases()
    # Use a stored canonical source name even if the interface was removed.
    sources = resolve_mirror_sample_sources(ctx, databases, port, removing=True)
    directions = ['rx', 'tx'] if direction == 'both' else [direction]
    grouped = {}
    for namespace, database, source in sources:
        entries = []
        for item in directions:
            key = (source, item)
            entry = database.get_entry(port_mirror.SAMPLE_TABLE, key)
            if not entry:
                continue
            if entry.get('mirror_session') != session_name:
                ctx.fail(f'Binding {source}|{item} references a different mirror session.')
            entries.append((key, None))
        if not entries:
            ctx.fail(f'No matching sampled mirror binding exists for {source} {direction}.')
        grouped.setdefault(namespace, []).extend(entries)
    for namespace, entries in grouped.items():
        apply_mirror_sample_bindings(ctx, databases[namespace], namespace, entries)


def set_mirror_sample_admin_state(ctx, session_name, port, direction, admin_state):
    """Validate all selected bindings before updating only their admin_state."""
    databases = port_mirror.config_databases()
    sources = resolve_mirror_sample_sources(ctx, databases, port, removing=admin_state == 'down')
    port_mirror.reject_sample_bindings_with_sflow_global(
        ctx, {namespace: database for namespace, database, _ in sources})
    directions = ['rx', 'tx'] if direction == 'both' else [direction]
    grouped = {}
    for namespace, database, source in sources:
        for item in directions:
            key = (source, item)
            entry = database.get_entry(port_mirror.SAMPLE_TABLE, key)
            if not entry:
                ctx.fail(f'No matching sampled mirror binding exists for {source} {item}.')
            if entry.get('mirror_session') != session_name:
                ctx.fail(f'Binding {source}|{item} references a different mirror session.')
            if admin_state == 'up':
                validate_mirror_sample_capabilities(ctx, namespace, [item], entry.get('truncate_size'))
            if entry.get('admin_state', 'down') != admin_state:
                grouped.setdefault(namespace, []).append((key, {'admin_state': admin_state}))
    for namespace, entries in grouped.items():
        apply_mirror_sample_bindings(ctx, databases[namespace], namespace, entries, update=True)


@sample.command('enable')
@click.argument('session_name', metavar='<session_name>')
@click.argument('port', metavar='<source_ports>')
@click.argument('direction', type=click.Choice(['rx', 'tx', 'both']))
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def sample_enable(ctx, session_name, port, direction):
    """Enable existing sampled ERSPAN bindings without changing their policy."""
    set_mirror_sample_admin_state(ctx, session_name, port, direction, 'up')


@sample.command('disable')
@click.argument('session_name', metavar='<session_name>')
@click.argument('port', metavar='<source_ports>')
@click.argument('direction', type=click.Choice(['rx', 'tx', 'both']))
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def sample_disable(ctx, session_name, port, direction):
    """Disable existing sampled ERSPAN bindings without removing their configuration."""
    set_mirror_sample_admin_state(ctx, session_name, port, direction, 'down')


#
# 'add' subgroup ('config mirror_session add ...')
#

@mirror_session.command('add')
@click.argument('session_name', metavar='<session_name>', required=True)
@click.argument('src_ip', metavar='<src_ip>', callback=validate_ipv4_address, required=True)
@click.argument('dst_ip', metavar='<dst_ip>', callback=validate_ipv4_address, required=True)
@click.argument('dscp', metavar='<dscp>', type=DSCP_RANGE, required=True)
@click.argument('ttl', metavar='<ttl>', type=TTL_RANGE, required=True)
@click.argument('gre_type', metavar='[gre_type]', callback=validate_gre_type, required=False)
@click.argument('queue', metavar='[queue]', type=QUEUE_RANGE, required=False)
@click.option("-l", "--label", "label", callback=validate_mirror_session_label,
              help="Configures stable label to persist the hardware mirror slot across warm reboot")
@click.option('--policer',
              help="Policer used to control the rate at which frames are mirrored")
def add(session_name, src_ip, dst_ip, dscp, ttl, gre_type, queue, label, policer):
    """ Add ERSPAN mirror session.(Legacy support) """
    add_erspan(session_name, src_ip, dst_ip, dscp, ttl,
               gre_type=gre_type, queue=queue, label=label, policer=policer)

@mirror_session.group(cls=clicommon.AbbreviationGroup, name='erspan')
@click.pass_context
def erspan(ctx):
    """ ERSPAN mirror_session """
    pass


#
# 'add' subcommand
#

@erspan.command('add')
@click.argument('session_name', metavar='<session_name>', required=True)
@click.argument('src_ip', metavar='<src_ip>', callback=validate_ipv4_address, required=True)
@click.argument('dst_ip', metavar='<dst_ip>', callback=validate_ipv4_address,required=True)
@click.argument('dscp', metavar='<dscp>', type=DSCP_RANGE, required=True)
@click.argument('ttl', metavar='<ttl>', type=TTL_RANGE, required=True)
@click.argument('gre_type', metavar='[gre_type]', callback=validate_gre_type, required=False)
@click.argument('queue', metavar='[queue]', type=QUEUE_RANGE, required=False)
@click.argument('src_port', metavar='[src_port]', required=False)
@click.argument('direction', metavar='[direction]', required=False)
@click.option("-l", "--label", "label", callback=validate_mirror_session_label,
              help="Configures stable label to persist the hardware mirror slot across warm reboot")
@click.option('--policer',
              help="Policer used to control the rate at which frames are mirrored")
def erspan_add(session_name, src_ip, dst_ip, dscp, ttl, gre_type, queue, src_port, direction,
               label, policer):
    """ Add ERSPAN mirror session """
    add_erspan(session_name, src_ip, dst_ip, dscp, ttl,
               gre_type=gre_type, queue=queue, src_port=src_port, direction=direction,
               label=label, policer=policer)


def gather_session_info(session_info, queue=None, src_port=None, direction=None,
                        label=None, policer=None):
    if queue is not None:
        session_info['queue'] = queue

    if src_port:
        session_info['src_port'] = ",".join(split_mirror_ports(src_port))
        if not direction:
            direction = "both"
        session_info['direction'] = direction.upper()

    if label is not None:
        session_info['label'] = label

    if policer is not None:
        session_info['policer'] = policer

    return session_info


def add_erspan(session_name, src_ip, dst_ip, dscp, ttl,
               gre_type=None, queue=None, src_port=None, direction=None,
               label=None, policer=None):
    session_info = {
            "type" : "ERSPAN",
            "src_ip": src_ip,
            "dst_ip": dst_ip,
            "dscp": dscp,
            "ttl": ttl
            }

    if gre_type is not None:
        session_info['gre_type'] = gre_type

    session_info = gather_session_info(session_info, queue=queue, src_port=src_port, direction=direction,
                                       label=label, policer=policer)
    raw_src_port = session_info.get('src_port')
    ctx = click.get_current_context()

    """
    For multi-npu platforms we need to program all front asic namespaces
    """
    namespaces = multi_asic.get_all_namespaces()
    if not namespaces['front_ns']:
        config_db = ValidatedConfigDBConnector(ConfigDBConnector())
        config_db.connect()
        state_db = None
        if label:
            state_db = connect_mirror_session_state_db()
        if ADHOC_VALIDATION:
            if validate_mirror_session_config(config_db, session_name, None, raw_src_port, direction) is False:
                return
        # Capability and uniqueness are not part of validate_mirror_session_config:
        # that helper runs only when ADHOC_VALIDATION is true. YANG covers label
        # syntax, not ASIC label support or uniqueness in this namespace.
        validate_mirror_session_label_capability(ctx, state_db)
        validate_mirror_session_label_uniqueness(ctx, config_db, label)
        if raw_src_port:
            session_info['src_port'] = normalize_mirror_src_port(config_db, raw_src_port)
        try:
            config_db.set_entry("MIRROR_SESSION", session_name, session_info)
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        log_mirror_session_created(session_name, session_info)

    else:
        # Validate and write src_port only in the matching namespace
        # so ERSPAN is still available for ACL-based mirroring everywhere.
        ns_src_ports = {}
        if raw_src_port:
            front_ns_set = set(namespaces['front_ns'])
            for orig in split_mirror_ports(raw_src_port):
                if not interface_name_is_valid(None, orig):
                    ctx.fail("Source Interface {} is invalid".format(orig))
                port_ns = get_port_namespace(orig)
                if port_ns not in front_ns_set:
                    ctx.fail("Source Interface {} is not a front-panel port".format(orig))
                ns_src_ports.setdefault(port_ns, []).append(orig)

        base_session_info = {k: v for k, v in session_info.items()
                             if k not in ('src_port', 'direction')}

        per_npu_configdb = {}
        per_npu_statedb = {}
        for front_asic_namespaces in namespaces['front_ns']:
            per_npu_configdb[front_asic_namespaces] = ValidatedConfigDBConnector(
                ConfigDBConnector(use_unix_socket_path=True, namespace=front_asic_namespaces)
            )
            per_npu_configdb[front_asic_namespaces].connect()
            per_npu_statedb[front_asic_namespaces] = None
            if label:
                per_npu_statedb[front_asic_namespaces] = connect_mirror_session_state_db(front_asic_namespaces)

        ns_session_infos = {}
        for front_asic_namespaces in namespaces['front_ns']:
            ns_ports = ns_src_ports.get(front_asic_namespaces)
            if ns_ports:
                ns_src_port = ",".join(ns_ports)
                if ADHOC_VALIDATION:
                    if validate_mirror_session_config(
                        per_npu_configdb[front_asic_namespaces],
                        session_name,
                        None,
                        ns_src_port,
                        direction,
                        front_asic_namespaces,
                        front_asic_configdbs=per_npu_configdb
                    ) is False:
                        return
                ns_session_info = dict(base_session_info)
                ns_session_info['src_port'] = normalize_mirror_src_port(
                    per_npu_configdb[front_asic_namespaces], ns_src_port
                )
                ns_session_info['direction'] = session_info.get('direction', 'BOTH')
            else:
                ns_src_port = None
                if ADHOC_VALIDATION:
                    if validate_mirror_session_config(
                        per_npu_configdb[front_asic_namespaces],
                        session_name,
                        None,
                        ns_src_port,
                        direction,
                        front_asic_namespaces,
                        front_asic_configdbs=per_npu_configdb
                    ) is False:
                        return
                ns_session_info = dict(base_session_info)

            # Capability and uniqueness are not part of validate_mirror_session_config:
            # that helper runs only when ADHOC_VALIDATION is true. YANG covers label
            # syntax, not ASIC label support or uniqueness in this namespace.
            validate_mirror_session_label_capability(ctx, per_npu_statedb[front_asic_namespaces])
            validate_mirror_session_label_uniqueness(ctx, per_npu_configdb[front_asic_namespaces], label)
            ns_session_infos[front_asic_namespaces] = ns_session_info

        for front_asic_namespaces in namespaces['front_ns']:
            try:
                per_npu_configdb[front_asic_namespaces].set_entry(
                    "MIRROR_SESSION",
                    session_name,
                    ns_session_infos[front_asic_namespaces]
                )
            except ValueError as e:
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        log_mirror_session_created(session_name, session_info)

@mirror_session.group(cls=clicommon.AbbreviationGroup, name='span')
@click.pass_context
def span(ctx):
    """ SPAN mirror session """
    pass


@span.command('add')
@click.argument('session_name', metavar='<session_name>', required=True)
@click.argument('dst_port', metavar='<dst_port>', required=True)
@click.argument('src_port', metavar='[src_port]', required=False)
@click.argument('direction', metavar='[direction]', required=False)
@click.argument('queue', metavar='[queue]', type=QUEUE_RANGE, required=False)
@click.option("-l", "--label", "label", callback=validate_mirror_session_label,
              help="Configures stable label to persist the hardware mirror slot across warm reboot")
@click.option('--policer',
              help="Policer used to control the rate at which frames are mirrored")
def span_add(session_name, dst_port, src_port, direction, queue, label, policer):
    """ Add SPAN mirror session """
    add_span(session_name, dst_port,
             src_port=src_port, direction=direction, queue=queue,
             label=label, policer=policer)


def add_span(session_name, dst_port,
             src_port=None, direction=None, queue=None,
             label=None, policer=None):
    # Save original dst_port for namespace detection (before alias conversion)
    original_dst_port = dst_port

    if clicommon.get_interface_naming_mode() == "alias":
        dst_port = interface_alias_to_name(None, dst_port)
        if dst_port is None:
            click.echo("Error: Destination Interface {} is invalid".format(original_dst_port))
            return False

    session_info = {
            "type" : "SPAN",
            "dst_port": dst_port,
            }

    session_info = gather_session_info(session_info, queue=queue, src_port=src_port, direction=direction,
                                       label=label, policer=policer)
    raw_src_port = session_info.get('src_port')
    ctx = click.get_current_context()

    """
    For multi-npu platforms we need to program all front asic namespaces
    """
    namespaces = multi_asic.get_all_namespaces()
    if not namespaces['front_ns']:
        config_db = ValidatedConfigDBConnector(ConfigDBConnector())
        config_db.connect()
        state_db = None
        if label:
            state_db = connect_mirror_session_state_db()
        if ADHOC_VALIDATION:
            if validate_mirror_session_config(config_db, session_name, dst_port, raw_src_port, direction) is False:
                return
        # Capability and uniqueness are not part of validate_mirror_session_config:
        # that helper runs only when ADHOC_VALIDATION is true. YANG covers label
        # syntax, not ASIC label support or uniqueness in this namespace.
        validate_mirror_session_label_capability(ctx, state_db)
        validate_mirror_session_label_uniqueness(ctx, config_db, label)
        if raw_src_port:
            session_info['src_port'] = normalize_mirror_src_port(config_db, raw_src_port)
        try:
            config_db.set_entry("MIRROR_SESSION", session_name, session_info)
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        log_mirror_session_created(session_name, session_info)
    else:
        # Auto-detect namespace from destination port
        dst_port_namespace = get_port_namespace(original_dst_port)
        if dst_port_namespace is None:
            ctx.fail("Destination Interface {} is invalid".format(original_dst_port))
        if dst_port_namespace not in namespaces['front_ns']:
            ctx.fail("Destination Interface {} is not a front-panel port".format(original_dst_port))

        # Verify all source ports are in the same namespace as destination port.
        if src_port:
            for port in split_mirror_ports(src_port):
                port_ns = get_port_namespace(port)
                if port_ns is None:
                    ctx.fail("Source Interface {} is invalid".format(port))
                if port_ns != dst_port_namespace:
                    ctx.fail(
                        ("Source Interface {} is not on the same ASIC as "
                         "Destination Interface {}").format(port, dst_port)
                    )

        per_npu_configdb = {}
        for front_asic_namespaces in namespaces['front_ns']:
            per_npu_configdb[front_asic_namespaces] = ValidatedConfigDBConnector(
                ConfigDBConnector(use_unix_socket_path=True, namespace=front_asic_namespaces)
            )
            per_npu_configdb[front_asic_namespaces].connect()

        config_db = per_npu_configdb[dst_port_namespace]
        state_db = None
        if label:
            state_db = connect_mirror_session_state_db(dst_port_namespace)
        if ADHOC_VALIDATION:
            if validate_mirror_session_config(
                config_db,
                session_name,
                dst_port,
                raw_src_port,
                direction,
                dst_port_namespace,
                front_asic_configdbs=per_npu_configdb
            ) is False:
                return
        # Capability and uniqueness are not part of validate_mirror_session_config:
        # that helper runs only when ADHOC_VALIDATION is true. YANG covers label
        # syntax, not ASIC label support or uniqueness in this namespace.
        validate_mirror_session_label_capability(ctx, state_db)
        validate_mirror_session_label_uniqueness(ctx, config_db, label)
        if raw_src_port:
            session_info['src_port'] = normalize_mirror_src_port(config_db, raw_src_port)
        try:
            config_db.set_entry("MIRROR_SESSION", session_name, session_info)
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        log_mirror_session_created(session_name, session_info)


@mirror_session.command()
@click.argument('session_name', metavar='<session_name>', required=True)
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def remove(session_name):
    """ Delete mirror session """

    """
    For multi-npu platforms we need to program all front asic namespaces
    """
    namespaces = multi_asic.get_all_namespaces()
    ctx = click.get_current_context()
    port_mirror.validate_export_removal(
        ctx, port_mirror.config_databases(connector_factory=ConfigDBConnector), session_name)
    if not namespaces['front_ns']:
        config_db = ValidatedConfigDBConnector(ConfigDBConnector())
        config_db.connect()
        if config_db.get_entry("MIRROR_SESSION", session_name):
            try:
                config_db.set_entry("MIRROR_SESSION", session_name, None)
            except JsonPatchConflict as e:
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))
            log_mirror_session_removed(session_name)
    else:
        per_npu_configdb = {}
        session_removed = False
        for front_asic_namespaces in namespaces['front_ns']:
            per_npu_configdb[front_asic_namespaces] = ValidatedConfigDBConnector(ConfigDBConnector(use_unix_socket_path=True, namespace=front_asic_namespaces))  # noqa: E501
            per_npu_configdb[front_asic_namespaces].connect()
            if per_npu_configdb[front_asic_namespaces].get_entry("MIRROR_SESSION", session_name):
                try:
                    per_npu_configdb[front_asic_namespaces].set_entry("MIRROR_SESSION", session_name, None)
                    session_removed = True
                except JsonPatchConflict as e:
                    ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        if session_removed:
            log_mirror_session_removed(session_name)

#
# 'pfcwd' group ('config pfcwd ...')
#
@config.group(cls=clicommon.AbbreviationGroup)
def pfcwd():
    """Configure pfc watchdog """
    pass

@pfcwd.command()
@click.option('--action', '-a', type=click.Choice(['drop', 'forward', 'alert']))
@click.option('--restoration-time', '-r', type=click.IntRange(100, 60000))
@click.option('--pfc-stat-history', is_flag=True, help="Enable historical statistics tracking")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.argument('ports', nargs=-1)
@click.argument('detection-time', type=click.IntRange(100, 5000))
def start(action, restoration_time, pfc_stat_history, ports, detection_time, verbose):
    """
    Start PFC watchdog on port(s). To config all ports, use all as input.

    Example:
        config pfcwd start --action drop all 400 --restoration-time 400
    """
    cmd = ['pfcwd', 'start']

    if action:
        cmd += ['--action', str(action)]

    if ports:
        ports = set(ports) - set(['ports', 'detection-time'])
        cmd += list(ports)

    if detection_time:
        cmd += [str(detection_time)]

    if restoration_time:
        cmd += ['--restoration-time', str(restoration_time)]

    if pfc_stat_history:
        cmd += ['--pfc-stat-history']

    clicommon.run_command(cmd, display_cmd=verbose)

@pfcwd.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def stop(verbose):
    """ Stop PFC watchdog """

    cmd = ['pfcwd', 'stop']

    clicommon.run_command(cmd, display_cmd=verbose)

@pfcwd.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
# Keep in sync with the pfcwd CLI validation and sonic-pfcwd YANG model.
@click.argument('poll_interval', type=click.IntRange(100, 1000))
def interval(poll_interval, verbose):
    """ Set PFC watchdog counter polling interval (ms) """

    cmd = ['pfcwd', 'interval', str(poll_interval)]

    clicommon.run_command(cmd, display_cmd=verbose)

@pfcwd.command('counter_poll')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.argument('counter_poll', type=click.Choice(['enable', 'disable']))
def counter_poll(counter_poll, verbose):
    """ Enable/disable counter polling """

    cmd = ['pfcwd', 'counter_poll', str(counter_poll)]

    clicommon.run_command(cmd, display_cmd=verbose)

@pfcwd.command('big_red_switch')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.argument('big_red_switch', type=click.Choice(['enable', 'disable']))
def big_red_switch(big_red_switch, verbose):
    """ Enable/disable BIG_RED_SWITCH mode """

    cmd = ['pfcwd', 'big_red_switch', str(big_red_switch)]

    clicommon.run_command(cmd, display_cmd=verbose)


@pfcwd.command('pfc_stat_history')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.argument('pfc_stat_history', type=click.Choice(['enable', 'disable']))
@click.argument('ports', nargs=-1)
def pfc_stat_history(ports, pfc_stat_history, verbose):
    """ Enable/disable PFC Historical Statistics mode on ports"""

    cmd = ['pfcwd', 'pfc_stat_history', pfc_stat_history]
    ports = set(ports) - set(['ports'])
    cmd += list(ports)

    clicommon.run_command(cmd, display_cmd=verbose)


@pfcwd.command('start_default')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def start_default(verbose):
    """ Start PFC WD by default configurations  """

    cmd = ['pfcwd', 'start_default']

    clicommon.run_command(cmd, display_cmd=verbose)

#
# 'cbf' group ('config cbf ...')
#
@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def cbf(ctx):
    """CBF-related configuration tasks"""
    pass

@cbf.command('clear')
def clear():
    """Clear CBF configuration"""
    log.log_info("'cbf clear' executing...")
    _clear_cbf()

@cbf.command('reload')
@click.pass_context
@click.option(
    '--json-data', type=click.STRING,
    help="json string with additional data, valid with --dry-run option"
)
@click.option(
    '--dry_run', type=click.STRING,
    help="Dry run, writes config to the given file"
)
def reload(ctx, dry_run, json_data):
    """Reload CBF configuration"""
    log.log_info("'cbf reload' executing...")
    _clear_cbf()

    _, hwsku_path = device_info.get_paths_to_platform_and_hwsku_dirs()
    sonic_version_file = device_info.get_sonic_version_file()
    from_db = ['-d', '--write-to-db']
    if dry_run:
        from_db = ['--additional-data'] + [str(json_data)] if json_data else []

    namespace_list = [DEFAULT_NAMESPACE]
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()

    for ns in namespace_list:
        if ns is DEFAULT_NAMESPACE:
            asic_id_suffix = ""
            config_db = ConfigDBConnector()
        else:
            asic_id = multi_asic.get_asic_id_from_name(ns)
            if asic_id is None:
                click.secho(
                    "Command 'cbf reload' failed with invalid namespace '{}'".
                        format(ns),
                    fg="yellow"
                )
                raise click.Abort()
            asic_id_suffix = str(asic_id)

            config_db = ConfigDBConnector(
                use_unix_socket_path=True, namespace=ns
            )

        config_db.connect()

        cbf_template_file = os.path.join(hwsku_path, asic_id_suffix, "cbf.json.j2")
        if os.path.isfile(cbf_template_file):
            cmd_ns = [] if ns is DEFAULT_NAMESPACE else ['-n', str(ns)]
            fname = "{}{}".format(dry_run, asic_id_suffix) if dry_run else "config-db"
            command = [SONIC_CFGGEN_PATH] + cmd_ns + from_db + ['-t', '{},{}'.format(cbf_template_file, fname), '-y', str(sonic_version_file)]

            # Apply the configuration
            clicommon.run_command(command, display_cmd=True)
        else:
            click.secho("CBF definition template not found at {}".format(
                cbf_template_file
            ), fg="yellow")

#
# 'qos' group ('config qos ...')
#
@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def qos(ctx):
    """QoS-related configuration tasks"""
    pass

@qos.command('clear')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def clear(verbose):
    """Clear QoS configuration"""
    log.log_info("'qos clear' executing...")
    _clear_qos(verbose=verbose)

def _update_buffer_calculation_model(config_db, model):
    """Update the buffer calculation model into CONFIG_DB"""
    buffer_model_changed = False
    device_metadata = config_db.get_entry('DEVICE_METADATA', 'localhost')
    if device_metadata.get('buffer_model') != model:
        buffer_model_changed = True
        device_metadata['buffer_model'] = model
        config_db.set_entry('DEVICE_METADATA', 'localhost', device_metadata)
    return buffer_model_changed

@qos.command('reload')
@click.pass_context
@click.option('--ports', is_flag=False, required=False, help="List of ports that needs to be updated")
@click.option('--no-dynamic-buffer', is_flag=True, help="Disable dynamic buffer calculation")
@click.option('--no-delay', is_flag=True, hidden=True)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option(
    '--json-data', type=click.STRING,
    help="json string with additional data, valid with --dry-run option"
)
@click.option(
    '--dry_run', type=click.STRING,
    help="Dry run, writes config to the given file"
)
def reload(ctx, no_dynamic_buffer, no_delay, dry_run, json_data, ports, verbose):
    status = True
    """Reload QoS configuration"""
    if ports:
        log.log_info("'qos reload --ports {}' executing...".format(ports))
        _qos_update_ports(ctx, ports, dry_run, json_data)
        return

    log.log_info("'qos reload' executing...")
    if not dry_run:
        status = _clear_qos(delay=not no_delay, verbose=verbose)

    _, hwsku_path = device_info.get_paths_to_platform_and_hwsku_dirs()
    sonic_version_file = device_info.get_sonic_version_file()
    from_db = ['-d']
    if dry_run:
        from_db = ['--additional-data'] + [str(json_data)] if json_data else []

    namespace_list = [DEFAULT_NAMESPACE]
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()

    buffer_model_updated = False
    vendors_supporting_dynamic_buffer = ["mellanox"]

    for ns in namespace_list:
        if ns is DEFAULT_NAMESPACE:
            asic_id_suffix = ""
            config_db = ConfigDBConnector()
        else:
            asic_id = multi_asic.get_asic_id_from_name(ns)
            if asic_id is None:
                click.secho(
                    "Command 'qos reload' failed with invalid namespace '{}'".
                        format(ns),
                    fg="yellow"
                )
                raise click.Abort()
            asic_id_suffix = str(asic_id)

            config_db = ConfigDBConnector(
                use_unix_socket_path=True, namespace=ns
            )

        config_db.connect()

        if not no_dynamic_buffer and asic_type in vendors_supporting_dynamic_buffer:
            buffer_template_file = os.path.join(hwsku_path, asic_id_suffix, "buffers_dynamic.json.j2")
            buffer_model_updated |= _update_buffer_calculation_model(config_db, "dynamic")
        else:
            buffer_template_file = os.path.join(hwsku_path, asic_id_suffix, "buffers.json.j2")
            if asic_type in vendors_supporting_dynamic_buffer:
                buffer_model_updated |= _update_buffer_calculation_model(config_db, "traditional")

        if os.path.isfile(buffer_template_file):
            qos_template_file = os.path.join(
                hwsku_path, asic_id_suffix, "qos.json.j2"
            )
            if os.path.isfile(qos_template_file):
                cmd_ns = [] if ns is DEFAULT_NAMESPACE else ['-n', str(ns)]
                buffer_fname = "/tmp/cfg_buffer{}.json".format(asic_id_suffix)
                qos_fname = "/tmp/cfg_qos{}.json".format(asic_id_suffix)

                command = [SONIC_CFGGEN_PATH] + cmd_ns + from_db + [
                    '-t', '{},{}'.format(buffer_template_file, buffer_fname),
                    '-t', '{},{}'.format(qos_template_file, qos_fname),
                    '-y', sonic_version_file
                ]
                clicommon.run_command(command, display_cmd=True)

                command = [SONIC_CFGGEN_PATH] + cmd_ns + ["-j", buffer_fname, "-j", qos_fname]
                if dry_run:
                    out, rc = clicommon.run_command(command + ["--print-data"], display_cmd=True, return_cmd=True)
                    if rc != 0:
                        # clicommon.run_command does this by default when rc != 0 and return_cmd=False
                        sys.exit(rc)
                    with open("{}{}".format(dry_run, asic_id_suffix), 'w') as f:
                        json.dump(json.loads(out), f, sort_keys=True, indent=4)
                else:
                    clicommon.run_command(command + ["--write-to-db"], display_cmd=True)

            else:
                click.secho("QoS definition template not found at {}".format(
                    qos_template_file
                ), fg="yellow")
        else:
            click.secho("Buffer definition template not found at {}".format(
                buffer_template_file
            ), fg="yellow")

    if buffer_model_updated:
        print("Buffer calculation model updated, restarting swss is required to take effect")

    if not status:
        sys.exit(1)

def _qos_update_ports(ctx, ports, dry_run, json_data):
    """Reload QoS configuration"""
    _, hwsku_path = device_info.get_paths_to_platform_and_hwsku_dirs()
    sonic_version_file = device_info.get_sonic_version_file()

    portlist = ports.split(',')
    portset_to_handle = set(portlist)
    portset_handled = set()

    namespace_list = [DEFAULT_NAMESPACE]
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()

    # Tables whose key is port only
    tables_single_index = [
        'PORT_QOS_MAP',
        'BUFFER_PORT_INGRESS_PROFILE_LIST',
        'BUFFER_PORT_EGRESS_PROFILE_LIST']
    # Tables whose key is port followed by other element
    tables_multi_index = [
        'QUEUE',
        'BUFFER_PG',
        'BUFFER_QUEUE']

    if json_data:
        from_db = ['--additional-data'] + [json_data] if json_data else []
    else:
        from_db = ["-d"]

    items_to_update = {}
    config_dbs = {}

    for ns in namespace_list:
        if ns is DEFAULT_NAMESPACE:
            asic_id_suffix = ""
            config_db = ConfigDBConnector()
        else:
            asic_id = multi_asic.get_asic_id_from_name(ns)
            if asic_id is None:
                click.secho("Command 'qos update' failed with invalid namespace '{}'".format(ns), fg="yellow")
                raise click.Abort()
            asic_id_suffix = str(asic_id)

            config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=ns)

        config_db.connect()
        config_dbs[ns] = config_db
        if is_dynamic_buffer_enabled(config_db):
            buffer_template_file = os.path.join(hwsku_path, asic_id_suffix, "buffers_dynamic.json.j2")
        else:
            buffer_template_file = os.path.join(hwsku_path, asic_id_suffix, "buffers.json.j2")

        if not os.path.isfile(buffer_template_file):
            click.secho("Buffer definition template not found at {}".format(buffer_template_file), fg="yellow")
            ctx.abort()

        qos_template_file = os.path.join(hwsku_path, asic_id_suffix, "qos.json.j2")

        if not os.path.isfile(qos_template_file):
            click.secho("QoS definition template not found at {}".format(qos_template_file), fg="yellow")
            ctx.abort()

        # Remove entries first
        for table_name in tables_single_index:
            for port in portset_to_handle:
                if config_db.get_entry(table_name, port):
                    config_db.set_entry(table_name, port, None)

        for table_name in tables_multi_index:
            entries = config_db.get_keys(table_name)
            for key in entries:
                # Add support for chassis/multi-dut:
                # on a single-dut, key = ('Ethernet136', '6')
                # while on a chassis, key = ('str2-chassis-lcx-1', 'Asic0', 'Ethernet84', '5')
                for element in key:
                    if element.startswith('Eth'):
                        port = element
                        break
                assert port is not None, "Port is not found in config DB"
                if not port in portset_to_handle:
                    continue
                config_db.set_entry(table_name, '|'.join(key), None)

        cmd_ns = [] if ns is DEFAULT_NAMESPACE else ['-n', str(ns)]
        command = [SONIC_CFGGEN_PATH] + cmd_ns + from_db + ['-t', '{},config-db'.format(buffer_template_file), '-t', '{},config-db'.format(qos_template_file), '-y', sonic_version_file, '--print-data']
        jsonstr, _ = clicommon.run_command(command, display_cmd=False, return_cmd=True)

        jsondict = json.loads(jsonstr)
        port_table = jsondict.get('PORT')
        if port_table:
            ports_to_update = set(port_table.keys()).intersection(portset_to_handle)
            if not ports_to_update:
                continue
        else:
            continue

        portset_handled.update(ports_to_update)

        items_to_apply = {}

        for table_name in tables_single_index:
            table_items_rendered = jsondict.get(table_name)
            if table_items_rendered:
                for key, data in table_items_rendered.items():
                    port = key
                    if not port in ports_to_update:
                        continue
                    # Push the rendered data to config-db
                    if not items_to_apply.get(table_name):
                        items_to_apply[table_name] = {}
                    items_to_apply[table_name][key] = data

        for table_name in tables_multi_index:
            table_items_rendered = jsondict.get(table_name)
            if table_items_rendered:
                for key, data in table_items_rendered.items():
                    port = key.split('|')[0]
                    if not port in ports_to_update:
                        continue
                    # Push the result to config-db
                    if not items_to_apply.get(table_name):
                        items_to_apply[table_name] = {}
                    items_to_apply[table_name][key] = data

        # Handle CABLE_LENGTH
        # This table needs to be specially handled because the port is not the index but the field name
        # The idea is for all the entries in template, the same entries in CONFIG_DB will be merged together
        # Eg. there is entry AZURE rendered from template for ports Ethernet0, Ethernet4 with cable length "5m":
        # and entry AZURE in CONFIG_DB for ports Ethernet8, Ethernet12, Ethernet16 with cable length "40m"
        # The entry that will eventually be pushed into CONFIG_DB is
        # {"AZURE": {"Ethernet0": "5m", "Ethernet4": "5m", "Ethernet8": "40m", "Ethernet12": "40m", "Ethernet16": "40m"}}
        table_name = 'CABLE_LENGTH'
        cable_length_table = jsondict.get(table_name)
        if cable_length_table:
            for key, item in cable_length_table.items():
                cable_length_from_db = config_db.get_entry(table_name, key)
                cable_length_from_template = {}
                for port in ports_to_update:
                    cable_len = item.get(port)
                    if cable_len:
                        cable_length_from_template[port] = cable_len
                # Reaching this point,
                # - cable_length_from_template contains cable length rendered from the template, eg Ethernet0 and Ethernet4 in the above example
                # - cable_length_from_db contains cable length existing in the CONFIG_DB,
                #   eg Ethernet8, Ethernet12, and Ethernet16 in the above example

                if not items_to_apply.get(table_name):
                    items_to_apply[table_name] = {}

                if cable_length_from_db:
                    cable_length_from_db.update(cable_length_from_template)
                    items_to_apply[table_name][key] = cable_length_from_db
                else:
                    items_to_apply[table_name][key] = cable_length_from_template

        if items_to_apply:
            items_to_update[ns] = items_to_apply

        if dry_run:
            with open(dry_run + ns, "w+") as f:
                json.dump(items_to_apply, f, sort_keys=True, indent=4)
        else:
            jsonstr = json.dumps(items_to_apply)
            cmd_ns = [] if ns is DEFAULT_NAMESPACE else ['-n', str(ns)]
            command = [SONIC_CFGGEN_PATH] + cmd_ns + ['--additional-data', jsonstr, '--write-to-db']
            clicommon.run_command(command, display_cmd=False)

    if portset_to_handle != portset_handled:
        click.echo("The port(s) {} are not updated because they do not exist".format(portset_to_handle - portset_handled))

def is_dynamic_buffer_enabled(config_db):
    """Return whether the current system supports dynamic buffer calculation"""
    device_metadata = config_db.get_entry('DEVICE_METADATA', 'localhost')
    return 'dynamic' == device_metadata.get('buffer_model')

#
# 'warm_restart' group ('config warm_restart ...')
#
@config.group(cls=clicommon.AbbreviationGroup, name='warm_restart')
@click.pass_context
@click.option('-s', '--redis-unix-socket-path', help='unix socket path for redis connection')
def warm_restart(ctx, redis_unix_socket_path):
    """warm_restart-related configuration tasks"""
    # Note: redis_unix_socket_path is a path string, and the ground truth is now from database_config.json.
    # We only use it as a bool indicator on either unix_socket_path or tcp port
    use_unix_socket_path = bool(redis_unix_socket_path)
    TABLE_NAME_SEPARATOR = '|'
    prefix = 'WARM_RESTART_ENABLE_TABLE' + TABLE_NAME_SEPARATOR
    ctx.obj = {'prefix': prefix}

    asic_namespaces = multi_asic.get_namespace_list()
    all_namespaces = asic_namespaces
    if multi_asic.is_multi_asic():
        all_namespaces = [multi_asic_util.constants.DEFAULT_NAMESPACE] + asic_namespaces
    ctx.obj["all_namespaces"] = all_namespaces
    ctx.obj["asic_namespaces"] = asic_namespaces
    ctx.obj["state_db"] = {}
    ctx.obj["config_db"] = {}
    for namespace in all_namespaces:
        config_db = ConfigDBConnector(namespace=namespace, use_unix_socket_path=use_unix_socket_path)
        config_db.connect(wait_for_init=False)
        state_db = SonicV2Connector(namespace=namespace, use_unix_socket_path=use_unix_socket_path)
        state_db.connect(state_db.STATE_DB, False)
        ctx.obj["state_db"][namespace] = state_db
        ctx.obj["config_db"][namespace] = config_db


@warm_restart.command('enable')
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.argument('module', metavar='<module>', default='system', required=False)
@click.pass_context
def warm_restart_enable(ctx, namespace, module):
    if namespace is not None:
        if namespace not in ctx.obj["all_namespaces"]:
            raise click.UsageError("Invalid namespace: {}".format(namespace))
    namespaces = [namespace] if namespace is not None else ctx.obj["all_namespaces"]

    config_db = ctx.obj["config_db"][multi_asic_util.constants.DEFAULT_NAMESPACE]
    feature_table = config_db.get_table('FEATURE')
    if module != 'system' and module not in feature_table:
        sys.exit('Feature {} is unknown'.format(module))
    prefix = ctx.obj['prefix']
    _hash = '{}{}'.format(prefix, module)

    for namespace in namespaces:
        state_db = ctx.obj["state_db"][namespace]
        state_db.set(state_db.STATE_DB, _hash, 'enable', 'true')
        state_db.close(state_db.STATE_DB)


@warm_restart.command('disable')
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.argument('module', metavar='<module>', default='system', required=False)
@click.pass_context
def warm_restart_disable(ctx, namespace, module):
    if namespace is not None:
        if namespace not in ctx.obj["all_namespaces"]:
            raise click.UsageError("Invalid namespace: {}".format(namespace))
    namespaces = [namespace] if namespace is not None else ctx.obj["all_namespaces"]

    config_db = ctx.obj["config_db"][multi_asic_util.constants.DEFAULT_NAMESPACE]
    feature_table = config_db.get_table('FEATURE')
    if module != 'system' and module not in feature_table:
        sys.exit('Feature {} is unknown'.format(module))
    prefix = ctx.obj['prefix']
    _hash = '{}{}'.format(prefix, module)

    for namespace in namespaces:
        state_db = ctx.obj["state_db"][namespace]
        state_db.set(state_db.STATE_DB, _hash, 'enable', 'false')
        state_db.close(state_db.STATE_DB)


@warm_restart.command('neighsyncd_timer')
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.argument('seconds', metavar='<seconds>', required=True, type=int)
@click.pass_context
def warm_restart_neighsyncd_timer(ctx, namespace, seconds):
    if namespace is not None:
        if namespace not in ctx.obj["asic_namespaces"]:
            raise click.UsageError("Invalid namespace: {}".format(namespace))
    namespaces = [namespace] if namespace is not None else ctx.obj["asic_namespaces"]

    if ADHOC_VALIDATION:
        if seconds not in range(1, 9999):
            ctx.fail("neighsyncd warm restart timer must be in range 1-9999")

    for namespace in namespaces:
        db = ValidatedConfigDBConnector(ctx.obj["config_db"][namespace])
        try:
            db.mod_entry('WARM_RESTART', 'swss', {'neighsyncd_timer': seconds})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@warm_restart.command('bgp_timer')
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.argument('seconds', metavar='<seconds>', required=True, type=int)
@click.pass_context
def warm_restart_bgp_timer(ctx, namespace, seconds):
    if namespace is not None:
        if namespace not in ctx.obj["asic_namespaces"]:
            raise click.UsageError("Invalid namespace: {}".format(namespace))
    namespaces = [namespace] if namespace is not None else ctx.obj["asic_namespaces"]

    if ADHOC_VALIDATION:
        if seconds not in range(1, 3600):
            ctx.fail("bgp warm restart timer must be in range 1-3600")

    for namespace in namespaces:
        db = ValidatedConfigDBConnector(ctx.obj["config_db"][namespace])
        try:
            db.mod_entry('WARM_RESTART', 'bgp', {'bgp_timer': seconds})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@warm_restart.command('teamsyncd_timer')
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.argument('seconds', metavar='<seconds>', required=True, type=int)
@click.pass_context
def warm_restart_teamsyncd_timer(ctx, namespace, seconds):
    if namespace is not None:
        if namespace not in ctx.obj["asic_namespaces"]:
            raise click.UsageError("Invalid namespace: {}".format(namespace))
    namespaces = [namespace] if namespace is not None else ctx.obj["asic_namespaces"]

    if ADHOC_VALIDATION:
        if seconds not in range(1, 3600):
            ctx.fail("teamsyncd warm restart timer must be in range 1-3600")

    for namespace in namespaces:
        db = ValidatedConfigDBConnector(ctx.obj["config_db"][namespace])
        try:
            db.mod_entry('WARM_RESTART', 'teamd', {'teamsyncd_timer': seconds})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@warm_restart.command('bgp_eoiu')
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.argument('enable', metavar='<enable>', default='true', required=False, type=click.Choice(["true", "false"]))
@click.pass_context
def warm_restart_bgp_eoiu(ctx, namespace, enable):
    if namespace is not None:
        if namespace not in ctx.obj["asic_namespaces"]:
            raise click.UsageError("Invalid namespace: {}".format(namespace))
    namespaces = [namespace] if namespace is not None else ctx.obj["asic_namespaces"]

    for namespace in namespaces:
        db = ValidatedConfigDBConnector(ctx.obj["config_db"][namespace])
        try:
            db.mod_entry('WARM_RESTART', 'bgp', {'bgp_eoiu': enable})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


def vrf_add_management_vrf(config_db):
    """Enable management vrf in config DB"""

    entry = config_db.get_entry('MGMT_VRF_CONFIG', "vrf_global")
    if entry and entry['mgmtVrfEnabled'] == 'true' :
        click.echo("ManagementVRF is already Enabled.")
        return None
    try:
        config_db.mod_entry('MGMT_VRF_CONFIG', "vrf_global", {"mgmtVrfEnabled": "true"})
    except ValueError as e:
        ctx = click.get_current_context()
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


def vrf_delete_management_vrf(config_db):
    """Disable management vrf in config DB"""

    entry = config_db.get_entry('MGMT_VRF_CONFIG', "vrf_global")
    if not entry or entry['mgmtVrfEnabled'] == 'false' :
        click.echo("ManagementVRF is already Disabled.")
        return None
    try:
        config_db.mod_entry('MGMT_VRF_CONFIG', "vrf_global", {"mgmtVrfEnabled": "false"})
    except ValueError as e:
        ctx = click.get_current_context()
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def snmpagentaddress(ctx):
    """SNMP agent listening IP address, port, vrf configuration"""
    config_db = ConfigDBConnector()
    config_db.connect()
    ctx.obj = {'db': config_db}

ip_family = {4: AF_INET, 6: AF_INET6}

@snmpagentaddress.command('add')
@click.argument('agentip', metavar='<SNMP AGENT LISTENING IP Address>', required=True)
@click.option('-p', '--port', help="SNMP AGENT LISTENING PORT")
@click.option('-v', '--vrf', help="VRF Name mgmt/DataVrfName/None")
@click.pass_context
def add_snmp_agent_address(ctx, agentip, port, vrf):
    """Add the SNMP agent listening IP:Port%Vrf configuration"""

    #Construct SNMP_AGENT_ADDRESS_CONFIG table key in the format ip|<port>|<vrf>
    # Link local IP address should be provided along with zone id
    # <link_local_ip>%<zone_id> for ex fe80::1%eth0
    agent_ip_addr = agentip.split('%')[0]
    if not clicommon.is_ipaddress(agent_ip_addr):
        click.echo("Invalid IP address")
        return False
    config_db = ctx.obj['db']
    if not vrf:
        entry = config_db.get_entry('MGMT_VRF_CONFIG', "vrf_global")
        if entry and entry['mgmtVrfEnabled'] == 'true' :
            click.echo("ManagementVRF is Enabled. Provide vrf.")
            return False
    found = 0
    ip = ipaddress.ip_address(agent_ip_addr)
    for intf in netifaces.interfaces():
        ipaddresses = netifaces.ifaddresses(intf)
        if ip_family[ip.version] in ipaddresses:
            for ipaddr in ipaddresses[ip_family[ip.version]]:
                if agentip.lower() == ipaddr['addr'].lower():
                    found = 1
                    break
        if found == 1:
            break
    else:
        click.echo("IP address is not available")
        return

    key = agentip+'|'
    if port:
        key = key+port
    #snmpd does not start if we have two entries with same ip and port.
    key1 = "SNMP_AGENT_ADDRESS_CONFIG|" + key + '*'
    entry = config_db.get_keys(key1)
    if entry:
        ip_port = agentip + ":" + port
        click.echo("entry with {} already exists ".format(ip_port))
        return
    key = key+'|'
    if vrf:
        key = key+vrf
    config_db.set_entry('SNMP_AGENT_ADDRESS_CONFIG', key, {})

    #Restarting the SNMP service will regenerate snmpd.conf and rerun snmpd
    cmd="systemctl restart snmp"
    os.system (cmd)

@snmpagentaddress.command('del')
@click.argument('agentip', metavar='<SNMP AGENT LISTENING IP Address>', required=True)
@click.option('-p', '--port', help="SNMP AGENT LISTENING PORT")
@click.option('-v', '--vrf', help="VRF Name mgmt/DataVrfName/None")
@click.pass_context
def del_snmp_agent_address(ctx, agentip, port, vrf):
    """Delete the SNMP agent listening IP:Port%Vrf configuration"""

    key = agentip+'|'
    if port:
        key = key+port
    key = key+'|'
    if vrf:
        key = key+vrf
    config_db = ctx.obj['db']
    config_db.set_entry('SNMP_AGENT_ADDRESS_CONFIG', key, None)
    cmd="systemctl restart snmp"
    os.system (cmd)

@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def snmptrap(ctx):
    """SNMP Trap server configuration to send traps"""
    config_db = ConfigDBConnector()
    config_db.connect()
    ctx.obj = {'db': config_db}

@snmptrap.command('modify')
@click.argument('ver', metavar='<SNMP Version>', type=click.Choice(['1', '2', '3']), required=True)
@click.argument('serverip', metavar='<SNMP TRAP SERVER IP Address>', required=True)
@click.option('-p', '--port', help="SNMP Trap Server port, default 162", default="162")
@click.option('-v', '--vrf', help="VRF Name mgmt/DataVrfName/None", default="None")
@click.option('-c', '--comm', help="Community", default="public")
@click.pass_context
def modify_snmptrap_server(ctx, ver, serverip, port, vrf, comm):
    """Modify the SNMP Trap server configuration"""

    #SNMP_TRAP_CONFIG for each SNMP version
    config_db = ctx.obj['db']
    if ver == "1":
        #By default, v1TrapDest value in snmp.yml is "NotConfigured". Modify it.
        config_db.mod_entry('SNMP_TRAP_CONFIG', "v1TrapDest", {"DestIp": serverip, "DestPort": port, "vrf": vrf, "Community": comm})
    elif ver == "2":
        config_db.mod_entry('SNMP_TRAP_CONFIG', "v2TrapDest", {"DestIp": serverip, "DestPort": port, "vrf": vrf, "Community": comm})
    else:
        config_db.mod_entry('SNMP_TRAP_CONFIG', "v3TrapDest", {"DestIp": serverip, "DestPort": port, "vrf": vrf, "Community": comm})

    cmd="systemctl restart snmp"
    os.system (cmd)

@snmptrap.command('del')
@click.argument('ver', metavar='<SNMP Version>', type=click.Choice(['1', '2', '3']), required=True)
@click.pass_context
def delete_snmptrap_server(ctx, ver):
    """Delete the SNMP Trap server configuration"""

    config_db = ctx.obj['db']
    if ver == "1":
        config_db.mod_entry('SNMP_TRAP_CONFIG', "v1TrapDest", None)
    elif ver == "2":
        config_db.mod_entry('SNMP_TRAP_CONFIG', "v2TrapDest", None)
    else:
        config_db.mod_entry('SNMP_TRAP_CONFIG', "v3TrapDest", None)
    cmd="systemctl restart snmp"
    os.system (cmd)



#
# 'snmp' group ('config snmp ...')
#
@config.group(cls=clicommon.AbbreviationGroup, name='snmp')
@clicommon.pass_db
def snmp(db):
    """SNMP configuration tasks"""


@snmp.group(cls=clicommon.AbbreviationGroup)
@clicommon.pass_db
def community(db):
    pass


def is_valid_community_type(commstr_type):
    commstr_types = ['RO', 'RW']
    if commstr_type not in commstr_types:
        click.echo("Invalid community type.  Must be either RO or RW")
        return False
    return True


def is_valid_user_type(user_type):
    convert_user_type = {'noauthnopriv': 'noAuthNoPriv', 'authnopriv': 'AuthNoPriv', 'priv': 'Priv'}
    if user_type not in convert_user_type:
        message = ("Invalid user type.  Must be one of these one of these three "
                   "'noauthnopriv' or 'authnopriv' or 'priv'")
        click.echo(message)
        return False, message
    return True, convert_user_type[user_type]


def is_valid_auth_type(user_auth_type):
    user_auth_types = ['MD5', 'SHA', 'HMAC-SHA-2']
    if user_auth_type not in user_auth_types:
        click.echo("Invalid user authentication type. Must be one of these 'MD5', 'SHA', or 'HMAC-SHA-2'")
        return False
    if user_auth_type == 'MD5':
        # MD5 is a legacy choice; still accepted for backward compatibility.
        click.echo("Warning: MD5 authentication is a legacy choice with known cryptographic "
                   "weaknesses. Please use 'SHA' or 'HMAC-SHA-2' instead.")
    return True


def is_valid_encrypt_type(encrypt_type):
    encrypt_types = ['DES', 'AES']
    if encrypt_type not in encrypt_types:
        click.echo("Invalid user encryption type.  Must be one of these two 'DES' or 'AES'")
        return False
    return True


def snmp_community_secret_check(snmp_secret):
    excluded_special_symbols = ['@', ":"]
    if len(snmp_secret) > 32:
        click.echo("SNMP community string length should be not be greater than 32")
        click.echo("SNMP community string should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP community string length should be not be greater than 32")
        return False
    if any(char in excluded_special_symbols for char in snmp_secret):
        click.echo("SNMP community string length should be not be greater than 32")
        click.echo("SNMP community string should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP community string should not have any of these "
                   "special symbols {}".format(excluded_special_symbols))
        return False
    return True


def snmp_username_check(snmp_username):
    excluded_special_symbols = ['@', ":"]
    if len(snmp_username) > 32:
        click.echo("SNMP user {} length should be not be greater than 32 characters".format(snmp_username))
        click.echo("SNMP community string should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP user {} length should not be greater than 32 characters".format(snmp_username))
        return False
    if any(char in excluded_special_symbols for char in snmp_username):
        click.echo("SNMP user {} length should be not be greater than 32 characters".format(snmp_username))
        click.echo("SNMP community string should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP user {} should not have any of these special "
                   "symbols {}".format(snmp_username, excluded_special_symbols))
        return False
    return True


def snmp_user_secret_check(snmp_secret):
    excluded_special_symbols = ['@', ":"]
    if len(snmp_secret) < 8:
        click.echo("SNMP user password length should be at least 8 characters")
        click.echo("SNMP user password length should be not be greater than 64")
        click.echo("SNMP user password should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP user password length should be at least 8 characters")
        return False
    if len(snmp_secret) > 64:
        click.echo("SNMP user password length should be at least 8 characters")
        click.echo("SNMP user password length should be not be greater than 64")
        click.echo("SNMP user password should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP user password length should be not be greater than 64")
        return False
    if any(char in excluded_special_symbols for char in snmp_secret):
        click.echo("SNMP user password length should be at least 8 characters")
        click.echo("SNMP user password length should be not be greater than 64")
        click.echo("SNMP user password should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        click.echo("FAILED: SNMP user password should not have any of these special "
                   "symbols {}".format(excluded_special_symbols))
        return False
    return True


@community.command('add')
@click.argument('community', metavar='<snmp_community>', required=True)
@click.argument('string_type', metavar='<RO|RW>', required=True)
@clicommon.pass_db
def add_community(db, community, string_type):
    """ Add snmp community string"""
    string_type = string_type.upper()
    if ADHOC_VALIDATION:
        if not is_valid_community_type(string_type):
            sys.exit(1)
        if not snmp_community_secret_check(community):
            sys.exit(2)
        snmp_communities = db.cfgdb.get_table("SNMP_COMMUNITY")
        if community in snmp_communities:
            click.echo("SNMP community {} is already configured".format(community))
            sys.exit(3)

    config_db = ValidatedConfigDBConnector(db.cfgdb)
    try:
        config_db.set_entry('SNMP_COMMUNITY', community, {'TYPE': string_type})
        click.echo("SNMP community {} added to configuration".format(community))
    except ValueError as e:
        ctx = click.get_current_context()
        ctx.fail("SNMP community configuration failed. Error: {}".format(e))

    try:
        click.echo("Restarting SNMP service...")
        clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
        clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
    except SystemExit as e:
        click.echo("Restart service snmp failed with error {}".format(e))
        raise click.Abort()


@community.command('del')
@click.argument('community', metavar='<snmp_community>', required=True)
@clicommon.pass_db
def del_community(db, community):
    """ Delete snmp community string"""
    if ADHOC_VALIDATION:
        snmp_communities = db.cfgdb.get_table("SNMP_COMMUNITY")
        if community not in snmp_communities:
            click.echo("SNMP community {} is not configured".format(community))
            sys.exit(1)

    config_db = ValidatedConfigDBConnector(db.cfgdb)
    try:
        config_db.set_entry('SNMP_COMMUNITY', community, None)
        click.echo("SNMP community {} removed from configuration".format(community))
    except JsonPatchConflict as e:
        ctx = click.get_current_context()
        ctx.fail("SNMP community {} is not configured. Error: {}".format(community, e))

    try:
        click.echo("Restarting SNMP service...")
        clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
        clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
    except SystemExit as e:
        click.echo("Restart service snmp failed with error {}".format(e))
        raise click.Abort()


@community.command('replace')
@click.argument('current_community', metavar='<current_community_string>', required=True)
@click.argument('new_community', metavar='<new_community_string>', required=True)
@clicommon.pass_db
def replace_community(db, current_community, new_community):
    """ Replace snmp community string"""
    snmp_communities = db.cfgdb.get_table("SNMP_COMMUNITY")
    if not current_community in snmp_communities:
        click.echo("Current SNMP community {} is not configured".format(current_community))
        sys.exit(1)
    if not snmp_community_secret_check(new_community):
        sys.exit(2)
    elif new_community in snmp_communities:
        click.echo("New SNMP community {} to replace current SNMP community {} already "
                   "configured".format(new_community, current_community))
        sys.exit(3)
    else:
        string_type = snmp_communities[current_community]['TYPE']
        db.cfgdb.set_entry('SNMP_COMMUNITY', new_community, {'TYPE': string_type})
        click.echo("SNMP community {} added to configuration".format(new_community))
        db.cfgdb.set_entry('SNMP_COMMUNITY', current_community, None)
        click.echo('SNMP community {} replace community {}'.format(new_community, current_community))
        try:
            click.echo("Restarting SNMP service...")
            clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
            clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
        except SystemExit as e:
            click.echo("Restart service snmp failed with error {}".format(e))
            raise click.Abort()


@snmp.group(cls=clicommon.AbbreviationGroup)
@clicommon.pass_db
def contact(db):
    pass


@contact.command('add')
@click.argument('contact', metavar='<contact_name>', required=True)
@click.argument('contact_email', metavar='<contact_info>', required=True)
@clicommon.pass_db
def add_contact(db, contact, contact_email):
    """ Add snmp contact name and contact info """
    snmp = db.cfgdb.get_table("SNMP")
    try:
        if snmp['CONTACT']:
            click.echo("Contact already exists.  Use sudo config snmp contact modify instead")
            sys.exit(1)
        else:
            db.cfgdb.set_entry('SNMP', 'CONTACT', {contact: contact_email}) # TODO: ERROR IN YANG MODEL. Contact name is not defined as key
            click.echo("Contact name {} and contact info {} have been added to "
                       "configuration".format(contact, contact_email))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()
    except KeyError:
        if "CONTACT" not in snmp.keys():
            db.cfgdb.set_entry('SNMP', 'CONTACT', {contact: contact_email})
            click.echo("Contact name {} and contact info {} have been added to "
                       "configuration".format(contact, contact_email))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()


@contact.command('del')
@click.argument('contact', metavar='<contact_name>', required=True)
@clicommon.pass_db
def del_contact(db, contact):
    """ Delete snmp contact name and email """
    snmp = db.cfgdb.get_table("SNMP")
    try:
        if not contact in (list(snmp['CONTACT'].keys()))[0]:
            click.echo("SNMP contact {} is not configured".format(contact))
            sys.exit(1)
        else:
            db.cfgdb.set_entry('SNMP', 'CONTACT', None)
            click.echo("SNMP contact {} removed from configuration".format(contact))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()
    except KeyError:
        if "CONTACT" not in snmp.keys():
            click.echo("Contact name {} is not configured".format(contact))
            sys.exit(2)


@contact.command('modify')
@click.argument('contact', metavar='<contact>', required=True)
@click.argument('contact_email', metavar='<contact_info>', required=True)
@clicommon.pass_db
def modify_contact(db, contact, contact_email):
    """ Modify snmp contact"""
    snmp = db.cfgdb.get_table("SNMP")
    try:
        current_snmp_contact_name = (list(snmp['CONTACT'].keys()))[0]
        if current_snmp_contact_name == contact:
            current_snmp_contact_email = snmp['CONTACT'][contact]
        else:
            current_snmp_contact_email = ''
        if contact == current_snmp_contact_name and contact_email == current_snmp_contact_email:
            click.echo("SNMP contact {} {} already exists".format(contact, contact_email))
            sys.exit(1)
        elif contact == current_snmp_contact_name and contact_email != current_snmp_contact_email:
            db.cfgdb.mod_entry('SNMP', 'CONTACT', {contact: contact_email})
            click.echo("SNMP contact {} info updated to {}".format(contact, contact_email))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()
        else:
            db.cfgdb.set_entry('SNMP', 'CONTACT', None)
            db.cfgdb.set_entry('SNMP', 'CONTACT', {contact: contact_email})
            click.echo("SNMP contact {} and contact info {} updated".format(contact, contact_email))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()
    except KeyError:
        if "CONTACT" not in snmp.keys():
            click.echo("Contact name {} is not configured".format(contact))
            sys.exit(3)


@snmp.group(cls=clicommon.AbbreviationGroup)
@clicommon.pass_db
def location(db):
    pass


@location.command('add')
@click.argument('location', metavar='<location>', required=True, nargs=-1)
@clicommon.pass_db
def add_location(db, location):
    """ Add snmp location"""
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    if isinstance(location, tuple):
        location = " ".join(location)
    elif isinstance(location, list):
        location = " ".join(location)
    snmp = config_db.get_table("SNMP")
    try:
        if snmp['LOCATION']:
            click.echo("Location already exists")
            sys.exit(1)
    except KeyError:
        if "LOCATION" not in snmp.keys():
            try:
                config_db.set_entry('SNMP', 'LOCATION', {'Location': location})
                click.echo("SNMP Location {} has been added to configuration".format(location))
            except ValueError:
                ctx = click.get_current_context()
                ctx.fail("Failed to set SNMP location. Error: {}".format(e))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()


@location.command('del')
@click.argument('location', metavar='<location>', required=True, nargs=-1)
@clicommon.pass_db
def delete_location(db, location):
    """ Delete snmp location"""
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    if isinstance(location, tuple):
        location = " ".join(location)
    elif isinstance(location, list):
        location = " ".join(location)
    snmp = db.cfgdb.get_table("SNMP")
    try:
        if location == snmp['LOCATION']['Location']:
            try:
                config_db.set_entry('SNMP', 'LOCATION', None)
                click.echo("SNMP Location {} removed from configuration".format(location))
            except (ValueError, JsonPatchConflict) as e:
                ctx = click.get_current_context()
                ctx.fail("Failed to remove SNMP location from configuration. Error: {}".format(e))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()
        else:
            click.echo("SNMP Location {} does not exist.  The location is {}".format(location, snmp['LOCATION']['Location']))
            sys.exit(1)
    except KeyError:
        if "LOCATION" not in snmp.keys():
            click.echo("SNMP Location {} is not configured".format(location))
            sys.exit(2)


@location.command('modify')
@click.argument('location', metavar='<location>', required=True, nargs=-1)
@clicommon.pass_db
def modify_location(db, location):
    """ Modify snmp location"""
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    if isinstance(location, tuple):
        location = " ".join(location)
    elif isinstance(location, list):
        location = " ".join(location)
    snmp = config_db.get_table("SNMP")
    try:
        snmp_location = snmp['LOCATION']['Location']
        if location in snmp_location:
            click.echo("SNMP location {} already exists".format(location))
            sys.exit(1)
        else:
            try:
                config_db.mod_entry('SNMP', 'LOCATION', {'Location': location})
                click.echo("SNMP location {} modified in configuration".format(location))
            except ValueError as e:
                ctx = click.get_current_context()
                ctx.fail("Failed to modify SNMP location. Error: {}".format(e))
            try:
                click.echo("Restarting SNMP service...")
                clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
                clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
            except SystemExit as e:
                click.echo("Restart service snmp failed with error {}".format(e))
                raise click.Abort()
    except KeyError:
        click.echo("Cannot modify SNMP Location.  You must use 'config snmp location add command <snmp_location>'")
        sys.exit(2)


from enum import IntEnum
class SnmpUserError(IntEnum):
    NameCheckFailure = 1
    TypeNoAuthNoPrivOrAuthNoPrivOrPrivCheckFailure = 2
    RoRwCheckFailure = 3
    NoAuthNoPrivHasAuthType = 4
    AuthTypeMd5OrShaOrHmacsha2IsMissing = 5
    AuthTypeMd5OrShaOrHmacsha2Failure = 6
    AuthPasswordMissing = 7
    AuthPasswordFailsComplexityRequirements = 8
    EncryptPasswordNotAllowedWithAuthNoPriv = 9
    EncryptTypeDesOrAesIsMissing = 10
    EncryptTypeFailsComplexityRequirements = 11
    EncryptPasswordMissingFailure = 12
    EncryptPasswordFailsComplexityRequirements = 13
    UserAlreadyConfigured = 14


@snmp.group(cls=clicommon.AbbreviationGroup)
@clicommon.pass_db
def user(db):
    pass


@user.command('add')
@click.argument('user', metavar='<snmp_user>', required=True)
@click.argument('user_type', metavar='<noAuthNoPriv|AuthNoPriv|Priv>', required=True)
@click.argument('user_permission_type', metavar='<RO|RW>', required=True)
@click.argument('user_auth_type', metavar='<MD5|SHA|HMAC-SHA-2>', required=False)
@click.argument('user_auth_password', metavar='<auth_password>', required=False)
@click.argument('user_encrypt_type', metavar='<DES|AES>', required=False)
@click.argument('user_encrypt_password', metavar='<encrypt_password>', required=False)
@clicommon.pass_db
def add_user(db, user, user_type, user_permission_type, user_auth_type, user_auth_password, user_encrypt_type,
             user_encrypt_password):
    """ Add snmp user"""
    if not snmp_username_check(user):
        sys.exit(SnmpUserError.NameCheckFailure)
    user_type = user_type.lower()
    user_type_info = is_valid_user_type(user_type)
    if not user_type_info[0]:
        sys.exit(SnmpUserError.TypeNoAuthNoPrivOrAuthNoPrivOrPrivCheckFailure)
    user_type = user_type_info[1]
    user_permission_type = user_permission_type.upper()
    if not is_valid_community_type(user_permission_type):
        sys.exit(SnmpUserError.RoRwCheckFailure)
    if user_type == "noAuthNoPriv":
        if user_auth_type:
            click.echo("User auth type not used with 'noAuthNoPriv'.  Please use 'AuthNoPriv' or 'Priv' instead")
            sys.exit(SnmpUserError.NoAuthNoPrivHasAuthType)
    else:
        if not user_auth_type:
            click.echo("User auth type is missing.  Must be MD5, SHA, or HMAC-SHA-2")
            sys.exit(SnmpUserError.AuthTypeMd5OrShaOrHmacsha2IsMissing)
        if user_auth_type:
            user_auth_type = user_auth_type.upper()
            if not is_valid_auth_type(user_auth_type):
                sys.exit(SnmpUserError.AuthTypeMd5OrShaOrHmacsha2Failure)
            elif not user_auth_password:
                click.echo("User auth password is missing")
                sys.exit(SnmpUserError.AuthPasswordMissing)
            elif user_auth_password:
                if not snmp_user_secret_check(user_auth_password):
                    sys.exit(SnmpUserError.AuthPasswordFailsComplexityRequirements)
        if user_type == "AuthNoPriv":
            if user_encrypt_type:
                click.echo("User encrypt type not used with 'AuthNoPriv'.  Please use 'Priv' instead")
                sys.exit(SnmpUserError.EncryptPasswordNotAllowedWithAuthNoPriv)
        elif user_type == "Priv":
            if not user_encrypt_type:
                click.echo("User encrypt type is missing.  Must be DES or AES")
                sys.exit(SnmpUserError.EncryptTypeDesOrAesIsMissing)
            if user_encrypt_type:
                user_encrypt_type = user_encrypt_type.upper()
                if not is_valid_encrypt_type(user_encrypt_type):
                    sys.exit(SnmpUserError.EncryptTypeFailsComplexityRequirements)
                elif not user_encrypt_password:
                    click.echo("User encrypt password is missing")
                    sys.exit(SnmpUserError.EncryptPasswordMissingFailure)
                elif user_encrypt_password:
                    if not snmp_user_secret_check(user_encrypt_password):
                        sys.exit(SnmpUserError.EncryptPasswordFailsComplexityRequirements)
    snmp_users = db.cfgdb.get_table("SNMP_USER")
    if user in snmp_users.keys():
        click.echo("SNMP user {} is already configured".format(user))
        sys.exit(SnmpUserError.UserAlreadyConfigured)
    else:
        if not user_auth_type:
            user_auth_type = ''
        if not user_auth_password:
            user_auth_password = ''
        if not user_encrypt_type:
            user_encrypt_type = ''
        if not user_encrypt_password:
            user_encrypt_password = ''
        db.cfgdb.set_entry('SNMP_USER', user, {'SNMP_USER_TYPE': user_type,
                                               'SNMP_USER_PERMISSION': user_permission_type,
                                               'SNMP_USER_AUTH_TYPE': user_auth_type,
                                               'SNMP_USER_AUTH_PASSWORD': user_auth_password,
                                               'SNMP_USER_ENCRYPTION_TYPE': user_encrypt_type,
                                               'SNMP_USER_ENCRYPTION_PASSWORD': user_encrypt_password})
        click.echo("SNMP user {} added to configuration".format(user))
        try:
            click.echo("Restarting SNMP service...")
            clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
            clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
        except SystemExit as e:
            click.echo("Restart service snmp failed with error {}".format(e))
            raise click.Abort()


@user.command('del')
@click.argument('user', metavar='<snmp_user>', required=True)
@clicommon.pass_db
def del_user(db, user):
    """ Del snmp user"""
    snmp_users = db.cfgdb.get_table("SNMP_USER")
    if user not in snmp_users:
        click.echo("SNMP user {} is not configured".format(user))
        sys.exit(1)
    else:
        db.cfgdb.set_entry('SNMP_USER', user, None)
        click.echo("SNMP user {} removed from configuration".format(user))
        try:
            click.echo("Restarting SNMP service...")
            clicommon.run_command(['systemctl', 'reset-failed', 'snmp.service'], display_cmd=False)
            clicommon.run_command(['systemctl', 'restart', 'snmp.service'], display_cmd=False)
        except SystemExit as e:
            click.echo("Restart service snmp failed with error {}".format(e))
            raise click.Abort()


#
# 'bmp' group ('config bmp ...')
#
@config.group()
@clicommon.pass_db
def bmp(db):
    """BMP-related configuration"""
    pass


#
# common function to update bmp config table
#
@clicommon.pass_db
def update_bmp_table(db, table_name, value):
    log.log_info(f"'bmp {value} {table_name}' executing...")
    bmp_table = db.cfgdb.get_table('BMP')
    if not bmp_table:
        bmp_table = {'table': {table_name: value}}
    else:
        bmp_table['table'][table_name] = value
    db.cfgdb.mod_entry('BMP', 'table', bmp_table['table'])


#
# 'enable' subgroup ('config bmp enable ...')
#
@bmp.group()
@clicommon.pass_db
def enable(db):
    """Enable BMP table dump """
    pass


#
# 'bgp-neighbor-table' command ('config bmp enable bgp-neighbor-table')
#
@enable.command('bgp-neighbor-table')
@clicommon.pass_db
def enable_bgp_neighbor_table(db):
    update_bmp_table('bgp_neighbor_table', 'true')


#
# 'bgp-rib-out-table' command ('config bmp enable bgp-rib-out-table')
#
@enable.command('bgp-rib-out-table')
@clicommon.pass_db
def enable_bgp_rib_out_table(db):
    update_bmp_table('bgp_rib_out_table', 'true')


#
# 'bgp-rib-in-table' command ('config bmp enable bgp-rib-in-table')
#
@enable.command('bgp-rib-in-table')
@clicommon.pass_db
def enable_bgp_rib_in_table(db):
    update_bmp_table('bgp_rib_in_table', 'true')


#
# 'disable' subgroup ('config bmp disable ...')
#
@bmp.group()
@clicommon.pass_db
def disable(db):
    """Disable BMP table dump """
    pass


#
# 'bgp-neighbor-table' command ('config bmp disable bgp-neighbor-table')
#
@disable.command('bgp-neighbor-table')
@clicommon.pass_db
def disable_bgp_neighbor_table(db):
    update_bmp_table('bgp_neighbor_table', 'false')


#
# 'bgp-rib-out-table' command ('config bmp disable bgp-rib-out-table')
#
@disable.command('bgp-rib-out-table')
@clicommon.pass_db
def diable_bgp_rib_out_table(db):
    update_bmp_table('bgp_rib_out_table', 'false')


#
# 'bgp-rib-in-table' command ('config bmp disable bgp-rib-in-table')
#
@disable.command('bgp-rib-in-table')
@clicommon.pass_db
def disable_bgp_rib_in_table(db):
    update_bmp_table('bgp_rib_in_table', 'false')


#
# 'bgp' group ('config bgp ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
def bgp():
    """BGP-related configuration tasks"""
    pass



# BGP module extensions
config.commands['bgp'].add_command(bgp_cli.DEVICE_GLOBAL)
config.commands['bgp'].add_command(bgp_cli.AGGREGATE_ADDRESS)

#
# 'shutdown' subgroup ('config bgp shutdown ...')
#

@bgp.group(cls=clicommon.AbbreviationGroup)
def shutdown():
    """Shut down BGP session(s)"""
    pass

# 'all' subcommand
@shutdown.command()
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def all(verbose):
    """Shut down all BGP sessions
       In the case of Multi-Asic platform, we shut only the EBGP sessions with external neighbors.
    """
    log.log_info("'bgp shutdown all' executing...")
    namespaces = [DEFAULT_NAMESPACE]

    if multi_asic.is_multi_asic():
        ns_list = multi_asic.get_all_namespaces()
        namespaces = ns_list['front_ns']

    # Connect to CONFIG_DB in linux host (in case of single ASIC) or CONFIG_DB in all the
    # namespaces (in case of multi ASIC) and do the specified "action" on the BGP neighbor(s)
    for namespace in namespaces:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
        config_db.connect()
        bgp_neighbor_ip_list = _get_all_neighbor_ipaddresses(config_db)
        for ipaddress in bgp_neighbor_ip_list:
            _change_bgp_session_status_by_addr(config_db, ipaddress, 'down', verbose)

# 'neighbor' subcommand
@shutdown.command()
@click.argument('ipaddr_or_hostname', metavar='<ipaddr_or_interface_or_hostname>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def neighbor(ipaddr_or_hostname, verbose):
    """Shut down BGP session by neighbor IP address, interface name or hostname.
       User can specify either internal or external BGP neighbor to shutdown
    """
    log.log_info("'bgp shutdown neighbor {}' executing...".format(ipaddr_or_hostname))
    namespaces = [DEFAULT_NAMESPACE]
    found_neighbor = False

    if multi_asic.is_multi_asic():
        ns_list = multi_asic.get_all_namespaces()
        namespaces = ns_list['front_ns'] + ns_list['back_ns']

    # Connect to CONFIG_DB in linux host (in case of single ASIC) or CONFIG_DB in all the
    # namespaces (in case of multi ASIC) and do the specified "action" on the BGP neighbor(s)
    for namespace in namespaces:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
        config_db.connect()
        if _change_bgp_session_status(config_db, ipaddr_or_hostname, 'down', verbose):
            found_neighbor = True

    if not found_neighbor:
        click.get_current_context().fail("Could not locate neighbor '{}'".format(ipaddr_or_hostname))

@bgp.group(cls=clicommon.AbbreviationGroup)
def startup():
    """Start up BGP session(s)"""
    pass

# 'all' subcommand
@startup.command()
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def all(verbose):
    """Start up all BGP sessions
       In the case of Multi-Asic platform, we startup only the EBGP sessions with external neighbors.
    """
    log.log_info("'bgp startup all' executing...")
    namespaces = [DEFAULT_NAMESPACE]

    if multi_asic.is_multi_asic():
        ns_list = multi_asic.get_all_namespaces()
        namespaces = ns_list['front_ns']

    # Connect to CONFIG_DB in linux host (in case of single ASIC) or CONFIG_DB in all the
    # namespaces (in case of multi ASIC) and do the specified "action" on the BGP neighbor(s)
    for namespace in namespaces:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
        config_db.connect()
        bgp_neighbor_ip_list = _get_all_neighbor_ipaddresses(config_db)
        for ipaddress in bgp_neighbor_ip_list:
            _change_bgp_session_status_by_addr(config_db, ipaddress, 'up', verbose)

# 'neighbor' subcommand
@startup.command()
@click.argument('ipaddr_or_hostname', metavar='<ipaddr_or_interface_or_hostname>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def neighbor(ipaddr_or_hostname, verbose):
    """Start up BGP session by neighbor IP address, interface name or hostname.
       User can specify either internal or external BGP neighbor to startup
    """
    log.log_info("'bgp startup neighbor {}' executing...".format(ipaddr_or_hostname))
    namespaces = [DEFAULT_NAMESPACE]
    found_neighbor = False

    if multi_asic.is_multi_asic():
        ns_list = multi_asic.get_all_namespaces()
        namespaces = ns_list['front_ns'] + ns_list['back_ns']

    # Connect to CONFIG_DB in linux host (in case of single ASIC) or CONFIG_DB in all the
    # namespaces (in case of multi ASIC) and do the specified "action" on the BGP neighbor(s)
    for namespace in namespaces:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
        config_db.connect()
        if _change_bgp_session_status(config_db, ipaddr_or_hostname, 'up', verbose):
            found_neighbor = True

    if not found_neighbor:
        click.get_current_context().fail("Could not locate neighbor '{}'".format(ipaddr_or_hostname))

#
# 'remove' subgroup ('config bgp remove ...')
#

@bgp.group(cls=clicommon.AbbreviationGroup)
def remove():
    "Remove BGP neighbor configuration from the device"
    pass

@remove.command('neighbor')
@click.argument('neighbor_ip_or_hostname', metavar='<neighbor_ip_or_hostname>', required=True)
def remove_neighbor(neighbor_ip_or_hostname):
    """Deletes BGP neighbor configuration of given hostname or ip from devices
       User can specify either internal or external BGP neighbor to remove
    """
    namespaces = [DEFAULT_NAMESPACE]
    removed_neighbor = False

    if multi_asic.is_multi_asic():
        ns_list = multi_asic.get_all_namespaces()
        namespaces = ns_list['front_ns'] + ns_list['back_ns']

    # Connect to CONFIG_DB in linux host (in case of single ASIC) or CONFIG_DB in all the
    # namespaces (in case of multi ASIC) and do the specified "action" on the BGP neighbor(s)
    for namespace in namespaces:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=namespace)
        config_db.connect()
        if _remove_bgp_neighbor_config(config_db, neighbor_ip_or_hostname):
            removed_neighbor = True

    if not removed_neighbor:
        click.get_current_context().fail("Could not locate neighbor '{}'".format(neighbor_ip_or_hostname))

#
# 'interface' group ('config interface ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
# TODO add "hidden=True if this is a single ASIC platform, once we have click 7.0 in all branches.
@click.option('-n', '--namespace', help='Namespace name',
             required=True if multi_asic.is_multi_asic() else False, type=click.Choice(multi_asic.get_namespace_list()))
@click.pass_context
def interface(ctx, namespace):
    """Interface-related configuration tasks"""
    # Set namespace to default_namespace if it is None.
    if namespace is None:
        namespace = DEFAULT_NAMESPACE
    config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=str(namespace))
    config_db.connect()
    ctx.obj = {'config_db': config_db, 'namespace': str(namespace)}


@config.group(cls=clicommon.AliasedGroup, name='switch-fast-linkup', context_settings=CONTEXT_SETTINGS)
@click.pass_context
def switch_fast_linkup_group(ctx):
    """Configure fast link-up global configuration parameters"""
    pass


# 'global' subcommand
@switch_fast_linkup_group.command(name='global')
@click.option('--polling-time', type=int, required=False, help='Polling time (sec)')
@click.option('--guard-time', type=int, required=False, help='Guard time (sec)')
@click.option('--ber', '--ber-threshold', type=int, required=False, help='BER threshold exponent (e.g., 12 for 1e-12)')
@clicommon.pass_db
def switch_fast_linkup_global_cmd(db, polling_time, guard_time, ber):
    """Configure global fast link-up feature parameters"""
    if polling_time is None and guard_time is None and ber is None:
        raise click.UsageError('Failed to configure fast link-up global: no options are provided')
    # Read capability and ranges from STATE_DB for validation
    state_db = db.db.STATE_DB
    cap_tbl = db.db.get_all(state_db, 'SWITCH_CAPABILITY|switch') or {}
    if cap_tbl.get('FAST_LINKUP_CAPABLE', 'false') != 'true':
        raise click.ClickException('Fast link-up is not supported on this platform')

    poll_range_str = cap_tbl.get('FAST_LINKUP_POLLING_TIMER_RANGE')
    guard_range_str = cap_tbl.get('FAST_LINKUP_GUARD_TIMER_RANGE')
    if not poll_range_str or not guard_range_str:
        raise click.ClickException('Fast link-up capability ranges are not defined on this platform')

    poll_range = poll_range_str.split(',')
    guard_range = guard_range_str.split(',')

    data = {}
    if polling_time is not None:
        if not (int(poll_range[0]) <= int(polling_time) <= int(poll_range[1])):
            raise click.ClickException('polling_time {} out of supported range [{}, {}]'.format(
                polling_time, poll_range[0], poll_range[1]))
        data['polling_time'] = str(polling_time)
    if guard_time is not None:
        if not (int(guard_range[0]) <= int(guard_time) <= int(guard_range[1])):
            raise click.ClickException('guard_time {} out of supported range [{}, {}]'.format(
                guard_time, guard_range[0], guard_range[1]))
        data['guard_time'] = str(guard_time)
    if ber is not None:
        if int(ber) < 1 or int(ber) > 255:
            raise click.ClickException('ber_threshold {} out of supported range [1, 255]'.format(ber))
        data['ber_threshold'] = str(ber)
    try:
        db.cfgdb.mod_entry('SWITCH_FAST_LINKUP', 'GLOBAL', data)

        log.log_notice('Configured fast link-up global: {}'.format(data))
    except Exception as e:
        log.log_error('Failed to configure fast link-up global: {}'.format(str(e)))
        raise SystemExit(1)


# 'fast-linkup' subcommand
@interface.command('fast-linkup')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('mode', metavar='<enabled|disabled>', required=True, type=click.Choice(['enabled', 'disabled']))
@click.option('-v', '--verbose', is_flag=True, help='Enable verbose output')
@click.pass_context
def fast_linkup(ctx, interface_name, mode, verbose):
    """Enable/disable fast link-up on an interface"""
    config_db = ctx.obj['config_db']
    namespace = ctx.obj.get('namespace', DEFAULT_NAMESPACE)

    if clicommon.get_interface_naming_mode() == 'alias':
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            raise click.ClickException("'interface_name' is None!")
    if not interface_name_is_valid(config_db, interface_name):
        raise click.ClickException('Interface name is invalid. Please enter a valid interface name')

    # Read capability from STATE_DB for validation
    db = Db()
    state_db = db.db_clients.get(namespace, db.db)
    cap_tbl = state_db.get_all(state_db.STATE_DB, 'SWITCH_CAPABILITY|switch') or {}
    if cap_tbl.get('FAST_LINKUP_CAPABLE', 'false') != 'true':
        raise click.ClickException('Fast link-up is not supported on this platform')

    log.log_info("'interface fast-linkup {} {}' executing...".format(interface_name, mode))
    if namespace is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-fl', str(mode)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-fl', str(mode), '-n', str(namespace)]
    if verbose:
        command += ['-vv']
    clicommon.run_command(command, display_cmd=verbose)


#
# 'startup' subcommand
#

@interface.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.pass_context
def startup(ctx, interface_name):
    """Start up interface"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    intf_fs = get_interface_names_in_namespace(ctx, interface_name)
    log.log_info("'interface startup {}' executing...".format(interface_name))
    for intf in intf_fs:
        table_name = get_port_table_name(intf)
        if not table_name:
            continue
        config_db.mod_entry(table_name, intf, {"admin_status": "up"})

#
# 'shutdown' subcommand
#

@interface.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.pass_context
def shutdown(ctx, interface_name):
    """Shut down interface"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    intf_fs = get_interface_names_in_namespace(ctx, interface_name)
    log.log_info("'interface shutdown {}' executing...".format(interface_name))
    for intf in intf_fs:
        table_name = get_port_table_name(intf)
        if not table_name:
            continue
        config_db.mod_entry(table_name, intf, {"admin_status": "down"})

#
# 'sys-mac' group ('config interface sys-mac ...')
#


@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def sys_mac(ctx):
    pass


@sys_mac.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('sys_mac', metavar='<sys_mac>', required=True)
@click.pass_context
def add_pc_sys_id_mac(ctx, interface_name, sys_mac):
    """Add System Mac"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])

    if not is_portchannel_name_valid(interface_name):
        ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                 .format(interface_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))
    if is_portchannel_present_in_db(config_db, interface_name) is False:
        ctx.fail("{} is not present.".format(interface_name))
    else:
        try:
            gateway_mac = netaddr.EUI(sys_mac)
        except Exception:
            ctx.fail(f'System MAC address {sys_mac} format is not valid.')
        if (gateway_mac.words[0] & 0b01):
            ctx.fail(f'System MAC address {sys_mac} is multicast, only unicast allowed.')

        # Update frr first to ensure FRR config succeeds before modifying CONFIG_DB
        port_id = port_id_from_if_name(interface_name)
        cmd = ['sudo', 'vtysh', '-c', 'configure terminal', '-c', 'interface {}'.format(interface_name)]
        evpn_es_tbl = config_db.get_entry('EVPN_ETHERNET_SEGMENT', interface_name)
        if evpn_es_tbl and 'type' in evpn_es_tbl and evpn_es_tbl['type'] == 'TYPE_3_MAC_BASED':
            if port_id is None:
                ctx.fail(f"Cannot extract port ID from interface name '{interface_name}'")
            cmd.append('-c')
            cmd.append('evpn mh es-id {}'.format(port_id))
            cmd.append('-c')
            cmd.append('evpn mh es-sys-mac {}'.format(sys_mac))
            run_vtysh_command(cmd, ctx)

        try:
            # Only write to CONFIG_DB after FRR update succeeds
            config_db.mod_entry("PORTCHANNEL", interface_name, {'system_mac': sys_mac})
        except (ValueError, JsonPatchConflict) as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@sys_mac.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('sys_mac', metavar='<sys_mac>', required=True)
@click.pass_context
def del_pc_sys_id_mac(ctx, interface_name, sys_mac):
    """Del System Mac"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])
    if not is_portchannel_name_valid(interface_name):
        ctx.fail("{} is invalid!, name should have prefix '{}' and suffix '{}'"
                 .format(interface_name, CFG_PORTCHANNEL_PREFIX, CFG_PORTCHANNEL_NO))
    if is_portchannel_present_in_db(config_db, interface_name) is False:
        ctx.fail("{} is not present.".format(interface_name))
    else:
        entry = dict(config_db.get_entry("PORTCHANNEL", interface_name))
        conf_sys_mac = None
        if 'system_mac' in entry:
            conf_sys_mac = entry['system_mac']
            del entry['system_mac']
        if conf_sys_mac and conf_sys_mac == sys_mac:
            # Update frr first to ensure FRR config succeeds before modifying CONFIG_DB
            cmd = ['sudo', 'vtysh', '-c', 'configure terminal', '-c', 'interface {}'.format(interface_name)]
            evpn_es_tbl = config_db.get_entry('EVPN_ETHERNET_SEGMENT', interface_name)
            if evpn_es_tbl and 'type' in evpn_es_tbl and evpn_es_tbl['type'] == 'TYPE_3_MAC_BASED':
                cmd.append('-c')
                cmd.append('no evpn mh es-sys-mac')
                run_vtysh_command(cmd, ctx)

            try:
                # Only write to CONFIG_DB after FRR update succeeds
                config_db.set_entry("PORTCHANNEL", interface_name, entry)
            except (ValueError, JsonPatchConflict) as e:
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        else:
            ctx.fail("For {} sys-mac is not present or different value is configured.".format(interface_name))

#
# 'speed' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interface_speed', metavar='<interface_speed>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def speed(ctx, interface_name, interface_speed, verbose):
    """Set interface speed"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    log.log_info("'interface speed {} {}' executing...".format(interface_name, interface_speed))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-s', str(interface_speed)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-s', str(interface_speed), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'link-training' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('mode', metavar='<mode>', required=True, type=click.Choice(["on", "off"]))
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def link_training(ctx, interface_name, mode, verbose):
    """Set interface link training mode"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    log.log_info("'interface link-training {} {}' executing...".format(interface_name, mode))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-lt', str(mode)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-lt', str(mode), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'autoneg' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('mode', metavar='<mode>', required=True, type=click.Choice(["enabled", "disabled"]))
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def autoneg(ctx, interface_name, mode, verbose):
    """Set interface auto negotiation mode"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    log.log_info("'interface autoneg {} {}' executing...".format(interface_name, mode))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-an', str(mode)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-an', str(mode), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'adv-speeds' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('speed_list', metavar='<speed_list>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def advertised_speeds(ctx, interface_name, speed_list, verbose):
    """Set interface advertised speeds"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    log.log_info("'interface advertised_speeds {} {}' executing...".format(interface_name, speed_list))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-S', str(speed_list)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-S', str(speed_list), '-n', ctx.obj['namespace']]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'interface-type' subcommand
#

@interface.command(name='type')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interface_type_value', metavar='<interface_type_value>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def interface_type(ctx, interface_name, interface_type_value, verbose):
    """Set interface type"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    log.log_info("'interface interface_type {} {}' executing...".format(interface_name, interface_type_value))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-t', str(interface_type_value)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-t', str(interface_type_value), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'advertised-interface-types' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interface_type_list', metavar='<interface_type_list>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def advertised_types(ctx, interface_name, interface_type_list, verbose):
    """Set interface advertised types"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    log.log_info("'interface advertised_interface_types {} {}' executing...".format(interface_name, interface_type_list))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-T', str(interface_type_list)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-T', str(interface_type_list), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'breakout' subcommand
#

@interface.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('mode', required=True, type=click.STRING, shell_complete=_get_breakout_options)
@click.option('-f', '--force-remove-dependencies', is_flag=True,  help='Clear all dependencies internally first.')
@click.option('-l', '--load-predefined-config', is_flag=True,  help='load predefied user configuration (alias, lanes, speed etc) first.')
@click.option('-y', '--yes', is_flag=True, callback=_abort_if_false, expose_value=False, prompt='Do you want to Breakout the port, continue?')
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.pass_context
def breakout(ctx, interface_name, mode, verbose, force_remove_dependencies, load_predefined_config):
    """ Set interface breakout mode """
    breakout_cfg_file = device_info.get_path_to_port_config_file()

    if not os.path.isfile(breakout_cfg_file) or not breakout_cfg_file.endswith('.json'):
        click.secho("[ERROR] Breakout feature is not available without platform.json file", fg='red')
        raise click.Abort()

    # Get the config_db connector
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])

    target_brkout_mode = mode

    # Get current breakout mode
    cur_brkout_dict = config_db.get_table('BREAKOUT_CFG')
    if len(cur_brkout_dict) == 0:
        click.secho("[ERROR] BREAKOUT_CFG table is NOT present in CONFIG DB", fg='red')
        raise click.Abort()

    if interface_name not in cur_brkout_dict.keys():
        click.secho("[ERROR] {} interface is NOT present in BREAKOUT_CFG table of CONFIG DB".format(interface_name), fg='red')
        raise click.Abort()

    cur_brkout_mode = cur_brkout_dict[interface_name]["brkout_mode"]

    # Validate Interface and Breakout mode
    if not _validate_interface_mode(ctx, breakout_cfg_file, interface_name, mode, cur_brkout_mode):
        raise click.Abort()

    """ Interface Deletion Logic """
    # Get list of interfaces to be deleted
    del_ports = get_child_ports(interface_name, cur_brkout_mode, breakout_cfg_file)
    del_intf_dict = {intf: del_ports[intf]["speed"] for intf in del_ports}

    if del_intf_dict:
        click.echo("\nPorts to be deleted : \n {}".format(json.dumps(del_intf_dict, indent=4)))
    else:
        click.secho("[ERROR] del_intf_dict is None! No interfaces are there to be deleted", fg='red')
        raise click.Abort()

    """ Interface Addition Logic """
    # Get list of interfaces to be added
    add_ports = get_child_ports(interface_name, target_brkout_mode, breakout_cfg_file)
    add_intf_dict = {intf: add_ports[intf]["speed"] for intf in add_ports}

    if add_intf_dict:
        click.echo("Ports to be added : \n {}".format(json.dumps(add_intf_dict, indent=4)))
    else:
        click.secho("[ERROR] port_dict is None!", fg='red')
        raise click.Abort()

    # validate all del_ports before calling breakOutPort
    for intf in del_intf_dict.keys():
        if not interface_name_is_valid(config_db, intf):
            click.secho("[ERROR] Interface name {} is invalid".format(intf))
            raise click.Abort()

    port_dict = {}
    for intf in add_intf_dict:
        if intf in add_ports:
            port_dict[intf] = add_ports[intf]

    # writing JSON object
    with open('new_port_config.json', 'w') as f:
        json.dump(port_dict, f, indent=4)

    # Start Iteration with Dy Port BreakOut Config Mgmt
    try:
        """ Load config for the commands which are capable of change in config DB """
        cm = load_ConfigMgmt(verbose)

        """ Delete all ports if forced else print dependencies using ConfigMgmt API """
        final_delPorts = [intf for intf in del_intf_dict]
        """ Warn user if tables without yang models exist and have final_delPorts """
        breakout_warnUser_extraTables(cm, final_delPorts, confirm=True)

        # Create a dictionary containing all the added ports with its capabilities like alias, lanes, speed etc.
        portJson = dict(); portJson['PORT'] = port_dict

        # breakout_Ports will abort operation on failure, So no need to check return
        breakout_Ports(cm, delPorts=final_delPorts, portJson=portJson, force=force_remove_dependencies,
                       loadDefConfig=load_predefined_config, verbose=verbose)

        # Set Current Breakout mode in config DB
        brkout_cfg_keys = config_db.get_keys('BREAKOUT_CFG')
        if interface_name not in  brkout_cfg_keys:
            click.secho("[ERROR] {} is not present in 'BREAKOUT_CFG' Table!".format(interface_name), fg='red')
            raise click.Abort()
        try:
            config_db.set_entry("BREAKOUT_CFG", interface_name, {'brkout_mode': target_brkout_mode})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        click.secho("Breakout process got successfully completed."
                    .format(interface_name), fg="cyan", underline=True)
        click.echo("Please note loaded setting will be lost after system reboot. To preserve setting, run `config save`.")

    except Exception as e:
        click.secho("Failed to break out Port. Error: {}".format(str(e)), fg='magenta')

        sys.exit(1)

def _get_all_mgmtinterface_keys():
    """Returns list of strings containing mgmt interface keys
    """
    config_db = ConfigDBConnector()
    config_db.connect()
    return list(config_db.get_table('MGMT_INTERFACE').keys())


#
# 'mtu' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interface_mtu', metavar='<interface_mtu>', required=True, type=click.IntRange(68, 9216))
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def mtu(ctx, interface_name, interface_mtu, verbose):
    """Set interface mtu"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']
    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    portchannel_member_table = config_db.get_table('PORTCHANNEL_MEMBER')
    if interface_is_in_portchannel(portchannel_member_table, interface_name):
        ctx.fail("'interface_name' is in portchannel!")

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-m', str(interface_mtu)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-m', str(interface_mtu), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)

#
# 'tpid' subcommand
#

@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interface_tpid', metavar='<interface_tpid>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def tpid(ctx, interface_name, interface_tpid, verbose):
    """Set interface tpid"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']
    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-tp', str(interface_tpid)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-tp', str(interface_tpid), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)


@interface.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interface_fec', metavar='<interface_fec>', required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
def fec(ctx, interface_name, interface_fec, verbose):
    """Set interface fec"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-f', str(interface_fec)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-f', str(interface_fec), '-n', str(ctx.obj['namespace'])]

    if verbose:
        command += ["-vv"]
    clicommon.run_command(command, display_cmd=verbose)


#
# EVPN interface commands
#
EVPN_ES_TABLE = 'EVPN_ETHERNET_SEGMENT'
EVPN_ES_DF_PREF_MIN = 1
EVPN_ES_DF_PREF_DEFAULT = 32767
EVPN_ES_DF_PREF_MAX = 65535
EVPN_ESI_NUM_BYTES = 10


def is_reserved_esi(esi_str):
    reserved = False

    if esi_str == "00:00:00:00:00:00:00:00:00:00":
        reserved = True
    elif esi_str.lower() == "ff:ff:ff:ff:ff:ff:ff:ff:ff:ff":
        reserved = True

    return reserved


def parse_esi_input(ctx, esi_input_strs):
    esi_args = {'df_pref': str(EVPN_ES_DF_PREF_DEFAULT)}

    if esi_input_strs[0] == 'auto-system-mac':
        esi_args['type'] = 'TYPE_3_MAC_BASED'
        esi_args['esi'] = 'AUTO'
    elif ':' in esi_input_strs[0]:
        if is_reserved_esi(esi_input_strs[0]):
            ctx.fail("Not allowed to configure a reserved ESI")

        esi_bytes = esi_input_strs[0].split(':')
        if len(esi_bytes) != EVPN_ESI_NUM_BYTES:
            ctx.fail(f"Failed to parse manual ESI {esi_input_strs[0]}")
        try:
            type_byte = int(esi_bytes[0], 16)
        except Exception as e:
            ctx.fail(f"Failed to parse ESI byte '{esi_bytes[0]}' - {e}")
        if type_byte != 0:
            ctx.fail(f"Manual ESI must start with type 0, got {esi_bytes[0]}")
        for byte in esi_bytes:
            try:
                parsed_byte = int(byte, 16)
            except Exception as e:
                ctx.fail(f"Failed to parse ESI byte '{byte}' - {e}")
            if parsed_byte > 0xFF:
                ctx.fail(f"'Byte' {byte} is > 255")
            if not re.fullmatch(r'[0-9a-fA-F]{2}', byte):
                ctx.fail(f"Failed to parse ESI byte '{byte}'")

        esi_args['type'] = 'TYPE_0_OPERATOR_CONFIGURED'
        esi_args['esi'] = esi_input_strs[0].lower()
    else:
        ctx.fail(f"Unknown ESI type {esi_input_strs[0]}")

    return esi_args


def port_id_from_if_name(if_name):
    """Extract the numeric port identifier from an interface name.
    Returns a string of digits (with any underscores removed) if the
    interface name matches the expected pattern, otherwise returns None.
    """
    port_id_re = re.compile(r'[a-zA-Z]+(?P<port_id>[0-9_]+)')
    match = port_id_re.search(if_name)
    if not match:
        return None
    port_id_group = match.group('port_id')
    if port_id_group:
        return port_id_group.replace('_', '')
    return None


def run_vtysh_command(cmd, ctx=None):
    """
    Run a vtysh command.
    If a Click context is provided, capture the return code/output and
    surface failures via ctx.fail() instead of exiting abruptly.
    When no context is provided, preserve the original behavior of
    clicommon.run_command(), which may call sys.exit() on error.
    """
    if ctx is None:
        # Preserve existing behavior for callers that don't use Click ctx
        return clicommon.run_command(cmd)
    output, rc = clicommon.run_command(cmd, return_cmd=True, ignore_error=True)
    if rc != 0:
        message = output if output else f"Command '{cmd}' failed with return code {rc}"
        ctx.fail(message)
    return output


def check_if_same_manual_esi_exists(ctx, esi_args, es_data):
    if esi_args['type'] == 'TYPE_0_OPERATOR_CONFIGURED':
        for es_intf_name, es_intf_data in es_data.items():
            if esi_args['esi'].lower() == es_intf_data.get('esi', '').lower():
                ctx.fail(f"The ESI '{esi_args['esi']}' is already in use by '{es_intf_name}'")


def is_valid_df_pref(df_pref):
    """
    Validate that the DF preference is an integer within the allowed range.
    Returns True if df_pref can be parsed as an integer and is between
    EVPN_ES_DF_PREF_MIN and EVPN_ES_DF_PREF_MAX (inclusive), otherwise False.
    """
    try:
        df_pref_int = int(df_pref)
    except (ValueError, TypeError):
        return False
    return df_pref_int in range(EVPN_ES_DF_PREF_MIN, EVPN_ES_DF_PREF_MAX + 1)

#
# 'evpn-esi' group ('config interface evpn-esi ...')
#


@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def evpn_esi(ctx):
    """Set EVPN ES interface attributes"""
    pass


@evpn_esi.command('add')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('esi_type', metavar='<esi_type>', required=True)
def add_evpn_es(ctx, interface_name, esi_type):
    """Add EVPN ES"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])

    es_data = config_db.get_table(EVPN_ES_TABLE)

    if clicommon.get_interface_naming_mode() == "alias":
        alias_name = interface_name
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail(f"The interface alias '{alias_name}' was not found!")

    if interface_name in es_data:
        ctx.fail(f"EVPN Ethernet segment {interface_name} already configured.")

    esi_args = parse_esi_input(ctx, [esi_type])

    check_if_same_manual_esi_exists(ctx, esi_args, es_data)

    try:
        # Update frr first to ensure FRR config succeeds before modifying CONFIG_DB
        port_id = port_id_from_if_name(interface_name)
        cmd = ['sudo', 'vtysh', '-c', 'configure terminal', '-c', 'interface {}'.format(interface_name)]
        esi_type = esi_args['type']
        if esi_type == 'TYPE_0_OPERATOR_CONFIGURED' and esi_args['esi']:
            cmd.append('-c')
            cmd.append('evpn mh es-id {}'.format(esi_args['esi']))
        elif esi_type == 'TYPE_3_MAC_BASED':
            if port_id is None:
                ctx.fail(f"Cannot extract port ID from interface name '{interface_name}'")
            cmd.append('-c')
            cmd.append('evpn mh es-id {}'.format(port_id))
            po_table = config_db.get_entry('PORTCHANNEL', interface_name)
            if po_table and 'system_mac' in po_table:
                cmd.append('-c')
                cmd.append('evpn mh es-sys-mac {}'.format(po_table['system_mac']))
        run_vtysh_command(cmd, ctx)

        # Only write to CONFIG_DB after FRR update succeeds
        config_db.set_entry(EVPN_ES_TABLE, interface_name, esi_args)
    except (ValueError, JsonPatchConflict) as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@evpn_esi.command('del')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
def del_evpn_es(ctx, interface_name):
    """Del EVPN ES"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])

    if clicommon.get_interface_naming_mode() == "alias":
        alias_name = interface_name
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail(f"The interface alias '{alias_name}' was not found!")

    evpn_es_keys = config_db.get_keys(EVPN_ES_TABLE)
    if interface_name not in evpn_es_keys:
        ctx.fail(f"EVPN Ethernet Segment '{interface_name}' does not exist")

    try:
        # Update frr first to ensure FRR config succeeds before modifying CONFIG_DB
        cmd = ['sudo', 'vtysh', '-c', 'configure terminal', '-c', 'interface {}'.format(interface_name)]
        cmd.append('-c')
        cmd.append('no evpn mh es-sys-mac')
        cmd.append('-c')
        cmd.append('no evpn mh es-df-pref')
        cmd.append('-c')
        cmd.append('no evpn mh es-id')
        run_vtysh_command(cmd, ctx)

        # Only delete from CONFIG_DB after FRR update succeeds
        config_db.set_entry(EVPN_ES_TABLE, interface_name, None)
    except JsonPatchConflict as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@interface.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('df_pref', metavar='<df_pref>', required=True)
@click.pass_context
def evpn_df_pref(ctx, interface_name, df_pref):
    """Set EVPN ES DF Preference"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])

    es_keys = config_db.get_keys(EVPN_ES_TABLE)

    if clicommon.get_interface_naming_mode() == "alias":
        alias_name = interface_name
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail(f"The interface alias '{alias_name}' was not found!")

    if interface_name not in es_keys:
        ctx.fail(f"EVPN Ethernet segment {interface_name} does not exist")

    if not is_valid_df_pref(df_pref):
        ctx.fail(
            f"EVPN Ethernet Segment {interface_name} - DF Preference {df_pref} is not valid. "
            f"Valid values are {EVPN_ES_DF_PREF_MIN}-{EVPN_ES_DF_PREF_MAX}."
        )

    try:
        # Update frr first to ensure FRR config succeeds before modifying CONFIG_DB
        cmd = ['sudo', 'vtysh', '-c', 'configure terminal', '-c', 'interface {}'.format(interface_name)]
        cmd.append('-c')
        cmd.append('evpn mh es-df-pref {}'.format(int(df_pref)))
        run_vtysh_command(cmd, ctx)

        # Only write to CONFIG_DB after FRR update succeeds
        config_db.mod_entry(EVPN_ES_TABLE, interface_name, {'df_pref': str(df_pref)})
    except (ValueError, JsonPatchConflict) as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'ip' subgroup ('config interface ip ...')
#

@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def ip(ctx):
    """Set IP interface attributes"""
    pass

def validate_vlan_exists(db,text):
    data = db.get_table('VLAN')
    keys = list(data.keys())
    return text in keys
#
# 'add' subcommand
#


@ip.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument("ip_addr", metavar="<ip_addr>", required=True)
@click.argument('gw', metavar='<default gateway IP address>', required=False)
@click.option('--secondary', "-s", is_flag=True, default=False)
@click.pass_context
def add_interface_ip(ctx, interface_name, ip_addr, gw, secondary):
    """Add an IP address towards the interface"""
    # Get the config_db connector
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    try:
        ip_address = ipaddress.ip_interface(ip_addr)
    except ValueError as err:
        ctx.fail("IP address is not valid: {}".format(err))

    if interface_name == 'eth0':

        # Configuring more than 1 IPv4 or more than 1 IPv6 address fails.
        # Allow only one IPv4 and only one IPv6 address to be configured for IPv6.
        # If a row already exist, overwrite it (by doing delete and add).
        mgmtintf_key_list = _get_all_mgmtinterface_keys()

        for key in mgmtintf_key_list:
            # For loop runs for max 2 rows, once for IPv4 and once for IPv6.
            # No need to capture the exception since the ip_addr is already validated earlier
            current_ip = ipaddress.ip_interface(key[1])
            if (ip_address.version == current_ip.version):
                # If user has configured IPv4/v6 address and the already available row is also IPv4/v6, delete it here.
                config_db.set_entry("MGMT_INTERFACE", ("eth0", key[1]), None)

        # Set the new row with new value
        if not gw:
            config_db.set_entry("MGMT_INTERFACE", (interface_name, str(ip_address)), {"NULL": "NULL"})
        else:
            config_db.set_entry("MGMT_INTERFACE", (interface_name, str(ip_address)), {"gwaddr": gw})

        return

    table_name = get_interface_table_name(interface_name)
    if table_name == "":
        ctx.fail(f"{interface_name} is not valid. Valid names [Ethernet/PortChannel/Vlan/Loopback]")

    # Add a validation to check this interface is in routed mode before
    # assigning an IP address to it. For sub-interfaces, check that the base
    # interface is in the right mode

    base_interface_name = interface_name

    # Handle short name
    match = re.search(r'\d', interface_name)
    if match:
        index = match.start()
        intf_type = interface_name[:index]
        intf_val = interface_name[index:]
        if intf_type == "Eth":
            intf_type = "Ethernet"
        elif intf_type == "Po":
            intf_type = "PortChannel"
        base_interface_name = intf_type + intf_val

    base_table_name = table_name
    if table_name == "VLAN_SUB_INTERFACE":
        interface_name_parts = base_interface_name.split(".")
        base_interface_name = interface_name_parts[0] if len(interface_name_parts) >= 2 else interface_name
        base_table_name = get_interface_table_name(base_interface_name)
        if base_table_name == "":
            ctx.fail(f"{interface_name} is not valid. Valid names [Ethernet/PortChannel/Vlan/Loopback]")

    portchannel_member_table = config_db.get_table('PORTCHANNEL_MEMBER')
    if interface_is_in_portchannel(portchannel_member_table, base_interface_name):
        ctx.fail(f"{base_interface_name} is configured as a member of portchannel.")

    # Add a validation to check this interface is not a member in vlan before
    vlan_member_table = config_db.get_table('VLAN_MEMBER')
    if (interface_is_in_vlan(vlan_member_table, base_interface_name)):
        ctx.fail("Interface {} is a member of vlan\nAborting!".format(base_interface_name))
        return

    if base_table_name == "INTERFACE" or base_table_name == "PORTCHANNEL_INTERFACE":
        if clicommon.is_valid_port(config_db, base_interface_name):
            is_port = True
        elif clicommon.is_valid_portchannel(config_db, base_interface_name):
            is_port = False
        else:
            ctx.fail("Interface {} does not exist".format(interface_name))

        interface_mode = None
        if is_port:
            interface_data = config_db.get_entry('PORT', base_interface_name)
        else:
            interface_data = config_db.get_entry('PORTCHANNEL', base_interface_name)

        if "mode" in interface_data:
            interface_mode = interface_data["mode"]

        if interface_mode == "trunk" or interface_mode == "access":
            click.echo("Interface {} is in {} mode and needs to be in routed mode!".format(
                interface_name, interface_mode))
            return

    if table_name == "VLAN_INTERFACE":
        if not validate_vlan_exists(config_db, interface_name):
            ctx.fail(f"Error: {interface_name} does not exist. Vlan must be created before adding an IP address")
            return

    interface_entry = config_db.get_entry(table_name, interface_name)
    if len(interface_entry) == 0:
        if table_name == "VLAN_SUB_INTERFACE":
            config_db.set_entry(table_name, interface_name, {"admin_status": "up"})
        else:
            config_db.set_entry(table_name, interface_name, {"NULL": "NULL"})

    if secondary:
        # We update the secondary flag only in case of VLAN Interface.
        if table_name == "VLAN_INTERFACE":
            vlan_interface_table = config_db.get_table(table_name)
            contains_primary = False
            for key, value in vlan_interface_table.items():
                if not isinstance(key, tuple):
                    continue
                name, prefix = key
                if name == interface_name and "secondary" not in value:
                    contains_primary = True
            if contains_primary:
                config_db.set_entry(table_name, (interface_name, str(ip_address)), {"secondary": "true"})
            else:
                ctx.fail("Primary for the interface {} is not set, so skipping adding the interface"
                         .format(interface_name))
    else:
        config_db.set_entry(table_name, (interface_name, str(ip_address)), {"NULL": "NULL"})

#
# 'del' subcommand
#

@ip.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument("ip_addr", metavar="<ip_addr>", required=True)
@click.pass_context
def remove(ctx, interface_name, ip_addr):
    """Remove an IP address from the interface"""
    # Get the config_db connector
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])
    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    try:
        ip_address = ipaddress.ip_interface(ip_addr)
    except ValueError as err:
        ctx.fail("IP address is not valid: {}".format(err))

    if interface_name == 'eth0':
        config_db.set_entry("MGMT_INTERFACE", (interface_name, str(ip_address)), None)
        return

    table_name = get_interface_table_name(interface_name)
    if table_name == "":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan/Loopback]")
    interface_addresses = get_interface_ipaddresses(config_db, interface_name)
    # If we deleting the last IP entry of the interface, check whether a static route present for the RIF
    # before deleting the entry and also the RIF.
    if interface_addresses == {ip_address}:
        # Check both IPv4 and IPv6 routes.
        ip_versions = [ "ip", "ipv6"]
        for ip_ver in ip_versions:
            # Compete the command and ask Zebra to return the routes.
            # Scopes of all VRFs will be checked.
            cmd = "show {} route vrf all static".format(ip_ver)
            if multi_asic.is_multi_asic():
                output = bgp_util.run_bgp_command(cmd, ctx.obj['namespace'])
            else:
                output = bgp_util.run_bgp_command(cmd)
            # If there is output data, check is there a static route,
            # bound to the interface.  Works with sub-interfaces as
            # "." is treated as part of the name (avoids Ethernet0 matching
            # Ethernet0.10) and digits are not truncated (avoids Ethernet24
            # matching Ethernet240).
            if output != "":
                intf_pattern = re.compile(
                    r'(?<![\w.]){}(?![\w.])'.format(re.escape(interface_name)))
                if intf_pattern.search(output):
                    ctx.fail(
                        "Cannot remove the last IP entry of interface {}."
                        " A static {} route is still bound to the RIF."
                        .format(interface_name, ip_ver))
    if multi_asic.is_multi_asic():
        command = ['sudo', 'ip', 'netns', 'exec', str(ctx.obj['namespace']), 'ip', 'neigh', 'flush', 'dev', str(interface_name), str(ip_address)]
    else:
        command = ['ip', 'neigh', 'flush', 'dev', str(interface_name), str(ip_address)]
    clicommon.run_command(command)
    remove_router_interface_ip_address(config_db, interface_name, ip_address)
    interface_addresses = get_interface_ipaddresses(config_db, interface_name)
    if len(interface_addresses) == 0 and is_interface_bind_to_vrf(config_db, interface_name) is False and get_intf_ipv6_link_local_mode(ctx, interface_name, table_name) != "enable":
        if table_name != "VLAN_SUB_INTERFACE":
            config_db.set_entry(table_name, interface_name, None)

#
# 'loopback-action' subcommand
#

@ip.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('action', metavar='<action>', required=True)
@click.pass_context
def loopback_action(ctx, interface_name, action):
    """Set IP interface loopback action"""
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail('Interface {} is invalid'.format(interface_name))

    if not clicommon.is_interface_in_config_db(config_db, interface_name):
        ctx.fail('Interface {} is not an IP interface'.format(interface_name))

    allowed_actions = ['drop', 'forward']
    if action not in allowed_actions:
        ctx.fail('Invalid action')

    table_name = get_interface_table_name(interface_name)
    config_db.mod_entry(table_name, interface_name, {"loopback_action": action})

#
# 'dhcp-mitigation-rate' subgroup ('config interface dhcp-mitigation-rate ...')
#


@interface.group(cls=clicommon.AbbreviationGroup, name='dhcp-mitigation-rate')
@click.pass_context
def dhcp_mitigation_rate(ctx):
    """Set interface DHCP rate limit attribute"""
    pass

#
# 'add' subcommand
#


@dhcp_mitigation_rate.command(name='add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('packet_rate', metavar='<DHCP packet rate>', required=True, type=int)
@click.pass_context
@clicommon.pass_db
def add_dhcp_mitigation_rate(db, ctx, interface_name, packet_rate):
    """Add a new DHCP mitigation rate on an interface"""
    # Get the config_db connector
    config_db = ValidatedConfigDBConnector(db.cfgdb)

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)

    if clicommon.is_valid_port(config_db, interface_name):
        pass
    elif clicommon.is_valid_portchannel(config_db, interface_name):
        ctx.fail("{} is a PortChannel!".format(interface_name))
    else:
        ctx.fail("{} does not exist".format(interface_name))

    if packet_rate <= 0:
        ctx.fail("DHCP rate limit is not valid. \nIt must be greater than 0.")

    port_data = config_db.get_entry('PORT', interface_name)

    if 'dhcp_rate_limit' in port_data:
        rate = port_data["dhcp_rate_limit"]
    else:
        rate = '0'

    if rate != '0':
        ctx.fail("{} has DHCP rate limit configured. \nRemove it to add new DHCP rate limit.".format(interface_name))

    try:
        config_db.mod_entry('PORT', interface_name, {"dhcp_rate_limit": "{}".format(str(packet_rate))})
    except ValueError as e:
        ctx.fail("{} invalid or does not exist. Error: {}".format(interface_name, e))

#
# 'del' subcommand
#


@dhcp_mitigation_rate.command(name='del')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('packet_rate', metavar='<DHCP packet rate>', required=True, type=int)
@click.pass_context
@clicommon.pass_db
def del_dhcp_mitigation_rate(db, ctx, interface_name, packet_rate):
    """Delete an existing DHCP mitigation rate on an interface"""
    # Get the config_db connector
    config_db = ValidatedConfigDBConnector(db.cfgdb)

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)

    if clicommon.is_valid_port(config_db, interface_name):
        pass
    elif clicommon.is_valid_portchannel(config_db, interface_name):
        ctx.fail("{} is a PortChannel!".format(interface_name))
    else:
        ctx.fail("{} does not exist".format(interface_name))

    if packet_rate <= 0:
        ctx.fail("DHCP rate limit is not valid. \nIt must be greater than 0.")

    port_data = config_db.get_entry('PORT', interface_name)

    if 'dhcp_rate_limit' in port_data:
        rate = port_data["dhcp_rate_limit"]
    else:
        rate = '0'

    if rate != str(packet_rate):
        ctx.fail("{} DHCP rate limit does not exist on {}.".format(packet_rate, interface_name))

    port_data["dhcp_rate_limit"] = "0"

    try:
        config_db.mod_entry('PORT', interface_name, {"dhcp_rate_limit": "0"})
    except ValueError as e:
        ctx.fail("{} invalid or does not exist. Error: {}".format(interface_name, e))

#
# buffer commands and utilities
#
def buffer_objects_map_check_legality(ctx, db, interface_name, input_map, is_new_id, is_pg):
    """
    Tool function to check whether input_map is legal.
    Three checking performed:
    1. Whether the input_map is legal: pgs are in range [0-7]
    2. Whether the input_map overlaps an existing pg in the port
    """
    def _parse_object_id(idsmap):
        """
        Tool function to parse the idsmap
        Args:
            idsmap: string containing object IDs map, like 3-4 or 7
        Return:
            The upper and lower bound. In case the idsmap is illegal, it returns None, None
        Example:
            3-4 => 3, 4
            7   => 7
            3-  => None, None
        """
        try:
            match = re.search("^([0-9]+)(-[0-9]+)?$", idsmap)
            lower = int(match.group(1))
            if match.group(2):
                upper = int(match.group(2)[1:])
            else:
                upper = lower
        except Exception:
            lower, upper = None, None

        return lower, upper

    config_db = db.cfgdb
    object_name = "priority group" if is_pg else "queue"

    try:
        # Fetch maximum object id from STATE_DB
        state_db = db.db
        field_name = 'max_priority_groups' if is_pg else 'max_queues'

        _hash = 'BUFFER_MAX_PARAM_TABLE|{}'.format(interface_name)
        buffer_max_params = state_db.get_all(state_db.STATE_DB, _hash)
        maximum_id = int(buffer_max_params.get(field_name)) - 1
    except Exception:
        ctx.fail("Unable to fetch {} from {} in STATE_DB".format(field_name, _hash))

    lower, upper = _parse_object_id(input_map)
    if not upper or not lower or upper < lower or lower < 0 or upper > maximum_id:
        ctx.fail("Buffer {} {} is not valid.".format(object_name, input_map))

    # Check overlapping.
    # To configure a new PG which is overlapping an existing one is not allowed
    # For example, to add '5-6' while '3-5' existing is illegal
    existing_object_maps = config_db.get_table("BUFFER_PG" if is_pg else "BUFFER_QUEUE")
    if not is_new_id:
        if not (interface_name, input_map) in existing_object_maps.keys():
            ctx.fail("Buffer {} {} doesn't exist".format(object_name, input_map))
        return

    for k, v in existing_object_maps.items():
        port, existing_object_map = k
        if port == interface_name:
            existing_lower, existing_upper = _parse_object_id(existing_object_map)
            if existing_upper < lower or existing_lower > upper:
                # new and existing pgs disjoint, legal
                pass
            else:
                ctx.fail("Buffer {} {} overlaps with existing {} {}".format(object_name, input_map, object_name, existing_object_map))


def update_buffer_object(db, interface_name, object_map, override_profile, is_pg, add=True):
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    ctx = click.get_current_context()

    # Check whether port is legal
    ports = config_db.get_entry("PORT", interface_name)
    if not ports:
        ctx.fail("Port {} doesn't exist".format(interface_name))

    buffer_table = "BUFFER_PG" if is_pg else "BUFFER_QUEUE"

    # Check whether object_map is legal
    # Check whether there is other lossless profiles configured on the interface
    buffer_objects_map_check_legality(ctx, db, interface_name, object_map, add, is_pg)

    # All checking passed
    if override_profile:
        profile_dict = config_db.get_entry("BUFFER_PROFILE", override_profile)
        if not profile_dict:
            ctx.fail("Profile {} doesn't exist".format(override_profile))
        pool_name = profile_dict.get("pool")
        if not pool_name:
            ctx.fail("Profile {} is invalid".format(override_profile))
        pool_dict = config_db.get_entry("BUFFER_POOL", pool_name)
        pool_dir = pool_dict.get("type")
        expected_dir = "ingress" if is_pg else "egress"
        if pool_dir != expected_dir:
            ctx.fail("Type of pool {} referenced by profile {} is wrong".format(pool_name, override_profile))
        if is_pg:
            if not 'xoff' in profile_dict.keys() and 'size' in profile_dict.keys():
                ctx.fail("Profile {} doesn't exist or isn't a lossless profile".format(override_profile))
        try:
            config_db.set_entry(buffer_table, (interface_name, object_map), {"profile": override_profile})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        try:
            config_db.set_entry(buffer_table, (interface_name, object_map), {"profile": "NULL"})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))

    if is_pg:
        adjust_pfc_enable(ctx, db, interface_name, object_map, True)


def remove_buffer_object_on_port(db, interface_name, buffer_object_map, is_pg=True):
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    ctx = click.get_current_context()

    # Check whether port is legal
    ports = config_db.get_entry("PORT", interface_name)
    if not ports:
        ctx.fail("Port {} doesn't exist".format(interface_name))

    # Remove all dynamic lossless PGs on the port
    buffer_table = "BUFFER_PG" if is_pg else "BUFFER_QUEUE"
    existing_buffer_objects = config_db.get_table(buffer_table)
    removed = False
    for k, v in existing_buffer_objects.items():
        port, existing_buffer_object = k
        if port == interface_name and (not buffer_object_map or buffer_object_map == existing_buffer_object):
            referenced_profile = v.get('profile')
            if referenced_profile and referenced_profile == 'ingress_lossy_profile':
                if buffer_object_map:
                    ctx.fail("Lossy PG {} can't be removed".format(buffer_object_map))
                else:
                    continue
            try:
                config_db.set_entry(buffer_table, (interface_name, existing_buffer_object), None)
            except JsonPatchConflict as e:
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))
            if is_pg:
                adjust_pfc_enable(ctx, db, interface_name, buffer_object_map, False)
            removed = True
    if not removed:
        object_name = "lossless priority group" if is_pg else "queue"
        if buffer_object_map:
            ctx.fail("No specified {} {} found on port {}".format(object_name, buffer_object_map, interface_name))
        else:
            ctx.fail("No {} found on port {}".format(object_name, interface_name))


def adjust_pfc_enable(ctx, db, interface_name, pg_map, add):
    config_db = ValidatedConfigDBConnector(db.cfgdb)

    # Fetch the original pfc_enable
    qosmap = config_db.get_entry("PORT_QOS_MAP", interface_name)
    pfc_enable = qosmap.get("pfc_enable")

    pfc_set = set()
    if pfc_enable:
        for priority in pfc_enable.split(","):
            pfc_set.add(int(priority))

    if pg_map:
        lower_bound = int(pg_map[0])
        upper_bound = int(pg_map[-1])

        for priority in range(lower_bound, upper_bound + 1):
            if add:
                pfc_set.add(priority)
            elif priority in pfc_set:
                pfc_set.remove(priority)

        empty_set = set()
        pfc_enable = ""
        if not pfc_set.issubset(empty_set):
            for priority in pfc_set:
                pfc_enable += str(priority) + ","
    elif not add:
        # Remove all
        pfc_enable = ""
    else:
        ctx.fail("Try to add empty priorities")

    qosmap["pfc_enable"] = pfc_enable[:-1]
    try:
        config_db.set_entry("PORT_QOS_MAP", interface_name, qosmap)
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


#
# 'buffer' subgroup ('config interface buffer ...')
#
@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def buffer(ctx):
    """Set or clear buffer configuration"""
    config_db = ctx.obj["config_db"]
    if not is_dynamic_buffer_enabled(config_db):
        ctx.fail("This command can only be executed on a system with dynamic buffer enabled")


#
# 'priority_group' subgroup ('config interface buffer priority_group ...')
#
@buffer.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def priority_group(ctx):
    """Set or clear buffer configuration"""
    pass


#
# 'lossless' subgroup ('config interface buffer priority_group lossless ...')
#
@priority_group.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def lossless(ctx):
    """Set or clear lossless PGs"""
    pass


#
# 'add' subcommand
#
@lossless.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('pg_map', metavar='<pg_map>', required=True)
@click.argument('override_profile', metavar='<override_profile>', required=False)
@clicommon.pass_db
def add_pg(db, interface_name, pg_map, override_profile):
    """Set lossless PGs for the interface"""
    update_buffer_object(db, interface_name, pg_map, override_profile, True)


#
# 'set' subcommand
#
@lossless.command('set')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('pg_map', metavar='<pg_map>', required=True)
@click.argument('override_profile', metavar='<override_profile>', required=False)
@clicommon.pass_db
def set_pg(db, interface_name, pg_map, override_profile):
    """Set lossless PGs for the interface"""
    update_buffer_object(db, interface_name, pg_map, override_profile, True, False)


#
# 'remove' subcommand
#
@lossless.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('pg_map', metavar='<pg_map', required=False)
@clicommon.pass_db
def remove_pg(db, interface_name, pg_map):
    """Clear lossless PGs for the interface"""
    remove_buffer_object_on_port(db, interface_name, pg_map)


#
# 'queue' subgroup ('config interface buffer queue ...')
#
@buffer.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def queue(ctx):
    """Set or clear buffer configuration"""
    pass


#
# 'add' subcommand
#
@queue.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('queue_map', metavar='<queue_map>', required=True)
@click.argument('buffer_profile', metavar='<buffer_profile>', required=True)
@clicommon.pass_db
def add_queue(db, interface_name, queue_map, buffer_profile):
    """Set lossless QUEUEs for the interface"""
    update_buffer_object(db, interface_name, queue_map, buffer_profile, False)


#
# 'set' subcommand
#
@queue.command('set')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('queue_map', metavar='<queue_map>', required=True)
@click.argument('buffer_profile', metavar='<buffer_profile>', required=True)
@clicommon.pass_db
def set_queue(db, interface_name, queue_map, buffer_profile):
    """Set lossless QUEUEs for the interface"""
    update_buffer_object(db, interface_name, queue_map, buffer_profile, False, False)


#
# 'remove' subcommand
#
@queue.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('queue_map', metavar='<queue_map>', required=False)
@clicommon.pass_db
def remove_queue(db, interface_name, queue_map):
    """Clear lossless QUEUEs for the interface"""
    remove_buffer_object_on_port(db, interface_name, queue_map, False)


#
# 'cable_length' subcommand
#

@interface.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('length', metavar='<length>', required=True)
@click.pass_context
def cable_length(ctx, interface_name, length):
    """Set interface cable length"""
    config_db = ValidatedConfigDBConnector(ctx.obj["config_db"])

    if not is_dynamic_buffer_enabled(config_db):
        ctx.fail("This command can only be supported on a system with dynamic buffer enabled")

    if ADHOC_VALIDATION:
        # Check whether port is legal
        ports = config_db.get_entry("PORT", interface_name)
        if not ports:
            ctx.fail("Port {} doesn't exist".format(interface_name))

        try:
            assert "m" == length[-1]
        except Exception:
            ctx.fail("Invalid cable length. Should be in format <num>m, like 300m".format(cable_length))

    keys = config_db.get_keys("CABLE_LENGTH")

    cable_length_set = {}
    cable_length_set[interface_name] = length
    try:
        config_db.mod_entry("CABLE_LENGTH", keys[0], cable_length_set)
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'transceiver' subgroup ('config interface transceiver ...')
#

@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def transceiver(ctx):
    """SFP transceiver configuration"""
    pass

#
# 'frequency' subcommand ('config interface transceiver frequency ...')
#
@transceiver.command()
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('frequency', metavar='<frequency>', required=True, type=int)
def frequency(ctx, interface_name, frequency):
    """Set transceiver (only for 400G-ZR) frequency"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if interface_name_is_valid(config_db, interface_name) is False:
        ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

    log.log_info("{} Setting transceiver frequency {} GHz".format(interface_name, frequency))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-F', str(frequency)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-F', str(frequency), '-n', str(ctx.obj['namespace'])]

    clicommon.run_command(command)


@transceiver.command('tx_power')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('tx-power', metavar='<tx-power>', required=True, type=float)
def tx_power(ctx, interface_name, tx_power):
    """Set transciever (only for 400G-ZR) Tx laser power.

    For negative values, you must insert ``--`` before the value so that
    Click treats it as a positional argument instead of an option. For example:

      config interface transceiver tx_power Ethernet0 -- -11
    """

    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if interface_name_is_valid(config_db, interface_name) is False:
        ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

    log.log_info("{} Setting transceiver power {} dBm".format(interface_name, tx_power))

    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        command = ['portconfig', '-p', str(interface_name), '-P', str(tx_power)]
    else:
        command = ['portconfig', '-p', str(interface_name), '-P', str(tx_power), '-n', str(ctx.obj['namespace'])]

    clicommon.run_command(command)

#
# 'lpmode' subcommand ('config interface transceiver lpmode ...')
#

@transceiver.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('state', metavar='(enable|disable)', type=click.Choice(['enable', 'disable']))
@click.pass_context
def lpmode(ctx, interface_name, state):
    """Enable/disable low-power mode for SFP transceiver module"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if interface_name_is_valid(config_db, interface_name) is False:
        ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

    cmd = ['sudo', 'sfputil', 'lpmode', "{}".format("on" if state == "enable" else "off"), str(interface_name)]
    clicommon.run_command(cmd)

#
# 'reset' subcommand ('config interface reset ...')
#

@transceiver.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.pass_context
def reset(ctx, interface_name):
    """Reset SFP transceiver module"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if interface_name_is_valid(config_db, interface_name) is False:
        ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

    cmd = ['sudo', 'sfputil', 'reset', str(interface_name)]
    clicommon.run_command(cmd)

#
# 'dom' subcommand ('config interface transceiver dom ...')
# This command is supported only for
#   1. non-breakout ports (subport = 0 or subport field is absent in CONFIG_DB)
#   2. first subport of breakout ports (subport = 1)

@transceiver.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('desired_config', metavar='(enable|disable)', type=click.Choice(['enable', 'disable']))
@click.pass_context
def dom(ctx, interface_name, desired_config):
    """Enable/disable DOM monitoring for SFP transceiver module"""
    log.log_info("interface transceiver dom {} {} executing...".format(interface_name, desired_config))
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if interface_name_is_valid(config_db, interface_name) is False:
        ctx.fail("Interface name is invalid. Please enter a valid interface name!!")

    port_table_entry = config_db.get_entry("PORT", interface_name)
    if not port_table_entry:
        ctx.fail("Interface {} does not exist".format(interface_name))

    # We are handling port configuration only for the below mentioned scenarios
    # Port is a non-breakout port (subport = 0 or subport field is absent in CONFIG_DB)
    # Port is first subport of breakout ports (subport = 1)
    # If the port is not in the above mentioned scenarios, then fail the command
    if port_table_entry.get("subport", '0') not in DOM_CONFIG_SUPPORTED_SUBPORTS:
        ctx.fail("DOM monitoring config only supported for subports {}".format(DOM_CONFIG_SUPPORTED_SUBPORTS))
    else:
        config_db.mod_entry("PORT", interface_name, {"dom_polling": "disabled" if desired_config == "disable" else "enabled"})

#
# 'mpls' subgroup ('config interface mpls ...')
#

@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def mpls(ctx):
    """Add or remove MPLS"""
    pass

#
# 'add' subcommand
#

@mpls.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.pass_context
def add(ctx, interface_name):
    """Add MPLS operation on the interface"""
    config_db = ctx.obj["config_db"]
    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if not clicommon.is_interface_in_config_db(config_db, interface_name):
        ctx.fail('interface {} doesn`t exist'.format(interface_name))
    if table_name == "":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    config_db.set_entry(table_name, interface_name, {"mpls": "enable"})

#
# 'remove' subcommand
#

@mpls.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.pass_context
def remove(ctx, interface_name):
    """Remove MPLS operation from the interface"""
    config_db = ctx.obj["config_db"]
    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if not clicommon.is_interface_in_config_db(config_db, interface_name):
        ctx.fail('interface {} doesn`t exist'.format(interface_name))
    if table_name == "":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    config_db.set_entry(table_name, interface_name, {"mpls": "disable"})

#
# 'vrf' subgroup ('config interface vrf ...')
#


@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def vrf(ctx):
    """Bind or unbind VRF"""
    pass

#
# 'bind' subcommand
#
@vrf.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrf_name', metavar='<vrf_name>', required=True)
@click.pass_context
def bind(ctx, interface_name, vrf_name):
    """Bind the interface to VRF"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    isVnet = False
    if (vrf_name.startswith('Vnet_')):
        isVnet = True

    if (isVnet):
        if not is_vnet_exists(config_db, vrf_name):
            ctx.fail("VNET %s does not exist!" % (vrf_name))
    else:
        if not is_vrf_exists(config_db, vrf_name):
            ctx.fail("VRF %s does not exist!" % (vrf_name))

    table_name = get_interface_table_name(interface_name)
    if table_name == "":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan/Loopback]")
    if is_interface_bind_to_vrf(config_db, interface_name) is True:
        if (isVnet):
            if (config_db.get_entry(table_name, interface_name).get('vnet_name') == vrf_name):
                return
        else:
            if (config_db.get_entry(table_name, interface_name).get('vrf_name') == vrf_name):
                return

    # Clean ip addresses if interface configured
    interface_addresses = get_interface_ipaddresses(config_db, interface_name)
    for ip_address in interface_addresses:
        remove_router_interface_ip_address(config_db, interface_name, ip_address)
    if table_name == "VLAN_SUB_INTERFACE":
        subintf_entry = config_db.get_entry(table_name, interface_name)
        if (isVnet):
            if 'vnet_name' in subintf_entry:
                subintf_entry.pop('vnet_name')
        else:
            if 'vrf_name' in subintf_entry:
                subintf_entry.pop('vrf_name')

    config_db.set_entry(table_name, interface_name, None)
    # When config_db del entry and then add entry with same key, the DEL will lost.
    if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
        state_db = SonicV2Connector(use_unix_socket_path=True)
    else:
        state_db = SonicV2Connector(use_unix_socket_path=True, namespace=ctx.obj['namespace'])
    state_db.connect(state_db.STATE_DB, False)
    _hash = '{}{}'.format('INTERFACE_TABLE|', interface_name)
    while state_db.exists(state_db.STATE_DB, _hash):
        time.sleep(0.01)
    state_db.close(state_db.STATE_DB)
    if table_name == "VLAN_SUB_INTERFACE":
        if (isVnet):
            subintf_entry['vnet_name'] = vrf_name
            config_db.set_entry(table_name, interface_name, subintf_entry)
        else:
            subintf_entry['vrf_name'] = vrf_name
            config_db.set_entry(table_name, interface_name, subintf_entry)
    else:
        if (isVnet):
            config_db.set_entry(table_name, interface_name, {"vnet_name": vrf_name})
        else:
            config_db.set_entry(table_name, interface_name, {"vrf_name": vrf_name})

    click.echo("Interface {} IP disabled and address(es) removed due to binding VRF {}.".format(interface_name, vrf_name))


#
# 'unbind' subcommand
#
@vrf.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.pass_context
def unbind(ctx, interface_name):
    """Unbind the interface to VRF"""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("interface is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan/Loopback]")

    if is_interface_bind_to_vrf(config_db, interface_name) is False:
        return
    if table_name == "VLAN_SUB_INTERFACE":
        subintf_entry = config_db.get_entry(table_name, interface_name)
        if 'vrf_name' in subintf_entry:
            subintf_entry.pop('vrf_name')
        elif 'vnet_name' in subintf_entry:
            subintf_entry.pop('vnet_name')

    interface_ipaddresses = get_interface_ipaddresses(config_db, interface_name)
    for ipaddress in interface_ipaddresses:
        remove_router_interface_ip_address(config_db, interface_name, ipaddress)
    if table_name == "VLAN_SUB_INTERFACE":
        # First delete subinterface, once subinterface deletion successful,
        # recreate same with same config on default vrf
        if 'state_db' not in ctx.obj:
            if ctx.obj['namespace'] is DEFAULT_NAMESPACE:
                state_db = SonicV2Connector(use_unix_socket_path=True)
            else:
                state_db = SonicV2Connector(use_unix_socket_path=True, namespace=ctx.obj['namespace'])
            state_db.connect(state_db.STATE_DB, False)
        else:
            state_db = ctx.obj['state_db']

        config_db.set_entry(table_name, interface_name, None)
        _hash = '{}{}'.format('INTERFACE_TABLE|', interface_name)
        while state_db.exists(state_db.STATE_DB, _hash):
            time.sleep(0.01)
        state_db.close(state_db.STATE_DB)
        config_db.set_entry(table_name, interface_name, subintf_entry)
    else:
        config_db.set_entry(table_name, interface_name, None)

    click.echo("Interface {} IP disabled and address(es) removed due to unbinding VRF.".format(interface_name))
#
# 'ipv6' subgroup ('config interface ipv6 ...')
#

@interface.group()
@click.pass_context
def ipv6(ctx):
    """Enable or Disable IPv6 processing on interface"""
    pass

@ipv6.group('enable')
def enable():
    """Enable IPv6 processing on interface"""
    pass

@ipv6.group('disable')
def disable():
    """Disable IPv6 processing on interface"""
    pass

#
# 'config interface ipv6 enable use-link-local-only <interface-name>'
#

@enable.command('use-link-local-only')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
def enable_use_link_local_only(ctx, interface_name):
    """Enable IPv6 link local address on interface"""
    db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    if interface_name.startswith("Ethernet"):
        interface_type = "INTERFACE"
    elif interface_name.startswith("PortChannel"):
        interface_type = "PORTCHANNEL_INTERFACE"
    elif interface_name.startswith("Vlan"):
        interface_type = "VLAN_INTERFACE"
    else:
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")

    if (interface_type == "INTERFACE" ) or (interface_type == "PORTCHANNEL_INTERFACE"):
        if interface_name_is_valid(db, interface_name) is False:
            ctx.fail("Interface name %s is invalid. Please enter a valid interface name!!" %(interface_name))

    if (interface_type == "VLAN_INTERFACE"):
        if not clicommon.is_valid_vlan_interface(db, interface_name):
            ctx.fail("Interface name %s is invalid. Please enter a valid interface name!!" %(interface_name))

    portchannel_member_table = db.get_table('PORTCHANNEL_MEMBER')

    if interface_is_in_portchannel(portchannel_member_table, interface_name):
        ctx.fail("{} is configured as a member of portchannel. Cannot configure the IPv6 link local mode!"
                .format(interface_name))

    vlan_member_table = db.get_table('VLAN_MEMBER')

    if interface_is_in_vlan(vlan_member_table, interface_name):
        ctx.fail("{} is configured as a member of vlan. Cannot configure the IPv6 link local mode!"
                .format(interface_name))

    interface_dict = db.get_table(interface_type)
    set_ipv6_link_local_only_on_interface(db, interface_dict, interface_type, interface_name, "enable")

#
# 'config interface ipv6 disable use-link-local-only <interface-name>'
#

@disable.command('use-link-local-only')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
def disable_use_link_local_only(ctx, interface_name):
    """Disable IPv6 link local address on interface"""
    db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    interface_type = ""
    if interface_name.startswith("Ethernet"):
        interface_type = "INTERFACE"
    elif interface_name.startswith("PortChannel"):
        interface_type = "PORTCHANNEL_INTERFACE"
    elif interface_name.startswith("Vlan"):
        interface_type = "VLAN_INTERFACE"
    else:
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")

    if (interface_type == "INTERFACE" ) or (interface_type == "PORTCHANNEL_INTERFACE"):
        if interface_name_is_valid(db, interface_name) is False:
            ctx.fail("Interface name %s is invalid. Please enter a valid interface name!!" %(interface_name))

    if (interface_type == "VLAN_INTERFACE"):
        if not clicommon.is_valid_vlan_interface(db, interface_name):
            ctx.fail("Interface name %s is invalid. Please enter a valid interface name!!" %(interface_name))

    portchannel_member_table = db.get_table('PORTCHANNEL_MEMBER')

    if interface_is_in_portchannel(portchannel_member_table, interface_name):
        ctx.fail("{} is configured as a member of portchannel. Cannot configure the IPv6 link local mode!"
                .format(interface_name))

    vlan_member_table = db.get_table('VLAN_MEMBER')
    if interface_is_in_vlan(vlan_member_table, interface_name):
        ctx.fail("{} is configured as a member of vlan. Cannot configure the IPv6 link local mode!"
                .format(interface_name))

    interface_dict = db.get_table(interface_type)
    set_ipv6_link_local_only_on_interface(db, interface_dict, interface_type, interface_name, "disable")


def is_vaild_intf_ip_addr(ip_addr) -> bool:
    """Check whether the ip address is valid"""
    try:
        ip_address = ipaddress.ip_interface(ip_addr)
    except ValueError as err:
        click.echo("IP address {} is not valid: {}".format(ip_addr, err))
        return False

    if ip_address.version == 6:
        if ip_address.is_unspecified:
            click.echo("IPv6 address {} is unspecified".format(str(ip_address)))
            return False
    elif ip_address.version == 4:
        if str(ip_address.ip) == "0.0.0.0":
            click.echo("IPv4 address {} is Zero".format(str(ip_address)))
            return False

    if ip_address.is_multicast:
        click.echo("IP address {} is multicast".format(str(ip_address)))
        return False

    ip = ip_address.ip
    if ip.is_loopback:
        click.echo("IP address {} is loopback address".format(str(ip_address)))
        return False

    return True


#
# 'vrrp' subgroup ('config interface vrrp ...')
#
@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def vrrp(ctx):
    """Vrrp configuration"""
    pass


#
# ip subgroup ('config interface vrrp ip ...')
#
@vrrp.group(cls=clicommon.AbbreviationGroup, name='ip')
@click.pass_context
def ip(ctx):
    """vrrp ip configuration """
    pass


@ip.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("ip_addr", metavar="<ip_addr>", required=True)
@click.pass_context
def add_vrrp_ip(ctx, interface_name, vrrp_id, ip_addr):
    """Add IPv4 address to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    if not is_vaild_intf_ip_addr(ip_addr):
        ctx.abort()
    if check_vrrp_ip_exist(config_db, ip_addr):
        ctx.abort()

    if "/" not in ip_addr:
        ctx.fail("IP address {} is missing a mask. Such as xx.xx.xx.xx/yy or xx:xx::xx/yy".format(str(ip_addr)))

    # check vip exist
    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    address_list = []
    if vrrp_entry:
        # update vrrp
        if "vip" in vrrp_entry:
            address_list = vrrp_entry.get("vip")
            # add ip address
            if len(address_list) >= 4:
                ctx.fail("The vrrp instance {} has already configured 4 IP addresses".format(vrrp_id))

    else:
        # create new vrrp
        vrrp_entry = {}
        vrrp_keys = config_db.get_keys("VRRP")
        if len(vrrp_keys) >= 254:
            ctx.fail("Has already configured 254 vrrp instances")
        intf_cfg = 0
        for key in vrrp_keys:
            if key[1] == str(vrrp_id):
                ctx.fail("The vrrp instance {} has already configured!".format(vrrp_id))
            if key[0] == interface_name:
                intf_cfg += 1
            if intf_cfg >= 16:
                ctx.fail("{} has already configured 16 vrrp instances!".format(interface_name))
        vrrp_entry["vid"] = vrrp_id

    address_list.append(ip_addr)
    vrrp_entry['vip'] = address_list

    config_db.set_entry("VRRP", (interface_name, str(vrrp_id)), vrrp_entry)


@ip.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("ip_addr", metavar="<ip_addr>", required=True)
@click.pass_context
def remove_vrrp_ip(ctx, interface_name, vrrp_id, ip_addr):
    """Remove IPv4 address to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    try:
        ipaddress.ip_interface(ip_addr)
    except ValueError as err:
        ctx.fail("IP address is not valid: {}".format(err))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("{} is not configured on the vrrp instance {}!".format(ip_addr, vrrp_id))

    address_list = vrrp_entry.get("vip")
    # address_list = vrrp_entry.get("vip")
    if not address_list:
        ctx.fail("{} is not configured on the vrrp instance {}!".format(ip_addr, vrrp_id))

    # del ip address
    if ip_addr in address_list:
        address_list.remove(ip_addr)
    else:
        ctx.fail("{} is not configured on the vrrp instance {}!".format(ip_addr, vrrp_id))
    vrrp_entry['vip'] = address_list
    config_db.set_entry("VRRP", (interface_name, str(vrrp_id)), vrrp_entry)


#
# track interface subgroup ('config interface vrrp track_interface ...')
#
@vrrp.group(cls=clicommon.AbbreviationGroup, name='track_interface')
@click.pass_context
def track_interface(ctx):
    """ vrrp track_interface configuration """
    pass


@track_interface.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("track_interface", metavar="<track_interface>", required=True)
@click.argument('priority_increment', metavar='<priority_increment>', required=True, type=click.IntRange(10, 50),
                default=20)
@click.pass_context
def add_track_interface(ctx, interface_name, vrrp_id, track_interface, priority_increment):
    """add track_interface to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        track_interface = interface_alias_to_name(config_db, track_interface)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")
        if track_interface is None:
            ctx.fail("'track_interface' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    table_name_t = get_interface_table_name(track_interface)
    if table_name_t == "" or table_name_t == "LOOPBACK_INTERFACE":
        ctx.fail("'track_interface' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if track_interface not in config_db.get_table(table_name_t):
        ctx.fail("Router Interface '{}' not found".format(track_interface))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp instance {} not found on interface {}".format(vrrp_id, interface_name))

    track_entry = config_db.get_entry("VRRP_TRACK", (interface_name, str(vrrp_id), track_interface))
    if track_entry:
        track_entry['priority_increment'] = priority_increment
    else:
        track_entry = {}
        track_entry["priority_increment"] = priority_increment

    vrrp_track_keys = config_db.get_keys("VRRP_TRACK")
    if vrrp_track_keys:
        track_key = (interface_name, str(vrrp_id))
        count = 0
        for item in vrrp_track_keys:
            subtuple1 = item[:2]
            if subtuple1 == track_key:
                count += 1

        if count >= 8:
            ctx.fail("The Vrrpv instance {} has already configured 8 track interfaces".format(vrrp_id))

    config_db.set_entry("VRRP_TRACK", (interface_name, str(vrrp_id), track_interface), track_entry)


@track_interface.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("track_interface", metavar="<track_interface>", required=True)
@click.pass_context
def remove_track_interface(ctx, interface_name, vrrp_id, track_interface):
    """Remove track_interface to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        track_interface = interface_alias_to_name(config_db, track_interface)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")
        if track_interface is None:
            ctx.fail("'track_interface' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    table_name_t = get_interface_table_name(track_interface)
    if table_name_t == "" or table_name_t == "LOOPBACK_INTERFACE":
        ctx.fail("'track_interface' is not valid. Valid names [Ethernet/PortChannel/Vlan]")

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp instance {} not found on interface {}".format(vrrp_id, interface_name))

    track_entry = config_db.get_entry("VRRP_TRACK", (interface_name, str(vrrp_id), track_interface))
    if not track_entry:
        ctx.fail("{} is not configured on the vrrp instance {}!".format(track_interface, vrrp_id))
    config_db.set_entry('VRRP_TRACK', (interface_name, str(vrrp_id), track_interface), None)


#
# 'vrrp' subcommand ('config interface vrrp priority ...')
#
@vrrp.command("priority")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('priority', metavar='<priority>', required=True, type=click.IntRange(1, 254), default=100)
@click.pass_context
def priority(ctx, interface_name, vrrp_id, priority):
    """config priority to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp_entry['priority'] = priority
    config_db.set_entry("VRRP", (interface_name, str(vrrp_id)), vrrp_entry)


#
# 'vrrp' subcommand ('config interface vrrp adv_interval ...')
#
@vrrp.command("adv_interval")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('interval', metavar='<interval>', required=True, type=click.IntRange(1, 255), default=1)
@click.pass_context
def adv_interval(ctx, interface_name, vrrp_id, interval):
    """config adv_interval to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp_entry['adv_interval'] = interval
    config_db.set_entry("VRRP", (interface_name, str(vrrp_id)), vrrp_entry)


#
# 'vrrp' subcommand ('config interface vrrp pre_empt ...')
#
@vrrp.command("pre_empt")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('mode', metavar='<mode>', required=True, type=click.Choice(["enabled", "disabled"]))
@click.pass_context
def pre_empt(ctx, interface_name, vrrp_id, mode):
    """Config pre_empt mode to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp_entry['preempt'] = mode
    config_db.set_entry("VRRP", (interface_name, str(vrrp_id)), vrrp_entry)


#
# 'vrrp' subcommand ('config interface vrrp version...')
#
@vrrp.command("version")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('version', metavar='<version>', required=True, type=click.Choice(["2", "3"]), default=3)
@click.pass_context
def version(ctx, interface_name, vrrp_id, version):
    """Config vrrp packet version to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp_entry['version'] = version
    config_db.set_entry("VRRP", (interface_name, str(vrrp_id)), vrrp_entry)


#
# 'vrrp' subcommand
#
@vrrp.command("add")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.pass_context
def add_vrrp(ctx, interface_name, vrrp_id):
    """Add vrrp instance to the interface"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if vrrp_entry:
        ctx.fail("{} has already configured the vrrp instance {}!".format(interface_name, vrrp_id))
    else:
        vrrp_keys = config_db.get_keys("VRRP")
        if len(vrrp_keys) >= 254:
            ctx.fail("Has already configured 254 vrrp instances!")
        intf_cfg = 0
        for key in vrrp_keys:
            if key[1] == str(vrrp_id):
                ctx.fail("The vrrp instance {} has already configured!".format(vrrp_id))
            if key[0] == interface_name:
                intf_cfg += 1
            if intf_cfg >= 16:
                ctx.fail("{} has already configured 16 vrrp instances!".format(interface_name))

        config_db.set_entry('VRRP', (interface_name, str(vrrp_id)), {"vid": vrrp_id})


@vrrp.command("remove")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.pass_context
def remove_vrrp(ctx, interface_name, vrrp_id):
    """Remove vrrp instance to the interface"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp_entry = config_db.get_entry("VRRP", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("{} dose not configured the vrrp instance {}!".format(interface_name, vrrp_id))
    config_db.set_entry('VRRP', (interface_name, str(vrrp_id)), None)


#
# 'vrrp6' subgroup ('config interface vrrp6 ...')
#
@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def vrrp6(ctx):
    """Vrrpv6 configuration"""
    pass


#
# ip subgroup ('config interface vrrp6 ipv6 ...')
#
@vrrp6.group(cls=clicommon.AbbreviationGroup, name='ipv6')
@click.pass_context
def ipv6(ctx):
    """Vrrpv6 ipv6 configuration """
    pass


@ipv6.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("ipv6_addr", metavar="<ipv6_addr>", required=True)
@click.pass_context
def add_vrrp6_ipv6(ctx, interface_name, vrrp_id, ipv6_addr):
    """Add IPv6 address to the Vrrpv6 instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    if not is_vaild_intf_ip_addr(ipv6_addr):
        ctx.abort()
    if check_vrrp_ip_exist(config_db, ipv6_addr):
        ctx.abort()

    if "/" not in ipv6_addr:
        ctx.fail("IPv6 address {} is missing a mask. Such as xx:xx::xx/yy".format(str(ipv6_addr)))

    # check vip exist
    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    address_list = []
    if vrrp6_entry:
        # update vrrp
        if "vip" in vrrp6_entry:
            address_list = vrrp6_entry.get("vip")
            # add ip address
            if len(address_list) >= 4:
                ctx.fail("The vrrp instance {} has already configured 4 IPv6 addresses".format(vrrp_id))

    else:
        # create new vrrp
        vrrp6_entry = {}
        vrrp6_keys = config_db.get_keys("VRRP6")
        if len(vrrp6_keys) >= 254:
            ctx.fail("Has already configured 254 Vrrpv6 instances.")
        intf_cfg = 0
        for key in vrrp6_keys:
            if key[1] == str(vrrp_id):
                ctx.fail("The Vrrpv6 instance {} has already configured!".format(vrrp_id))
            if key[0] == interface_name:
                intf_cfg += 1
            if intf_cfg >= 16:
                ctx.fail("{} has already configured 16 Vrrpv6 instances!".format(interface_name))
        vrrp6_entry["vid"] = vrrp_id

    address_list.append(ipv6_addr)
    vrrp6_entry['vip'] = address_list

    config_db.set_entry("VRRP6", (interface_name, str(vrrp_id)), vrrp6_entry)


@ipv6.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("ipv6_addr", metavar="<ipv6_addr>", required=True)
@click.pass_context
def remove_vrrp_ipv6(ctx, interface_name, vrrp_id, ipv6_addr):
    """Remove IPv6 address to the Vrrpv6 instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    try:
        ipaddress.ip_interface(ipv6_addr)
    except ValueError as err:
        ctx.fail("IPv6 address is not valid: {}".format(err))

    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp6_entry:
        ctx.fail("{} is not configured on the Vrrpv6 instance {}!".format(ipv6_addr, vrrp_id))

    address_list = vrrp6_entry.get("vip")
    # address_list = vrrp6_entry.get("vip")
    if not address_list:
        ctx.fail("{} is not configured on the Vrrpv6 instance {}!".format(ipv6_addr, vrrp_id))

    # del ip address
    if ipv6_addr in address_list:
        address_list.remove(ipv6_addr)
    else:
        ctx.fail("{} is not configured on the Vrrpv6 instance {}!".format(ipv6_addr, vrrp_id))
    vrrp6_entry['vip'] = address_list
    config_db.set_entry("VRRP6", (interface_name, str(vrrp_id)), vrrp6_entry)


def check_vrrp_ip_exist(config_db, ip_addr) -> bool:
    addr_type = ipaddress.ip_interface(ip_addr).version
    vrrp_table = "VRRP" if addr_type == 4 else "VRRP6"
    vrrp_keys = config_db.get_keys(vrrp_table)
    for vrrp_key in vrrp_keys:
        vrrp_entry = config_db.get_entry(vrrp_table, vrrp_key)
        if "vip" not in vrrp_entry:
            continue
        if ip_addr in vrrp_entry["vip"]:
            click.echo("{} has already configured on the {} vrrp instance {}!".format(ip_addr, vrrp_key[0],
                                                                                      vrrp_key[1]))
            return True
    return False


#
# track interface subgroup ('config interface vrrp6 track_interface ...')
#
@vrrp6.group(cls=clicommon.AbbreviationGroup, name='track_interface')
@click.pass_context
def vrrp6_track_interface(ctx):
    """ Vrrpv6 track_interface configuration """
    pass


@vrrp6_track_interface.command('add')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("track_interface", metavar="<track_interface>", required=True)
@click.argument('priority_increment', metavar='<priority_increment>', required=True, type=click.IntRange(10, 50),
                default=20)
@click.pass_context
def add_track_interface_v6(ctx, interface_name, vrrp_id, track_interface, priority_increment):
    """add track_interface to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        track_interface = interface_alias_to_name(config_db, track_interface)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")
        if track_interface is None:
            ctx.fail("'track_interface' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    table_name_t = get_interface_table_name(track_interface)
    if table_name_t == "" or table_name_t == "LOOPBACK_INTERFACE":
        ctx.fail("'track_interface' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if track_interface not in config_db.get_table(table_name_t):
        ctx.fail("Router Interface '{}' not found".format(track_interface))

    vrrp_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp6 instance {} not found on interface {}".format(vrrp_id, interface_name))

    # track_intf_key = track_interface + "|weight|" + str(weight)
    vrrp6_track_keys = config_db.get_keys("VRRP6_TRACK")
    if vrrp6_track_keys:
        track_key = (interface_name, str(vrrp_id))
        count = 0
        for item in vrrp6_track_keys:
            subtuple1 = item[:2]
            if subtuple1 == track_key:
                count += 1

        if count >= 8:
            ctx.fail("The Vrrpv6 instance {} has already configured 8 track interfaces".format(vrrp_id))

    # create a new entry
    track6_entry = {}
    track6_entry["priority_increment"] = priority_increment
    config_db.set_entry("VRRP6_TRACK", (interface_name, str(vrrp_id), track_interface), track6_entry)


@vrrp6_track_interface.command('remove')
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument("track_interface", metavar="<track_interface>", required=True)
@click.pass_context
def remove_track_interface_v6(ctx, interface_name, vrrp_id, track_interface):
    """Remove track_interface to the vrrp instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        track_interface = interface_alias_to_name(config_db, track_interface)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")
        if track_interface is None:
            ctx.fail("'track_interface' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    table_name_t = get_interface_table_name(track_interface)
    if table_name_t == "" or table_name_t == "LOOPBACK_INTERFACE":
        ctx.fail("'track_interface' is not valid. Valid names [Ethernet/PortChannel/Vlan]")

    vrrp_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp_entry:
        ctx.fail("vrrp6 instance {} not found on interface {}".format(vrrp_id, interface_name))

    track6_entry = config_db.get_entry("VRRP6_TRACK", (interface_name, str(vrrp_id), track_interface))
    if not track6_entry:
        ctx.fail("{} is not configured on the vrrp6 instance {}!".format(track_interface, vrrp_id))
    config_db.set_entry('VRRP6_TRACK', (interface_name, str(vrrp_id), track_interface), None)


#
# 'vrrp6' subcommand ('config interface vrrp6 priority ...')
#
@vrrp6.command("priority")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('priority', metavar='<priority>', required=True, type=click.IntRange(1, 254), default=100)
@click.pass_context
def priority_v6(ctx, interface_name, vrrp_id, priority):
    """config priority to the Vrrpv6 instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp6_entry:
        ctx.fail("Vrrpv6 instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp6_entry['priority'] = priority
    config_db.set_entry("VRRP6", (interface_name, str(vrrp_id)), vrrp6_entry)


#
# 'vrrp' subcommand ('config interface vrrp6 adv_interval ...')
#
@vrrp6.command("adv_interval")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('interval', metavar='<interval>', required=True, type=click.IntRange(1, 255), default=1000)
@click.pass_context
def adv_interval_v6(ctx, interface_name, vrrp_id, interval):
    """config adv_interval to the Vrrpv6 instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp6_entry:
        ctx.fail("Vrrpv6 instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp6_entry['adv_interval'] = interval
    config_db.set_entry("VRRP6", (interface_name, str(vrrp_id)), vrrp6_entry)


#
# 'vrrp' subcommand ('config interface vrrp6 pre_empt ...')
#
@vrrp6.command("pre_empt")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.argument('mode', metavar='<mode>', required=True, type=click.Choice(["enabled", "disabled"]))
@click.pass_context
def pre_empt_v6(ctx, interface_name, vrrp_id, mode):
    """Config pre_empt mode to the Vrrpv6 instance"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp6_entry:
        ctx.fail("Vrrpv6 instance {} not found on interface {}".format(vrrp_id, interface_name))

    vrrp6_entry['preempt'] = mode
    config_db.set_entry("VRRP6", (interface_name, str(vrrp_id)), vrrp6_entry)


#
# 'vrrp6' subcommand
#
@vrrp6.command("add")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.pass_context
def add_vrrp_v6(ctx, interface_name, vrrp_id):
    """Add Vrrpv6 instance to the interface"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if vrrp6_entry:
        ctx.fail("{} has already configured the Vrrpv6 instance {}!".format(interface_name, vrrp_id))
    else:
        vrrp6_keys = config_db.get_keys("VRRP6")
        if len(vrrp6_keys) >= 254:
            ctx.fail("Has already configured 254 Vrrpv6 instances!")
        intf_cfg = 0
        for key in vrrp6_keys:
            if key[1] == str(vrrp_id):
                ctx.fail("The Vrrpv6 instance {} has already configured!".format(vrrp_id))
            if key[0] == interface_name:
                intf_cfg += 1
            if intf_cfg >= 16:
                ctx.fail("{} has already configured 16 Vrrpv6 instances!".format(interface_name))

        config_db.set_entry('VRRP6', (interface_name, str(vrrp_id)), {"vid": vrrp_id})


@vrrp6.command("remove")
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrrp_id', metavar='<vrrp_id>', required=True, type=click.IntRange(1, 255))
@click.pass_context
def remove_vrrp_v6(ctx, interface_name, vrrp_id):
    """Remove Vrrpv6 instance to the interface"""
    config_db = ctx.obj["config_db"]

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    table_name = get_interface_table_name(interface_name)
    if table_name == "" or table_name == "LOOPBACK_INTERFACE":
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan]")
    if interface_name not in config_db.get_table(table_name):
        ctx.fail("Router Interface '{}' not found".format(interface_name))

    vrrp6_entry = config_db.get_entry("VRRP6", (interface_name, str(vrrp_id)))
    if not vrrp6_entry:
        ctx.fail("{} dose not configured the Vrrpv6 instance {}!".format(interface_name, vrrp_id))
    config_db.set_entry('VRRP6', (interface_name, str(vrrp_id)), None)


#
# 'vrf' group ('config vrf ...')
#

@config.group(cls=clicommon.AbbreviationGroup, name='vrf')
@click.option('-n', '--namespace', help='Namespace name', default=None,
              type=click.Choice(multi_asic.get_namespace_list()))
@click.pass_context
def vrf(ctx, namespace):
    """ VRF-related configuration tasks """
    # Data VRFs live in the per-ASIC CONFIG_DB; the management VRF lives
    # in the host/global CONFIG_DB. Connect to the (optionally namespaced)
    # DB here for data-VRF subcommands; the mgmt-VRF path re-targets the
    # global DB and rejects -n at runtime.
    ns = namespace if namespace else DEFAULT_NAMESPACE
    config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=str(ns))
    config_db.connect()
    ctx.obj = {}
    ctx.obj['config_db'] = config_db
    ctx.obj['namespace'] = namespace

@vrf.command('add')
@click.argument('vrf_name', metavar='<vrf_name>', required=True)
@click.pass_context
def add_vrf(ctx, vrf_name):
    """Add vrf"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])
    if not vrf_name.startswith("Vrf") and not (vrf_name == 'mgmt') and not (vrf_name == 'management'):
        ctx.fail("'vrf_name' must begin with 'Vrf' or named 'mgmt'/'management' in case of ManagementVRF.")
    if not isInterfaceNameValid(vrf_name):
        ctx.fail("'vrf_name' length should not exceed {} characters".format(IFACE_NAME_MAX_LEN))

    is_mgmt = vrf_name in ('mgmt', 'management')
    if is_mgmt:
        if ctx.obj['namespace'] is not None:
            ctx.fail("-n/--namespace is not applicable to the management VRF; it is configured in the host CONFIG_DB.")
    else:
        if multi_asic.is_multi_asic() and ctx.obj['namespace'] is None:
            ctx.fail("-n/--namespace is required for data VRFs on multi-ASIC platforms.")

    if is_vrf_exists(config_db, vrf_name):
        ctx.fail("VRF {} already exists!".format(vrf_name))
    elif is_mgmt:
        vrf_add_management_vrf(config_db)
    else:
        try:
            config_db.set_entry('VRF', vrf_name, {"NULL": "NULL"})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))

@vrf.command('del')
@click.argument('vrf_name', metavar='<vrf_name>', required=True)
@click.pass_context
def del_vrf(ctx, vrf_name):
    """Del vrf"""
    config_db = ValidatedConfigDBConnector(ctx.obj['config_db'])
    if not vrf_name.startswith("Vrf") and not (vrf_name == 'mgmt') and not (vrf_name == 'management'):
        ctx.fail("'vrf_name' must begin with 'Vrf' or named 'mgmt'/'management' in case of ManagementVRF.")
    if not isInterfaceNameValid(vrf_name):
        ctx.fail("'vrf_name' length should not exceed {} characters".format((IFACE_NAME_MAX_LEN)))

    is_mgmt = vrf_name in ('mgmt', 'management')
    if is_mgmt:
        if ctx.obj['namespace'] is not None:
            ctx.fail("-n/--namespace is not applicable to the management VRF; it is configured in the host CONFIG_DB.")
    else:
        if multi_asic.is_multi_asic() and ctx.obj['namespace'] is None:
            ctx.fail("-n/--namespace is required for data VRFs on multi-ASIC platforms.")

    syslog_table = config_db.get_table("SYSLOG_SERVER")
    syslog_vrf_dev = "mgmt" if vrf_name == "management" else vrf_name
    for syslog_entry, syslog_data in syslog_table.items():
        syslog_vrf = syslog_data.get("vrf")
        if syslog_vrf == syslog_vrf_dev:
            ctx.fail("Failed to remove VRF device: {} is in use by SYSLOG_SERVER|{}".format(syslog_vrf, syslog_entry))
    # Dont proceed if the vrf is used in dhcpv4_relay
    try:
        check_dhcpv4_relay_dependencies(config_db, vrf_name, 'vrf')
    except ValueError as e:
        ctx.fail(str(e))

    if not is_vrf_exists(config_db, vrf_name):
        ctx.fail("VRF {} does not exist!".format(vrf_name))
    elif is_mgmt:
        vrf_delete_management_vrf(config_db)
    else:
        del_interface_bind_to_vrf(config_db, vrf_name)
        try:
            config_db.set_entry('VRF', vrf_name, None)
        except JsonPatchConflict as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        click.echo("VRF {} deleted and all associated IP addresses removed.".format(vrf_name))

@vrf.command('add_vrf_vni_map')
@click.argument('vrfname', metavar='<vrf-name>', required=True, type=str)
@click.argument('vni', metavar='<vni>', required=True)
@click.pass_context
def add_vrf_vni_map(ctx, vrfname, vni):
    if multi_asic.is_multi_asic() and ctx.obj['namespace'] is None:
        ctx.fail("-n/--namespace is required on multi-ASIC platforms.")
    config_db = ctx.obj['config_db']
    vrf_table = config_db.get_table('VRF')
    if vrfname != 'default' and vrfname not in vrf_table:
        ctx.fail("vrf {} doesn't exist".format(vrfname))
    if not vni.isdigit():
        ctx.fail("Invalid VNI {}. Only valid VNI is accepted".format(vni))

    if clicommon.vni_id_is_valid(int(vni)) is False:
        ctx.fail("Invalid VNI {}. Valid range [1 to 16777215].".format(vni))

    current_vni = vrf_table.get(vrfname, {}).get('vni')
    if current_vni is not None and str(current_vni) != '0':
        if str(current_vni) == vni:
            return
        ctx.fail("VRF {} is already mapped to VNI {}. Delete the existing mapping before assigning VNI {}"
                 .format(vrfname, current_vni, vni))

    found = 0
    vxlan_table = config_db.get_table('VXLAN_TUNNEL_MAP')
    vxlan_keys = vxlan_table.keys()
    if vxlan_keys is not None:
        for key in vxlan_keys:
            if (vxlan_table[key]['vni'] == vni):
                found = 1
                break

    if (found == 0):
        ctx.fail("VLAN VNI not mapped. Please create VLAN VNI map entry first")

    found = 0
    vrf_keys = vrf_table.keys()
    if vrf_keys is not None:
        for vrf_key in vrf_keys:
            if (vrf_key != vrfname and 'vni' in vrf_table[vrf_key] and
                    str(vrf_table[vrf_key]['vni']) == vni):
                found = 1
                break

    if (found == 1):
        ctx.fail("VNI already mapped to vrf {}".format(vrf_key))

    config_db.mod_entry('VRF', vrfname, {"vni": vni})

@vrf.command('del_vrf_vni_map')
@click.argument('vrfname', metavar='<vrf-name>', required=True, type=str)
@click.pass_context
def del_vrf_vni_map(ctx, vrfname):
    if multi_asic.is_multi_asic() and ctx.obj['namespace'] is None:
        ctx.fail("-n/--namespace is required on multi-ASIC platforms.")
    config_db = ctx.obj['config_db']
    vrf_table = config_db.get_table('VRF')
    if vrfname != 'default' and vrfname not in vrf_table:
        ctx.fail("vrf {} doesn't exist".format(vrfname))

    current_vni = vrf_table.get(vrfname, {}).get('vni')
    if current_vni is None or str(current_vni) == '0':
        ctx.fail("VRF {} has no VNI mapping".format(vrfname))

    if vrfname == 'default':
        # The default VRF exists independently of CONFIG_DB. Its VRF row is a
        # logical entry used only to carry the L3VNI mapping, so remove the row
        # when the mapping is deleted. Named VRF rows must remain present and
        # continue to use vni=0 to remove only their mapping.
        config_db.mod_entry('VRF', vrfname, None)
    else:
        config_db.mod_entry('VRF', vrfname, {"vni": 0})

#
# 'route' group ('config route ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
@click.option('-n', '--namespace', help='Namespace name',
              required=True if multi_asic.is_multi_asic() else False,
              type=click.Choice(multi_asic.get_namespace_list()))
@click.pass_context
@clicommon.pass_db
def route(db, ctx, namespace):
    """route-related configuration tasks"""
    if namespace is None:
        namespace = DEFAULT_NAMESPACE
    if db.cfgdb_clients:
        config_db = db.cfgdb_clients[namespace]
    else:
        config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=str(namespace))
        config_db.connect()
    # Preserve ctx.obj if it's already set (e.g., in tests or when called from other commands)
    if not isinstance(ctx.obj, dict):
        ctx.obj = {}
    ctx.obj['config_db'] = config_db
    ctx.obj['namespace'] = str(namespace)


@route.command('add', context_settings={"ignore_unknown_options": True})
@click.argument('command_str', metavar='prefix [vrf <vrf_name>] <A.B.C.D/M> nexthop [vrf <vrf_name>] \
                <A.B.C.D>|<dev <dev_name>>|<A.B.C.D dev <dev_name>>', nargs=-1, type=click.Path())
@click.pass_context
def add_route(ctx, command_str):
    """Add route command"""
    config_db = ctx.obj['config_db']
    key, route, vrf = cli_sroute_to_config(ctx, command_str)

    entry_counter = 1
    if 'nexthop' in route:
        entry_counter = len(route['nexthop'].split(','))
    if 'ifname' in route and len(route['ifname'].split(',')) > entry_counter:
        entry_counter = len(route['ifname'].split(','))

    # Alignment in case the command contains several nexthop ip
    for i in range(entry_counter):
        # Set vrf to empty string if not defined
        if 'nexthop-vrf' in route:
            if i >= len(route['nexthop-vrf'].split(',')):
                vrf = route['nexthop-vrf'].split(',')[0]
                route['nexthop-vrf'] += ',' + vrf
        else:
            route['nexthop-vrf'] = vrf

        # Set nexthop to empty string if not defined
        if 'nexthop' in route:
            if i >= len(route['nexthop'].split(',')):
                route['nexthop'] += ','
        else:
            route['nexthop'] = ''

        # Set ifname to empty string if not defined
        if 'ifname' in route:
            if i >= len(route['ifname'].split(',')):
                route['ifname'] += ','
        else:
            route['ifname'] = ''

        # Set default values for distance and blackhole because the command doesn't have such an option
        if 'distance' in route:
            if i >= len(route['distance'].split(',')):
                route['distance'] += ',0'
        else:
            route['distance'] = '0'

        if 'blackhole' in route:
            if i >= len(route['blackhole'].split(',')):
                # If the user configure with "ifname" as "null", set 'blackhole' attribute as true.
                if route['ifname'].split(',')[i] == 'null':
                    route['blackhole'] += ',true'
                else:
                    route['blackhole'] += ',false'
        else:
            # If the user configure with "ifname" as "null", set 'blackhole' attribute as true.
            if 'ifname' in route and route['ifname'] == 'null':
                route['blackhole'] = 'true'
            else:
                route['blackhole'] = 'false'

    # Check if exist entry with key
    keys = config_db.get_keys('STATIC_ROUTE')
    if tuple(key.split("|")) in keys:
        # If exist update current entry
        current_entry = config_db.get_entry('STATIC_ROUTE', key)

        # Check for duplicate nexthop: build existing (nexthop, nexthop-vrf, ifname) tuples
        # and reject the add if the incoming tuple is already present.
        existing_nh = current_entry.get('nexthop', '').split(',')
        existing_nhvrf = current_entry.get('nexthop-vrf', '').split(',')
        existing_ifname = current_entry.get('ifname', '').split(',')
        existing_zip = list(itertools.zip_longest(existing_nh, existing_nhvrf, existing_ifname, fillvalue=''))

        incoming_tuple = (
            route.get('nexthop', ''),
            route.get('nexthop-vrf', vrf),
            route.get('ifname', ''),
        )
        if incoming_tuple in existing_zip:
            ctx.fail('Nexthop {} already exists for route {}'.format(incoming_tuple, key))

        for item in ['nexthop', 'nexthop-vrf', 'ifname', 'distance', 'blackhole']:
            if item not in current_entry:
                current_entry[item] = ''
            if item in route:
                current_entry[item] += ',' + route[item]
            else:
                current_entry[item] += ','

        config_db.set_entry("STATIC_ROUTE", key, current_entry)
    else:
        config_db.set_entry("STATIC_ROUTE", key, route)


@route.command('del', context_settings={"ignore_unknown_options": True})
@click.argument('command_str', metavar='prefix [vrf <vrf_name>] <A.B.C.D/M> nexthop [vrf <vrf_name>] \
                <A.B.C.D>|<dev <dev_name>>|<A.B.C.D dev <dev_name>>', nargs=-1, type=click.Path())
@click.pass_context
def del_route(ctx, command_str):
    """Del route command"""
    config_db = ctx.obj['config_db']
    key, route, vrf = cli_sroute_to_config(ctx, command_str, strict_nh=False)
    keys = config_db.get_keys('STATIC_ROUTE')

    if not tuple(key.split("|")) in keys:
        ctx.fail("Route {} doesn't exist".format(key))
    else:
        # If not defined nexthop or intf name remove entire route
        if not 'nexthop' in route and not 'ifname' in route:
            config_db.set_entry("STATIC_ROUTE", key, None)
            return

        current_entry = config_db.get_entry('STATIC_ROUTE', key)

        nh = ['']
        nh_vrf = ['']
        ifname = ['']
        distance = ['']
        blackhole = ['']
        if 'nexthop' in current_entry:
            nh = current_entry['nexthop'].split(',')
        if 'nexthop-vrf' in current_entry:
            nh_vrf = current_entry['nexthop-vrf'].split(',')
        if 'ifname' in current_entry:
            ifname = current_entry['ifname'].split(',')
        if 'distance' in current_entry:
            distance = current_entry['distance'].split(',')
        if 'blackhole' in current_entry:
            blackhole = current_entry['blackhole'].split(',')

        # Zip data from config_db into tuples
        # {'nexthop': '10.0.0.2,20.0.0.2', 'vrf-nexthop': ',Vrf-RED', 'ifname': ','}
        # [('10.0.0.2', '', ''), ('20.0.0.2', 'Vrf-RED', '')]
        nh_zip = list(itertools.zip_longest(nh, nh_vrf, ifname, fillvalue=''))
        cli_tuple = ()

        # Create tuple from CLI argument
        # config route add prefix 1.4.3.4/32 nexthop vrf Vrf-RED 20.0.0.2
        # ('20.0.0.2', 'Vrf-RED', '')
        for item in ['nexthop', 'nexthop-vrf', 'ifname']:
            if item in route:
                if ',' in route[item]:
                    ctx.fail('Only one nexthop can be deleted at a time')
                cli_tuple += (route[item],)
            elif item == 'nexthop-vrf':
                cli_tuple += (vrf,)
            else:
                cli_tuple += ('',)

        if cli_tuple in nh_zip:
            # If cli tuple is in config_db find its index and delete from lists
            idx = nh_zip.index(cli_tuple)
            if len(nh) - 1 >= idx:
                del nh[idx]
            if len(nh_vrf) - 1 >= idx:
                del nh_vrf[idx]
            if len(ifname) - 1 >= idx:
                del ifname[idx]
            if len(distance) - 1 >= idx:
                del distance[idx]
            if len(blackhole) - 1 >= idx:
                del blackhole[idx]
        else:
            ctx.fail('Not found {} in {}'.format(cli_tuple, key))

        if (len(nh) == 0 or (len(nh) == 1 and nh[0] == '')) and \
            (len(ifname) == 0 or (len(ifname) == 1 and ifname[0] == '')):
            # If there are no nexthop and ifname fields in the current record, delete it
            config_db.set_entry("STATIC_ROUTE", key, None)
        else:
            # Otherwise it still has ECMP nexthop or ifname fields, so compose it from the lists into db
            current_entry['nexthop'] = ','.join((str(e)) for e in nh)
            current_entry['nexthop-vrf'] = ','.join((str(e)) for e in nh_vrf)
            current_entry['ifname'] = ','.join((str(e)) for e in ifname)
            current_entry['distance'] = ','.join((str(e)) for e in distance)
            current_entry['blackhole'] = ','.join((str(e)) for e in blackhole)
            config_db.set_entry("STATIC_ROUTE", key, current_entry)

#
# 'acl' group ('config acl ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
def acl():
    """ACL-related configuration tasks"""
    pass

#
# 'add' subgroup ('config acl add ...')
#

@acl.group(cls=clicommon.AbbreviationGroup)
def add():
    """
    Add ACL configuration.
    """
    pass


def get_acl_bound_ports(namespace=None):
    config_db = ConfigDBConnector(namespace=namespace)
    config_db.connect()

    ports = set()
    portchannel_members = set()

    portchannel_member_dict = config_db.get_table("PORTCHANNEL_MEMBER")
    for key in portchannel_member_dict:
        ports.add(key[0])
        portchannel_members.add(key[1])

    port_dict = config_db.get_table("PORT")
    for key in port_dict:
        if key not in portchannel_members:
            ports.add(key)

    return list(ports)


def expand_vlan_ports(port_name, namespace=None):
    """
    Expands a given VLAN interface into its member ports.

    If the provided interface is a VLAN, then this method will return its member ports.

    If the provided interface is not a VLAN, then this method will return a list with only
    the provided interface in it.
    """
    config_db = ConfigDBConnector(namespace=namespace)
    config_db.connect()

    if port_name not in config_db.get_keys("VLAN"):
        return [port_name]

    vlan_members = config_db.get_keys("VLAN_MEMBER")

    members = [member for vlan, member in vlan_members if port_name == vlan]

    if not members:
        raise ValueError("Cannot bind empty VLAN {}".format(port_name))

    return members


def parse_acl_table_info(table_name, table_type, description, ports, stage, namespace=None):
    table_info = {"type": table_type}

    if description:
        table_info["policy_desc"] = description
    else:
        table_info["policy_desc"] = table_name

    if not ports and ports != None:
        raise ValueError("Cannot bind empty list of ports")

    port_list = []
    valid_acl_ports = get_acl_bound_ports(namespace)
    if ports:
        for port in ports.split(","):
            port_list += expand_vlan_ports(port, namespace)
        port_list = list(set(port_list))  # convert to set first to remove duplicate ifaces
    else:
        port_list = valid_acl_ports

    for port in port_list:
        if port not in valid_acl_ports:
            raise ValueError("Cannot bind ACL to specified port {}".format(port))

    table_info["ports"] = port_list

    table_info["stage"] = stage

    return table_info

#
# 'table' subcommand ('config acl add table ...')
#


@add.command('table')
@click.argument("table_name", metavar="<table_name>")
@click.argument("table_type", metavar="<table_type>")
@click.option("-d", "--description")
@click.option("-p", "--ports")
@click.option("-s", "--stage", type=click.Choice(["ingress", "egress"]), default="ingress")
@click.option('-n', '--namespace', help='Namespace name', type=click.Choice(multi_asic.get_namespace_list()))
@click.pass_context
def add_table(ctx, table_name, table_type, description, ports, stage, namespace):
    """
    Add ACL table
    """
    config_db = ConfigDBConnector(namespace=namespace)
    config_db.connect()

    try:
        table_info = parse_acl_table_info(table_name, table_type, description, ports, stage, namespace)
    except ValueError as e:
        ctx.fail("Failed to parse ACL table config: exception={}".format(e))

    config_db.set_entry("ACL_TABLE", table_name, table_info)

#
# 'remove' subgroup ('config acl remove ...')
#

@acl.group(cls=clicommon.AbbreviationGroup)
def remove():
    """
    Remove ACL configuration.
    """
    pass

#
# 'table' subcommand ('config acl remove table ...')
#


@remove.command('table')
@click.argument("table_name", metavar="<table_name>")
@click.option('-n', '--namespace', help='Namespace name', type=click.Choice(multi_asic.get_namespace_list()))
def remove_table(table_name, namespace):
    """
    Remove ACL table
    """
    config_db = ConfigDBConnector(namespace=namespace)
    config_db.connect()
    config_db.set_entry("ACL_TABLE", table_name, None)


#
# 'acl update' group
#

@acl.group(cls=clicommon.AbbreviationGroup)
def update():
    """ACL-related configuration tasks"""
    pass


#
# 'full' subcommand
#

@update.command()
@click.argument('file_name', required=True)
def full(file_name):
    """Full update of ACL rules configuration."""
    log.log_info("'acl update full {}' executing...".format(file_name))
    command = ['acl-loader', 'update', 'full', str(file_name)]
    clicommon.run_command(command)


#
# 'incremental' subcommand
#

@update.command()
@click.argument('file_name', required=True)
def incremental(file_name):
    """Incremental update of ACL rule configuration."""
    log.log_info("'acl update incremental {}' executing...".format(file_name))
    command = ['acl-loader', 'update', 'incremental', str(file_name)]
    clicommon.run_command(command)


#
# 'dropcounters' group ('config dropcounters ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
def dropcounters():
    """Drop counter related configuration tasks"""
    pass


#
# 'install' subcommand ('config dropcounters install')
#
@dropcounters.command()
@click.argument("counter_name", type=str, required=True)
@click.argument("counter_type", type=str, required=True)
@click.argument("reasons",      type=str, required=True)
@click.option("-a", "--alias", type=str, help="Alias for this counter")
@click.option("-g", "--group", type=str, help="Group for this counter")
@click.option("-d", "--desc",  type=str, help="Description for this counter")
@click.option("-w", "--window", type=int, help="Window size in seconds")
@click.option("-dct", "--drop-count-threshold",  type=int,
              help="Minimum threshold for drop counts to be classified as an incident")
@click.option('-ict', '--incident-count-threshold', type=int,
              help="Minimum number of incidents to trigger a persistent drop alert")
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def install(counter_name, alias, group, counter_type, desc, reasons, window,
            incident_count_threshold, drop_count_threshold, verbose, namespace):
    """Install a new drop counter"""
    command = ['dropconfig', '-c', 'install', '-n', str(counter_name), '-t', str(counter_type), '-r', str(reasons)]
    if alias:
        command += ['-a', str(alias)]
    if group:
        command += ['-g', str(group)]
    if desc:
        command += ['-d', str(desc)]
    if namespace:
        command += ['-ns', str(namespace)]
    if window:
        command += ['-w', str(window)]
    if drop_count_threshold:
        command += ['-dct', str(drop_count_threshold)]
    if incident_count_threshold:
        command += ['-ict', str(incident_count_threshold)]

    clicommon.run_command(command, display_cmd=verbose)


#
# 'enable drop monitor' subcommand  ('config dropcounters enable_monitor')
#
@dropcounters.command()
@click.option("-c", "--counter-name", type=str, help="Name of the counter", default=None)
@click.option("-w", "--window", type=int, help="Window size in seconds")
@click.option("-dct", "--drop-count-threshold",  type=int,
              help="Minimum threshold for drop counts to be classified as an incident")
@click.option('-ict', '--incident-count-threshold', type=int,
              help="Minimum number of incidents to trigger a persistent drop alert")
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def enable_monitor(counter_name, window, incident_count_threshold, drop_count_threshold, verbose, namespace):
    """Enable drop monitor feature. If no counter is provided, global feature status is set to enabled."""
    command = ['dropconfig', '-c', 'enable_drop_monitor']
    if counter_name:
        command += ['-n', str(counter_name)]
    if window:
        command += ['-w', str(window)]
    if drop_count_threshold:
        command += ['-dct', str(drop_count_threshold)]
    if incident_count_threshold:
        command += ['-ict', str(incident_count_threshold)]
    if namespace:
        command += ['-ns', str(namespace)]

    clicommon.run_command(command, display_cmd=verbose)


#
# 'disable drop monitor' subcommand  ('config dropcounters disable_monitor')
#
@dropcounters.command()
@click.option("-c", "--counter-name", type=str, help="Name of the counter", default=None)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def disable_monitor(counter_name, verbose, namespace):
    """Disable drop monitor feature. If no counter is provided, global feature status is set to disabled."""
    command = ['dropconfig', '-c', 'disable_drop_monitor']
    if counter_name:
        command += ['-n', str(counter_name)]
    if namespace:
        command += ['-ns', str(namespace)]
    clicommon.run_command(command, display_cmd=verbose)


#
# 'delete' subcommand ('config dropcounters delete')
#
@dropcounters.command()
@click.argument("counter_name", type=str, required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def delete(counter_name, verbose, namespace):
    """Delete an existing drop counter"""
    command = ['dropconfig', '-c', 'uninstall', '-n', str(counter_name)]
    if namespace:
        command += ['-ns', str(namespace)]
    clicommon.run_command(command, display_cmd=verbose)


#
# 'add_reasons' subcommand ('config dropcounters add_reasons')
#
@dropcounters.command('add-reasons')
@click.argument("counter_name", type=str, required=True)
@click.argument("reasons",      type=str, required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def add_reasons(counter_name, reasons, verbose, namespace):
    """Add reasons to an existing drop counter"""
    command = ['dropconfig', '-c', 'add', '-n', str(counter_name), '-r', str(reasons)]
    if namespace:
        command += ['-ns', str(namespace)]
    clicommon.run_command(command, display_cmd=verbose)


#
# 'remove_reasons' subcommand ('config dropcounters remove_reasons')
#
@dropcounters.command('remove-reasons')
@click.argument("counter_name", type=str, required=True)
@click.argument("reasons",      type=str, required=True)
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def remove_reasons(counter_name, reasons, verbose, namespace):
    """Remove reasons from an existing drop counter"""
    command = ['dropconfig', '-c', 'remove', '-n', str(counter_name), '-r', str(reasons)]
    if namespace:
        command += ['-ns', str(namespace)]
    clicommon.run_command(command, display_cmd=verbose)


#
# 'ecn' command ('config ecn ...')
#
@config.command()
@click.option('-profile', metavar='<profile_name>', type=str, required=True, help="Profile name")
@click.option('-rmax', metavar='<red threshold max>', type=int, help="Set red max threshold")
@click.option('-rmin', metavar='<red threshold min>', type=int, help="Set red min threshold")
@click.option('-ymax', metavar='<yellow threshold max>', type=int, help="Set yellow max threshold")
@click.option('-ymin', metavar='<yellow threshold min>', type=int, help="Set yellow min threshold")
@click.option('-gmax', metavar='<green threshold max>', type=int, help="Set green max threshold")
@click.option('-gmin', metavar='<green threshold min>', type=int, help="Set green min threshold")
@click.option('-rdrop', metavar='<red drop probability>', type=click.IntRange(0, 100), help="Set red drop probability")
@click.option('-ydrop', metavar='<yellow drop probability>', type=click.IntRange(0, 100), help="Set yellow drop probability")
@click.option('-gdrop', metavar='<green drop probability>', type=click.IntRange(0, 100), help="Set green drop probability")
@click.option('-v', '--verbose', is_flag=True, help="Enable verbose output")
@multi_asic_util.multi_asic_click_option_namespace
def ecn(profile, rmax, rmin, ymax, ymin, gmax, gmin, rdrop, ydrop, gdrop, verbose, namespace):
    """ECN-related configuration tasks"""
    log.log_info("'ecn -profile {}' executing...".format(profile))
    command = ['ecnconfig', '-p', str(profile)]
    if rmax is not None: command += ['-rmax', str(rmax)]
    if rmin is not None: command += ['-rmin', str(rmin)]
    if ymax is not None: command += ['-ymax', str(ymax)]
    if ymin is not None: command += ['-ymin', str(ymin)]
    if gmax is not None: command += ['-gmax', str(gmax)]
    if gmin is not None: command += ['-gmin', str(gmin)]
    if rdrop is not None: command += ['-rdrop', str(rdrop)]
    if ydrop is not None: command += ['-ydrop', str(ydrop)]
    if gdrop is not None: command += ['-gdrop', str(gdrop)]
    if verbose: command += ["-vv"]
    if namespace is not None:
        command += ['-n', str(namespace)]
    clicommon.run_command(command, display_cmd=verbose)


#
# 'mmu' command ('config mmu...')
#
@config.command()
@click.option('-p', metavar='<profile_name>', type=str, required=True, help="Profile name")
@click.option('-a', metavar='<alpha>', type=click.IntRange(-8,8), help="Set alpha for profile type dynamic")
@click.option('-s', metavar='<staticth>', type=click.IntRange(min=0), help="Set staticth for profile type static")
@click.option('-t', type=click.Choice(["on", "off"]), help="Set packet trimming eligibility")
@click.option('--verbose', '-vv', is_flag=True, help="Enable verbose output")
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def mmu(p, a, s, t, namespace, verbose):
    """mmuconfig configuration tasks"""
    log.log_info("'mmuconfig -p {}' executing...".format(p))
    command = ['mmuconfig', '-p', str(p)]
    if a is not None: command += ['-a', str(a)]
    if s is not None: command += ['-s', str(s)]
    if t is not None:
        command += ['-t', str(t)]
    if namespace is not None:
        command += ['-n', str(namespace)]
    if verbose:
        command += ['-vv']
    clicommon.run_command(command)


#
# 'pfc' group ('config interface pfc ...')
#

@interface.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def pfc(ctx):
    """Set PFC configuration."""
    pass


#
# 'pfc asymmetric' ('config interface pfc asymmetric ...')
#

@pfc.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('status', type=click.Choice(['on', 'off']))
@multi_asic_util.multi_asic_click_option_namespace
@click.pass_context
def asymmetric(ctx, interface_name, status, namespace):
    """Set asymmetric PFC configuration."""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    cmd = ['pfc', 'config', 'asymmetric', str(status), str(interface_name)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd)

#
# 'pfc priority' command ('config interface pfc priority ...')
#

@pfc.command()
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('priority', type=click.Choice([str(x) for x in range(8)]))
@click.argument('status', type=click.Choice(['on', 'off']))
@multi_asic_util.multi_asic_click_option_namespace
@click.pass_context
def priority(ctx, interface_name, priority, status, namespace):
    """Set PFC priority configuration."""
    # Get the config_db connector
    config_db = ctx.obj['config_db']

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = interface_alias_to_name(config_db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    cmd = ['pfc', 'config', 'priority', str(status), str(interface_name), str(priority)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd)

#
# 'buffer' group ('config buffer ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def buffer(ctx):
    """Configure buffer_profile"""
    config_db = ConfigDBConnector()
    config_db.connect()

    if not is_dynamic_buffer_enabled(config_db):
        ctx.fail("This command can only be supported on a system with dynamic buffer enabled")


@buffer.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def profile(ctx):
    """Configure buffer profile"""
    pass


@profile.command('add')
@click.argument('profile', metavar='<profile>', required=True)
@click.option('--xon', metavar='<xon>', type=int, help="Set xon threshold")
@click.option('--xoff', metavar='<xoff>', type=int, help="Set xoff threshold")
@click.option('--size', metavar='<size>', type=int, help="Set reserved size size")
@click.option('--dynamic_th', metavar='<dynamic_th>', type=str, help="Set dynamic threshold")
@click.option('--pool', metavar='<pool>', type=str, help="Buffer pool")
@clicommon.pass_db
def add_profile(db, profile, xon, xoff, size, dynamic_th, pool):
    """Add or modify a buffer profile"""
    config_db = db.cfgdb
    ctx = click.get_current_context()

    profile_entry = config_db.get_entry('BUFFER_PROFILE', profile)
    if profile_entry:
        ctx.fail("Profile {} already exist".format(profile))

    update_profile(ctx, config_db, profile, xon, xoff, size, dynamic_th, pool)


@profile.command('set')
@click.argument('profile', metavar='<profile>', required=True)
@click.option('--xon', metavar='<xon>', type=int, help="Set xon threshold")
@click.option('--xoff', metavar='<xoff>', type=int, help="Set xoff threshold")
@click.option('--size', metavar='<size>', type=int, help="Set reserved size size")
@click.option('--dynamic_th', metavar='<dynamic_th>', type=str, help="Set dynamic threshold")
@click.option('--pool', metavar='<pool>', type=str, help="Buffer pool")
@clicommon.pass_db
def set_profile(db, profile, xon, xoff, size, dynamic_th, pool):
    """Add or modify a buffer profile"""
    config_db = db.cfgdb
    ctx = click.get_current_context()

    profile_entry = config_db.get_entry('BUFFER_PROFILE', profile)
    if not profile_entry:
        ctx.fail("Profile {} doesn't exist".format(profile))

    if not 'xoff' in profile_entry.keys() and xoff:
        ctx.fail("Can't change profile {} from dynamically calculating headroom to non-dynamically one".format(profile))

    update_profile(ctx, config_db, profile, xon, xoff, size, dynamic_th, pool, profile_entry)


def _is_shared_headroom_pool_enabled(ctx, config_db):
    ingress_lossless_pool = config_db.get_entry('BUFFER_POOL', 'ingress_lossless_pool')
    if 'xoff' in ingress_lossless_pool:
        return True

    default_lossless_param_table = config_db.get_table('DEFAULT_LOSSLESS_BUFFER_PARAMETER')
    if not default_lossless_param_table:
        ctx.fail("Dynamic buffer calculation is enabled while no entry found in DEFAULT_LOSSLESS_BUFFER_PARAMETER table")
    default_lossless_param = list(default_lossless_param_table.values())[0]
    over_subscribe_ratio = default_lossless_param.get('over_subscribe_ratio')
    if over_subscribe_ratio and over_subscribe_ratio != '0':
        return True

    return False


def update_profile(ctx, config_db, profile_name, xon, xoff, size, dynamic_th, pool, profile_entry = None):
    config_db = ValidatedConfigDBConnector(config_db)
    params = {}
    if profile_entry:
        params = profile_entry

    shp_enabled = _is_shared_headroom_pool_enabled(ctx, config_db)

    if not pool:
        pool = 'ingress_lossless_pool'
    params['pool'] = pool
    if not config_db.get_entry('BUFFER_POOL', pool):
        ctx.fail("Pool {} doesn't exist".format(pool))

    if xon:
        params['xon'] = xon
    else:
        xon = params.get('xon')

    if xoff:
        params['xoff'] = xoff
    else:
        xoff = params.get('xoff')

    if size:
        params['size'] = size
    else:
        size = params.get('size')

    dynamic_calculate = False if (xon or xoff or size) else True

    if dynamic_calculate:
        params['headroom_type'] = 'dynamic'
        if not dynamic_th:
            ctx.fail("Either size information (xon, xoff, size) or dynamic_th needs to be provided")
        params['dynamic_th'] = dynamic_th
    else:
        if not xon:
            ctx.fail("Xon is mandatory for non-dynamic profile")

        if not xoff:
            if shp_enabled:
                ctx.fail("Shared headroom pool is enabled, xoff is mandatory for non-dynamic profile")
            elif not size:
                ctx.fail("Neither xoff nor size is provided")
            else:
                xoff_number = int(size) - int(xon)
                if xoff_number <= 0:
                    ctx.fail("The xoff must be greater than 0 while we got {} (calculated by: size {} - xon {})".format(xoff_number, size, xon))
                params['xoff'] = str(xoff_number)

        if not size:
            if shp_enabled:
                size = int(xon)
            else:
                size = int(xon) + int(xoff)
            params['size'] = size

        if dynamic_th:
            params['dynamic_th'] = dynamic_th
        elif not params.get('dynamic_th'):
            # Fetch all the keys of default_lossless_buffer_parameter table
            # and then get the default_dynamic_th from that entry (should be only one)
            keys = config_db.get_keys('DEFAULT_LOSSLESS_BUFFER_PARAMETER')
            if len(keys) != 1:
                ctx.fail("Multiple entries are found in DEFAULT_LOSSLESS_BUFFER_PARAMETER while no dynamic_th specified")

            default_lossless_param = config_db.get_entry('DEFAULT_LOSSLESS_BUFFER_PARAMETER', keys[0])
            if 'default_dynamic_th' in default_lossless_param:
                params['dynamic_th'] = default_lossless_param['default_dynamic_th']
            else:
                ctx.fail("No dynamic_th defined in DEFAULT_LOSSLESS_BUFFER_PARAMETER")

    try:
        config_db.set_entry("BUFFER_PROFILE", (profile_name), params)
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

@profile.command('remove')
@click.argument('profile', metavar='<profile>', required=True)
@clicommon.pass_db
def remove_profile(db, profile):
    """Delete a buffer profile"""
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    ctx = click.get_current_context()

    existing_pgs = config_db.get_table("BUFFER_PG")
    for k, v in existing_pgs.items():
        port, pg = k
        referenced_profile = v.get('profile')
        if referenced_profile and referenced_profile == profile:
            ctx.fail("Profile {} is referenced by {}|{} and can't be removed".format(profile, port, pg))

    entry = config_db.get_entry("BUFFER_PROFILE", profile)
    if entry:
        try:
            config_db.set_entry("BUFFER_PROFILE", profile, None)
        except JsonPatchConflict as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        ctx.fail("Profile {} doesn't exist".format(profile))

@buffer.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def shared_headroom_pool(ctx):
    """Configure buffer shared headroom pool"""
    pass


@shared_headroom_pool.command()
@click.argument('ratio', metavar='<ratio>', type=int, required=True)
@clicommon.pass_db
def over_subscribe_ratio(db, ratio):
    """Configure over subscribe ratio"""
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    ctx = click.get_current_context()

    port_number = len(config_db.get_table('PORT'))
    if ratio < 0 or ratio > port_number:
        ctx.fail("Invalid over-subscribe-ratio value {}. It should be in range [0, {}]".format(ratio, port_number))

    default_lossless_param = config_db.get_table("DEFAULT_LOSSLESS_BUFFER_PARAMETER")
    first_item = True
    for k, v in default_lossless_param.items():
        if not first_item:
            ctx.fail("More than one item in DEFAULT_LOSSLESS_BUFFER_PARAMETER table. Only the first one is updated")
        first_item = False

        if ratio == 0:
            if "over_subscribe_ratio" in v.keys():
                v.pop("over_subscribe_ratio")
        else:
            v["over_subscribe_ratio"] = ratio

        try:
            config_db.set_entry("DEFAULT_LOSSLESS_BUFFER_PARAMETER", k, v)
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


@shared_headroom_pool.command()
@click.argument('size', metavar='<size>', type=int, required=True)
@clicommon.pass_db
def size(db, size):
    """Configure shared headroom pool size"""
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    state_db = db.db
    ctx = click.get_current_context()

    _hash = 'BUFFER_MAX_PARAM_TABLE|global'
    buffer_max_params = state_db.get_all(state_db.STATE_DB, _hash)
    if buffer_max_params:
        mmu_size = buffer_max_params.get('mmu_size')
        if mmu_size and int(mmu_size) < size:
            ctx.fail("Shared headroom pool must be less than mmu size ({})".format(mmu_size))

    ingress_lossless_pool = config_db.get_entry("BUFFER_POOL", "ingress_lossless_pool")

    if size == 0:
        if "xoff" in ingress_lossless_pool:
            ingress_lossless_pool.pop("xoff")
    else:
        ingress_lossless_pool["xoff"] = size

    try:
        config_db.set_entry("BUFFER_POOL", "ingress_lossless_pool", ingress_lossless_pool)
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


#
# 'platform' group ('config platform ...')
#

@config.group(cls=clicommon.AbbreviationGroup)
def platform():
    """Platform-related configuration tasks"""

# 'firmware' subgroup ("config platform firmware ...")
@platform.group(cls=clicommon.AbbreviationGroup)
def firmware():
    """Firmware configuration tasks"""
    pass

# 'install' subcommand ("config platform firmware install")
@firmware.command(
    context_settings=dict(
        ignore_unknown_options=True,
        allow_extra_args=True
    ),
    add_help_option=False
)
@click.argument('args', nargs=-1, type=click.UNPROCESSED)
def install(args):
    """Install platform firmware"""
    cmd = ["fwutil", "install"] + list(args)

    try:
        subprocess.check_call(cmd)
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)

# 'update' subcommand ("config platform firmware update")
@firmware.command(
    context_settings=dict(
        ignore_unknown_options=True,
        allow_extra_args=True
    ),
    add_help_option=False
)
@click.argument('args', nargs=-1, type=click.UNPROCESSED)
def update(args):
    """Update platform firmware"""
    cmd = ["fwutil", "update"] + list(args)

    try:
        subprocess.check_call(cmd)
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)

#
# 'watermark' group ("show watermark telemetry interval")
#

@config.group(cls=clicommon.AbbreviationGroup)
def watermark():
    """Configure watermark """
    pass

@watermark.group(cls=clicommon.AbbreviationGroup)
def telemetry():
    """Configure watermark telemetry"""
    pass

@telemetry.command()
@click.argument('interval', required=True)
def interval(interval):
    """Configure watermark telemetry interval"""
    command = ['watermarkcfg', '--config-interval', str(interval)]
    clicommon.run_command(command)


#
# 'interface_naming_mode' subgroup ('config interface_naming_mode ...')
#

@config.group(cls=clicommon.AbbreviationGroup, name='interface_naming_mode')
def interface_naming_mode():
    """Modify interface naming mode for interacting with SONiC CLI"""
    pass

@interface_naming_mode.command('default')
def naming_mode_default():
    """Set CLI interface naming mode to DEFAULT (SONiC port name)"""
    set_interface_naming_mode('default')

@interface_naming_mode.command('alias')
def naming_mode_alias():
    """Set CLI interface naming mode to ALIAS (Vendor port alias)"""
    set_interface_naming_mode('alias')

@interface.group('storm-control')
@click.pass_context
def storm_control(ctx):
    """ Configure storm-control"""
    pass

@storm_control.command('add')
@click.argument('port_name',metavar='<port_name>', required=True)
@click.argument('storm_type',metavar='<storm_type>', required=True, type=click.Choice(["broadcast", "unknown-unicast", "unknown-multicast"]))
@click.argument('kbps',metavar='<kbps_value>', required=True, type=click.IntRange(0,100000000))
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.pass_context
def add_interface_storm(ctx, port_name,storm_type, kbps, namespace):
    if storm_control_set_entry(port_name, kbps, storm_type, namespace) is False:
        ctx.fail("Unable to add {} storm-control to interface {}".format(storm_type, port_name))

@storm_control.command('del')
@click.argument('port_name',metavar='<port_name>', required=True)
@click.argument('storm_type',metavar='<storm_type>', required=True, type=click.Choice(["broadcast", "unknown-unicast", "unknown-multicast"]))
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.pass_context
def del_interface_storm(ctx,port_name,storm_type, namespace):
    if storm_control_delete_entry(port_name, storm_type) is False:
        ctx.fail("Unable to delete {} storm-control from interface {}".format(storm_type, port_name))

def is_loopback_name_valid(loopback_name):
    """Loopback name validation
    """

    if loopback_name[:CFG_LOOPBACK_PREFIX_LEN] != CFG_LOOPBACK_PREFIX :
        return False
    if (loopback_name[CFG_LOOPBACK_PREFIX_LEN:].isdigit() is False or
          int(loopback_name[CFG_LOOPBACK_PREFIX_LEN:]) > CFG_LOOPBACK_ID_MAX_VAL) :
        return False
    if len(loopback_name) > CFG_LOOPBACK_NAME_TOTAL_LEN_MAX:
        return False
    return True

#
# 'loopback' group ('config loopback ...')
#
@config.group()
@click.pass_context
@click.option('-s', '--redis-unix-socket-path', help='unix socket path for redis connection')
def loopback(ctx, redis_unix_socket_path):
    """Loopback-related configuration tasks"""
    kwargs = {}
    if redis_unix_socket_path:
        kwargs['unix_socket_path'] = redis_unix_socket_path
    config_db = ConfigDBConnector(**kwargs)
    config_db.connect(wait_for_init=False)
    ctx.obj = {'db': config_db}

@loopback.command('add')
@click.argument('loopback_name', metavar='<loopback_name>', required=True)
@click.pass_context
def add_loopback(ctx, loopback_name):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        if is_loopback_name_valid(loopback_name) is False:
            ctx.fail("{} is invalid, name should have prefix '{}' and suffix '{}' and should not exceed {} characters"
                    .format(loopback_name, CFG_LOOPBACK_PREFIX, CFG_LOOPBACK_NO, IFACE_NAME_MAX_LEN))

        lo_intfs = [k for k, v in config_db.get_table('LOOPBACK_INTERFACE').items() if type(k) != tuple]
        if loopback_name in lo_intfs:
            ctx.fail("{} already exists".format(loopback_name)) # TODO: MISSING CONSTRAINT IN YANG VALIDATION

    try:
        config_db.set_entry('LOOPBACK_INTERFACE', loopback_name, {"NULL" : "NULL"})
    except ValueError:
        ctx.fail("{} is invalid, name should have prefix '{}' and suffix '{}' ".format(loopback_name, CFG_LOOPBACK_PREFIX, CFG_LOOPBACK_NO))

@loopback.command('del')
@click.argument('loopback_name', metavar='<loopback_name>', required=True)
@click.pass_context
def del_loopback(ctx, loopback_name):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    lo_config_db = config_db.get_table('LOOPBACK_INTERFACE')

    if ADHOC_VALIDATION:
        if is_loopback_name_valid(loopback_name) is False:
            ctx.fail("{} is invalid, name should have prefix '{}' and suffix '{}' "
                    .format(loopback_name, CFG_LOOPBACK_PREFIX, CFG_LOOPBACK_NO))
        lo_intfs = [k for k, v in lo_config_db.items() if type(k) != tuple]
        if loopback_name not in lo_intfs:
            ctx.fail("{} does not exist".format(loopback_name))

    # Dont proceed if the loopback is used in dhcpv4_relay
    try:
        check_dhcpv4_relay_dependencies(config_db, loopback_name, 'interface')
    except ValueError as e:
        ctx.fail(str(e))

    ips = [ k[1] for k in lo_config_db if type(k) == tuple and k[0] == loopback_name ]
    for ip in ips:
        config_db.set_entry('LOOPBACK_INTERFACE', (loopback_name, ip), None)

    try:
        config_db.set_entry('LOOPBACK_INTERFACE', loopback_name, None)
    except JsonPatchConflict:
        ctx.fail("{} does not exist".format(loopback_name))


@config.group(cls=clicommon.AbbreviationGroup)
def ztp():
    """ Configure Zero Touch Provisioning """
    if os.path.isfile('/usr/bin/ztp') is False:
        sys.exit("ZTP feature unavailable in this image version")

    if os.geteuid() != 0:
        sys.exit("Root privileges are required for this operation")

@ztp.command()
@click.option('-y', '--yes', is_flag=True, callback=_abort_if_false,
                expose_value=False, prompt='ZTP will be restarted. You may lose switch data and connectivity, continue?')
@click.argument('run', required=False, type=click.Choice(["run"]))
def run(run):
    """Restart ZTP of the device."""
    command = ['ztp', 'run', '-y']
    clicommon.run_command(command, display_cmd=True)

@ztp.command()
@click.option('-y', '--yes', is_flag=True, callback=_abort_if_false,
                expose_value=False, prompt='Active ZTP session will be stopped and disabled, continue?')
@click.argument('disable', required=False, type=click.Choice(["disable"]))
def disable(disable):
    """Administratively Disable ZTP."""
    command = ['ztp', 'disable', '-y']
    clicommon.run_command(command, display_cmd=True)

@ztp.command()
@click.argument('enable', required=False, type=click.Choice(["enable"]))
def enable(enable):
    """Administratively Enable ZTP."""
    command = ['ztp', 'enable']
    clicommon.run_command(command, display_cmd=True)

#
# 'ntp' group ('config ntp ...')
#
@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def ntp(ctx):
    """NTP server configuration tasks"""
    # This is checking to see if ctx.obj is a dictionary, to differentiate it
    # between unit test scenario and runtime scenario.
    if not isinstance(ctx.obj, dict):
        config_db = ConfigDBConnector()
        config_db.connect()
        ctx.obj = {'db': config_db}


def _restart_chrony_if_needed(ctx, db):
    # YANG validation already restarts chrony through GCU.
    if db.yang_enabled:
        return
    # Type=simple reports hostcfgd active while it waits for warm/fast boot,
    # before subscribing to NTP changes. Its initial load only seeds the cache.
    if subprocess.call(['systemctl', 'is-active', '--quiet', 'hostcfgd']) == 0:
        try:
            state_db = swsscommon.DBConnector('STATE_DB', 0)
            if not swsscommon.RestartWaiter.isAdvancedBootInProgress(state_db):
                return
        except RuntimeError as e:
            log.log_warning(
                "Unable to check warm/fast boot state: {}; restarting chrony synchronously.".format(e),
                also_print_to_console=True)
    try:
        click.echo("Restarting chrony service...")
        clicommon.run_command(['systemctl', 'restart', 'chrony'], display_cmd=False)
    except SystemExit as e:
        ctx.fail("Restart service chrony failed with error {}".format(e))


@ntp.command('add')
@click.argument('ntp_ip_address', metavar='<ntp_ip_address>', required=True)
@click.option('--association-type', type=click.Choice(["server", "pool"], case_sensitive=False), default="server",
              help="Define the association type for this NTP server")
@click.option('--iburst', is_flag=True, help="Enable iburst for this NTP server")
@click.option('--version', type=int, help="Specify the version for this NTP server")
@click.pass_context
def add_ntp_server(ctx, ntp_ip_address, association_type, iburst, version):
    """ Add NTP server IP """
    if ADHOC_VALIDATION:
        if not clicommon.is_ipaddress(ntp_ip_address) and association_type != "pool":
            ctx.fail('Invalid IP address')
    db = ValidatedConfigDBConnector(ctx.obj['db'])
    ntp_servers = db.get_table("NTP_SERVER")
    if ntp_ip_address in ntp_servers:
        click.echo("NTP server {} is already configured".format(ntp_ip_address))
        return
    else:
        ntp_server_options = {}
        if version:
            ntp_server_options['version'] = version
        if association_type != "server":
            ntp_server_options['association_type'] = association_type
        if iburst:
            ntp_server_options['iburst'] = "on"
        try:
            db.set_entry('NTP_SERVER', ntp_ip_address, ntp_server_options)
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        click.echo("NTP server {} added to configuration".format(ntp_ip_address))
        _restart_chrony_if_needed(ctx, db)

@ntp.command('del')
@click.argument('ntp_ip_address', metavar='<ntp_ip_address>', required=True)
@click.pass_context
def del_ntp_server(ctx, ntp_ip_address):
    """ Delete NTP server IP """
    db = ValidatedConfigDBConnector(ctx.obj['db'])
    ntp_servers = db.get_table("NTP_SERVER")
    if ntp_ip_address in ntp_servers:
        try:
            db.set_entry('NTP_SERVER', '{}'.format(ntp_ip_address), None)
        except JsonPatchConflict as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        click.echo("NTP server {} removed from configuration".format(ntp_ip_address))
    else:
        ctx.fail("NTP server {} is not configured.".format(ntp_ip_address))
    _restart_chrony_if_needed(ctx, db)

#
# 'sflow' group ('config sflow ...')
#
@config.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def sflow(ctx):
    """sFlow-related configuration tasks"""
    config_db = ConfigDBConnector()
    config_db.connect()
    ctx.obj = {'db': config_db}

#
# 'sflow' command ('config sflow enable')
#
@sflow.command()
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def enable(ctx):
    """Enable sFlow"""
    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'up'}}
    else:
        sflow_tbl['global']['admin_state'] = 'up'

    try:
        config_db.mod_entry('SFLOW', 'global', sflow_tbl['global'])
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

    try:
        proc = subprocess.Popen(['systemctl', 'is-active', 'sflow'], text=True, stdout=subprocess.PIPE)
        (out, err) = proc.communicate()
    except SystemExit as e:
        ctx.fail("Unable to check sflow status {}".format(e))

    if out != "active":
        log.log_info("sflow service is not enabled. Starting sflow docker...")
        clicommon.run_command(['sudo', 'systemctl', 'enable', 'sflow'])
        clicommon.run_command(['sudo', 'systemctl', 'start', 'sflow'])

#
# 'sflow' command ('config sflow disable')
#
@sflow.command()
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def disable(ctx):
    """Disable sFlow"""
    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'down'}}
    else:
        sflow_tbl['global']['admin_state'] = 'down'

    try:
        config_db.mod_entry('SFLOW', 'global', sflow_tbl['global'])
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'sflow' command ('config sflow polling-interval ...')
#
@sflow.command('polling-interval')
@click.argument('interval',  metavar='<polling_interval>', required=True,
                type=int)
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def polling_int(ctx, interval):
    """Set polling-interval for counter-sampling (0 to disable)"""
    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    if ADHOC_VALIDATION:
        if interval not in range(5, 301) and interval != 0:
            ctx.fail("Polling interval must be between 5-300 (0 to disable)")

    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'down'}}

    sflow_tbl['global']['polling_interval'] = interval
    try:
        config_db.mod_entry('SFLOW', 'global', sflow_tbl['global'])
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

def is_port_egress_sflow_supported():
    state_db = SonicV2Connector(use_unix_socket_path=True)
    state_db.connect(state_db.STATE_DB, False)
    entry_name="SWITCH_CAPABILITY|switch"
    supported = state_db.get(state_db.STATE_DB, entry_name,"PORT_EGRESS_SAMPLE_CAPABLE")
    return supported

#
# 'sflow' command ('config sflow sample-direction ...')
#
@sflow.command('sample-direction')
@click.argument('direction',  metavar='<sample_direction>', required=True, type=str)
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def global_sample_direction(ctx, direction):
    """Set sampling direction """
    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    if ADHOC_VALIDATION:
        if direction:
            if direction not in ['rx', 'tx', 'both']:
                ctx.fail("Direction {} is invalid".format(direction))

            if ((direction == 'tx' or direction == 'both') and (is_port_egress_sflow_supported() == 'false')):
                ctx.fail("Sample direction {} is not supported on this platform".format(direction))

    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'down'}}

    sflow_tbl['global']['sample_direction'] = direction
    try:
        config_db.mod_entry('SFLOW', 'global', sflow_tbl['global'])
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))


def is_sflow_mirror_on_drop_supported():
    state_db = SonicV2Connector(use_unix_socket_path=True)
    state_db.connect(state_db.STATE_DB, False)
    entry_name = "SWITCH_CAPABILITY|switch"
    supported = state_db.get(state_db.STATE_DB, entry_name, "MIRROR_ON_DROP_CAPABLE")
    return supported


#
# 'sflow' command ('config sflow drop-monitor-limit ...')
#
@sflow.command('drop-monitor-limit')
@click.argument('limit', metavar='<packet_per_second>', required=True, type=int)
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def drop_monitor_limit(ctx, limit):
    """Enable and rate limit dropped packet notifications. (1-500, 0 to disable)"""
    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    if ADHOC_VALIDATION:
        if is_sflow_mirror_on_drop_supported() == 'false':
            ctx.fail("Drop monitor is not supported on this platform")

    if limit not in range(0, 501):
        ctx.fail("Drop monitor limit must be between 1-500 (0 to disable)")

    config_db = ctx.obj['db']
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'down'}}

    sflow_tbl['global']['drop_monitor_limit'] = limit
    config_db.mod_entry('SFLOW', 'global', sflow_tbl['global'])


def is_valid_sample_rate(rate):
    return rate.isdigit() and int(rate) in range(256, 8388608 + 1)


#
# 'sflow interface' group
#
@sflow.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def interface(ctx):
    """Configure sFlow settings for an interface"""
    pass

#
# 'sflow' command ('config sflow interface enable  ...')
#
@interface.command()
@click.argument('ifname', metavar='<interface_name>', required=True, type=str)
@click.pass_context
def enable(ctx, ifname):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        if not interface_name_is_valid(config_db, ifname) and ifname != 'all':
            click.echo("Invalid interface name")
            return

    intf_dict = config_db.get_table('SFLOW_SESSION')

    if intf_dict and ifname in intf_dict:
        intf_dict[ifname]['admin_state'] = 'up'
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname, intf_dict[ifname])
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname, {'admin_state': 'up'})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'sflow' command ('config sflow interface disable  ...')
#
@interface.command()
@click.argument('ifname', metavar='<interface_name>', required=True, type=str)
@click.pass_context
def disable(ctx, ifname):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        if not interface_name_is_valid(config_db, ifname) and ifname != 'all':
            click.echo("Invalid interface name")
            return

    intf_dict = config_db.get_table('SFLOW_SESSION')

    if intf_dict and ifname in intf_dict:
        intf_dict[ifname]['admin_state'] = 'down'
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname, intf_dict[ifname])
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname,
                                {'admin_state': 'down'})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'sflow' command ('config sflow interface sample-rate  ...')
#
@interface.command('sample-rate')
@click.argument('ifname', metavar='<interface_name>', required=True, type=str)
@click.argument('rate', metavar='<sample_rate>', required=True, type=str)
@click.pass_context
def sample_rate(ctx, ifname, rate):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        if not interface_name_is_valid(config_db, ifname) and ifname != 'all':
            click.echo('Invalid interface name')
            return
        if not is_valid_sample_rate(rate) and rate != 'default':
            click.echo('Error: Sample rate must be between 256 and 8388608 or default')
            return

    sess_dict = config_db.get_table('SFLOW_SESSION')

    if sess_dict and ifname in sess_dict.keys():
        if rate == 'default':
            if 'sample_rate' not in sess_dict[ifname]:
                return
            del sess_dict[ifname]['sample_rate']
            try:
                config_db.set_entry('SFLOW_SESSION', ifname, sess_dict[ifname])
            except ValueError as e:
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))
            return
        sess_dict[ifname]['sample_rate'] = rate
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname, sess_dict[ifname])
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        if rate != 'default':
            try:
                config_db.mod_entry('SFLOW_SESSION', ifname, {'sample_rate': rate})
            except ValueError as e:
                ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'sflow' command ('config sflow interface sample-direction  ...')
#
@interface.command('sample-direction')
@click.argument('ifname', metavar='<interface_name>', required=True, type=str)
@click.argument('direction', metavar='<sample_direction>', required=True, type=str)
@click.pass_context
def interface_sample_direction(ctx, ifname, direction):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        if not interface_name_is_valid(config_db, ifname) and ifname != 'all':
            click.echo('Invalid interface name')
            return
        if direction:
            if direction not in ['rx', 'tx', 'both']:
                ctx.fail("Direction {} is invalid".format(direction))

            if (direction == 'tx' or direction == 'both') and (is_port_egress_sflow_supported() == 'false'):
                ctx.fail("Sample direction {} is not supported on this platform".format(direction))

    sess_dict = config_db.get_table('SFLOW_SESSION')

    if sess_dict and ifname in sess_dict.keys():
        sess_dict[ifname]['sample_direction'] = direction
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname, sess_dict[ifname])
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    else:
        try:
            config_db.mod_entry('SFLOW_SESSION', ifname, {'sample_direction': direction})
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))


#
# 'sflow collector' group
#
@sflow.group(cls=clicommon.AbbreviationGroup)
@click.pass_context
def collector(ctx):
    """Add/Delete a sFlow collector"""
    pass

def is_valid_collector_info(name, ip, port, vrf_name):
    if len(name) > 16:
        click.echo("Collector name must not exceed 16 characters")
        return False

    if port not in range(0, 65535 + 1):
        click.echo("Collector port number must be between 0 and 65535")
        return False

    if not clicommon.is_ipaddress(ip):
        click.echo("Invalid IP address")
        return False

    if vrf_name != 'default' and vrf_name != 'mgmt':
        click.echo("Only 'default' and 'mgmt' VRF are supported")
        return False

    return True

#
# 'sflow' command ('config sflow collector add ...')
#
@collector.command()
@click.option('--port', required=False, type=int, default=6343,
              help='Collector port number')
@click.option('--vrf', required=False, type=str, default='default',
              help='Collector VRF')
@click.argument('name', metavar='<collector_name>', required=True)
@click.argument('ipaddr', metavar='<IPv4/v6_address>', required=True)
@click.pass_context
def add(ctx, name, ipaddr, port, vrf):
    """Add a sFlow collector"""
    ipaddr = ipaddr.lower()

    if not is_valid_collector_info(name, ipaddr, port, vrf):
        return

    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    collector_tbl = config_db.get_table('SFLOW_COLLECTOR')

    if (collector_tbl and name not in collector_tbl and len(collector_tbl) == 2):
        click.echo("Only 2 collectors can be configured, please delete one")
        return

    try:
        config_db.mod_entry('SFLOW_COLLECTOR', name,
                            {"collector_ip": ipaddr,  "collector_port": port,
                             "collector_vrf": vrf})
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    return

#
# 'sflow' command ('config sflow collector del ...')
#
@collector.command('del')
@click.argument('name', metavar='<collector_name>', required=True)
@click.pass_context
def del_collector(ctx, name):
    """Delete a sFlow collector"""
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    if ADHOC_VALIDATION:
        collector_tbl = config_db.get_table('SFLOW_COLLECTOR')

        if name not in collector_tbl:
            click.echo("Collector: {} not configured".format(name))
            return

    try:
        config_db.set_entry('SFLOW_COLLECTOR', name, None)
    except (JsonPatchConflict, JsonPointerException) as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'sflow agent-id' group
#
@sflow.group(cls=clicommon.AbbreviationGroup, name='agent-id')
@click.pass_context
def agent_id(ctx):
    """Add/Delete a sFlow agent"""
    pass

#
# 'sflow' command ('config sflow agent-id add ...')
#
@agent_id.command()
@click.argument('ifname', metavar='<interface_name>', required=True)
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def add(ctx, ifname):
    """Add sFlow agent information"""
    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    if ADHOC_VALIDATION:
        if ifname not in netifaces.interfaces():
            click.echo("Invalid interface name")
            return

    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'down'}}

    if 'agent_id' in sflow_tbl['global']:
        click.echo("Agent already configured. Please delete it first.")
        return

    sflow_tbl['global']['agent_id'] = ifname
    try:
        config_db.mod_entry('SFLOW', 'global', sflow_tbl['global'])
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# 'sflow' command ('config sflow agent-id del')
#
@agent_id.command('del')
@click.pass_context
@try_lock(SAMPLING_CONFIG_LOCK, timeout=0)
def delete(ctx):
    """Delete sFlow agent information"""
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sflow_tbl = config_db.get_table('SFLOW')

    if not sflow_tbl:
        sflow_tbl = {'global': {'admin_state': 'down'}}

    if 'agent_id' not in sflow_tbl['global']:
        click.echo("sFlow agent not configured.")
        return

    port_mirror.reject_sflow_global_with_sample_bindings(ctx, ctx.obj['db'])
    sflow_tbl['global'].pop('agent_id')
    try:
        config_db.set_entry('SFLOW', 'global', sflow_tbl['global'])
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))

#
# set ipv6 link local mode on a given interface
#
def set_ipv6_link_local_only_on_interface(config_db, interface_dict, interface_type, interface_name, mode):

    curr_mode = config_db.get_entry(interface_type, interface_name).get('ipv6_use_link_local_only')
    if curr_mode is not None:
        if curr_mode == mode:
            return
    else:
        if mode == "disable":
            return

    if mode == "enable":
        config_db.mod_entry(interface_type, interface_name, {"ipv6_use_link_local_only": mode})
        return

    # If we are disabling the ipv6 link local on an interface, and if no other interface
    # attributes/ip addresses are configured on the interface, delete the interface from the interface table
    exists = False
    for key in interface_dict.keys():
        if not isinstance(key, tuple):
            if interface_name == key:
                #Interface bound to non-default-vrf do not delete the entry
                if 'vrf_name' in interface_dict[key]:
                    if len(interface_dict[key]['vrf_name']) > 0:
                        exists = True
                        break
            continue
        if interface_name in key:
            exists = True
            break

    if exists:
        config_db.mod_entry(interface_type, interface_name, {"ipv6_use_link_local_only": mode})
    else:
        config_db.set_entry(interface_type, interface_name, None)

#
# 'ipv6' group ('config ipv6 ...')
#

@config.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=True if multi_asic.is_multi_asic() else False,
              type=click.Choice(multi_asic.get_namespace_list()))
@click.pass_context
def ipv6(ctx, namespace):
    """IPv6 configuration"""
    if namespace is None:
        namespace = DEFAULT_NAMESPACE
    config_db = multi_asic.connect_config_db_for_ns(namespace)
    ctx.ensure_object(dict)
    ctx.obj['config_db'] = config_db
    ctx.obj['namespace'] = str(namespace)

#
# 'enable' command ('config ipv6 enable ...')
#
@ipv6.group()
@click.pass_context
def enable(ctx):
    """Enable IPv6 on all interfaces """

#
# 'link-local' command ('config ipv6 enable link-local')
#
@enable.command('link-local')
@click.pass_context
def enable_link_local(ctx):
    """Enable IPv6 link-local on all interfaces """
    config_db = ctx.obj['config_db']
    vlan_member_table = config_db.get_table('VLAN_MEMBER')
    portchannel_member_table = config_db.get_table('PORTCHANNEL_MEMBER')

    mode = "enable"

    # Enable ipv6 link local on VLANs
    vlan_dict = config_db.get_table('VLAN')
    for key in vlan_dict.keys():
        set_ipv6_link_local_only_on_interface(config_db, vlan_dict, 'VLAN_INTERFACE', key, mode)

    # Enable ipv6 link local on PortChannels
    portchannel_dict = config_db.get_table('PORTCHANNEL')
    for key in portchannel_dict.keys():
        if interface_is_in_vlan(vlan_member_table, key):
            continue
        set_ipv6_link_local_only_on_interface(config_db, portchannel_dict, 'PORTCHANNEL_INTERFACE', key, mode)

    port_dict = config_db.get_table('PORT')
    for key in port_dict.keys():
        if interface_is_in_portchannel(portchannel_member_table, key) or interface_is_in_vlan(vlan_member_table, key):
            continue
        set_ipv6_link_local_only_on_interface(config_db, port_dict, 'INTERFACE', key, mode)

#
# 'disable' command ('config ipv6 disable ...')
#
@ipv6.group()
@click.pass_context
def disable(ctx):
    """Disable IPv6 on all interfaces """

#
# 'link-local' command ('config ipv6 disable link-local')
#
@disable.command('link-local')
@click.pass_context
def disable_link_local(ctx):
    """Disable IPv6 link local on all interfaces """
    config_db = ctx.obj['config_db']

    mode = "disable"

    tables = ['INTERFACE', 'VLAN_INTERFACE', 'PORTCHANNEL_INTERFACE']

    for table_type in tables:
        table_dict = config_db.get_table(table_type)
        if table_dict:
            for key in table_dict.keys():
                if isinstance(key, str) is False:
                    continue
                set_ipv6_link_local_only_on_interface(config_db, table_dict, table_type, key, mode)

# 'static-anycast-gateway' group ('config static-anycast-gateway ...')
#


@config.group(cls=clicommon.AbbreviationGroup, name='static-anycast-gateway')
def static_anycast_gateway():
    """sag-related configuration tasks"""
    pass

#
# 'static-anycast-gateway mac_address' group
#


@static_anycast_gateway.group(cls=clicommon.AbbreviationGroup, name='mac_address')
def mac_address():
    """Add/Delete static-anycast-gateway mac address"""
    pass


@mac_address.command('add')
@click.argument('mac_address', metavar='<mac_address>', required=True, type=str)
@clicommon.pass_db
def add_mac(db, mac_address):
    """Add static-anycast-gateway mac address command"""
    log.log_info(f"'static-anycast-gateway mac_address add {mac_address}' executing...")

    try:
        gateway_mac = netaddr.EUI(mac_address)
    except Exception:
        click.get_current_context().fail(f'static-anycast-gateway MAC address {mac_address} format is not valid.')

    if (gateway_mac.words[0] & 0b01):
        click.get_current_context().fail(
            f'static-anycast-gateway MAC address {mac_address} is multicast, only allow unicast.')

    if not db.cfgdb.get_entry('SAG', 'GLOBAL'):
        db.cfgdb.set_entry('SAG', 'GLOBAL', {'gateway_mac': mac_address})
    else:
        click.get_current_context().fail(
            f'static-anycast-gateway MAC address {mac_address} already exists. Remove it first'
        )


@mac_address.command('del')
@clicommon.pass_db
def del_mac(db):
    """Del static-anycast-gateway mac address command"""
    sag_entry = db.cfgdb.get_entry('SAG', 'GLOBAL')
    if sag_entry:
        mac_address = sag_entry.get('gateway_mac', 'unknown')
        if mac_address == 'unknown':
            click.get_current_context().fail('static-anycast-gateway MAC address not found.')
        log.log_info(f"'static-anycast-gateway mac_address del {mac_address}' executing...")
        vlan_intf_table = db.cfgdb.get_table('VLAN_INTERFACE') or {}
        enabled_vlans = sorted(vlan for vlan, entry in vlan_intf_table.items()
                               if entry.get('static_anycast_gateway') == 'true')
        if enabled_vlans:
            click.get_current_context().fail(
                'static-anycast-gateway MAC address is in use by VLAN interfaces: {}'.format(
                    ', '.join(enabled_vlans)
                )
            )
        remaining_entry = dict(sag_entry)
        remaining_entry.pop('gateway_mac', None)
        db.cfgdb.set_entry('SAG', 'GLOBAL', remaining_entry if remaining_entry else None)
    else:
        log.log_info("'static-anycast-gateway mac_address del' executing...")
        click.get_current_context().fail('static-anycast-gateway MAC address not found.')

#
# 'rate' group ('config rate ...')
#

@config.group()
def rate():
    """Set port rates configuration."""
    pass


@rate.command()
@click.argument('interval', metavar='<interval>', type=click.IntRange(min=1, max=1000), required=True)
@click.argument('rates_type', type=click.Choice(['all', 'port', 'rif', 'flowcnt-trap']), default='all')
def smoothing_interval(interval, rates_type):
    """Set rates smoothing interval """
    counters_db = SonicV2Connector()
    counters_db.connect('COUNTERS_DB')

    alpha = 2.0/(interval + 1)

    if rates_type in ['port', 'all']:
        counters_db.set('COUNTERS_DB', 'RATES:PORT', 'PORT_SMOOTH_INTERVAL', interval)
        counters_db.set('COUNTERS_DB', 'RATES:PORT', 'PORT_ALPHA', alpha)
    if rates_type in ['rif', 'all']:
        counters_db.set('COUNTERS_DB', 'RATES:RIF', 'RIF_SMOOTH_INTERVAL', interval)
        counters_db.set('COUNTERS_DB', 'RATES:RIF', 'RIF_ALPHA', alpha)
    if rates_type in ['flowcnt-trap', 'all']:
        counters_db.set('COUNTERS_DB', 'RATES:TRAP', 'TRAP_SMOOTH_INTERVAL', interval)
        counters_db.set('COUNTERS_DB', 'RATES:TRAP', 'TRAP_ALPHA', alpha)


# Load plugins and register them
helper = util_base.UtilHelper()
helper.load_and_register_plugins(plugins, config)

#
# 'subinterface' group ('config subinterface ...')
#
@config.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=True if multi_asic.is_multi_asic() else False,
              type=click.Choice(multi_asic.get_namespace_list()))
@click.option('-s', '--redis-unix-socket-path', help='unix socket path for redis connection')
@click.pass_context
def subinterface(ctx, namespace, redis_unix_socket_path):
    """subinterface-related configuration tasks"""
    if namespace is None:
        namespace = DEFAULT_NAMESPACE
    kwargs = {'namespace': str(namespace)}
    if redis_unix_socket_path:
        kwargs['unix_socket_path'] = redis_unix_socket_path
        kwargs['use_unix_socket_path'] = True
    config_db = ConfigDBConnector(**kwargs)
    config_db.connect(wait_for_init=False)
    ctx.obj = {'db': config_db, 'namespace': str(namespace)}

def subintf_vlan_check(config_db, parent_intf, vlan):
    subintf_db = config_db.get_table('VLAN_SUB_INTERFACE')
    subintf_names = [k for k in subintf_db if type(k) != tuple]
    for subintf in subintf_names:
        sub_intf_sep_idx = subintf.find(VLAN_SUB_INTERFACE_SEPARATOR)
        if sub_intf_sep_idx == -1:
            continue
        if parent_intf == subintf[:sub_intf_sep_idx]:
            if 'vlan' in subintf_db[subintf]:
                if str(vlan) == subintf_db[subintf]['vlan']:
                    return True
            else:
                vlan_id = subintf[sub_intf_sep_idx + 1:]
                if str(vlan) == vlan_id:
                    return True
    return False

def is_subintf_shortname(intf):
    if VLAN_SUB_INTERFACE_SEPARATOR in intf:
        if intf.startswith("Ethernet") or intf.startswith("PortChannel"):
            return False
        return True
    return False

@subinterface.command('add')
@click.argument('subinterface_name', metavar='<subinterface_name>', required=True)
@click.argument('vid', metavar='<vid>', required=False, type=click.IntRange(1,4094))
@click.pass_context
def add_subinterface(ctx, subinterface_name, vid):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])
    sub_intf_sep_idx = subinterface_name.find(VLAN_SUB_INTERFACE_SEPARATOR)
    interface_alias = subinterface_name[:sub_intf_sep_idx]
    if ADHOC_VALIDATION:
        if sub_intf_sep_idx == -1:
            ctx.fail("{} is invalid vlan subinterface".format(subinterface_name))

        if interface_alias is None:
            ctx.fail("{} invalid subinterface".format(interface_alias))
        if not isInterfaceNameValid(subinterface_name):
            ctx.fail("Subinterface name length should not exceed {} characters".format(IFACE_NAME_MAX_LEN))

        if interface_alias.startswith("Po") is True:
            intf_table_name = CFG_PORTCHANNEL_PREFIX
        elif interface_alias.startswith("Eth") is True:
            intf_table_name = 'PORT'
        else:
            ctx.fail("{} is invalid vlan subinterface".format(subinterface_name))

        port_dict = config_db.get_table(intf_table_name)
        parent_intf = get_intf_longname(interface_alias)
        if interface_alias is not None:
            if not port_dict:
                ctx.fail("{} parent interface not found. {} table none".format(interface_alias, intf_table_name))
            if parent_intf not in port_dict.keys():
                ctx.fail("{} parent interface not found".format(subinterface_name))

        # Validate if parent is portchannel member
        portchannel_member_table = config_db.get_table('PORTCHANNEL_MEMBER')
        if interface_is_in_portchannel(portchannel_member_table, parent_intf): # TODO: MISSING CONSTRAINT IN YANG MODEL
            ctx.fail("{} is configured as a member of portchannel. Cannot configure subinterface"
                    .format(parent_intf))

        # Validate if parent is vlan member
        vlan_member_table = config_db.get_table('VLAN_MEMBER')
        if interface_is_in_vlan(vlan_member_table, parent_intf): # TODO: MISSING CONSTRAINT IN YANG MODEL
            ctx.fail("{} is configured as a member of vlan. Cannot configure subinterface"
                    .format(parent_intf))

        sub_intfs = [k for k,v in config_db.get_table('VLAN_SUB_INTERFACE').items() if type(k) != tuple]
        if subinterface_name in sub_intfs:
            ctx.fail("{} already exists".format(subinterface_name)) # TODO: MISSING CONSTRAINT IN YANG MODEL

        if subintf_vlan_check(config_db, get_intf_longname(interface_alias), vid) is True:
            ctx.fail("Vlan {} encap already configured on other subinterface on {}".format(vid, interface_alias)) # TODO: MISSING CONSTRAINT IN YANG MODEL

        if vid is None and is_subintf_shortname(subinterface_name):
            ctx.fail("{} Encap vlan is mandatory or short name subinterfaces".format(subinterface_name)) # TODO: MISSING CONSTRAINT IN YANG MODEL

    subintf_dict = {}
    if vid is not None:
        subintf_dict.update({"vlan" : vid})
    subintf_dict.update({"admin_status" : "up"})

    try:
        config_db.set_entry('VLAN_SUB_INTERFACE', subinterface_name, subintf_dict)
    except ValueError as e:
        ctx.fail("Invalid vlan subinterface. Error: {}".format(e))

@subinterface.command('del')
@click.argument('subinterface_name', metavar='<subinterface_name>', required=True)
@click.pass_context
def del_subinterface(ctx, subinterface_name):
    config_db = ValidatedConfigDBConnector(ctx.obj['db'])

    if ADHOC_VALIDATION:
        sub_intf_sep_idx = subinterface_name.find(VLAN_SUB_INTERFACE_SEPARATOR)
        if sub_intf_sep_idx == -1:
            ctx.fail("{} is invalid vlan subinterface".format(subinterface_name))

        #subinterface_name = subintf_get_shortname(subinterface_name)
        if interface_name_is_valid(config_db, subinterface_name) is False:
            ctx.fail("{} is invalid ".format(subinterface_name))

        subintf_config_db = config_db.get_table('VLAN_SUB_INTERFACE')
        sub_intfs = [k for k,v in subintf_config_db.items() if type(k) != tuple]
        if subinterface_name not in sub_intfs:
            ctx.fail("{} does not exists".format(subinterface_name))

    ips = {}
    ips = [ k[1] for k in config_db.get_table('VLAN_SUB_INTERFACE') if type(k) == tuple and k[0] == subinterface_name ]
    for ip in ips:
        try:
            ipaddress.ip_network(ip, strict=False)
            config_db.set_entry('VLAN_SUB_INTERFACE', (subinterface_name, ip), None)
        except ValueError:
            ctx.fail("Invalid ip {} found on interface {}".format(ip, subinterface_name))

    subintf_config_db = config_db.get_table('INTERFACE')
    ips = [ k[1] for k in subintf_config_db if type(k) == tuple and k[0] == subinterface_name ]
    for ip in ips:
        config_db.set_entry('INTERFACE', (subinterface_name, ip), None)

    try:
        config_db.set_entry('VLAN_SUB_INTERFACE', subinterface_name, None)
    except JsonPatchConflict as e:
        ctx.fail("{} is invalid vlan subinterface. Error: {}".format(subinterface_name, e))


#
# 'clock' group ('config clock ...')
#
@config.group()
def clock():
    """Configuring system clock"""
    pass


def get_tzs(ctx, param, incomplete):
    ret = clicommon.run_command(['timedatectl', 'list-timezones'],
                                display_cmd=False, ignore_error=False,
                                return_cmd=True)
    if len(ret) == 0:
        return []

    lst = ret[0].split('\n')
    return [k for k in lst if incomplete in k]


@clock.command()
@click.argument('timezone', metavar='<timezone_name>', required=True,
                shell_complete=get_tzs)
def timezone(timezone):
    """Set system timezone"""

    if timezone not in get_tzs(None, None, ''):
        click.echo(f'Timezone {timezone} does not conform format')
        sys.exit(1)

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry(swsscommon.CFG_DEVICE_METADATA_TABLE_NAME, 'localhost',
                        {'timezone': timezone})


@clock.command()
@click.argument('date', metavar='<YYYY-MM-DD>', required=True)
@click.argument('time', metavar='<HH:MM:SS>', required=True)
def date(date, time):
    """Set system date and time"""
    valid = True
    try:
        datetime.datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        click.echo(f'Date {date} does not conform format YYYY-MM-DD')
        valid = False

    try:
        datetime.datetime.strptime(time, '%H:%M:%S')
    except ValueError:
        click.echo(f'Time {time} does not conform format HH:MM:SS')
        valid = False

    if not valid:
        sys.exit(1)

    date_time = f'{date} {time}'
    clicommon.run_command(['timedatectl', 'set-time', date_time])


#
# 'asic-sdk-health-event' group ('config asic-sdk-health-event ...')
#
@config.group()
def asic_sdk_health_event():
    """Configuring asic-sdk-health-event"""
    pass


@asic_sdk_health_event.group()
def suppress():
    """Suppress ASIC/SDK health event"""
    pass


def handle_asic_sdk_health_suppress(db, severity, category_list, max_events, namespace):
    ctx = click.get_current_context()

    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()
    else:
        namespace_list = [DEFAULT_NAMESPACE]

    severityCapabilities = {
        "fatal": "REG_FATAL_ASIC_SDK_HEALTH_CATEGORY",
        "warning": "REG_WARNING_ASIC_SDK_HEALTH_CATEGORY",
        "notice": "REG_NOTICE_ASIC_SDK_HEALTH_CATEGORY"
    }

    if category_list:
        categories = {"software", "firmware", "cpu_hw", "asic_hw"}

        if category_list == 'none':
            suppressedCategoriesList = []
        elif category_list == 'all':
            suppressedCategoriesList = list(categories)
        else:
            suppressedCategoriesList = category_list.split(',')

            unsupportCategories = set(suppressedCategoriesList) - categories
            if unsupportCategories:
                ctx.fail("Invalid category(ies): {}".format(unsupportCategories))

    for ns in namespace_list:
        if namespace and namespace != ns:
            continue

        config_db = db.cfgdb_clients[ns]
        state_db = db.db_clients[ns]

        entry_name = "SWITCH_CAPABILITY|switch"
        if "true" != state_db.get(state_db.STATE_DB, entry_name, "ASIC_SDK_HEALTH_EVENT"):
            ctx.fail("ASIC/SDK health event is not supported on the platform")

        if "true" != state_db.get(state_db.STATE_DB, entry_name, severityCapabilities[severity]):
            ctx.fail("Suppressing ASIC/SDK health {} event is not supported on the platform".format(severity))

        entry = config_db.get_entry("SUPPRESS_ASIC_SDK_HEALTH_EVENT", severity)
        need_remove = False
        noarg = True

        if category_list:
            noarg = False
            if suppressedCategoriesList:
                entry["categories"] = suppressedCategoriesList
            elif entry.get("categories"):
                entry.pop("categories")
                need_remove = True

        if max_events is not None:
            noarg = False
            if max_events > 0:
                entry["max_events"] = max_events
            elif entry.get("max_events"):
                entry.pop("max_events")
                need_remove = True

        if noarg:
            ctx.fail("At least one argument should be provided!")

        if entry:
            config_db.set_entry("SUPPRESS_ASIC_SDK_HEALTH_EVENT", severity, entry)
        elif need_remove:
            config_db.set_entry("SUPPRESS_ASIC_SDK_HEALTH_EVENT", severity, None)


@suppress.command()
@click.option('--category-list', metavar='<category_list>', type=str, help="Categories to be suppressed")
@click.option('--max-events', metavar='<max_events>', type=click.IntRange(0), help="Maximum number of received events")
@click.option('--namespace', '-n', 'namespace', required=False, default=None, show_default=False,
              help='Option needed for multi-asic only: provide namespace name',
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()))
@clicommon.pass_db
def fatal(db, category_list, max_events, namespace):
    handle_asic_sdk_health_suppress(db, 'fatal', category_list, max_events, namespace)


@suppress.command()
@click.option('--category-list', metavar='<category_list>', type=str, help="Categories to be suppressed")
@click.option('--max-events', metavar='<max_events>', type=click.IntRange(0), help="Maximum number of received events")
@click.option('--namespace', '-n', 'namespace', required=False, default=None, show_default=False,
              help='Option needed for multi-asic only: provide namespace name',
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()))
@clicommon.pass_db
def warning(db, category_list, max_events, namespace):
    handle_asic_sdk_health_suppress(db, 'warning', category_list, max_events, namespace)


@suppress.command()
@click.option('--category-list', metavar='<category_list>', type=str, help="Categories to be suppressed")
@click.option('--max-events', metavar='<max_events>', type=click.IntRange(0), help="Maximum number of received events")
@click.option('--namespace', '-n', 'namespace', required=False, default=None, show_default=False,
              help='Option needed for multi-asic only: provide namespace name',
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()))
@clicommon.pass_db
def notice(db, category_list, max_events, namespace):
    handle_asic_sdk_health_suppress(db, 'notice', category_list, max_events, namespace)


#
# 'serial_console' group ('config  serial_console')
#
@config.group(cls=clicommon.AbbreviationGroup, name='serial_console')
def serial_console():
    """Configuring system serial-console behavior"""
    pass


@serial_console.command('sysrq-capabilities')
@click.argument('sysrq_capabilities', metavar='<enabled|disabled>', required=True,
                type=click.Choice(['enabled', 'disabled']))
def sysrq_capabilities(sysrq_capabilities):
    """Set serial console sysrq-capabilities state"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry("SERIAL_CONSOLE", 'POLICIES',
                        {'sysrq_capabilities': sysrq_capabilities})


@serial_console.command('inactivity-timeout')
@click.argument('inactivity_timeout', metavar='<timeout>', required=True,
                type=click.IntRange(0, 35000))
def inactivity_timeout_serial(inactivity_timeout):
    """Set serial console inactivity timeout"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry("SERIAL_CONSOLE", 'POLICIES',
                        {'inactivity_timeout': inactivity_timeout})


#
# 'ssh' group ('config  ssh')
#
@config.group(cls=clicommon.AbbreviationGroup, name='ssh')
def ssh():
    """Configuring system ssh behavior"""
    pass


@ssh.command('inactivity-timeout')
@click.argument('inactivity_timeout', metavar='<timeout>', required=True,
                type=click.IntRange(0, 35000))
def inactivity_timeout_ssh(inactivity_timeout):
    """Set ssh inactivity timeout"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry("SSH_SERVER", 'POLICIES',
                        {'inactivity_timeout': inactivity_timeout})


@ssh.command('max-sessions')
@click.argument('max-sessions', metavar='<max-sessions>', required=True,
                type=click.IntRange(0, 100))
def max_sessions(max_sessions):
    """Set max number of concurrent logins"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry("SSH_SERVER", 'POLICIES',
                        {'max_sessions': max_sessions})


#
# 'banner' group ('config banner ...')
#
@config.group()
def banner():
    """Configuring system banner messages"""
    pass


@banner.command()
@click.argument('state', metavar='<enabled|disabled>', required=True, type=click.Choice(['enabled', 'disabled']))
def state(state):
    """Set banner feature state"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry(swsscommon.CFG_BANNER_MESSAGE_TABLE_NAME, 'global',
                        {'state': state})


@banner.command()
@click.argument('message', metavar='<message>', required=True)
def login(message):
    """Set login message"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry(swsscommon.CFG_BANNER_MESSAGE_TABLE_NAME, 'global',
                        {'login': message})


@banner.command()
@click.argument('message', metavar='<message>', required=True)
def logout(message):
    """Set logout message"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry(swsscommon.CFG_BANNER_MESSAGE_TABLE_NAME, 'global',
                        {'logout': message})


@banner.command()
@click.argument('message', metavar='<message>', required=True)
def motd(message):
    """Set message of the day"""

    config_db = ConfigDBConnector()
    config_db.connect()
    config_db.mod_entry(swsscommon.CFG_BANNER_MESSAGE_TABLE_NAME, 'global',
                        {'motd': message})


#
# 'fdb' group ('config fdb ...')
#

@config.group()
@multi_asic_util.multi_asic_click_option_namespace(required=True)
def fdb(namespace):
    """FDB (MAC) configuration tasks"""
    pass


@fdb.command('mac-sync-mode')
@click.argument('mode', metavar='<kernel|fpm>', required=True, type=click.Choice(['kernel', 'fpm']))
@clicommon.pass_db
@click.pass_context
def mac_sync_mode(ctx, db, mode):
    """Select how MAC (FDB) state is synchronized with FRR"""

    # Each ASIC's fpmsyncd and fdbsyncd read the CONFIG_DB of their namespace.
    namespace = multi_asic_util.get_namespace_from_ctx(default=DEFAULT_NAMESPACE)
    cfgdb = db.cfgdb_clients[namespace]

    metadata = cfgdb.get_entry('DEVICE_METADATA', 'localhost')
    if mode == 'kernel' and metadata.get('subtype') == 'L3EvpnMH':
        ctx.fail("An L3EvpnMH device synchronizes MACs over FPM only")

    config_db = ValidatedConfigDBConnector(cfgdb)
    try:
        # Table name matches CFG_FDB_SYNC_TABLE_NAME in sonic-swss (fpmsyncd/macsync.h).
        config_db.mod_entry('FDB_SYNC', 'global',
                            {'mac_sync_mode': mode})
    except (ValueError, JsonPatchConflict) as e:
        ctx.fail("Failed to save to ConfigDB. Error: {}".format(e))


#
# 'vnet' group ('config vnet ...')
#

@config.group(cls=clicommon.AbbreviationGroup, name='vnet')
@multi_asic_util.multi_asic_click_option_namespace(required=True)
def vnet(namespace):
    """VNET-related configuration tasks"""
    pass


@vnet.command('add')
@click.argument('vnet_name', metavar='<vnet_name>', type=str, required=True)
@click.argument('vni', metavar='<vni>', required=True)
@click.argument('vxlan_tunnel', metavar='<vxlan_tunnel>', required=True)
@click.argument('peer_list', metavar='<peer_list>', required=False)
@click.argument('guid', metavar='<guid>', type=str, required=False)
@click.argument('scope', metavar='<scope>', required=False)
@click.argument('advertise_prefix', metavar='<advertise_prefix>', type=bool, required=False)
@click.argument('overlay_dmac', metavar='<overlay_dmac>', required=False)
@click.argument('src_mac', metavar='<src_mac>', required=False)
@clicommon.pass_db
def add_vnet(db, vnet_name, vni, vxlan_tunnel, peer_list, guid, scope, advertise_prefix, overlay_dmac, src_mac):
    """Add Vnet"""
    ctx = click.get_current_context()

    namespace = multi_asic_util.get_namespace_from_ctx(default=DEFAULT_NAMESPACE)

    cfg_db = db.cfgdb_clients[namespace]
    config_db = ValidatedConfigDBConnector(cfg_db)

    vnet_name_is_valid(ctx, vnet_name)

    if not vni.isdigit() or clicommon.vni_id_is_valid(int(vni)) is False:
        ctx.fail("Invalid VNI {}. Valid range [1 to 16777215].".format(vni))
    if not clicommon.is_vxlan_tunnel_exists(config_db, vxlan_tunnel):
        ctx.fail("Vxlan tunnel {} does not exist!".format(vxlan_tunnel))

    subvnet_dict = {}
    subvnet_dict["vni"] = vni
    subvnet_dict["vxlan_tunnel"] = vxlan_tunnel

    if peer_list:
        peer_list = peer_list.split(',')
        for peer in peer_list:
            vnet_name_is_valid(ctx, peer)
        subvnet_dict["peer_list"] = peer_list

    if guid:
        if len(guid) > GUID_MAX_LEN:
            ctx.fail("'guid' length should not exceed {} characters".format(GUID_MAX_LEN))
        subvnet_dict["guid"] = guid

    if scope:
        if scope != 'default':
            ctx.fail("Only 'default' value is allowed for scope!")
        subvnet_dict["scope"] = scope

    if advertise_prefix:
        subvnet_dict["advertise_prefix"] = advertise_prefix

    if overlay_dmac:
        if not clicommon.is_mac_address_valid(overlay_dmac):
            ctx.fail("Invalid MAC for overlay dmac {} .".format(overlay_dmac))
        subvnet_dict["overlay_dmac"] = overlay_dmac

    if src_mac:
        if not clicommon.is_mac_address_valid(src_mac):
            ctx.fail("Invalid MAC for src mac {} .".format(src_mac))
        subvnet_dict["src_mac"] = src_mac

    try:
        config_db.set_entry('VNET', vnet_name, subvnet_dict)
    except ValueError as e:
        ctx.fail("Invalid ConfigDB. Error: {}".format(e))
    click.echo("VNET {} is added/updated.".format(vnet_name))


@vnet.command('del')
@click.argument('vnet_name', metavar='<vnet_name>', required=True)
@clicommon.pass_db
def del_vnet(db, vnet_name):
    """Del Vnet"""
    ctx = click.get_current_context()

    namespace = multi_asic_util.get_namespace_from_ctx(default=DEFAULT_NAMESPACE)

    cfg_db = db.cfgdb_clients[namespace]
    config_db = ValidatedConfigDBConnector(cfg_db)

    vnet_name_is_valid(ctx, vnet_name)

    if not is_vnet_exists(config_db, vnet_name):
        ctx.fail("VNET {} does not exist!".format(vnet_name))
    else:
        del_interface_bind_to_vnet(config_db, vnet_name)
        del_route_bind_to_vnet(config_db, vnet_name)

        try:
            config_db.set_entry('VNET', vnet_name, None)
        except JsonPatchConflict as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        click.echo("VNET {} deleted and all associated IP addresses and routes removed.".format(vnet_name))


@vnet.command('add-route')
@click.argument('vnet_name', metavar='<vnet_name>', type=str, required=True)
@click.argument('prefix', metavar='<prefix>', required=True)
@click.argument('endpoint', metavar='<endpoint>', required=True)
@click.argument('vni', metavar='<vni>', required=False)
@click.argument('mac_address', metavar='<mac_address>', required=False)
@click.argument('endpoint_monitor', metavar='<endpoint_monitor>', required=False)
@click.argument('profile', metavar='<profile>', type=str, required=False)
@click.argument('primary', metavar='<primary>', required=False)
@click.argument('monitoring', metavar='<monitoring>', type=str, required=False)
@click.argument('adv_prefix', metavar='<adv_prefix>', required=False)
@clicommon.pass_db
def add_vnet_route(db, vnet_name, prefix, endpoint, vni, mac_address, endpoint_monitor,
                   profile, primary, monitoring, adv_prefix):
    """Add/Update VNET Route"""
    ctx = click.get_current_context()

    namespace = multi_asic_util.get_namespace_from_ctx(default=DEFAULT_NAMESPACE)

    cfg_db = db.cfgdb_clients[namespace]
    config_db = ValidatedConfigDBConnector(cfg_db)

    vnet_name_is_valid(ctx, vnet_name)

    if not is_vnet_exists(config_db, vnet_name):
        ctx.fail("VNET {} does not exist, cannot add a route!".format(vnet_name))
    if not clicommon.is_ipprefix(prefix):
        ctx.fail("Invalid prefix {}".format(prefix))
    else:
        if not clicommon.is_ipaddress(endpoint):
            ctx.fail("Endpoint has invalid IP address {}".format(endpoint))

        subvnet_dict = {}
        subvnet_dict["endpoint"] = endpoint

        if vni:
            if not vni.isdigit() or clicommon.vni_id_is_valid(int(vni)) is False:
                ctx.fail("Invalid VNI {}. Valid range [1 to 16777215].".format(vni))
            subvnet_dict["vni"] = vni

        if mac_address:
            if not clicommon.is_mac_address_valid(mac_address):
                ctx.fail("Invalid MAC {}".format(mac_address))
            subvnet_dict["mac_address"] = mac_address

        if endpoint_monitor:
            if not clicommon.is_ipaddress(endpoint_monitor):
                ctx.fail("Endpoint monitor has invalid IP address {}".format(endpoint_monitor))
            subvnet_dict["endpoint_monitor"] = endpoint_monitor

        if profile:
            subvnet_dict['profile'] = profile

        if primary:
            if not clicommon.is_ipaddress(primary):
                ctx.fail("Primary has invalid IP address {}".format(primary))
            subvnet_dict['primary'] = primary

        if monitoring:
            subvnet_dict['monitoring'] = monitoring

        if adv_prefix:
            if not clicommon.is_ipprefix(adv_prefix):
                ctx.fail("Invalid adv_prefix {}".format(adv_prefix))
            subvnet_dict['adv_prefix'] = adv_prefix

        try:
            config_db.set_entry('VNET_ROUTE_TUNNEL', (vnet_name, prefix), subvnet_dict)
        except ValueError as e:
            ctx.fail("Invalid ConfigDB. Error: {}".format(e))
        click.echo("VNET route added/updated for the VNET {}.".format(vnet_name))


@vnet.command('del-route')
@click.argument('vnet_name', metavar='<vnet_name>', type=str, required=True)
@click.argument('prefix', metavar='<prefix>', required=False)
@clicommon.pass_db
def del_vnet_route(db, vnet_name, prefix):
    """Del a specific VNET route or all VNET routes"""
    ctx = click.get_current_context()

    namespace = multi_asic_util.get_namespace_from_ctx(default=DEFAULT_NAMESPACE)

    cfg_db = db.cfgdb_clients[namespace]
    config_db = ValidatedConfigDBConnector(cfg_db)

    vnet_name_is_valid(ctx, vnet_name)

    if not is_vnet_exists(config_db, vnet_name):
        ctx.fail("VNET {} does not exist, cannot delete the route!".format(vnet_name))
    if not is_vnet_route_exists(config_db, vnet_name):
        ctx.fail("Routes dont exist for the VNET {}, can't delete it!".format(vnet_name))
    if prefix:
        if not clicommon.is_ipprefix(prefix):
            ctx.fail("Invalid prefix {}".format(prefix))
        if not is_specific_vnet_route_exists(config_db, vnet_name, prefix):
            ctx.fail("Route does not exist for the VNET {}, can't delete it!".format(vnet_name))
        else:
            for key in config_db.get_table('VNET_ROUTE_TUNNEL'):
                if key[0] == vnet_name and key[1] == prefix:
                    try:
                        config_db.set_entry('VNET_ROUTE_TUNNEL', (vnet_name, prefix), None)
                    except ValueError as e:
                        ctx.fail("Invalid ConfigDB. Error: {}".format(e))
                    click.echo("Specific route deleted for the VNET {}.".format(vnet_name))
    else:
        del_route_bind_to_vnet(config_db, vnet_name)
        click.echo("All routes deleted for the VNET {}.".format(vnet_name))


if __name__ == '__main__':
    config()
