import json
import os
import re
import shlex
import sys

import subprocess
import click
from utilities_common import constants
import utilities_common.cli as clicommon
import utilities_common.multi_asic as multi_asic_util
from natsort import natsorted
from tabulate import tabulate
from sonic_py_common import multi_asic
from sonic_py_common import device_info
from sonic_py_common import syslogger
from utilities_common.redis_transport import cli_uses_unix_socket
from swsscommon.swsscommon import ConfigDBConnector, SonicV2Connector
from portconfig import get_child_ports
import sonic_platform_base.sonic_sfp.sfputilhelper

from . import portchannel
from collections import OrderedDict
from datetime import datetime

HWSKU_JSON = 'hwsku.json'

REDIS_HOSTIP = "127.0.0.1"
LANES = "lanes"
ASIC = "asic"
STATUS = "status"
DOWN = "DOWN"
UP = "UP"
APPL_PORT_TABLE = "PORT_TABLE"
OPER_STATUS = "oper_status"

log = syslogger.SysLogger("show_interfaces")

# Read given JSON file
def readJsonFile(fileName):

    try:
        with open(fileName) as f:
            result = json.load(f)
    except FileNotFoundError as e:
        click.echo("{}".format(str(e)), err=True)
        raise click.Abort()
    except json.decoder.JSONDecodeError as e:
        click.echo("Invalid JSON file format('{}')\n{}".format(fileName, str(e)), err=True)
        raise click.Abort()
    except Exception as e:
        click.echo("{}\n{}".format(type(e), str(e)), err=True)
        raise click.Abort()
    return result


def try_convert_interfacename_from_alias(ctx, interfacename, ignore_missing=False, check_db=False):
    """
    Try to convert interface name from alias

    Args:
        ignore_missing: Return None instead of failing when an alias is not found.
        check_db: Check that the interface exists in CONFIG_DB when not using alias mode.
    """

    if clicommon.get_interface_naming_mode() == "alias":
        alias = interfacename
        interfacename = clicommon.InterfaceAliasConverter().alias_to_name(alias)
        # TODO: ideally alias_to_name should return None when it cannot find
        # the port name for the alias
        if interfacename == alias:
            if ignore_missing:
                return None
            ctx.fail("cannot find interface name for alias {}".format(alias))
    elif check_db:
        port_dict = multi_asic.get_port_table(namespace=None, use_tcp=not cli_uses_unix_socket())
        if not port_dict or interfacename not in port_dict:
            ctx.fail("interface {} does not exist".format(interfacename))

    return interfacename

#
# 'interfaces' group ("show interfaces ...")
#


@click.group(cls=clicommon.AliasedGroup)
def interfaces():
    """Show details of the network interfaces"""
    pass


# 'alias' subcommand ("show interfaces alias")
@interfaces.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
def alias(interfacename, namespace, display):
    """Show Interface Name/Alias Mapping"""

    ctx = click.get_current_context()

    port_dict = multi_asic.get_port_table(namespace=namespace, use_tcp=not cli_uses_unix_socket())

    header = ['Name', 'Alias']
    body = []

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        # If we're given an interface name, output name and alias for that interface only
        if interfacename in port_dict:
            if 'alias' in port_dict[interfacename]:
                body.append([interfacename, port_dict[interfacename]['alias']])
            else:
                body.append([interfacename, interfacename])
        else:
            ctx.fail("Invalid interface name {}".format(interfacename))
    else:
        # Output name and alias for all interfaces
        for port_name in natsorted(list(port_dict.keys())):
            if ((display == multi_asic_util.constants.DISPLAY_EXTERNAL) and
                ('role' in port_dict[port_name]) and
                    (port_dict[port_name]['role'] is multi_asic.INTERNAL_PORT)):
                continue
            if 'alias' in port_dict[port_name]:
                body.append([port_name, port_dict[port_name]['alias']])
            else:
                body.append([port_name, port_name])

    click.echo(tabulate(body, header))


@interfaces.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def description(interfacename, namespace, display, verbose):
    """Show interface status, protocol and description"""

    ctx = click.get_current_context()

    cmd = ['intfutil', '-c', 'description']

    # ignore the display option when interface name is passed
    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-i', str(interfacename)]
        if multi_asic.is_multi_asic():
            cmd += ['-d', str(display)]
    else:
        cmd += ['-d', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)

# 'naming_mode' subcommand ("show interfaces naming_mode")


@interfaces.command('naming_mode')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def naming_mode(verbose):
    """Show interface naming_mode status"""

    click.echo(clicommon.get_interface_naming_mode())


def _is_packet_chassis_supervisor():
    return device_info.is_supervisor() and device_info.is_packet_chassis()


def _validate_location(ctx, param, value):
    if value is not None and not _is_packet_chassis_supervisor():
        raise click.BadParameter(
            'is only supported on chassis-packet supervisors',
            param_hint=param.name)
    return value


class _PacketChassisLocationOption(click.Option):
    def get_help_record(self, ctx):
        if not _is_packet_chassis_supervisor():
            return None
        return super().get_help_record(ctx)


@interfaces.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--location', '-l', help='Chassis location to query',
              cls=_PacketChassisLocationOption, callback=_validate_location)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def status(interfacename, namespace, display, location, verbose):
    """Show Interface status information"""

    if device_info.is_supervisor():
        if device_info.is_packet_chassis():
            if location is None or location.lower() == 'all':
                remote_returncode = _run_remote_status('all')
                if display == 'all':
                    click.echo(f"======== {_get_local_supervisor_name()} output: ========")
                    local_status = _run_local_status(
                        interfacename, namespace, display, verbose, ignore_missing_alias=True)
                    if not local_status:
                        click.echo(
                            f"Interface alias {interfacename} is not present on "
                            f"{_get_local_supervisor_name()}; displaying remote results only.")
                _show_internal_interfaces_hint(interfacename, display)
                sys.exit(remote_returncode)
            elif re.fullmatch(r'supervisor\d*', location, re.IGNORECASE):
                requested_supervisor = location.upper()
                local_supervisor = _get_local_supervisor_name()
                if requested_supervisor != 'SUPERVISOR' and requested_supervisor != local_supervisor:
                    raise click.BadParameter(
                        f'{requested_supervisor} is not the local supervisor ({local_supervisor})',
                        param_hint='--location')
                if display == 'all':
                    click.echo(f"======== {_get_local_supervisor_name()} output: ========")
                    _run_local_status(interfacename, namespace, display, verbose)
                _show_internal_interfaces_hint(interfacename, display)
            elif re.fullmatch(r'line-card\d+', location, re.IGNORECASE):
                sys.exit(_run_remote_status(location.upper()))
            else:
                raise click.BadParameter(
                    'use SUPERVISOR, LINE-CARD<n>, or all', param_hint='--location')
            return

        # the command will be executed directly by rexec
        click.echo("Since the current device is a chassis supervisor, "
                   "this command will be executed remotely on all linecards")
        proc = subprocess.run(["rexec", "all"] + ["-c", " ".join(sys.argv)])
        sys.exit(proc.returncode)

    ignore_missing_alias = os.getenv('SONIC_CLI_AGGREGATE_QUERY') == '1'
    _run_local_status(
        interfacename, namespace, display, verbose,
        ignore_missing_alias=ignore_missing_alias)


def _get_local_supervisor_name():
    try:
        from sonic_platform import platform
        chassis = platform.Platform().get_chassis()
        local_slot = chassis.get_my_slot()
        if local_slot is not None:
            for module in chassis.get_all_modules():
                if str(module.get_slot()) != str(local_slot):
                    continue
                module_name = module.get_name()
                if module_name and re.fullmatch(
                        r'supervisor\d+', str(module_name), re.IGNORECASE):
                    return str(module_name).upper()
    except Exception:
        pass

    hostname = device_info.get_hostname(use_tcp=not cli_uses_unix_socket())
    match = re.search(r'(?:^|[-_])(?:rp|supervisor)(\d*)$', hostname, re.IGNORECASE)
    return f"SUPERVISOR{match.group(1) or '0'}" if match else 'SUPERVISOR0'


def _show_internal_interfaces_hint(interfacename, display):
    if interfacename is None and display != 'all':
        click.echo('Use -d all to display internal interfaces.')


def _run_local_status(interfacename, namespace, display, verbose, ignore_missing_alias=False):
    ctx = click.get_current_context()

    cmd = ['intfutil', '-c', 'status']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(
            ctx, interfacename, ignore_missing=ignore_missing_alias)
        if interfacename is None:
            return False

        cmd += ['-i', str(interfacename)]
        if multi_asic.is_multi_asic():
            cmd += ['-d', str(display)]
    else:
        cmd += ['-d', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)
    return True


def _remote_status_command(ignore_missing_alias=False):
    args = []
    skip_next = False
    for arg in sys.argv:
        if skip_next:
            skip_next = False
            continue
        if arg in ('-l', '--location'):
            skip_next = True
            continue
        if arg.startswith('-l') and arg != '-l':
            continue
        if arg.startswith('--location='):
            continue
        args.append(arg)
    if clicommon.get_interface_naming_mode() == 'alias':
        env_args = ['env', 'SONIC_CLI_IFACE_MODE=alias']
        if ignore_missing_alias:
            env_args.append('SONIC_CLI_AGGREGATE_QUERY=1')
        args = env_args + args
    return shlex.join(args)


def _run_remote_status(location):
    # An aggregate query spans line cards, so an alias that belongs to one
    # location is expected to be absent on the others. Preserve the existing
    # error for an explicitly selected line card.
    ignore_missing_alias = location.lower() == 'all'
    proc = subprocess.run(
        ['rexec', location, '-c', _remote_status_command(ignore_missing_alias)])
    return proc.returncode


@interfaces.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def tpid(interfacename, namespace, display, verbose):
    """Show Interface tpid information"""

    ctx = click.get_current_context()

    cmd = ['intfutil', '-c', 'tpid']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-i', str(interfacename)]
        if multi_asic.is_multi_asic():
            cmd += ['-d', str(display)]
    else:
        cmd += ['-d', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


#
# 'breakout' group ###
#
@interfaces.group(invoke_without_command=True)
@click.pass_context
def breakout(ctx):
    """Show Breakout Mode information by interfaces"""
    # Reading data from Redis configDb
    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()
    ctx.obj = {'db': config_db}

    try:
        cur_brkout_tbl = config_db.get_table('BREAKOUT_CFG')
    except Exception as e:
        click.echo("Breakout table is not present in Config DB")
        raise click.Abort()

    if ctx.invoked_subcommand is None:
        # Get port capability from platform and hwsku related files
        hwsku_path = device_info.get_path_to_hwsku_dir()
        platform_file = device_info.get_path_to_port_config_file()
        platform_dict = readJsonFile(platform_file)['interfaces']
        hwsku_file = os.path.join(hwsku_path, HWSKU_JSON)
        hwsku_dict = readJsonFile(hwsku_file)['interfaces']

        if not platform_dict or not hwsku_dict:
            click.echo("Can not load port config from {} or {} file".format(platform_file, hwsku_file))
            raise click.Abort()

        for port_name in platform_dict:
            # Check whether port is available in `BREAKOUT_CFG` table or not
            if  port_name not in cur_brkout_tbl:
                continue
            cur_brkout_mode = cur_brkout_tbl[port_name]["brkout_mode"]

            # Update default breakout mode and current breakout mode to platform_dict
            platform_dict[port_name].update(hwsku_dict[port_name])
            platform_dict[port_name]["Current Breakout Mode"] = cur_brkout_mode

            # List all the child ports if present
            child_port_dict = get_child_ports(port_name, cur_brkout_mode, platform_file)
            if not child_port_dict:
                click.echo("Cannot find ports from {} file ".format(platform_file))
                raise click.Abort()

            child_ports = natsorted(list(child_port_dict.keys()))

            children, speeds = [], []
            # Update portname and speed of child ports if present
            for port in child_ports:
                speed = config_db.get_entry('PORT', port).get('speed')
                if speed is not None:
                    speeds.append(str(int(speed)//1000)+'G')
                    children.append(port)

            platform_dict[port_name]["child ports"] = ",".join(children)
            platform_dict[port_name]["child port speeds"] = ",".join(speeds)

        # Sorted keys by name in natural sort Order for human readability

        parsed = OrderedDict((k, platform_dict[k]) for k in natsorted(list(platform_dict.keys())))
        click.echo(json.dumps(parsed, indent=4))


# 'breakout current-mode' subcommand ("show interfaces breakout current-mode")
@breakout.command('current-mode')
@click.argument('interface', metavar='<interface_name>', required=False, type=str)
@click.pass_context
def currrent_mode(ctx, interface):
    """Show current Breakout mode Info by interface(s)"""

    config_db = ctx.obj['db']

    header = ['Interface', 'Current Breakout Mode']
    body = []

    try:
        cur_brkout_tbl = config_db.get_table('BREAKOUT_CFG')
    except Exception as e:
        click.echo("Breakout table is not present in Config DB")
        raise click.Abort()

    # Show current Breakout Mode of user prompted interface
    if interface is not None:
        # Check whether interface is available in `BREAKOUT_CFG` table or not
        if interface in cur_brkout_tbl:
            body.append([interface, str(cur_brkout_tbl[interface]['brkout_mode'])])
        else:
            body.append([interface, "Not Available"])
        click.echo(tabulate(body, header, tablefmt="grid"))
        return

    # Show current Breakout Mode for all interfaces
    for name in natsorted(list(cur_brkout_tbl.keys())):
        body.append([name, str(cur_brkout_tbl[name]['brkout_mode'])])
    click.echo(tabulate(body, header, tablefmt="grid"))


#
# 'neighbor' group ###
#
@interfaces.group(cls=clicommon.AliasedGroup)
def neighbor():
    """Show neighbor related information"""
    pass


# 'expected' subcommand ("show interface neighbor expected")
@neighbor.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_option_namespace
@clicommon.pass_db
def expected(db, interfacename, namespace):
    """Show expected neighbor information by interfaces"""

    if not namespace:
        namespace = multi_asic_util.constants.DEFAULT_NAMESPACE

    neighbor_dict = db.cfgdb_clients[namespace].get_table("DEVICE_NEIGHBOR")
    if neighbor_dict is None:
        click.echo("DEVICE_NEIGHBOR information is not present.")
        return

    neighbor_metadata_dict = db.cfgdb_clients[namespace].get_table("DEVICE_NEIGHBOR_METADATA")
    if neighbor_metadata_dict is None:
        click.echo("DEVICE_NEIGHBOR_METADATA information is not present.")
        return

    for port in natsorted(list(neighbor_dict.keys())):
        temp_port = port
        if clicommon.get_interface_naming_mode() == "alias":
            port = clicommon.InterfaceAliasConverter().name_to_alias(port)
            neighbor_dict[port] = neighbor_dict.pop(temp_port)
    header = ['LocalPort', 'Neighbor', 'NeighborPort',
              'NeighborLoopback', 'NeighborMgmt', 'NeighborType']
    body = []
    if interfacename:
        try:
            device = neighbor_dict[interfacename]['name']
            body.append([interfacename,
                         device,
                         neighbor_dict[interfacename]['port'],
                         neighbor_metadata_dict[device]['lo_addr'] if 'lo_addr'
                         in neighbor_metadata_dict[device] else 'None',
                         neighbor_metadata_dict[device]['mgmt_addr'] if 'mgmt_addr'
                         in neighbor_metadata_dict[device] else 'None',
                         neighbor_metadata_dict[device]['type'] if 'type'
                         in neighbor_metadata_dict[device] else 'None'])
        except KeyError:
            click.echo("No neighbor information available for interface {}".format(interfacename))
            return
    else:
        for port in natsorted(list(neighbor_dict.keys())):
            try:
                device = neighbor_dict[port]['name']
                body.append([port,
                             device,
                             neighbor_dict[port]['port'],
                             neighbor_metadata_dict[device]['lo_addr'] if 'lo_addr'
                             in neighbor_metadata_dict[device] else 'None',
                             neighbor_metadata_dict[device]['mgmt_addr'] if 'mgmt_addr'
                             in neighbor_metadata_dict[device] else 'None',
                             neighbor_metadata_dict[device]['type'] if 'type'
                             in neighbor_metadata_dict[device] else 'None'])
            except KeyError:
                pass

    click.echo(tabulate(body, header))


@interfaces.command()
@click.argument('interfacename', required=False)
@click.option('--namespace', '-n', 'namespace', default=None,
              type=str, show_default=True, help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--display', '-d', 'display', default=None, show_default=False,
              type=str, help='all|frontend')
@click.pass_context

def mpls(ctx, interfacename, namespace, display):
    """Show Interface MPLS status"""
    # Edge case: Force show frontend interfaces on single asic
    if not (multi_asic.is_multi_asic()):
       if (display == 'frontend' or display == 'all' or display is None):
           display = None
       else:
           print("Error: Invalid display option command for single asic")
           return

    display = "all" if interfacename else display
    masic = multi_asic_util.MultiAsic(display_option=display, namespace_option=namespace)
    ns_list = masic.get_ns_list_based_on_options()
    intfs_data = {}
    intf_found = False

    for ns in ns_list:

        appl_db = multi_asic.connect_to_all_dbs_for_ns(namespace=ns, use_tcp=not cli_uses_unix_socket())

        if interfacename is not None:
            interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        # Fetching data from appl_db for intfs
        keys = appl_db.keys(appl_db.APPL_DB, "INTF_TABLE:*")
        for key in keys if keys else []:
            tokens = key.split(":")
            ifname = tokens[1]
            # Skip INTF_TABLE entries with address information
            if len(tokens) != 2:
                continue

            if (interfacename is not None):
                if (interfacename != ifname):
                    continue

                intf_found = True

            # Skip subinterfaces (e.g., Ethernet0.100) - they are not in PORT table
            if clicommon.VLAN_SUB_INTERFACE_SEPARATOR in ifname:
                continue

            if (display != "all"):
                if ("Loopback" in ifname):
                    continue

                if ifname.startswith("Ethernet") and multi_asic.is_port_internal(ifname, ns):
                    continue

                if ifname.startswith("PortChannel") and multi_asic.is_port_channel_internal(ifname, ns):
                    continue

            mpls_intf = appl_db.get_all(appl_db.APPL_DB, key)

            if 'mpls' not in mpls_intf or mpls_intf['mpls'] == 'disable':
                intfs_data.update({ifname: 'disable'})
            else:
                intfs_data.update({ifname: mpls_intf['mpls']})

    # Check if interface is valid
    if (interfacename is not None and not intf_found):
        ctx.fail('interface {} doesn`t exist'.format(interfacename))

    header = ['Interface', 'MPLS State']
    body = []

    # Output name and alias for all interfaces
    for intf_name in natsorted(list(intfs_data.keys())):
        if clicommon.get_interface_naming_mode() == "alias":
            alias = clicommon.InterfaceAliasConverter().name_to_alias(intf_name)
            body.append([alias, intfs_data[intf_name]])
        else:
            body.append([intf_name, intfs_data[intf_name]])

    click.echo(tabulate(body, header))


interfaces.add_command(portchannel.portchannel)


@interfaces.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.pass_context
def flap(ctx, interfacename, namespace, display):
    """Show Interface Flap Information <interfacename>"""

    if interfacename:
        display = constants.DISPLAY_ALL

    masic = multi_asic_util.MultiAsic(display_option=display, namespace_option=namespace)
    ns_list = masic.get_ns_list_based_on_options()

    if interfacename:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

    # Prepare the table headers and body
    header = [
        'Interface',
        'Flap Count',
        'Admin',
        'Oper',
        'Link Down TimeStamp(UTC)',
        'Link Up TimeStamp(UTC)'
    ]
    body = []
    intf_found = False

    for ns in ns_list:
        masic.current_namespace = ns
        appl_db = multi_asic.connect_to_all_dbs_for_ns(namespace=ns, use_tcp=not cli_uses_unix_socket())
        port_dict = multi_asic.get_port_table(namespace=ns, use_tcp=not cli_uses_unix_socket())

        # Loop through all ports or the specified port
        ports = [interfacename] if interfacename else natsorted(list(port_dict.keys()))

        for port in ports:
            if port not in port_dict:
                continue

            # Skip internal ports based on display option
            if masic.skip_display(constants.PORT_OBJ, port):
                continue
            if interfacename and port == interfacename:
                intf_found = True
            port_data = appl_db.get_all(appl_db.APPL_DB, f'PORT_TABLE:{port}') or {}

            flap_count = port_data.get('flap_count', 'Never')
            admin_status = port_data.get('admin_status', 'Unknown').capitalize()
            oper_status = port_data.get('oper_status', 'Unknown').capitalize()

            # Get timestamps and convert them to UTC format if possible
            last_up_time = port_data.get('last_up_time', 'Never')
            last_down_time = port_data.get('last_down_time', 'Never')

            # Format output row
            row = [
                port,
                flap_count,
                admin_status,
                oper_status,
                last_down_time,
                last_up_time
            ]

            body.append(row)

    # Validate interface name after checking all namespaces
    if interfacename and not intf_found:
        ctx.fail("Invalid interface name {}".format(interfacename))

    # Sort the body by interface name for consistent display
    body = natsorted(body, key=lambda x: x[0])

    # Display the formatted table
    click.echo(tabulate(body, header))


def get_all_port_errors(interfacename):

    port_operr_table = {}
    db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), host=REDIS_HOSTIP)
    db.connect(db.STATE_DB)

    # Retrieve the errors data from the PORT_OPERR_TABLE
    port_operr_table = db.get_all(db.STATE_DB, 'PORT_OPERR_TABLE|{}'.format(interfacename))
    db.close(db.STATE_DB)

    return port_operr_table


@interfaces.command()
@click.argument('interfacename', required=True)
@click.pass_context
def errors(ctx, interfacename):
    """Show Interface Errors <interfacename>"""
    # Try to convert interface name from alias
    interfacename = try_convert_interfacename_from_alias(click.get_current_context(), interfacename)

    port_operr_table = get_all_port_errors(interfacename)

    # Define a list of all potential errors's DB entries
    ALL_PORT_ERRORS = [
        ("oper_error_status", "oper_error_status_time"),
        ("mac_local_fault_count", "mac_local_fault_time"),
        ("mac_remote_fault_count", "mac_remote_fault_time"),
        ("fec_sync_loss_count", "fec_sync_loss_time"),
        ("fec_alignment_loss_count", "fec_alignment_loss_time"),
        ("high_ser_error_count", "high_ser_error_time"),
        ("high_ber_error_count", "high_ber_error_time"),
        ("data_unit_crc_error_count", "data_unit_crc_error_time"),
        ("data_unit_misalignment_error_count", "data_unit_misalignment_error_time"),
        ("signal_local_error_count", "signal_local_error_time"),
        ("crc_rate_count", "crc_rate_time"),
        ("data_unit_size_count", "data_unit_size_time"),
        ("code_group_error_count", "code_group_error_time"),
        ("no_rx_reachability_count", "no_rx_reachability_time")
    ]

    # Prepare the table headers and body
    header = ['Port Errors', 'Count', 'Last timestamp(UTC)']
    body = []

    # Populate the table body with all errors, defaulting missing ones to 0 and Never
    for count_key, time_key in ALL_PORT_ERRORS:
        if port_operr_table is not None:
            count = port_operr_table.get(count_key, "0")  # Default count to '0'
            timestamp = port_operr_table.get(time_key, "Never")  # Default timestamp to 'Never'
        else:
            count = "0"
            timestamp = "Never"

        # Add to table
        body.append([count_key.replace('_', ' ').replace('count', ''), count, timestamp])

    # Sort the body for consistent display
    body.sort(key=lambda x: x[0])

    # Display the formatted table
    click.echo(tabulate(body, header))

#
# transceiver group (show interfaces trasceiver ...)
#
@interfaces.group(cls=clicommon.AliasedGroup)
def transceiver():
    """Show SFP Transceiver information"""
    pass


@transceiver.command()
@click.argument('interfacename', required=False)
@click.option('-d', '--dom', 'dump_dom', is_flag=True, help="Also display Digital Optical Monitoring (DOM) data")
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def eeprom(interfacename, dump_dom, namespace, verbose):
    """Show interface transceiver EEPROM information"""

    ctx = click.get_current_context()

    cmd = ['sfpshow', 'eeprom']

    if dump_dom:
        cmd += ["--dom"]

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


@transceiver.command()
@click.argument('interfacename', required=False)
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def pm(interfacename, namespace, verbose):
    """Show interface transceiver performance monitoring information"""

    ctx = click.get_current_context()

    cmd = ['sfpshow', 'pm']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(
            ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


@transceiver.command('status')  # 'status' is the actual sub-command name under 'transceiver' command
@click.argument('interfacename', required=False)
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def transceiver_status(interfacename, namespace, verbose):
    """Show interface transceiver status information"""

    ctx = click.get_current_context()

    cmd = ['sfpshow', 'status']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(
            ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


@transceiver.command()
@click.argument('interfacename', required=False)
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def info(interfacename, namespace, verbose):
    """Show interface transceiver information"""

    ctx = click.get_current_context()

    cmd = ['sfpshow', 'info']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


@transceiver.command()
@click.argument('interfacename', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def lpmode(interfacename, verbose):
    """Show interface transceiver low-power mode status"""

    ctx = click.get_current_context()

    cmd = ['sudo', 'sfputil', 'show', 'lpmode']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    clicommon.run_command(cmd, display_cmd=verbose)


@transceiver.command()
@click.argument('interfacename', required=False)
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@clicommon.pass_db
def presence(db, interfacename, namespace, verbose):
    """Show interface transceiver presence"""

    ctx = click.get_current_context()

    cmd = ['sfpshow', 'presence']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


@transceiver.command()
@click.argument('interfacename', required=False)
@click.option('--fetch-from-hardware', '-hw', 'fetch_from_hardware', is_flag=True, default=False)
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@clicommon.pass_db
def error_status(db, interfacename, fetch_from_hardware, namespace, verbose):
    """ Show transceiver error-status """

    ctx = click.get_current_context()

    cmd = ['sudo', 'sfputil', 'show', 'error-status']

    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-p', str(interfacename)]

    if fetch_from_hardware:
        cmd += ["-hw"]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


#
# counters group ("show interfaces counters ...")
#

@interfaces.group(invoke_without_command=True)
@multi_asic_util.multi_asic_click_options
@click.option('-i', '--interface', help="Filter by interface name")
@click.option('-a', '--printall', is_flag=True, help="Show all counters")
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('-j', '--json', 'json_fmt', is_flag=True, help="Print in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option('--nonzero', is_flag=True, help="Only display non zero counters")
@click.pass_context
def counters(ctx, namespace, display, interface, printall, period, json_fmt, verbose, nonzero):
    """Show interface counters"""

    if ctx.invoked_subcommand is None:
        cmd = ["portstat"]

        if printall:
            cmd += ["-a"]
        if period is not None:
            cmd += ['-p', str(period)]
        if interface is not None:
            interface = try_convert_interfacename_from_alias(ctx, interface)
            cmd += ['-i', str(interface)]
            if multi_asic.is_multi_asic():
                cmd += ['-s', str(display)]
        else:
            cmd += ['-s', str(display)]
        if namespace is not None:
            cmd += ['-n', str(namespace)]
        if json_fmt:
            cmd += ['-j']
        if nonzero:
            cmd += ['-nz']

        clicommon.run_command(cmd, display_cmd=verbose)


# 'errors' subcommand ("show interfaces counters errors")
@counters.command()
@multi_asic_util.multi_asic_click_options
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('-j', '--json', 'json_fmt', is_flag=True, help="Print in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def errors(namespace, display, period, json_fmt, verbose):  # noqa: F811
    """Show interface counters errors"""

    cmd = ['portstat', '-e']

    if period is not None:
        cmd += ['-p', str(period)]

    cmd += ['-s', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    if json_fmt:
        cmd += ['-j']

    clicommon.run_command(cmd, display_cmd=verbose)


# 'fec-stats' subcommand ("show interfaces counters errors")
@counters.command('fec-stats')
@multi_asic_util.multi_asic_click_options
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('-j', '--json', 'json_fmt', is_flag=True, help="Print in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option('--nonzero', is_flag=True, help="Only display non zero counters")
def fec_stats(namespace, display, period, json_fmt, verbose, nonzero):
    """Show interface counters fec-stats"""

    cmd = ['portstat', '-f']

    if period is not None:
        cmd += ['-p', str(period)]

    cmd += ['-s', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    if json_fmt:
        cmd += ['-j']

    if nonzero:
        cmd += ['-nz']

    clicommon.run_command(cmd, display_cmd=verbose)


# 'fec-histogram' subcommand ("show interfaces counters fec-histogram")
@counters.command('fec-histogram')
@multi_asic_util.multi_asic_click_options
@click.argument('interfacename', required=True)
@click.pass_context
def fec_histogram(ctx, interfacename, namespace, display):
    """Show interface counters fec-histogram"""

    cmd = ['portstat', '-fh']

    interfacename = try_convert_interfacename_from_alias(ctx, interfacename, check_db=True)
    cmd += ['-i', str(interfacename)]
    if multi_asic.is_multi_asic():
        cmd += ['-s', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd)


# 'rates' subcommand ("show interfaces counters rates")
@counters.command()
@multi_asic_util.multi_asic_click_options
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('-j', '--json', 'json_fmt', is_flag=True, help="Print in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def rates(namespace, display, period, json_fmt, verbose):
    """Show interface counters rates"""

    cmd = ['portstat', '-R']

    if period is not None:
        cmd += ['-p', str(period)]
    cmd += ['-s', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    if json_fmt:
        cmd += ['-j']

    clicommon.run_command(cmd, display_cmd=verbose)


# 'counters' subcommand ("show interfaces counters rif")
@counters.command()
@click.argument('interface', metavar='[INTERFACE_NAME]', required=False, type=str)
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('-j', '--json', 'json_fmt', is_flag=True, help="Print in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.pass_context
def rif(ctx, interface, period, json_fmt, verbose):
    """Show interface counters rif"""

    cmd = ['intfstat']

    if period is not None:
        cmd += ['-p', str(period)]
    if interface is not None:
        interface = try_convert_interfacename_from_alias(ctx, interface)
        cmd += ['-i', str(interface)]
    if json_fmt:
        cmd += ['-j']

    clicommon.run_command(cmd, display_cmd=verbose)


# 'counters' subcommand ("show interfaces counters trim")
@counters.command()
@click.argument('interface', metavar='[INTERFACE_NAME]', required=False, type=str)
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('-j', '--json', 'json_fmt', is_flag=True, help="Print in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.pass_context
def trim(ctx, interface, period, json_fmt, verbose):
    """Show interface counters trim"""

    cmd = ['portstat', '-T']

    if interface is not None:
        interface = try_convert_interfacename_from_alias(ctx, interface)
        cmd += ['-i', str(interface)]
    if period is not None:
        cmd += ['-p', str(period)]
    if json_fmt:
        cmd += ['-j']

    clicommon.run_command(cmd, display_cmd=verbose)


# 'counters' subcommand ("show interfaces counters detailed")
@counters.command()
@click.argument('interface', metavar='<INTERFACE_NAME>', required=True, type=str)
@click.option('-p', '--period', type=click.INT, help="Display statistics over a specified period (in seconds)")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.pass_context
def detailed(ctx, interface, period, verbose):
    """Show interface counters detailed"""

    cmd = ['portstat', '-l']

    if period is not None:
        cmd += ['-p', str(period)]
    if interface is not None:
        interface = try_convert_interfacename_from_alias(ctx, interface)
        cmd += ['-i', str(interface)]

    clicommon.run_command(cmd, display_cmd=verbose)


#
# autoneg group (show interfaces autoneg ...)
#
@interfaces.group(name='autoneg', cls=clicommon.AliasedGroup)
def autoneg():
    """Show interface autoneg information"""
    pass


# 'autoneg status' subcommand ("show interfaces autoneg status")
@autoneg.command(name='status')
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def autoneg_status(interfacename, namespace, display, verbose):
    """Show interface autoneg status"""

    ctx = click.get_current_context()

    cmd = ['intfutil', '-c', 'autoneg']

    # ignore the display option when interface name is passed
    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-i', str(interfacename)]
        if multi_asic.is_multi_asic():
            cmd += ['-d', str(display)]
    else:
        cmd += ['-d', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)


#
# link-training group (show interfaces link-training ...)
#


@interfaces.group(name='link-training', cls=clicommon.AliasedGroup)
def link_training():
    """Show interface link-training information"""
    pass


# 'link-training status' subcommand ("show interfaces link-training status")
@link_training.command(name='status')
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def link_training_status(interfacename, namespace, display, verbose):
    """Show interface link-training status"""

    ctx = click.get_current_context()

    cmd = ['intfutil', '-c', 'link_training']

    # ignore the display option when interface name is passed
    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-i', str(interfacename)]
        if multi_asic.is_multi_asic():
            cmd += ['-d', str(display)]
    else:
        cmd += ['-d', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)

#
# fec group (show interfaces fec ...)
#


@interfaces.group(name='fec', cls=clicommon.AliasedGroup)
def fec():
    """Show interface fec information"""
    pass


# 'fec status' subcommand ("show interfaces fec status")
@fec.command(name='status')
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def fec_status(interfacename, namespace, display, verbose):
    """Show interface fec status"""

    ctx = click.get_current_context()

    cmd = ['intfutil', '-c', 'fec']

    # ignore the display option when interface name is passed
    if interfacename is not None:
        interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

        cmd += ['-i', str(interfacename)]
        if multi_asic.is_multi_asic():
            cmd += ['-d', str(display)]
    else:
        cmd += ['-d', str(display)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    clicommon.run_command(cmd, display_cmd=verbose)

#
# switchport group (show interfaces switchport ...)
#


@interfaces.group(name='switchport', cls=clicommon.AliasedGroup)
def switchport():
    """Show interface switchport information"""
    pass


@switchport.command(name="config")
@clicommon.pass_db
def switchport_mode_config(db):
    """Show interface switchport config information"""

    port_data = list(db.cfgdb.get_table('PORT').keys())
    portchannel_data = list(db.cfgdb.get_table('PORTCHANNEL').keys())

    portchannel_member_table = db.cfgdb.get_table('PORTCHANNEL_MEMBER')

    for interface in port_data:
        if clicommon.interface_is_in_portchannel(portchannel_member_table, interface):
            port_data.remove(interface)

    keys = port_data + portchannel_data

    def tablelize(keys):
        table = []

        for key in natsorted(keys):
            r = [clicommon.get_interface_name_for_display(db, key),
                 clicommon.get_interface_switchport_mode(db, key),
                 clicommon.get_interface_untagged_vlan_members(db, key),
                 clicommon.get_interface_tagged_vlan_members(db, key)]
            table.append(r)

        return table

    header = ['Interface', 'Mode', 'Untagged', 'Tagged']
    click.echo(tabulate(tablelize(keys), header, tablefmt="simple", stralign='left'))


@switchport.command(name="status")
@clicommon.pass_db
def switchport_mode_status(db):
    """Show interface switchport status information"""

    port_data = list(db.cfgdb.get_table('PORT').keys())
    portchannel_data = list(db.cfgdb.get_table('PORTCHANNEL').keys())

    portchannel_member_table = db.cfgdb.get_table('PORTCHANNEL_MEMBER')

    for interface in port_data:
        if clicommon.interface_is_in_portchannel(portchannel_member_table, interface):
            port_data.remove(interface)

    keys = port_data + portchannel_data

    def tablelize(keys):
        table = []

        for key in natsorted(keys):
            r = [clicommon.get_interface_name_for_display(db, key),
                 clicommon.get_interface_switchport_mode(db, key)]
            table.append(r)

        return table

    header = ['Interface', 'Mode']
    click.echo(tabulate(tablelize(keys), header, tablefmt="simple", stralign='left'))

#
#  dhcp-mitigation-rate group (show interfaces dhcp-mitigation-rate ...)
#


@interfaces.command(name='dhcp-mitigation-rate')
@click.argument('interfacename', required=False)
@clicommon.pass_db
def dhcp_mitigation_rate(db, interfacename):
    """Show interface dhcp-mitigation-rate information"""

    ctx = click.get_current_context()

    keys = []

    if interfacename is None:
        port_data = list(db.cfgdb.get_table('PORT').keys())
        keys = port_data

    else:
        if clicommon.is_valid_port(db.cfgdb, interfacename):
            pass
        elif clicommon.is_valid_portchannel(db.cfgdb, interfacename):
            ctx.fail("{} is a PortChannel!".format(interfacename))
        else:
            ctx.fail("{} does not exist".format(interfacename))

        keys.append(interfacename)

    def tablelize(keys):
        table = []
        for key in natsorted(keys):
            r = [
                clicommon.get_interface_name_for_display(db, key),
                clicommon.get_interface_dhcp_mitigation_rate(db.cfgdb, key)
                ]
            table.append(r)
        return table

    header = ['Interface', 'DHCP Mitigation Rate']
    click.echo(tabulate(tablelize(keys), header, tablefmt="simple", stralign='left'))


#
# fast-linkup group (show interfaces fast-linkup ...)
#


@interfaces.group(name='fast-linkup', cls=clicommon.AliasedGroup)
def fast_linkup():
    """Show interface fast-linkup information"""
    pass


@fast_linkup.command(name='status')
@clicommon.pass_db
def fast_linkup_status(db):
    """show interfaces fast-linkup status"""
    config_db = db.cfgdb
    ports = config_db.get_table('PORT') or {}
    rows = []
    for ifname, entry in natsorted(ports.items()):
        fast_linkup = entry.get('fast_linkup', 'false')
        rows.append([ifname, fast_linkup])
    click.echo(tabulate(rows, headers=['Interface', 'fast_linkup'], tablefmt='outline'))


def display_phy_signal_attribute(attr_display_name, attr_json):
    """
    Display PHY signal attribute per lane for an interface.

    Expected format: {"0": ["F", 0, 0], "1": ["T", 1234567890, 2], ...}
    Array elements: [state, timestamp_ms, change_count]
    - state: "T" (True), "F" (False), "T*" (True, just changed), "F*" (False, just changed)
    - timestamp_ms: milliseconds since epoch of last change (0 = never changed)
    - change_count: total number of state changes
    """
    if not attr_json:
        click.echo("{}: No data available".format(attr_display_name))
        click.echo("")
        return

    try:
        lane_data = json.loads(attr_json)
    except json.JSONDecodeError:
        click.echo("{}: Invalid data format".format(attr_display_name))
        return

    # Prepare table headers
    header = [f"{attr_display_name}:", 'Current State', 'Changes', 'Last Change (UTC)']
    body = []

    # Build table rows
    for lane_num in sorted(lane_data.keys(), key=int):
        lane_info = lane_data[lane_num]
        if isinstance(lane_info, list) and len(lane_info) == 3:
            status = lane_info[0]  # "T*", "F*", "T", or "F"
            timestamp_ms = lane_info[1]
            change_count = lane_info[2]

            if timestamp_ms > 0:
                dt = datetime.utcfromtimestamp(timestamp_ms / 1000.0)
                last_change = dt.strftime('%Y-%m-%d %H:%M:%S')
            else:
                last_change = 'Never'

            body.append(['Lane{}:'.format(lane_num), status, change_count, last_change])

    # Display table if there's data
    if not body:
        click.echo("{}: No data available".format(attr_display_name))
    else:
        click.echo(tabulate(body, header, tablefmt='simple', numalign='left'))
    click.echo("")


def display_phy_pam4_eye_attribute(attr_display_name, attr_json):
    """
    Display PAM4 eye values per lane.

    Expected format:
      {"0": {"upper_ht": 100, "upper_wd": -1, "middle_ht": 80,
             "middle_wd": -1, "lower_ht": 60, "lower_wd": -1}, ...}
    """
    if not attr_json:
        click.echo("{}: No data available".format(attr_display_name))
        click.echo("")
        return

    try:
        lane_data = json.loads(attr_json)
    except json.JSONDecodeError:
        click.echo("{}: Invalid data format".format(attr_display_name))
        return

    click.echo("{}:".format(attr_display_name))
    header = ['Lane', 'Upper Ht', 'Upper Wd', 'Middle Ht', 'Middle Wd', 'Lower Ht', 'Lower Wd']
    body = []
    for lane in sorted(lane_data.keys(), key=int):
        eye = lane_data[lane]
        if not isinstance(eye, dict):
            continue
        body.append([
            lane,
            eye.get('upper_ht', 'N/A'),
            eye.get('upper_wd', 'N/A'),
            eye.get('middle_ht', 'N/A'),
            eye.get('middle_wd', 'N/A'),
            eye.get('lower_ht', 'N/A'),
            eye.get('lower_wd', 'N/A'),
        ])

    if not body:
        click.echo("No data available")
    else:
        click.echo(tabulate(body, header, tablefmt='simple', numalign='left'))
    click.echo("")


def _get_port_phy_attr_datasets(db, namespace, interfacename):
    """
    Collect PORT_PHY_ATTR datasets for main ASIC and gearbox line/system sides.

    Returns list of (side_label, data_dict). Main ASIC uses COUNTERS_DB;
    gearbox sides use GB_COUNTERS_DB with {alias}_line / {alias}_system keys.
    """
    datasets = []

    port_name_map = db.db_clients[namespace].get_all(db.db.COUNTERS_DB, 'COUNTERS_PORT_NAME_MAP') or {}
    if interfacename in port_name_map:
        vid_str = port_name_map[interfacename]
        table_key = 'PORT_PHY_ATTR:{}'.format(vid_str)
        port_phy_data = db.db_clients[namespace].get_all(db.db.COUNTERS_DB, table_key) or {}
        if port_phy_data:
            datasets.append(('ASIC', port_phy_data))

    try:
        gb_port_name_map = db.db_clients[namespace].get_all('GB_COUNTERS_DB', 'COUNTERS_PORT_NAME_MAP') or {}
    except Exception:
        gb_port_name_map = {}

    for side in ('system', 'line'):
        gb_name = '{}_{}'.format(interfacename, side)
        if gb_name not in gb_port_name_map:
            continue
        vid_str = gb_port_name_map[gb_name]
        table_key = 'PORT_PHY_ATTR:{}'.format(vid_str)
        try:
            gb_data = db.db_clients[namespace].get_all('GB_COUNTERS_DB', table_key) or {}
        except Exception:
            gb_data = {}
        if gb_data:
            datasets.append((side.capitalize(), gb_data))

    return datasets


@interfaces.command('phy-signal')
@click.argument('interfacename', required=True)
@multi_asic_util.multi_asic_click_options
@click.option('--rxsig', is_flag=True, help='Show RX signal detect status')
@click.option('--feclock', is_flag=True, help='Show FEC alignment lock status')
@click.option('--rxlock', is_flag=True, help='Show RX lock status')
@click.option('--rxpcs', is_flag=True, help='Show PCS RX link status')
@click.pass_context
@clicommon.pass_db
def phy_signal(db, ctx, interfacename, namespace, display, rxsig, feclock, rxlock, rxpcs):
    """Show PHY signal attributes status for interface"""

    if not any([rxsig, feclock, rxlock, rxpcs]):
        ctx.fail("At least one option must be specified.")

    if namespace is None:
        namespace = constants.DEFAULT_NAMESPACE

    interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

    # Convert to alias for display if in alias mode
    display_name = interfacename
    if clicommon.get_interface_naming_mode() == "alias":
        display_name = clicommon.InterfaceAliasConverter().name_to_alias(interfacename)

    port_dict = multi_asic.get_port_table(namespace=namespace, use_tcp=not cli_uses_unix_socket())
    if interfacename not in port_dict:
        ctx.fail("Invalid interface name {}".format(interfacename))

    datasets = _get_port_phy_attr_datasets(db, namespace, interfacename)
    if not datasets:
        click.echo("No PHY attribute data available for {}".format(display_name))
        click.echo("Ensure 'counterpoll phy enable' has been run")
        return

    for side_label, port_phy_data in datasets:
        if len(datasets) == 1 and side_label == 'ASIC':
            click.echo("Interface: {}".format(display_name))
        else:
            click.echo("Interface: {} ({})".format(display_name, side_label))
        click.echo("=" * 80)

        if rxsig:
            display_phy_signal_attribute('RX Signal Detect', port_phy_data.get('phy_rx_signal_detect'))

        if feclock:
            display_phy_signal_attribute('FEC Alignment Lock', port_phy_data.get('pcs_fec_lane_alignment_lock'))

        if rxlock:
            display_phy_signal_attribute('RX Lock Status', port_phy_data.get('rx_lock_status'))

        if rxpcs:
            pcs_val = port_phy_data.get('pcs_rx_link_status')
            if not pcs_val:
                click.echo("PCS RX Link Status: No data available")
                click.echo("")
            else:
                click.echo("PCS RX Link Status: {}".format(pcs_val))
                click.echo("")


def display_phy_numeric_attribute(attr_display_name, attr_json, val_header="Value"):
    """
    Display simple per-lane numeric values (SNR, VGA) in horizontal format for an interface.

    Expected format: {"0": 36697, "1": 35200, "2": 34500, "3": 36000}
    """
    if not attr_json:
        click.echo("{}: No data available".format(attr_display_name))
        click.echo("")
        return

    try:
        lane_data = json.loads(attr_json)
    except json.JSONDecodeError:
        click.echo("{}: Invalid data format".format(attr_display_name))
        return

    click.echo("{}:".format(attr_display_name))
    click.echo("-" * 80)

    lanes = sorted(lane_data.keys(), key=int)

    # If no lanes, show "No data available"
    if not lanes:
        click.echo("No data available")
        click.echo("")
        return

    lane_row = ['Lane:'] + lanes

    value_row = [val_header+":"]
    for lane in lanes:
        lane_value = lane_data[lane]
        value_row.append(str(lane_value))

    body = [lane_row, value_row]

    click.echo(tabulate(body, tablefmt='plain', numalign='left'))
    click.echo("")


def display_phy_taps_attribute(attr_display_name, attr_json):
    """
    Display per lane tap attribute values for an interface.

    Input format: {"0": [{"tap0": -10}, {"tap1": 5}, ...], "1": [...], ...}
    """
    if not attr_json:
        click.echo("{}: No data available".format(attr_display_name))
        click.echo("")
        return

    try:
        tap_data = json.loads(attr_json)
    except json.JSONDecodeError:
        click.echo("{}: Invalid data format".format(attr_display_name))
        return

    click.echo("{}:".format(attr_display_name))

    lanes = sorted(tap_data.keys(), key=int)
    if not lanes:
        click.echo("No tap data available")
        return

    first_lane_data = tap_data[lanes[0]]
    if isinstance(first_lane_data, list) and len(first_lane_data) > 0:
        num_taps = len(first_lane_data)
        header = ['Lane'] + ['Tap{}'.format(i) for i in range(num_taps)]
        body = []

        for lane in lanes:
            lane_taps = tap_data[lane]
            row = ['{}'.format(lane)]
            if isinstance(lane_taps, list):
                for tap_dict in lane_taps:
                    if isinstance(tap_dict, dict):
                        for tap_name, tap_val_list in tap_dict.items():
                            row.append(str(tap_val_list))
                            break  # There should only be one val.
            body.append(row)
        click.echo(tabulate(body, header, tablefmt='simple', numalign="left"))
    click.echo("")


@interfaces.command('phy-serdes')
@click.argument('interfacename', required=True)
@multi_asic_util.multi_asic_click_options
@click.option('--snr', is_flag=True, help='Show RX SNR values')
@click.option('--rxvga', is_flag=True, help='Show RX VGA values')
@click.option('--txfir', is_flag=True, help='Show TX FIR tap values')
@click.option('--rxffe', is_flag=True, help='Show RX FFE tap values')
@click.option('--pam4eye', is_flag=True, help='Show PAM4 eye values')
@click.pass_context
@clicommon.pass_db
def phy_serdes(db, ctx, interfacename, namespace, display, snr, rxvga, txfir, rxffe, pam4eye):
    """Show PHY SERDES parameters for interface"""

    if not any([snr, rxvga, txfir, rxffe, pam4eye]):
        ctx.fail("At least one option must be specified.")

    if namespace is None:
        namespace = constants.DEFAULT_NAMESPACE

    interfacename = try_convert_interfacename_from_alias(ctx, interfacename)

    # Convert to alias for display if in alias mode
    display_name = interfacename
    if clicommon.get_interface_naming_mode() == "alias":
        display_name = clicommon.InterfaceAliasConverter().name_to_alias(interfacename)

    port_dict = multi_asic.get_port_table(namespace=namespace, use_tcp=not cli_uses_unix_socket())
    if interfacename not in port_dict:
        ctx.fail("Invalid interface name {}".format(interfacename))

    datasets = _get_port_phy_attr_datasets(db, namespace, interfacename)
    if not datasets:
        click.echo("No PHY SERDES data available for {}".format(display_name))
        click.echo("Ensure 'counterpoll phy enable' has been run")
        return

    for side_label, port_phy_data in datasets:
        if len(datasets) == 1 and side_label == 'ASIC':
            click.echo("Interface: {}".format(display_name))
        else:
            click.echo("Interface: {} ({})".format(display_name, side_label))
        click.echo("=" * 80)

        if snr:
            display_phy_numeric_attribute('RX SNR', port_phy_data.get('rx_snr'), "SNR")

        if rxvga:
            display_phy_numeric_attribute('RX VGA', port_phy_data.get('rx_vga'), "VGA")

        if txfir:
            display_phy_taps_attribute('TX FIR Taps', port_phy_data.get('tx_fir_taps_list'))

        if rxffe:
            display_phy_taps_attribute('RX FFE Taps', port_phy_data.get('rx_ffe_taps_list'))

        if pam4eye:
            display_phy_pam4_eye_attribute('PAM4 Eye Values', port_phy_data.get('pam4_eye_values'))


@interfaces.group(name='label-port', cls=clicommon.AliasedGroup)
def labelport():
    """Show label-port information"""
    pass


def get_ports_data():
    """
    This function returns a dictionary of ports, their lanes and status
    """
    ports_dict = {}
    namespaces = multi_asic.get_namespace_list()
    for namespace in namespaces:
        db = multi_asic.connect_to_all_dbs_for_ns(namespace=namespace, use_tcp=not cli_uses_unix_socket())
        port_table = multi_asic.get_port_table(namespace=namespace, use_tcp=not cli_uses_unix_socket())
        for port_name, port_info in port_table.items():
            lanes = [lane for lane in port_info.get(LANES, "").split(',') if lane]
            oper = db.get(db.APPL_DB, f"{APPL_PORT_TABLE}:{port_name}", OPER_STATUS)
            status = (oper or DOWN).upper()
            ports_dict[port_name] = {
                LANES: [int(lane) for lane in lanes],
                STATUS: status,
                ASIC: namespace
            }
    return ports_dict


def get_labelport_to_ports_map(ports_dict, labelport_map, lanes_per_asic):
    """
    This function returns a dictionary of LabelPorts -> ports
    key = labelport_num, value = list of ports connected to this LabelPort
    """
    lanes_to_labelport = {}
    for k, values in labelport_map.items():
        for v in values:
            lanes_to_labelport[int(v)] = int(k)
    labelport_lanes_number = len(labelport_map[list(labelport_map.keys())[0]])
    labelport_to_ports_map = {}
    for port, info in ports_dict.items():
        for lane in info.get(LANES, []):
            asic_number = multi_asic.get_asic_index_from_namespace(info.get(ASIC))
            lane += asic_number * lanes_per_asic
            labelport_num = lanes_to_labelport.get(lane)
            try:
                position = labelport_map[str(labelport_num)].index(str(lane))
            except (KeyError, ValueError):
                log.log_debug("Lane {} not found in labelport {}".format(lane, labelport_num))
                continue
            port_name = f"{port}|{info.get(ASIC)}" if info.get(ASIC) != "" else port
            if labelport_num not in labelport_to_ports_map:
                labelport_to_ports_map[int(labelport_num)] = ['-'] * labelport_lanes_number
            labelport_to_ports_map[int(labelport_num)][position] = f"{port_name}({info.get(STATUS, DOWN)})"
    return labelport_to_ports_map


@labelport.command(name='status')
def labelport_status():
    """
    Show a mapping and status of label-ports -> ports
    """
    # Get the labelport -> lanes mapping from platform.json
    platform_data = device_info.get_platform_json_data()
    if platform_data is None:
        click.echo("No platform data found", err=True)
        raise click.Abort()
    labelport_map = platform_data.get('label_port_lanes_mapping')
    if labelport_map is None:
        click.echo("No Label-port mapping found in platform data", err=True)
        raise click.Abort()
    lanes_per_asic = 0
    if multi_asic.is_multi_asic():
        try:
            lanes_per_asic = int(platform_data.get('number_of_lanes_per_asic'))
        except (TypeError, ValueError):
            click.echo("No number of lanes per ASIC found in platform data", err=True)
            raise click.Abort()
    labelport_lanes_number = len(labelport_map[list(labelport_map.keys())[0]])
    # Get all ports data
    ports_dict = get_ports_data()

    # Create a dictionary of labelports -> ports: key = labelport_num, value = list of ports connected to this labelport
    labelport_to_ports_map = get_labelport_to_ports_map(ports_dict, labelport_map, lanes_per_asic)

    # Build the table
    header = ['Label Port'] + [f'Lane {i+1}' for i in range(labelport_lanes_number)]
    body = [
        [int(labelport)] + labelport_to_ports_map.get(
            int(labelport), ['-'] * labelport_lanes_number
        )
        for labelport in sorted(labelport_map.keys(), key=int)
    ]
    click.echo(tabulate(body, header, tablefmt="outline"))
