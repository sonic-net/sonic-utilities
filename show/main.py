import ipaddress
import json
import os
import subprocess
import sys
import re

import click
import lazy_object_proxy
import utilities_common.cli as clicommon
from sonic_py_common import multi_asic
import utilities_common.multi_asic as multi_asic_util
from importlib import reload
from natsort import natsorted
from sonic_py_common import device_info
from utilities_common.redis_transport import RedisPolicyGroup, cli_uses_unix_socket
from swsscommon.swsscommon import SonicV2Connector, ConfigDBConnector
from tabulate import tabulate
from utilities_common import util_base
from utilities_common import hft as hft_common
from utilities_common import port_mirror
from utilities_common.db import Db
from datetime import datetime
import utilities_common.bgp_util as bgp_util
import utilities_common.constants as constants
from utilities_common.general import load_db_config
from json.decoder import JSONDecodeError
from sonic_py_common.general import getstatusoutput_noshell_pipe

# mock the redis for unit test purposes #
try:
    if os.environ["UTILITIES_UNIT_TESTING"] == "2":
        modules_path = os.path.join(os.path.dirname(__file__), "..")
        tests_path = os.path.join(modules_path, "tests")
        sys.path.insert(0, modules_path)
        sys.path.insert(0, tests_path)
        import mock_tables.dbconnector
    if os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] == "multi_asic":
        import mock_tables.mock_multi_asic
        reload(mock_tables.mock_multi_asic)
        mock_tables.dbconnector.load_namespace_config()

except KeyError:
    pass

from . import acl as show_acl
from . import bgp_common
from .vtysh_helper import vtysh_command
from . import chassis_modules
from . import dropcounters
from . import evpn
from . import fabric
from . import feature
from . import fgnhg
from . import flow_counters
from . import hft
from . import gearbox
from . import interfaces
from . import kdump
from . import kube
from . import muxcable
from . import nat
from . import platform
from . import p4_table
from . import processes
from . import reboot_cause
from . import sflow
from . import vlan
from . import vnet
from . import vxlan
from . import system_health
from . import warm_restart
from . import plugins
from . import syslog
from . import dns
from . import bgp_cli
from . import stp
from . import llr
from . import srv6
from . import switch
from . import icmp
from . import copp
from . import orchagent
from . import bridge_port_protection

# Global Variables
PLATFORM_JSON = 'platform.json'
HWSKU_JSON = 'hwsku.json'
GEARBOX_CONFIG_FILE = 'gearbox_config.json'
PORT_STR = "Ethernet"
BMP_STATE_DB = 'BMP_STATE_DB'

VLAN_SUB_INTERFACE_SEPARATOR = '.'

COMMAND_TIMEOUT = 300

# Read given JSON file
def readJsonFile(fileName):
    try:
        with open(fileName) as f:
            result = json.load(f)
    except Exception as e:
        click.echo(str(e))
        raise click.Abort()
    return result

def run_command(command, display_cmd=False, return_cmd=False, shell=False):
    if not shell:
        command_str = ' '.join(command)
    else:
        command_str = command

    if display_cmd:
        click.echo(click.style("Command: ", fg='cyan') + click.style(command_str, fg='green'))

    # No conversion needed for intfutil commands as it already displays
    # both SONiC interface name and alias name for all interfaces.
    if clicommon.get_interface_naming_mode() == "alias" and not command_str.startswith("intfutil"):
        clicommon.run_command_in_alias_mode(command, shell=shell)
        raise sys.exit(0)

    proc = subprocess.Popen(command, shell=shell, text=True, stdout=subprocess.PIPE)

    while True:
        if return_cmd:
            output = proc.communicate()[0]
            return output
        output = proc.stdout.readline()
        if output == "" and proc.poll() is not None:
            break
        if output:
            click.echo(output.rstrip('\n'))

    rc = proc.poll()
    if rc != 0:
        sys.exit(rc)

def get_cmd_output(cmd):
    proc = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE)
    return proc.communicate()[0], proc.returncode

def get_config_json_by_namespace(namespace):
    cmd = ['sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []), '--print-data']
    if namespace is not None and namespace != multi_asic.DEFAULT_NAMESPACE:
        cmd += ['-n', namespace]

    stdout, rc = get_cmd_output(cmd)
    if rc:
        click.echo("Failed to get cmd output '{}':rc {}".format(cmd, rc))
        raise click.Abort()

    try:
        config_json = json.loads(stdout)
    except JSONDecodeError as e:
        click.echo("Failed to load output '{}':{}".format(cmd, e))
        raise click.Abort()

    return config_json

# Lazy global class instance for SONiC interface name to alias conversion
iface_alias_converter = lazy_object_proxy.Proxy(lambda: clicommon.InterfaceAliasConverter())

#
# Display all storm-control data
#
def display_storm_all():
    """ Show storm-control """
    header = ['Interface Name', 'Storm Type', 'Rate (kbps)']
    body = []

    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()

    table = config_db.get_table('PORT_STORM_CONTROL')

    #To avoid further looping below
    if not table:
        return

    sorted_table = natsorted(table)

    for storm_key in sorted_table:
        interface_name = storm_key[0]
        storm_type = storm_key[1]
        #interface_name, storm_type = storm_key.split(':')
        data = config_db.get_entry('PORT_STORM_CONTROL', storm_key)

        if not data:
            return

        kbps = data['kbps']

        body.append([interface_name, storm_type, kbps])

    click.echo(tabulate(body, header, tablefmt="grid"))


#
# Connect to the CONFIG_DB that holds storm-control configuration. On
# multi-ASIC platforms storm-control config lives in the per-ASIC CONFIG_DB,
# so connect to the requested namespace instead of the default (host) database.
#
def connect_storm_control_config_db(namespace=None):
    if namespace is None:
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
        config_db.connect()
    else:
        config_db = multi_asic.connect_config_db_for_ns(namespace, use_tcp=not cli_uses_unix_socket())
    return config_db


#
# Get storm-control configurations per interface append to body
#
def get_storm_interface(intf, body, config_db):
    storm_type_list = ['broadcast', 'unknown-unicast', 'unknown-multicast']

    for storm_type in storm_type_list:
        storm_key = intf + '|' + storm_type
        data = config_db.get_entry('PORT_STORM_CONTROL', storm_key)

        if data:
            kbps = data['kbps']
            body.append([intf, storm_type, kbps])


#
# Display storm-control data of given interface
#
def display_storm_interface(intf, namespace=None):
    """ Show storm-control """

    storm_type_list = ['broadcast','unknown-unicast','unknown-multicast']

    header = ['Interface Name', 'Storm Type', 'Rate (kbps)']
    body = []

    config_db = connect_storm_control_config_db(namespace)

    table = config_db.get_table('PORT_STORM_CONTROL')

    #To avoid further looping below
    if not table:
        return

    for storm_type in storm_type_list:
        storm_key = intf + '|' + storm_type
        data = config_db.get_entry('PORT_STORM_CONTROL', storm_key)

        if data:
            kbps = data['kbps']
            body.append([intf, storm_type, kbps])

    click.echo(tabulate(body, header, tablefmt="grid"))

def connect_config_db():
    """
    Connects to config_db
    """
    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()
    return config_db


def platform_has_gearbox():
    """
    Checks whether the platform ships a gearbox configuration on any ASIC.

    Gearbox presence is a platform property: gearsyncd enables gearbox iff a
    gearbox_config.json exists in the hwsku directory it is given. On
    single-ASIC platforms that is the hwsku directory itself; on multi-ASIC
    platforms each swss instance is handed the per-ASIC subdirectory
    (/usr/share/sonic/device/<platform>/<hwsku>/<asic_id>), so both locations
    are checked here.
    """
    try:
        hwsku_dir = device_info.get_path_to_hwsku_dir()
    except Exception:
        return False

    if not hwsku_dir:
        return False

    if os.path.isfile(os.path.join(hwsku_dir, GEARBOX_CONFIG_FILE)):
        return True

    num_asics = multi_asic.get_num_asics()
    if num_asics == 1:
        return False

    return any(os.path.isfile(os.path.join(hwsku_dir, str(asic_id), GEARBOX_CONFIG_FILE))
               for asic_id in range(num_asics))


CONTEXT_SETTINGS = dict(help_option_names=['-h', '--help', '-?'])

#
# 'cli' group (root group)
#


class ShowGroup(clicommon.AliasedGroup, RedisPolicyGroup):
    pass


# This is our entrypoint - the main "show" command
# TODO: Consider changing function name to 'show' for better understandability
@click.group(cls=ShowGroup, context_settings=CONTEXT_SETTINGS)
@click.pass_context
def cli(ctx):
    """SONiC command line - 'show' command"""

    # Load database config files
    load_db_config()
    if ctx.invoked_subcommand:
        command = ctx.command.get_command(ctx, ctx.invoked_subcommand)
        # These groups open their own connections after selecting the endpoint.
        if command in (show_acl.acl, muxcable.muxcable, orchagent.orchagent):
            return
    ctx.obj = Db(use_tcp=not cli_uses_unix_socket())


# Add groups from other modules
cli.add_command(show_acl.acl)
cli.add_command(chassis_modules.chassis)
cli.add_command(dropcounters.dropcounters)
cli.add_command(evpn.evpn)
cli.add_command(fabric.fabric)
cli.add_command(feature.feature)
cli.add_command(fgnhg.fgnhg)
cli.add_command(flow_counters.flowcnt_route)
cli.add_command(flow_counters.flowcnt_trap)
if hft_common.is_supported_platform():
    cli.add_command(hft.hft)
cli.add_command(kdump.kdump)
cli.add_command(interfaces.interfaces)
cli.add_command(kdump.kdump)
cli.add_command(kube.kubernetes)
cli.add_command(muxcable.muxcable)
cli.add_command(nat.nat)
cli.add_command(platform.platform)
cli.add_command(p4_table.p4_table)
cli.add_command(processes.processes)
cli.add_command(reboot_cause.reboot_cause)
cli.add_command(sflow.sflow)
cli.add_command(vlan.vlan)
cli.add_command(vnet.vnet)
cli.add_command(vxlan.vxlan)
cli.add_command(system_health.system_health)
cli.add_command(warm_restart.warm_restart)
cli.add_command(dns.dns)
cli.add_command(stp.spanning_tree)
cli.add_command(llr.llr)
cli.add_command(srv6.srv6)
cli.add_command(switch.switch)
cli.add_command(icmp.icmp)
cli.add_command(copp.copp)
cli.add_command(orchagent.orchagent)
cli.add_command(bridge_port_protection.bridge_port_protection)

# syslog module
cli.add_command(syslog.syslog)

# Add gearbox commands only on platforms that have a gearbox
if platform_has_gearbox():
    cli.add_command(gearbox.gearbox)

# bgp module
cli.add_command(bgp_cli.BGP)

#
# 'vrf' command ("show vrf")
#

def get_interface_bind_to_vrf(config_db, vrf_name):
    """Get interfaces belong to vrf
    """
    tables = ['INTERFACE', 'PORTCHANNEL_INTERFACE', 'VLAN_INTERFACE', 'LOOPBACK_INTERFACE', 'VLAN_SUB_INTERFACE']
    data = []
    for table_name in tables:
        interface_dict = config_db.get_table(table_name)
        if interface_dict:
            for interface in interface_dict:
                if 'vrf_name' in interface_dict[interface] and vrf_name == interface_dict[interface]['vrf_name']:
                    data.append(interface)
    return data

@cli.command()
@click.argument('vrf_name', required=False)
@click.pass_context
def vrf(ctx, vrf_name):
    """Show vrf config"""
    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()
    header = ['VRF', 'Interfaces']
    body = []
    vrf_dict = config_db.get_table('VRF')
    if vrf_name is not None and vrf_name not in vrf_dict:
        ctx.fail(f"VRF {vrf_name} is not configured.")
    if vrf_dict:
        vrfs = []
        if vrf_name is None:
            vrfs = list(vrf_dict.keys())
        elif vrf_name in vrf_dict:
            vrfs = [vrf_name]
        for vrf in vrfs:
            intfs = get_interface_bind_to_vrf(config_db, vrf)
            intfs = natsorted(intfs)
            if len(intfs) == 0:
                body.append([vrf, ""])
            else:
                body.append([vrf, intfs[0]])
                for intf in intfs[1:]:
                    body.append(["", intf])
    click.echo(tabulate(body, header))

#
# 'events' command ("show event-counters")
#

@cli.command()
def event_counters():
    """Show events counter"""
    # dump keys as formatted
    counters_db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), host='127.0.0.1')
    counters_db.connect(counters_db.COUNTERS_DB, retry_on=False)

    header = ['name', 'count']
    keys = counters_db.keys(counters_db.COUNTERS_DB, 'COUNTERS_EVENTS*')
    table = []

    for key in natsorted(keys):
        key_list = key.split(':')
        data_dict = counters_db.get_all(counters_db.COUNTERS_DB, key)
        table.append((key_list[1], data_dict["value"]))

    if table:
        click.echo(tabulate(table, header, tablefmt='simple', stralign='right'))
    else:
        click.echo('No data available in COUNTERS_EVENTS\n')


#
# 'arp' command ("show arp")
#

@cli.command()
@click.argument('ipaddress', required=False)
@click.option('-if', '--iface')
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def arp(ipaddress, iface, namespace, display, verbose):
    """Show IP ARP table"""
    cmd = ['nbrshow', '-4']

    if ipaddress is not None:
        cmd += ['-ip', str(ipaddress)]

    if iface is not None:
        if clicommon.get_interface_naming_mode() == "alias":
            if not ((iface.startswith("PortChannel")) or
                    (iface.startswith("eth"))):
                iface = iface_alias_converter.alias_to_name(iface)

        cmd += ['-if', str(iface)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    cmd += ['-d', str(display)]

    run_command(cmd, display_cmd=verbose)

#
# 'ndp' command ("show ndp")
#

@cli.command()
@click.argument('ip6address', required=False)
@click.option('-if', '--iface')
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def ndp(ip6address, iface, namespace, display, verbose):
    """Show IPv6 Neighbour table"""
    cmd = ['nbrshow', '-6']

    if ip6address is not None:
        cmd += ['-ip', str(ip6address)]

    if iface is not None:
        cmd += ['-if', str(iface)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    cmd += ['-d', str(display)]

    run_command(cmd, display_cmd=verbose)

def is_mgmt_vrf_enabled(ctx):
    """Check if management VRF is enabled"""
    if ctx.invoked_subcommand is None:
        cmd = [
            'sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []),
            '--var-json', 'MGMT_VRF_CONFIG',
        ]

        p = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try :
            mvrf_dict = json.loads(p.stdout.read())
        except ValueError:
            print("MGMT_VRF_CONFIG is not present.")
            return False

        # if the mgmtVrfEnabled attribute is configured, check the value
        # and return True accordingly.
        if 'mgmtVrfEnabled' in mvrf_dict['vrf_global']:
            if (mvrf_dict['vrf_global']['mgmtVrfEnabled'] == "true"):
                #ManagementVRF is enabled. Return True.
                return True

    return False

#
# 'storm-control' group
# "show storm-control [interface <interface>]"
#
@cli.group('storm-control', invoke_without_command=True)
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--display', '-d', 'display', default=None, show_default=False, type=str, help='all|frontend')
@click.pass_context
def storm_control(ctx, namespace, display):
    """ Show storm-control """
    header = ['Interface Name', 'Storm Type', 'Rate (kbps)']
    body = []
    if ctx.invoked_subcommand is None:
        if namespace is None:
            display_storm_all()
        else:
            config_db = connect_storm_control_config_db(namespace)
            table = config_db.get_table('PORT_STORM_CONTROL')
            # To avoid further looping below
            if table:
                interfaces = multi_asic_util.multi_asic_get_ip_intf_from_ns(namespace)
                for intf in interfaces:
                    get_storm_interface(intf, body, config_db)
            click.echo(tabulate(body, header, tablefmt="grid"))

@storm_control.command('interface')
@click.argument('interface', metavar='<interface>',required=True)
@click.pass_context
def interface(ctx, interface):
    # Get namespace from parent context
    namespace = ctx.parent.params.get('namespace')

    if multi_asic.is_multi_asic() and namespace not in multi_asic.get_namespace_list():
        ctx.fail('-n/--namespace option required. provide namespace from list {}'.format(multi_asic.get_namespace_list()))
    if interface:
        display_storm_interface(interface, namespace)

#
# 'mgmt-vrf' group ("show mgmt-vrf ...")
#

@cli.group('mgmt-vrf', invoke_without_command=True)
@click.argument('routes', required=False, type=click.Choice(["routes"]))
@click.pass_context
def mgmt_vrf(ctx,routes):
    """Show management VRF attributes"""

    if is_mgmt_vrf_enabled(ctx) is False:
        click.echo("\nManagementVRF : Disabled")
        return
    else:
        if routes is None:
            click.echo("\nManagementVRF : Enabled")
            click.echo("\nManagement VRF interfaces in Linux:")
            cmd = ['ip', '-d', 'link', 'show', 'mgmt']
            run_command(cmd)
            cmd = ['ip', 'link', 'show', 'vrf', 'mgmt']
            run_command(cmd)
        else:
            click.echo("\nRoutes in Management VRF Routing Table:")
            cmd = ['ip', 'route', 'show', 'table', '6000']
            run_command(cmd)

#
# 'management_interface' group ("show management_interface ...")
#

@cli.group(name='management_interface', cls=clicommon.AliasedGroup)
def management_interface():
    """Show management interface parameters"""
    pass

# 'address' subcommand ("show management_interface address")
@management_interface.command()
def address ():
    """Show IP address configured for management interface"""

    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()

    # Fetching data from config_db for MGMT_INTERFACE
    mgmt_ip_data = config_db.get_table('MGMT_INTERFACE')
    for key in natsorted(list(mgmt_ip_data.keys())):
        click.echo("Management IP address = {0}".format(key[1]))
        click.echo("Management Network Default Gateway = {0}".format(mgmt_ip_data[key]['gwaddr']))

#
# 'snmpagentaddress' group ("show snmpagentaddress ...")
#

@cli.group('snmpagentaddress', invoke_without_command=True)
@click.pass_context
def snmpagentaddress (ctx):
    """Show SNMP agent listening IP address configuration"""
    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()
    agenttable = config_db.get_table('SNMP_AGENT_ADDRESS_CONFIG')

    header = ['ListenIP', 'ListenPort', 'ListenVrf']
    body = []
    for agent in agenttable:
        body.append([agent[0], agent[1], agent[2]])
    click.echo(tabulate(body, header))

#
# 'snmptrap' group ("show snmptrap ...")
#

@cli.group('snmptrap', invoke_without_command=True)
@click.pass_context
def snmptrap (ctx):
    """Show SNMP agent Trap server configuration"""
    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()
    traptable = config_db.get_table('SNMP_TRAP_CONFIG')

    header = ['Version', 'TrapReceiverIP', 'Port', 'VRF', 'Community']
    body = []
    for row in traptable:
        if row == "v1TrapDest":
            ver=1
        elif row == "v2TrapDest":
            ver=2
        else:
            ver=3
        body.append([ver, traptable[row]['DestIp'], traptable[row]['DestPort'], traptable[row]['vrf'], traptable[row]['Community']])
    click.echo(tabulate(body, header))


#
# 'subinterfaces' group ("show subinterfaces ...")
#

@cli.group(cls=clicommon.AliasedGroup)
def subinterfaces():
    """Show details of the sub port interfaces"""
    pass

# 'subinterfaces' subcommand ("show subinterfaces status")
@subinterfaces.command()
@click.argument('subinterfacename', type=str, required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def status(subinterfacename, namespace, display, verbose):
    """Show sub port interface status information"""
    cmd = ['intfutil', '-c', 'status']

    if subinterfacename is not None:
        sub_intf_sep_idx = subinterfacename.find(VLAN_SUB_INTERFACE_SEPARATOR)
        if sub_intf_sep_idx == -1:
            print("Invalid sub port interface name")
            return

        if clicommon.get_interface_naming_mode() == "alias":
            subinterfacename = iface_alias_converter.alias_to_name(subinterfacename)

        cmd += ['-i', str(subinterfacename)]
    else:
        cmd += ['-i', 'subport']

    if multi_asic.is_multi_asic():
        cmd += ['-d', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    run_command(cmd, display_cmd=verbose)

#
# 'pfc' group ("show pfc ...")
#

@cli.group(cls=clicommon.AliasedGroup)
def pfc():
    """Show details of the priority-flow-control (pfc) """
    pass

# 'counters' subcommand ("show interfaces pfccounters")
@pfc.command()
@multi_asic_util.multi_asic_click_options
@click.option('--history', is_flag=True, help="Display historical PFC statistics")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def counters(namespace, history, display, verbose):
    """Show pfc counters"""

    cmd = ['pfcstat', '-s', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    if history:
        cmd += ['--history']

    run_command(cmd, display_cmd=verbose)

@pfc.command()
@click.argument('interface', type=click.STRING, required=False)
@multi_asic_util.multi_asic_click_option_namespace
def priority(interface, namespace):
    """Show pfc priority"""
    cmd = ['pfc', 'show', 'priority']
    if interface is not None and clicommon.get_interface_naming_mode() == "alias":
        interface = iface_alias_converter.alias_to_name(interface)

    if interface is not None:
        cmd += [str(interface)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    run_command(cmd)

@pfc.command()
@click.argument('interface', type=click.STRING, required=False)
@multi_asic_util.multi_asic_click_option_namespace
def asymmetric(interface, namespace):
    """Show asymmetric pfc"""
    cmd = ['pfc', 'show', 'asymmetric']
    if interface is not None and clicommon.get_interface_naming_mode() == "alias":
        interface = iface_alias_converter.alias_to_name(interface)

    if interface is not None:
        cmd += [str(interface)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]

    run_command(cmd)

# 'pfcwd' subcommand ("show pfcwd...")
@cli.group(cls=clicommon.AliasedGroup)
def pfcwd():
    """Show details of the pfc watchdog """
    pass

@pfcwd.command()
@multi_asic_util.multi_asic_click_options
@click.option('--json', 'json_output', is_flag=True, help="Display output in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def config(namespace, display, json_output, verbose):
    """Show pfc watchdog config"""

    cmd = ['pfcwd', 'show', 'config', '-d', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    if json_output:
        cmd += ['--json']

    # echoing the command would corrupt the JSON
    run_command(cmd, display_cmd=verbose and not json_output)

@pfcwd.command()
@multi_asic_util.multi_asic_click_options
@click.option('--history', is_flag=True,
              help='Show recent PFC storms, newest first: the 5 most recent on the switch, '
                   'or every stored storm of the given queues or ports')
@click.option('--count', type=click.IntRange(min=1), default=None, help='Number of storms to show (with --history)')
@click.option('--json', 'json_output', is_flag=True, help="Display output in JSON format")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.argument('queues', nargs=-1)
def stats(namespace, display, history, count, json_output, verbose, queues):
    """Show pfc watchdog stats"""

    cmd = ['pfcwd', 'show', 'stats', '-d', str(display)]
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    if history:
        cmd += ['--history']
    if count is not None:
        cmd += ['--count', str(count)]
    if json_output:
        cmd += ['--json']
    cmd += list(queues)

    # echoing the command would corrupt the JSON
    run_command(cmd, display_cmd=verbose and not json_output)

#
# 'watermark' group ("show watermark telemetry interval")
#

@cli.group(cls=clicommon.AliasedGroup)
def watermark():
    """Show details of watermark """
    pass

@watermark.group()
def telemetry():
    """Show watermark telemetry info"""
    pass

@telemetry.command('interval')
def show_tm_interval():
    """Show telemetry interval"""
    command = ['watermarkcfg', '--show-interval']
    run_command(command)


#
# 'queue' group ("show queue ...")
#

@cli.group(cls=clicommon.AliasedGroup)
def queue():
    """Show details of the queues """
    pass


# 'counters' subcommand ("show queue counters")
@queue.command()
@click.argument('interfacename', metavar='[INTERFACE_NAME]', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('-a', '--all', is_flag=True, help="All counters")
@click.option('-T', '--trim', is_flag=True, help="Trimming counters")
@click.option('-V', '--voq', is_flag=True, help="VOQ counters")
@click.option('-nz', '--nonzero', is_flag=True, help="Non Zero Counters")
@click.option('-j', '--json', is_flag=True, help="JSON output")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def counters(interfacename, namespace, display, all, trim, voq, nonzero, json, verbose):  # noqa: F811
    """Show queue counters"""

    cmd = ["queuestat"]

    if interfacename is not None:
        if clicommon.get_interface_naming_mode() == "alias":
            interfacename = iface_alias_converter.alias_to_name(interfacename)

    if interfacename is not None:
        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    if all:
        cmd += ["-a"]

    if trim:
        cmd += ["-T"]

    if voq:
        cmd += ["-V"]

    if nonzero:
        cmd += ["-nz"]

    if json:
        cmd += ["-j"]

    run_command(cmd, display_cmd=verbose)


# 'wredcounters' subcommand ("show queue wredcounters")
@queue.command()
@click.argument('interfacename', required=False)
@multi_asic_util.multi_asic_click_options
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option('--json', is_flag=True, help="JSON output")
@click.option('--voq', is_flag=True, help="VOQ counters")
@click.option('-nz', '--nonzero', is_flag=True, help="Non Zero Counters")
@click.option('--summary', is_flag=True, help="Summary counters")
def wredcounters(interfacename, namespace, display, verbose, json, voq, nonzero, summary):
    """Show queue wredcounters"""

    cmd = ["wredstat"]

    if interfacename is not None:
        if clicommon.get_interface_naming_mode() == "alias":
            interfacename = iface_alias_converter.alias_to_name(interfacename)

    if interfacename is not None:
        cmd += ['-p', str(interfacename)]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    if json:
        cmd += ["-j"]

    if voq:
        cmd += ["-V"]

    if nonzero:
        cmd += ["-nz"]

    if summary:
        cmd += ["-s"]

    run_command(cmd, display_cmd=verbose)

#
# 'watermarks' subgroup ("show queue watermarks ...")
#

@queue.group()
def watermark():
    """Show user WM for queues"""
    pass

# 'unicast' subcommand ("show queue watermarks unicast")
@watermark.command('unicast')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def wm_q_uni(namespace, json_output):
    """Show user WM for unicast queues"""
    command = ['watermarkstat', '-t', 'q_shared_uni']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

# 'multicast' subcommand ("show queue watermarks multicast")
@watermark.command('multicast')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def wm_q_multi(namespace, json_output):
    """Show user WM for multicast queues"""
    command = ['watermarkstat', '-t', 'q_shared_multi']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

# 'all' subcommand ("show queue watermarks all")
@watermark.command('all')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def wm_q_all(namespace, json_output):
    """Show user WM for all queues"""
    command = ['watermarkstat', '-t', 'q_shared_all']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

#
# 'persistent-watermarks' subgroup ("show queue persistent-watermarks ...")
#

@queue.group(name='persistent-watermark')
def persistent_watermark():
    """Show persistent WM for queues"""
    pass

# 'unicast' subcommand ("show queue persistent-watermarks unicast")
@persistent_watermark.command('unicast')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def pwm_q_uni(namespace, json_output):
    """Show persistent WM for unicast queues"""
    command = ['watermarkstat', '-p', '-t', 'q_shared_uni']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

# 'multicast' subcommand ("show queue persistent-watermarks multicast")
@persistent_watermark.command('multicast')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def pwm_q_multi(namespace, json_output):
    """Show persistent WM for multicast queues"""
    command = ['watermarkstat', '-p', '-t', 'q_shared_multi']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

# 'all' subcommand ("show queue persistent-watermarks all")
@persistent_watermark.command('all')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def pwm_q_all(namespace, json_output):
    """Show persistent WM for all queues"""
    command = ['watermarkstat', '-p', '-t', 'q_shared_all']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

#
# 'priority-group' group ("show priority-group ...")
#

@cli.group(name='priority-group', cls=clicommon.AliasedGroup)
def priority_group():
    """Show details of the PGs """

@priority_group.group()
def watermark():
    """Show priority-group user WM"""
    pass

@watermark.command('headroom')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def wm_pg_headroom(namespace, json_output):
    """Show user headroom WM for pg"""
    command = ['watermarkstat', '-t', 'pg_headroom']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

@watermark.command('shared')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def wm_pg_shared(namespace, json_output):
    """Show user shared WM for pg"""
    command = ['watermarkstat', '-t', 'pg_shared']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)

@priority_group.group()
def drop():
    """Show priority-group"""
    pass

@drop.command('counters')
@multi_asic_util.multi_asic_click_option_namespace
def pg_drop_counters(namespace):
    """Show dropped packets for priority-group"""
    command = ['pg-drop', '-c', 'show']
    if namespace is not None:
        command += ['-n', str(namespace)]
    run_command(command)

@priority_group.group(name='persistent-watermark')
def persistent_watermark():
    """Show priority-group persistent WM"""
    pass

@persistent_watermark.command('headroom')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def pwm_pg_headroom(namespace, json_output):
    """Show persistent headroom WM for pg"""
    command = ['watermarkstat', '-p', '-t', 'pg_headroom']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)


@persistent_watermark.command('shared')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--json', '-j', 'json_output', is_flag=True, default=False, show_default=True, help="Display JSON output")
def pwm_pg_shared(namespace, json_output):
    """Show persistent shared WM for pg"""
    command = ['watermarkstat', '-p', '-t', 'pg_shared']
    if namespace is not None:
        command += ['-n', str(namespace)]
    if json_output:
        command += ["-j"]
    run_command(command)


#
# 'buffer_pool' group ("show buffer_pool ...")
#

@cli.group(name='buffer_pool', cls=clicommon.AliasedGroup)
def buffer_pool():
    """Show details of the buffer pools"""

@buffer_pool.command('watermark')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def wm_buffer_pool(namespace):
    """Show user WM for buffer pools"""
    command = ['watermarkstat', '-t', 'buffer_pool']
    if namespace is not None:
        command += ['-n', str(namespace)]
    run_command(command)


@buffer_pool.command('persistent-watermark')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def pwm_buffer_pool(namespace):
    """Show persistent WM for buffer pools"""
    command = ['watermarkstat', '-p', '-t', 'buffer_pool']
    if namespace is not None:
        command += ['-n', str(namespace)]
    run_command(command)


#
# 'headroom-pool' group ("show headroom-pool ...")
#

@cli.group(name='headroom-pool', cls=clicommon.AliasedGroup)
def headroom_pool():
    """Show details of headroom pool"""

@headroom_pool.command('watermark')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def wm_headroom_pool(namespace):
    """Show user WM for headroom pool"""
    command = ['watermarkstat', '-t', 'headroom_pool']
    if namespace is not None:
        command += ['-n', str(namespace)]
    run_command(command)


@headroom_pool.command('persistent-watermark')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def pwm_headroom_pool(namespace):
    """Show persistent WM for headroom pool"""
    command = ['watermarkstat', '-p', '-t', 'headroom_pool']
    if namespace is not None:
        command += ['-n', str(namespace)]
    run_command(command)


#
# 'mac' command ("show mac ...")
#

@cli.group(cls=clicommon.AliasedGroup, invoke_without_command="true")
@click.pass_context
@click.option('-v', '--vlan')
@click.option('-p', '--port')
@click.option('-a', '--address')
@click.option('-t', '--type')
@click.option('-c', '--count', is_flag=True)
@click.option('-l', '--local', is_flag=True)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option('-n',
              '--namespace',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def mac(ctx, vlan, port, address, type, count, local, verbose, namespace):
    """Show MAC (FDB) entries"""

    if ctx.invoked_subcommand is not None:
        return

    cmd = ["fdbshow"]

    if vlan is not None:
        cmd += ['-v', str(vlan)]

    if port is not None:
        cmd += ['-p', str(port)]

    if address is not None:
        cmd += ['-a', str(address)]

    if type is not None:
        cmd += ['-t', str(type)]

    if count:
        cmd += ["-c"]

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    if local:
        cmd += ["-l"]

    run_command(cmd, display_cmd=verbose)

@mac.command('aging-time')
@click.pass_context
def aging_time(ctx):
    app_db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket())
    app_db.connect(app_db.APPL_DB)
    table = "SWITCH_TABLE*"
    keys = app_db.keys(app_db.APPL_DB, table)

    if not keys:
        click.echo("Aging time not configured for the switch")
        return

    for key in keys:
        fdb_aging_time = app_db.get(app_db.APPL_DB, key, 'fdb_aging_time')
        if fdb_aging_time is not None:
            click.echo("Aging time for {} is {} seconds".format(key.split(':')[-1], fdb_aging_time))
        else:
            click.echo("Aging time not configured for the {}".format(key.split(':')[-1]))


def get_mac_sync_mode(config_db):
    # An L3EvpnMH device always synchronizes MACs over FPM, whatever FDB_SYNC says.
    metadata = config_db.get_entry('DEVICE_METADATA', 'localhost')
    if metadata.get('subtype') == 'L3EvpnMH':
        return 'fpm'
    # Table name matches CFG_FDB_SYNC_TABLE_NAME in sonic-swss (fpmsyncd/macsync.h).
    fdb_sync = config_db.get_entry('FDB_SYNC', 'global')
    return fdb_sync.get('mac_sync_mode', 'kernel')


def get_running_mac_sync_mode(state_db):
    # fpmsyncd publishes the mode it started with, so it lags a config change until the bgp container restarts.
    # Table name matches STATE_FDB_SYNC_TABLE_NAME in sonic-swss (fpmsyncd/macsync.h).
    return state_db.get('STATE_DB', 'FDB_SYNC|global', 'mac_sync_mode') or 'unknown'


@mac.command('sync-mode')
@clicommon.pass_db
@click.pass_context
def mac_sync_mode(ctx, db):
    """Show how MAC (FDB) state is synchronized with FRR"""
    # Each ASIC has its own mode, in the CONFIG_DB of its namespace: the one selected, or all of them.
    try:
        ns_list = multi_asic_util.multi_asic_get_ns_list(multi_asic_util.get_namespace_from_ctx())
    except ValueError as e:
        ctx.fail(str(e))

    for ns in ns_list:
        configured = get_mac_sync_mode(db.cfgdb_clients[ns])
        running = get_running_mac_sync_mode(db.db_clients[ns])
        indent = ""
        if len(ns_list) > 1:
            click.echo("{}:".format(ns))
            indent = "  "
        click.echo("{}Configured: {}".format(indent, configured))
        click.echo("{}Running: {}".format(indent, running))
        # fpmsyncd runs in fpm mode only for an exact 'fpm' and in kernel mode for anything else.
        effective = 'fpm' if configured == 'fpm' else 'kernel'
        if running != 'unknown' and running != effective:
            click.echo("{}The configured mode takes effect when the bgp container restarts.".format(indent))


#
# 'show route-map' command ("show route-map")
#

@cli.command('route-map')
@click.argument('route_map_name', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def route_map(route_map_name, verbose):
    """show route-map"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show route-map']
    if route_map_name is not None:
        cmd[-1] += ' {}'.format(route_map_name)
    run_command(cmd, display_cmd=verbose)


#
# 'vrrp' group ("show vrrp ...")
#
@cli.group(cls=clicommon.AliasedGroup, invoke_without_command="true")
@click.pass_context
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp(ctx, verbose):
    """Show vrrp commands"""
    if ctx.invoked_subcommand is not None:
        return

    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp']
    run_command(cmd, display_cmd=verbose)


# 'interface' command
@vrrp.command('interface')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrid', metavar='<vrid>', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp_interface(ctx, interface_name, vrid, verbose):
    """show vrrp interface <interface_name> <vrid>"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp']
    if vrid is not None:
        cmd[-1] += ' interface {} {}'.format(interface_name, vrid)
    else:
        cmd[-1] += ' interface {}'.format(interface_name)
    run_command(cmd, display_cmd=verbose)


# 'vrid' command
@vrrp.command('vrid')
@click.pass_context
@click.argument('vrid', metavar='<vrid>', required=True)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp_vrid(ctx, vrid, verbose):
    """show vrrp vrid <vrid>"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp {}'.format(vrid)]
    run_command(cmd, display_cmd=verbose)


# 'summary' command
@vrrp.command('summary')
@click.pass_context
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp_summary(ctx, verbose):
    """show vrrp summary"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp summary']
    run_command(cmd, display_cmd=verbose)


#
# 'vrrp6' group ("show vrrp6 ...")
#
@cli.group(cls=clicommon.AliasedGroup, invoke_without_command="true")
@click.pass_context
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp6(ctx, verbose):
    """Show vrrp6 commands"""
    if ctx.invoked_subcommand is not None:
        return

    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp6']
    run_command(cmd, display_cmd=verbose)


# 'interface' command
@vrrp6.command('interface')
@click.pass_context
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('vrid', metavar='<vrid>', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp6_interface(ctx, interface_name, vrid, verbose):
    """show vrrp6 interface <interface_name> <vrid>"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp6']
    if vrid is not None:
        cmd[-1] += ' interface {} {}'.format(interface_name, vrid)
    else:
        cmd[-1] += ' interface {}'.format(interface_name)
    run_command(cmd, display_cmd=verbose)


# 'vrid' command
@vrrp6.command('vrid')
@click.pass_context
@click.argument('vrid', metavar='<vrid>', required=True)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp6_vrid(ctx, vrid, verbose):
    """show vrrp6 vrid <vrid>"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp6 {}'.format(vrid)]
    run_command(cmd, display_cmd=verbose)


# 'summary' command
@vrrp6.command('summary')
@click.pass_context
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def vrrp6_summary(ctx, verbose):
    """show vrrp6 summary"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show vrrp6 summary']
    run_command(cmd, display_cmd=verbose)


#
# 'ip' group ("show ip ...")
#

# This group houses IP (i.e., IPv4) commands and subgroups
@cli.group(cls=clicommon.AliasedGroup)
def ip():
    """Show IP (IPv4) commands"""
    pass


#
# 'show ip interfaces' command
#
# Display all interfaces with master, an IPv4 address, admin/oper states, their BGP neighbor name and peer ip.
# Addresses from all scopes are included. Interfaces with no addresses are
# excluded.
#

@ip.group(invoke_without_command=True)
@multi_asic_util.multi_asic_click_options
@click.pass_context
def interfaces(ctx, namespace, display):
    if ctx.invoked_subcommand is None:
        cmd = ['sudo', 'ipintutil', '-a', 'ipv4']
        if namespace is not None:
            cmd += ['-n', str(namespace)]

        cmd += ['-d', str(display)]
        clicommon.run_command(cmd)

#
# 'show ip interfaces loopback-action' command
#

@interfaces.command()
def loopback_action():
    """show ip interfaces loopback-action"""
    config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
    config_db.connect()
    header = ['Interface', 'Action']
    body = []

    if_tbl = config_db.get_table('INTERFACE')
    vlan_if_tbl = config_db.get_table('VLAN_INTERFACE')
    po_if_tbl = config_db.get_table('PORTCHANNEL_INTERFACE')
    sub_if_tbl = config_db.get_table('VLAN_SUB_INTERFACE')

    all_tables = {}
    for tbl in [if_tbl, vlan_if_tbl, po_if_tbl, sub_if_tbl]:
        all_tables.update(tbl)

    if all_tables:
        ifs_action = []
        ifs = list(all_tables.keys())
        for iface in ifs:
            if 'loopback_action' in all_tables[iface]:
                action = all_tables[iface]['loopback_action']
                ifs_action.append([iface, action])
        body = natsorted(ifs_action)
    click.echo(tabulate(body, header))

#
# 'route' subcommand ("show ip route")
#


@ip.command(cls=vtysh_command("show ip route"))
@click.argument('args', nargs=-1, required=False)
@click.option('--display', '-d', 'display', default=None, show_default=False, type=str, help='all|frontend')
@click.option('--namespace', '-n', 'namespace', default=None, type=str, show_default=False, help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def route(args, namespace, display, verbose):
    """Show IP (IPv4) routing table"""
    # Call common handler to handle the show ip route cmd
    bgp_common.show_routes(args, namespace, display, verbose, "ip")

#
# 'prefix-list' subcommand ("show ip prefix-list")
#

@ip.command('prefix-list')
@click.argument('prefix_list_name', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def prefix_list(prefix_list_name, verbose):
    """show ip prefix-list"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show ip prefix-list']
    if prefix_list_name is not None:
        cmd[-1] += ' {}'.format(prefix_list_name)
    run_command(cmd, display_cmd=verbose)


# 'protocol' command
@ip.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def protocol(verbose):
    """Show IPv4 protocol information"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', "show ip protocol"]
    run_command(cmd, display_cmd=verbose)

#
# 'fib' subcommand ("show ip fib")
#
@ip.command()
@click.argument('ipaddress', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def fib(ipaddress, verbose):
    """Show IP FIB table"""
    cmd = ['fibshow', '-4']
    if ipaddress is not None:
        cmd += ['-ip', str(ipaddress)]
    run_command(cmd, display_cmd=verbose)


#
# 'ipv6' group ("show ipv6 ...")
#

# This group houses IPv6-related commands and subgroups
@cli.group(cls=clicommon.AliasedGroup)
def ipv6():
    """Show IPv6 commands"""
    pass

#
# 'prefix-list' subcommand ("show ipv6 prefix-list")
#

@ipv6.command('prefix-list')
@click.argument('prefix_list_name', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def prefix_list(prefix_list_name, verbose):
    """show ip prefix-list"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', 'show ipv6 prefix-list']
    if prefix_list_name is not None:
        cmd[-1] += ' {}'.format(prefix_list_name)
    run_command(cmd, display_cmd=verbose)



#
# 'show ipv6 interfaces' command
#
# Display all interfaces with master, an IPv6 address, admin/oper states, their BGP neighbor name and peer ip.
# Addresses from all scopes are included. Interfaces with no addresses are
# excluded.
#
@ipv6.command()
@multi_asic_util.multi_asic_click_options
def interfaces(namespace, display):
    cmd = ['sudo', 'ipintutil', '-a', 'ipv6']

    if namespace is not None:
        cmd += ['-n', str(namespace)]

    cmd += ['-d', str(display)]

    clicommon.run_command(cmd)


#
# 'nd' group ("show ipv6 nd ...")
#

# Tables where ND configuration fields may live, keyed by interface type
_ND_INTERFACE_TABLES = ("INTERFACE", "PORTCHANNEL_INTERFACE", "VLAN_INTERFACE",
                        "VLAN_SUB_INTERFACE")

# Dedicated per-prefix ND Router Advertisement tables
_ND_PREFIX_TABLES = ("INTERFACE_ND_PREFIX", "PORTCHANNEL_INTERFACE_ND_PREFIX",
                     "VLAN_INTERFACE_ND_PREFIX", "VLAN_SUB_INTERFACE_ND_PREFIX")

# Mapping of CONFIG_DB field -> display column header for 'show ipv6 nd interfaces'
_ND_INTERFACE_FIELDS = [
    ("nd_reachable_time", "Reachable Time (ms)"),
    ("nd_ra_interval", "RA Interval (s)"),
    ("nd_ra_interval_msec", "RA Interval (ms)"),
    ("nd_ra_lifetime", "RA Lifetime (s)"),
    ("nd_ra_hop_limit", "RA Hop Limit"),
    ("nd_ra_retrans_interval", "Retrans Interval (ms)"),
    ("nd_router_preference", "Router Preference"),
    ("nd_mtu", "MTU"),
    ("nd_managed_config_flag", "Managed Flag"),
    ("nd_other_config_flag", "Other Flag"),
    ("nd_adv_interval_option", "Adv Interval Option"),
    ("nd_ra_fast_retrans", "Fast Retrans"),
    ("nd_suppress_ra", "Suppress RA"),
]

# Mapping of CONFIG_DB field -> display column header for 'show ipv6 nd prefix'
_ND_PREFIX_FIELDS = [
    ("nd_prefix_no_advertise", "No Advertise"),
    ("nd_prefix_valid_lifetime", "Valid Lifetime (s)"),
    ("nd_prefix_preferred_lifetime", "Preferred Lifetime (s)"),
    ("nd_prefix_router_address", "Router Address"),
    ("nd_prefix_off_link", "Off-Link"),
    ("disable_autoconfiguration", "No Autoconfig"),
]


@ipv6.group(cls=clicommon.AliasedGroup, name='nd')
def ipv6_nd():
    """Show IPv6 Neighbor Discovery (Router Advertisement) configuration"""
    pass


def _nd_resolve_interface_name(interface_name):
    """Convert an alias to the real interface name, if needed, for show commands."""
    if interface_name is None:
        return None
    if clicommon.get_interface_naming_mode() == "alias":
        real_name = iface_alias_converter.alias_to_name(interface_name)
        if real_name is not None:
            return real_name
    return interface_name


def _nd_collect_entries(config_db, interface_name, tables=_ND_INTERFACE_TABLES):
    """Collect (table, key, entry) tuples for all nd_* configured interfaces,
    optionally filtered to a single interface_name."""
    collected = []
    for table in tables:
        table_data = config_db.get_table(table)
        for key, entry in table_data.items():
            # key may be a plain interface name, or a tuple for compound keys (e.g. prefix entries)
            if isinstance(key, tuple):
                key_interface = key[0]
            else:
                key_interface = key
            if interface_name is not None and key_interface != interface_name:
                continue
            collected.append((table, key, entry))
    return collected


@ipv6_nd.command('interfaces')
@click.argument('interface_name', metavar='[<interface_name>]', required=False)
@multi_asic_util.multi_asic_click_option_namespace
def nd_show_interfaces(interface_name, namespace):
    """Show IPv6 ND/RA configuration per interface"""
    interface_name = _nd_resolve_interface_name(interface_name)
    multi_asic_mode = multi_asic.is_multi_asic()

    header = (["Asic"] if multi_asic_mode else []) + ["Interface"] + [col for _, col in _ND_INTERFACE_FIELDS]
    body = []

    masic = multi_asic_util.MultiAsic(namespace_option=namespace)
    for ns in masic.get_ns_list_based_on_options():
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        for table, key, entry in _nd_collect_entries(config_db, interface_name):
            if isinstance(key, tuple):
                # Skip prefix entries (compound keys); those belong to 'show ipv6 nd prefix'
                continue
            if not any(field in entry for field, _ in _ND_INTERFACE_FIELDS):
                continue
            row = ([ns] if multi_asic_mode else []) + [key]
            for field, _ in _ND_INTERFACE_FIELDS:
                row.append(entry.get(field, ""))
            body.append(row)

    body = natsorted(body, key=lambda r: (r[0], r[1]) if multi_asic_mode else r[0])
    click.echo(tabulate(body, header, tablefmt="simple"))


def _is_ipv6_prefix(value):
    """Return True if value is an IPv6 network/interface address."""
    try:
        return ipaddress.ip_interface(value).version == 6
    except ValueError:
        return False


@ipv6_nd.command('prefix')
@click.argument('interface_name', metavar='[<interface_name>]', required=False)
@multi_asic_util.multi_asic_click_option_namespace
def nd_show_prefix(interface_name, namespace):
    """Show IPv6 ND Router Advertisement prefix configuration"""
    interface_name = _nd_resolve_interface_name(interface_name)
    multi_asic_mode = multi_asic.is_multi_asic()

    header = (["Asic"] if multi_asic_mode else []) + ["Interface", "Prefix"] + [col for _, col in _ND_PREFIX_FIELDS]
    body = []

    masic = multi_asic_util.MultiAsic(namespace_option=namespace)
    for ns in masic.get_ns_list_based_on_options():
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        for table, key, entry in _nd_collect_entries(config_db, interface_name, _ND_PREFIX_TABLES):
            if not isinstance(key, tuple):
                # ND prefix rows are always compound (<interface>|<prefix>).
                continue

            intf, prefix = key[0], key[1]
            if not _is_ipv6_prefix(prefix):
                continue

            # Show even default-advertised prefixes (no explicit nd_prefix_* fields set).
            row = ([ns] if multi_asic_mode else []) + [intf, prefix]
            for field, _ in _ND_PREFIX_FIELDS:
                row.append(entry.get(field, ""))
            body.append(row)

    body = natsorted(body, key=lambda r: (r[0], r[1], r[2]) if multi_asic_mode else (r[0], r[1]))
    click.echo(tabulate(body, header, tablefmt="simple"))


#
# 'route' subcommand ("show ipv6 route")
#

@ipv6.command(cls=vtysh_command("show ipv6 route"))
@click.argument('args', nargs=-1, required=False)
@click.option('--display', '-d', 'display', default=None, show_default=False, type=str, help='all|frontend')
@click.option('--namespace', '-n', 'namespace', default=None, type=str, show_default=False, help='Namespace name or all')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def route(args, namespace, display, verbose):
    """Show IPv6 routing table"""
    # Call common handler to handle the show ipv6 route cmd
    bgp_common.show_routes(args, namespace, display, verbose, "ipv6")

# 'protocol' command
@ipv6.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def protocol(verbose):
    """Show IPv6 protocol information"""
    cmd = ['sudo', bgp_util.get_vtysh_shell_cmd(), '-c', "show ipv6 protocol"]
    run_command(cmd, display_cmd=verbose)

#
# Inserting BGP functionality into cli's show parse-chain.
#
from .bgp_frr_v4 import bgp as bgp_v4  # noqa: E305,E402
ip.add_command(bgp_v4)
from .bgp_frr_v6 import bgp as bgp_v6  # noqa: E402
ipv6.add_command(bgp_v6)
#
# 'link-local-mode' subcommand ("show ipv6 link-local-mode")
#

@ipv6.command('link-local-mode')
@multi_asic_util.multi_asic_click_option_namespace
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def link_local_mode(namespace, verbose):
    """show ipv6 link-local-mode"""
    header = ['Interface Name', 'Mode']
    body = []
    tables = ['PORT', 'PORTCHANNEL', 'VLAN']

    masic = multi_asic_util.MultiAsic(namespace_option=namespace)
    ns_list = masic.get_ns_list_based_on_options()

    for ns in ns_list:
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()
        interface = ""

        for table in tables:
            if table == "PORT":
                interface = "INTERFACE"
            elif table == "PORTCHANNEL":
                interface = "PORTCHANNEL_INTERFACE"
            elif table == "VLAN":
                interface = "VLAN_INTERFACE"

            port_dict = config_db.get_table(table)
            interface_dict = config_db.get_table(interface)
            link_local_data = {}

            for port in port_dict.keys():
                if port not in interface_dict:
                    body.append([port, 'Disabled'])
                elif interface_dict:
                    value = interface_dict[port]
                    if 'ipv6_use_link_local_only' in value:
                        link_local_data[port] = interface_dict[port]['ipv6_use_link_local_only']
                        if link_local_data[port] == 'enable':
                            body.append([port, 'Enabled'])
                        else:
                            body.append([port, 'Disabled'])
                    else:
                        body.append([port, 'Disabled'])

    click.echo(tabulate(body, header, tablefmt="grid"))

#
# 'fib' subcommand ("show ipv6 fib")
#
@ipv6.command()
@click.argument('ipaddress', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def fib(ipaddress, verbose):
    """Show IP FIB table"""
    cmd = ['fibshow', '-6']
    if ipaddress is not None:
        cmd += ['-ip', str(ipaddress)]
    run_command(cmd, display_cmd=verbose)

#
# 'lldp' group ("show lldp ...")
#

@cli.group(cls=clicommon.AliasedGroup)
def lldp():
    """Show LLDP information"""
    pass

# Default 'lldp' command (called if no subcommands or their aliases were passed)
@lldp.command()
@click.argument('interfacename', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def neighbors(interfacename, verbose):
    """Show LLDP neighbors"""
    cmd = ['sudo', 'lldpshow', '-d']

    if interfacename is not None:
        if clicommon.get_interface_naming_mode() == "alias":
            interfacename = iface_alias_converter.alias_to_name(interfacename)

        cmd += ['-p', str(interfacename)]

    run_command(cmd, display_cmd=verbose)

# 'table' subcommand ("show lldp table")
@lldp.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def table(verbose):
    """Show LLDP neighbors in tabular format"""
    cmd = ['sudo', 'lldpshow']
    run_command(cmd, display_cmd=verbose)


#
# 'logging' command ("show logging")
#

@cli.command()
@click.argument('process', required=False)
@click.option('-l', '--lines', type=int)
@click.option('-f', '--follow', is_flag=True)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def logging(process, lines, follow, verbose):
    """Show system log"""
    if os.path.exists("/var/log.tmpfs"):
        log_path = "/var/log.tmpfs"
    else:
        log_path = "/var/log"
    if follow:
        run_command(['sudo', 'tail', '-F', '{}/syslog'.format(log_path)], display_cmd=verbose)
        return

    log_files = ["{}/syslog.1".format(log_path)] if os.path.isfile("{}/syslog.1".format(log_path)) else []
    log_files.append("{}/syslog".format(log_path))
    cat_cmd = ["sudo", "cat"] + log_files

    if process is None and lines is None:
        run_command(cat_cmd, display_cmd=verbose)
        return

    # Only "cat" needs root, to read the log files; "grep"/"tail" run as the
    # invoking user -- same privilege boundary as the old
    # "sudo cat ... | grep ... | tail ..." shell form, instead of running the
    # user-controlled process regex (or tail) as root.
    cmds = [cat_cmd]
    if process is not None:
        # "-h" keeps output filename-free across multiple files; "--" stops
        # a process value starting with "-" from being read as a grep option.
        cmds.append(["grep", "-h", "--", process])
    if lines is not None:
        cmds.append(["tail", "-n", str(lines)])

    if verbose:
        click.echo(click.style("Command: ", fg='cyan') +
                   click.style(' | '.join(' '.join(cmd) for cmd in cmds), fg='green'))

    # Chain the pipeline manually (rather than via getstatusoutput_noshell_pipe,
    # which buffers the whole output via communicate()) so the last stage
    # inherits the terminal's stdout and streams line-by-line, while still
    # avoiding a shell entirely.
    procs = []
    stdin = None
    for i, cmd in enumerate(cmds):
        stdout = subprocess.PIPE if i < len(cmds) - 1 else None
        procs.append(subprocess.Popen(cmd, stdin=stdin, stdout=stdout))
        if stdin is not None:
            stdin.close()  # SIGPIPE upstream if a downstream stage exits early
        stdin = procs[-1].stdout

    for proc in procs:
        proc.wait()
    rc = next((proc.returncode for proc in reversed(procs) if proc.returncode), 0)
    if rc:
        sys.exit(rc)

#
# 'version' command ("show version")
#

@cli.command()
@click.option("--brief", is_flag=True, help="Brief output, omit docker image information")
def version(brief):
    """Show version information"""
    version_info = device_info.get_sonic_version_info()
    platform_info = device_info.get_platform_info(use_tcp=not cli_uses_unix_socket())
    chassis_info = platform.get_chassis_info()

    sys_uptime_cmd = ["uptime"]
    sys_uptime = subprocess.Popen(sys_uptime_cmd, text=True, stdout=subprocess.PIPE)

    sys_date = datetime.now()

    click.echo("\nSONiC Software Version: SONiC.{}".format(version_info.get('build_version', 'N/A')))
    click.echo("SONiC OS Version: {}".format(version_info.get('sonic_os_version', 'N/A')))
    click.echo("Distribution: Debian {}".format(version_info.get('debian_version', 'N/A')))
    click.echo("Kernel: {}".format(version_info.get('kernel_version', os.uname().release)))
    click.echo("Build commit: {}".format(version_info['commit_id']))
    click.echo("Build date: {}".format(version_info['build_date']))
    click.echo("Built by: {}".format(version_info['built_by']))
    click.echo("\nPlatform: {}".format(platform_info['platform']))
    click.echo("HwSKU: {}".format(platform_info['hwsku']))
    click.echo("ASIC: {}".format(platform_info['asic_type']))
    click.echo("ASIC Count: {}".format(platform_info['asic_count']))
    click.echo("Serial Number: {}".format(chassis_info['serial']))
    if chassis_info.get('switch_host_serial') != 'N/A':
        click.echo("Switch-Host Serial Number: {}".format(chassis_info['switch_host_serial']))
    click.echo("Model Number: {}".format(chassis_info['model']))
    click.echo("Hardware Revision: {}".format(chassis_info['revision']))
    click.echo("Uptime: {}".format(sys_uptime.stdout.read().strip()))
    click.echo("Date: {}".format(sys_date.strftime("%a %d %b %Y %X")))

    if not brief:
        click.echo("\nDocker images:")
        cmd = ['sudo', 'docker', 'images', '--format', "table {{.Repository}}\\t{{.Tag}}\\t{{.ID}}\\t{{.Size}}"]
        p = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE)
        click.echo(p.stdout.read())

#
# 'environment' command ("show environment")
#

@cli.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def environment(verbose):
    """Show environmentals (voltages, fans, temps)"""
    cmd = ['sudo', 'sensors']
    run_command(cmd, display_cmd=verbose)


#
# 'users' command ("show users")
#

@cli.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def users(verbose):
    """Show users"""
    cmd = ["who"]
    run_command(cmd, display_cmd=verbose)


#
# 'techsupport' command ("show techsupport")
#

@cli.command()
@click.option('--since', required=False, help="Collect logs and core files since given date")
@click.option('-g', '--global-timeout', required=False, type=int, help="Global timeout in minutes. WARN: Dump might be incomplete if enforced")
@click.option('-c', '--cmd-timeout', default=5, type=int, help="Individual command timeout in minutes. Default 5 mins")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option('--allow-process-stop', is_flag=True, help="Dump additional data which may require system interruption")
@click.option('--silent', is_flag=True, help="Run techsupport in silent mode")
@click.option('--debug-dump', is_flag=True, help="Collect Debug Dump Output")
@click.option('--redirect-stderr', '-r', is_flag=True, help="Redirect an intermediate errors to STDERR")
@click.option('--flow-dump', is_flag=True, help="Collect DPU flow dump (Only valid on DPU platforms)")
def techsupport(since, global_timeout, cmd_timeout, verbose, allow_process_stop,
                silent, debug_dump, redirect_stderr, flow_dump):
    """Gather information for troubleshooting"""
    cmd = ["sudo"]

    if global_timeout:
        cmd += ['timeout', '--kill-after={}s'.format(COMMAND_TIMEOUT), '-s', 'SIGTERM', '--foreground', '{}m'.format(global_timeout)]

    if silent:
        cmd += ["generate_dump"]
        click.echo("Techsupport is running with silent option. This command might take a long time.")
    else:
        cmd += ['generate_dump', '-v']

    if allow_process_stop:
        cmd += ["-a"]

    if since:
        cmd += ['-s', str(since)]

    if debug_dump:
        cmd += ["-d"]

    if flow_dump:
        cmd += ["-f"]

    cmd += ['-t', str(cmd_timeout)]
    if redirect_stderr:
        cmd += ["-r"]
    run_command(cmd, display_cmd=verbose)


#
# 'runningconfiguration' group ("show runningconfiguration")
#

@cli.group(cls=clicommon.AliasedGroup)
def runningconfiguration():
    """Show current running configuration information"""
    pass


# 'all' subcommand ("show runningconfiguration all")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def all(verbose):
    """Show full running configuration"""
    output = {}
    bgpraw_cmd = "show running-config"

    import utilities_common.bgp_util as bgp_util
    # In multiaisc, the namespace is changed to 'localhost' by design
    host_config = get_config_json_by_namespace(multi_asic.DEFAULT_NAMESPACE)
    output['localhost'] = host_config

    if multi_asic.is_multi_asic():
        ns_list = multi_asic.get_namespace_list()
        for ns in ns_list:
            ns_config = get_config_json_by_namespace(ns)
            if bgp_util.is_bgp_feature_state_enabled(ns):
                ns_config['bgpraw'] = bgp_util.run_bgp_show_command(bgpraw_cmd, ns, exit_on_fail=False)
            output[ns] = ns_config
        click.echo(json.dumps(output, indent=4))
    else:
        host_config['bgpraw'] = bgp_util.run_bgp_show_command(bgpraw_cmd, exit_on_fail=False)
        click.echo(json.dumps(output['localhost'], indent=4))


# 'acl' subcommand ("show runningconfiguration acl")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def acl(verbose):
    """Show acl running configuration"""
    cmd = ['sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []), '--var-json', 'ACL_RULE']
    run_command(cmd, display_cmd=verbose)


# 'ports' subcommand ("show runningconfiguration ports <portname>")
@runningconfiguration.command()
@click.argument('portname', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def ports(portname, verbose):
    """Show ports running configuration"""
    cmd = ['sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []), '--var-json', 'PORT']

    if portname is not None:
        cmd += ["--key", str(portname)]

    run_command(cmd, display_cmd=verbose)


# 'bgp' subcommand ("show runningconfiguration bgp")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
@click.option('--namespace', '-n', 'namespace', required=False, default=None, type=str, show_default=False,
              help='Option needed for multi-asic only: provide namespace name',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
def bgp(namespace, verbose):
    """
    Show BGP running configuration
    Note:
        multi-asic can run 'show run bgp' and show from all asics, or 'show run bgp -n <ns>'
        single-asic only run 'show run bgp', '-n' is not available
    """

    if multi_asic.is_multi_asic():
        if namespace and namespace not in multi_asic.get_namespace_list():
            ctx = click.get_current_context()
            ctx.fail("invalid value for -n/--namespace option. provide namespace from list {}".format(multi_asic.get_namespace_list()))
    if not multi_asic.is_multi_asic() and namespace:
        ctx = click.get_current_context()
        ctx.fail("-n/--namespace is not available for single asic")

    output = ""
    cmd = "show running-config bgp"
    import utilities_common.bgp_util as bgp_util
    if multi_asic.is_multi_asic():
        if not namespace:
            ns_list = multi_asic.get_namespace_list()
            for ns in ns_list:
                output += "\n------------Showing running config bgp on {}------------\n".format(ns)
                output += bgp_util.run_bgp_show_command(cmd, ns)
        else:
            output += "\n------------Showing running config bgp on {}------------\n".format(namespace)
            output += bgp_util.run_bgp_show_command(cmd, namespace)
    else:
        output += bgp_util.run_bgp_show_command(cmd)
    print(output)


# 'interfaces' subcommand ("show runningconfiguration interfaces")
@runningconfiguration.command()
@click.argument('interfacename', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def interfaces(interfacename, verbose):
    """Show interfaces running configuration"""
    cmd = [
        'sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []),
        '--var-json', 'INTERFACE',
    ]

    if interfacename is not None:
        cmd += ["--key", str(interfacename)]

    run_command(cmd, display_cmd=verbose)


# 'ntp' subcommand ("show runningconfiguration ntp")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def ntp(verbose):
    """Show NTP running configuration"""
    ntp_servers = []
    ntp_dict = {}
    with open("/etc/chrony/chrony.conf") as ntp_file:
        data = ntp_file.readlines()
    for line in data:
        if line.startswith("server "):
            ntp_server = line.split(" ")[1]
            ntp_servers.append(ntp_server)
    ntp_dict['NTP Servers'] = ntp_servers
    print(tabulate(ntp_dict, headers=list(ntp_dict.keys()), tablefmt="simple", stralign='left', missingval=""))



# 'snmp' subcommand ("show runningconfiguration snmp")
@runningconfiguration.group("snmp", invoke_without_command=True)
@clicommon.pass_db
@click.pass_context
def snmp(ctx, db):
    """Show SNMP running configuration"""
    if ctx.invoked_subcommand is None:
       show_run_snmp(db.cfgdb)


# ("show runningconfiguration snmp community")
@snmp.command('community')
@click.option('--json', 'json_output', required=False, is_flag=True, type=click.BOOL,
              help="Display the output in JSON format")
@clicommon.pass_db
def community(db, json_output):
    """show SNMP running configuration community"""
    snmp_comm_header = ["Community String", "Community Type"]
    snmp_comm_body = []
    snmp_comm_keys = db.cfgdb.get_table('SNMP_COMMUNITY')
    snmp_comm_strings = snmp_comm_keys.keys()
    if json_output:
        click.echo(snmp_comm_keys)
    else:
        for line in snmp_comm_strings:
            comm_string = line
            comm_string_type = snmp_comm_keys[line]['TYPE']
            snmp_comm_body.append([comm_string, comm_string_type])
        click.echo(tabulate(natsorted(snmp_comm_body), snmp_comm_header))


# ("show runningconfiguration snmp contact")
@snmp.command('contact')
@click.option('--json', 'json_output', required=False, is_flag=True, type=click.BOOL,
              help="Display the output in JSON format")
@clicommon.pass_db
def contact(db, json_output):
    """show SNMP running configuration contact"""
    snmp = db.cfgdb.get_table('SNMP')
    snmp_header = ["Contact", "Contact Email"]
    snmp_body = []
    if json_output:
        try:
            if snmp['CONTACT']:
                click.echo(snmp['CONTACT'])
        except KeyError:
            snmp['CONTACT'] = {}
            click.echo(snmp['CONTACT'])
    else:
        try:
            if snmp['CONTACT']:
                snmp_contact = list(snmp['CONTACT'].keys())
                snmp_contact_email = [snmp['CONTACT'][snmp_contact[0]]]
                snmp_body.append([snmp_contact[0], snmp_contact_email[0]])
        except KeyError:
            snmp['CONTACT'] = ''
        click.echo(tabulate(snmp_body, snmp_header))


# ("show runningconfiguration snmp location")
@snmp.command('location')
@click.option('--json', 'json_output', required=False, is_flag=True, type=click.BOOL,
              help="Display the output in JSON format")
@clicommon.pass_db
def location(db, json_output):
    """show SNMP running configuration location"""
    snmp = db.cfgdb.get_table('SNMP')
    snmp_header = ["Location"]
    snmp_body = []
    if json_output:
        try:
            if snmp['LOCATION']:
                click.echo(snmp['LOCATION'])
        except KeyError:
            snmp['LOCATION'] = {}
            click.echo(snmp['LOCATION'])
    else:
        try:
            if snmp['LOCATION']:
                snmp_location = [snmp['LOCATION']['Location']]
                snmp_body.append(snmp_location)
        except KeyError:
            snmp['LOCATION'] = ''
        click.echo(tabulate(snmp_body, snmp_header))


# ("show runningconfiguration snmp user")
@snmp.command('user')
@click.option('--json', 'json_output', required=False, is_flag=True, type=click.BOOL,
              help="Display the output in JSON format")
@clicommon.pass_db
def users(db, json_output):
    """show SNMP running configuration user"""
    snmp_users = db.cfgdb.get_table('SNMP_USER')
    snmp_user_header = ['User', "Permission Type", "Type", "Auth Type", "Auth Password", "Encryption Type",
                        "Encryption Password"]
    snmp_user_body = []
    if json_output:
        click.echo(snmp_users)
    else:
        for snmp_user, snmp_user_value in snmp_users.items():
            snmp_user_permissions_type = snmp_users[snmp_user].get('SNMP_USER_PERMISSION', 'Null')
            snmp_user_auth_type = snmp_users[snmp_user].get('SNMP_USER_AUTH_TYPE', 'Null')
            snmp_user_auth_password = snmp_users[snmp_user].get('SNMP_USER_AUTH_PASSWORD', 'Null')
            snmp_user_encryption_type = snmp_users[snmp_user].get('SNMP_USER_ENCRYPTION_TYPE', 'Null')
            snmp_user_encryption_password = snmp_users[snmp_user].get('SNMP_USER_ENCRYPTION_PASSWORD', 'Null')
            snmp_user_type = snmp_users[snmp_user].get('SNMP_USER_TYPE', 'Null')
            snmp_user_body.append([snmp_user, snmp_user_permissions_type, snmp_user_type, snmp_user_auth_type,
                                   snmp_user_auth_password, snmp_user_encryption_type, snmp_user_encryption_password])
        click.echo(tabulate(natsorted(snmp_user_body), snmp_user_header))


# ("show runningconfiguration snmp")
@clicommon.pass_db
def show_run_snmp(db, ctx):
    snmp_contact_location_table = db.cfgdb.get_table('SNMP')
    snmp_comm_table = db.cfgdb.get_table('SNMP_COMMUNITY')
    snmp_users = db.cfgdb.get_table('SNMP_USER')
    snmp_location_header = ["Location"]
    snmp_location_body = []
    snmp_contact_header = ["SNMP_CONTACT", "SNMP_CONTACT_EMAIL"]
    snmp_contact_body = []
    snmp_comm_header = ["Community String", "Community Type"]
    snmp_comm_body = []
    snmp_user_header = ['User', "Permission Type", "Type", "Auth Type", "Auth Password", "Encryption Type",
                        "Encryption Password"]
    snmp_user_body = []
    try:
        if snmp_contact_location_table['LOCATION']:
            snmp_location = [snmp_contact_location_table['LOCATION']['Location']]
            snmp_location_body.append(snmp_location)
    except KeyError:
        snmp_contact_location_table['LOCATION'] = ''
    click.echo(tabulate(snmp_location_body, snmp_location_header))
    click.echo("\n")
    try:
        if snmp_contact_location_table['CONTACT']:
            snmp_contact = list(snmp_contact_location_table['CONTACT'].keys())
            snmp_contact_email = [snmp_contact_location_table['CONTACT'][snmp_contact[0]]]
            snmp_contact_body.append([snmp_contact[0], snmp_contact_email[0]])
    except KeyError:
        snmp_contact_location_table['CONTACT'] = ''
    click.echo(tabulate(snmp_contact_body, snmp_contact_header))
    click.echo("\n")
    snmp_comm_strings = snmp_comm_table.keys()
    for line in snmp_comm_strings:
        comm_string = line
        comm_string_type = snmp_comm_table[line]['TYPE']
        snmp_comm_body.append([comm_string, comm_string_type])
    click.echo(tabulate(natsorted(snmp_comm_body), snmp_comm_header))
    click.echo("\n")
    for snmp_user, snmp_user_value in snmp_users.items():
        snmp_user_permissions_type = snmp_users[snmp_user].get('SNMP_USER_PERMISSION', 'Null')
        snmp_user_auth_type = snmp_users[snmp_user].get('SNMP_USER_AUTH_TYPE', 'Null')
        snmp_user_auth_password = snmp_users[snmp_user].get('SNMP_USER_AUTH_PASSWORD', 'Null')
        snmp_user_encryption_type = snmp_users[snmp_user].get('SNMP_USER_ENCRYPTION_TYPE', 'Null')
        snmp_user_encryption_password = snmp_users[snmp_user].get('SNMP_USER_ENCRYPTION_PASSWORD', 'Null')
        snmp_user_type = snmp_users[snmp_user].get('SNMP_USER_TYPE', 'Null')
        snmp_user_body.append([snmp_user, snmp_user_permissions_type, snmp_user_type, snmp_user_auth_type,
                               snmp_user_auth_password, snmp_user_encryption_type, snmp_user_encryption_password])
    click.echo(tabulate(natsorted(snmp_user_body), snmp_user_header))


# 'syslog' subcommand ("show runningconfiguration syslog")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def syslog(verbose):
    """Show Syslog running configuration"""

    header = ["Syslog Servers"]
    body = []

    re_syslog = re.compile(r'^action\(type=\"omfwd\" Target=\"{1}(.+?)\"{1}.*\)')

    try:
        with open("/etc/rsyslog.conf") as syslog_file:
            data = syslog_file.readlines()
    except Exception as e:
        raise click.ClickException(str(e))

    for line in data:
        re_match = re_syslog.match(line)
        if re_match:
            body.append(["[{}]".format(re_match.group(1))])

    click.echo(tabulate(body, header, tablefmt="simple", stralign="left", missingval=""))


# 'spanning-tree' subcommand ("show runningconfiguration spanning_tree")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def spanning_tree(verbose):
    """Show spanning_tree running configuration"""
    stp_list = ["STP", "STP_PORT", "STP_VLAN", "STP_VLAN_PORT"]
    for key in stp_list:
        cmd = [
            'sudo', 'sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []),
            '--var-json', key,
        ]
        run_command(cmd, display_cmd=verbose)


# 'copp' subcommand ("show runningconfiguration copp")
@runningconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def copp(verbose):
    """Show copp running configuration"""
    copp_list = ["COPP_GROUP", "COPP_TRAP"]
    for key in copp_list:
        cmd = [
            'sudo', 'sonic-cfggen', '-d', *(['--redis-unix-socket'] if cli_uses_unix_socket() else []),
            '--var-json', key,
        ]
        run_command(cmd, display_cmd=verbose)

#
# 'startupconfiguration' group ("show startupconfiguration ...")
#

@cli.group(cls=clicommon.AliasedGroup)
def startupconfiguration():
    """Show startup configuration information"""
    pass


# 'bgp' subcommand  ("show startupconfiguration bgp")
@startupconfiguration.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def bgp(verbose):
    """Show BGP startup configuration"""
    click.echo("Routing-Stack is: frr")
    run_command(['sudo', 'docker', 'exec', 'bgp', 'cat', '/etc/frr/bgpd.conf'], display_cmd=verbose)

#
# 'ntp' command ("show ntp")
#

@cli.command()
@click.pass_context
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def ntp(ctx, verbose):
    """Show NTP information"""
    chronyc_tracking_cmd = ["chronyc", "-n", "tracking"]
    chronyc_sources_cmd = ["chronyc", "-n", "sources"]
    if is_mgmt_vrf_enabled(ctx) is True:
        # ManagementVRF is enabled. Call chronyc using "ip vrf exec" based on linux version
        chronyc_tracking_cmd = ["sudo", "ip", "vrf", "exec", "mgmt"] + chronyc_tracking_cmd
        chronyc_sources_cmd = ["sudo", "ip", "vrf", "exec", "mgmt"] + chronyc_sources_cmd

    run_command(chronyc_tracking_cmd, display_cmd=verbose)
    run_command(chronyc_sources_cmd, display_cmd=verbose)

#
# 'uptime' command ("show uptime")
#

@cli.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def uptime(verbose):
    """Show system uptime"""
    cmd = ['uptime', '-p']
    run_command(cmd, display_cmd=verbose)


#
# 'clock' command group ("show clock ...")
#
@cli.group('clock', invoke_without_command=True)
@click.pass_context
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def clock(ctx, verbose):
    """Show date and time"""
    # If invoking subcomand, no need to do anything
    if ctx.invoked_subcommand is not None:
        return

    run_command(['date'], display_cmd=verbose)


@clock.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def timezones(verbose):
    """List of available timezones"""
    run_command(['timedatectl', 'list-timezones'], display_cmd=verbose)


#
# 'system-memory' command ("show system-memory")
#
@cli.command('system-memory')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def system_memory(verbose):
    """Show memory information"""
    cmd = ['free', '-m']
    run_command(cmd, display_cmd=verbose)


@cli.command('services')
def services():
    """Show all daemon services"""
    cmd = ["sudo", "docker", "ps", "--format", '{{.Names}}']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
    while True:
        line = proc.stdout.readline()
        if line != '':
                print(line.rstrip()+'\t'+"docker")
                print("---------------------------")
                cmd0 = ["sudo", "docker", "exec", line.rstrip(), "ps", "aux"]
                cmd1 = ["sed", '$d']
                _, stdout = getstatusoutput_noshell_pipe(cmd0, cmd1)
                print(stdout)
        else:
                break

@cli.command()
@clicommon.pass_db
def aaa(db):
    """Show AAA configuration"""
    config_db = db.cfgdb
    data = config_db.get_table('AAA')
    output = ''

    aaa = {
        'authentication': {
            'login': 'local (default)',
            'failthrough': 'False (default)'
        },
        'authorization': {
            'login': 'local (default)'
        },
        'accounting': {
            'login': 'disable (default)'
        }
    }
    if 'authentication' in data:
        aaa['authentication'].update(data['authentication'])
    if 'authorization' in data:
        aaa['authorization'].update(data['authorization'])
    if 'accounting' in data:
        aaa['accounting'].update(data['accounting'])
    for row in aaa:
        entry = aaa[row]
        for key in entry:
            output += ('AAA %s %s %s\n' % (row, key, str(entry[key])))
    click.echo(output)


@cli.command()
@clicommon.pass_db
def tacacs(db):
    """Show TACACS+ configuration"""
    config_db = db.cfgdb
    output = ''
    data = config_db.get_table('TACPLUS')

    tacplus = {
        'global': {
            'auth_type': 'pap (default)',
            'timeout': '5 (default)',
            'passkey': '<EMPTY_STRING> (default)',
            'traceid_authorization': 'False (default)'
        }
    }
    if 'global' in data:
        tacplus['global'].update(data['global'])
    for key in tacplus['global']:
        output += ('TACPLUS global %s %s\n' % (str(key), str(tacplus['global'][key])))

    data = config_db.get_table('TACPLUS_SERVER')
    if data != {}:
        for row in data:
            entry = data[row]
            output += ('\nTACPLUS_SERVER address %s\n' % row)
            for key in entry:
                output += ('               %s %s\n' % (key, str(entry[key])))
    click.echo(output)

@cli.command()
@clicommon.pass_db
def radius(db):
    """Show RADIUS configuration"""
    output = ''
    config_db = db.cfgdb
    data = config_db.get_table('RADIUS')

    radius = {
        'global': {
            'auth_type': 'pap (default)',
            'retransmit': '3 (default)',
            'timeout': '5 (default)',
            'passkey': '<EMPTY_STRING> (default)'
        }
    }
    if 'global' in data:
        radius['global'].update(data['global'])
    for key in radius['global']:
        output += ('RADIUS global %s %s\n' % (str(key), str(radius['global'][key])))

    data = config_db.get_table('RADIUS_SERVER')
    if data != {}:
        for row in data:
            entry = data[row]
            output += ('\nRADIUS_SERVER address %s\n' % row)
            for key in entry:
                output += ('               %s %s\n' % (key, str(entry[key])))

    counters_db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), host='127.0.0.1')
    counters_db.connect(counters_db.COUNTERS_DB, retry_on=False)

    if radius['global'].get('statistics', False) and (data != {}):
        for row in data:
            exists = counters_db.exists(counters_db.COUNTERS_DB,
                                     'RADIUS_SERVER_STATS:{}'.format(row))
            if not exists:
                continue

            counter_entry = counters_db.get_all(counters_db.COUNTERS_DB,
                    'RADIUS_SERVER_STATS:{}'.format(row))
            output += ('\nStatistics for RADIUS_SERVER address %s\n' % row)
            for key in counter_entry:
                if counter_entry[key] != "0":
                    output += ('               %s %s\n' % (key, str(counter_entry[key])))
    try:
        counters_db.close(counters_db.COUNTERS_DB)
    except Exception as e:
        pass

    click.echo(output)

#
# 'mirror_session' command  ("show mirror_session ...")
#
@cli.command('mirror_session')
@click.argument('session_name', required=False)
@click.option('--session-name', 'explicit_session_name', help='Show an export session, including one named sample.')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def mirror_session(session_name, verbose, explicit_session_name):
    """Show mirror sessions, or use sample to show sampled source bindings."""
    if explicit_session_name is not None:
        if session_name is not None:
            raise click.UsageError('Specify a positional session name or --session-name, not both.')
        run_command(['acl-loader', 'show', 'session', explicit_session_name], display_cmd=verbose)
        return
    if session_name == 'sample':
        rows = []
        state_db = SonicV2Connector(host='127.0.0.1')
        state_db.connect(state_db.STATE_DB)
        hwsflow_truncate = 'Disabled' if state_db.get(state_db.STATE_DB, 'SWITCH_CAPABILITY|switch',
                                                      'MIRROR_SESSION_TRUNCATION_CAPABLE') == 'false' else '128'
        databases = port_mirror.config_databases()
        for namespace, database in databases.items():
            for key, value in database.get_table(port_mirror.SAMPLE_TABLE).items():
                source, direction = port_mirror.binding_key(key)
                # An HWSFLOW binding shows the sample rate and truncate size of its session.
                session = database.get_entry('MIRROR_SESSION', value.get('mirror_session', ''))
                hwsflow = session.get('type') == 'HWSFLOW'
                policy = session if hwsflow else value
                row = [source, direction, value.get('mirror_session', ''),
                       value.get('admin_state', 'down'), policy.get('sample_rate', ''),
                       policy.get('truncate_size', hwsflow_truncate if hwsflow else 'Disabled')]
                if len(databases) > 1:
                    row.insert(0, namespace or 'host')
                rows.append(row)
        headers = ['Source Port', 'Direction', 'Mirror Session', 'Admin State',
                   'Sample Rate', 'Truncate Size']
        if len(databases) > 1:
            headers.insert(0, 'Namespace')
        click.echo('Sampled Mirror Bindings')
        click.echo(tabulate(natsorted(rows), headers=headers))
        return
    cmd = ['acl-loader', 'show', 'session']

    if session_name is not None:
        cmd += [str(session_name)]

    run_command(cmd, display_cmd=verbose)


#
# 'policer' command  ("show policer ...")
#
@cli.command()
@click.argument('policer_name', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def policer(policer_name, verbose):
    """Show existing policers"""
    cmd = ['acl-loader', 'show', 'policer']

    if policer_name is not None:
        cmd += [str(policer_name)]

    run_command(cmd, display_cmd=verbose)


#
# 'ecn' command ("show ecn")
#
@cli.command('ecn')
@multi_asic_util.multi_asic_click_option_namespace
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def ecn(namespace, verbose):
    """Show ECN configuration"""
    cmd = ['ecnconfig', '-l']
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    run_command(cmd, display_cmd=verbose)


#
# 'boot' command ("show boot")
#
@cli.command('boot')
def boot():
    """Show boot configuration"""
    cmd = ["sudo", "sonic-installer", "list"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
    click.echo(proc.stdout.read())


#
# 'mmu' command ("show mmu")
#
@cli.command('mmu')
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--verbose', '-vv', is_flag=True, help="Enable verbose output")
def mmu(namespace, verbose):
    """Show mmu configuration"""
    cmd = ['mmuconfig', '-l']
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    if verbose:
        cmd += ['-vv']
    run_command(cmd)

#
# 'buffer' command ("show buffer")
#
@cli.group(cls=clicommon.AliasedGroup)
def buffer():
    """Show buffer information"""
    pass

#
# 'configuration' command ("show buffer command")
#


@buffer.command()
@click.option('--namespace',
              '-n',
              'namespace',
              default=None,
              type=str,
              show_default=True,
              help='Namespace name or all',
              callback=multi_asic_util.multi_asic_namespace_validation_callback)
@click.option('--verbose', '-vv', is_flag=True, help="Enable verbose output")
def configuration(namespace, verbose):
    """show buffer configuration"""
    cmd = ['mmuconfig', '-l']
    if namespace is not None:
        cmd += ['-n', str(namespace)]
    if verbose:
        cmd += ['-vv']
    run_command(cmd)

#
# 'information' command ("show buffer state")
#
@buffer.command()
def information():
    """show buffer information"""
    cmd = ['buffershow', '-l']
    run_command(cmd)


#
# 'line' command ("show line")
#
@cli.command('line')
@click.option('--brief', '-b', is_flag=True,
              help="Show information for only configured console lines")
@click.option('--show-escape', "-e", is_flag=True, help="Show escape character for each line")
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def line(brief, show_escape, verbose):
    """Show all console lines and their info include available ttyUSB devices unless specified brief mode"""
    cmd = ['consutil', 'show-escape' if show_escape else 'show'] + (["-b"] if brief else [])
    run_command(cmd, display_cmd=verbose)
    return


#
# 'ztp status' command ("show ztp status")
#
@cli.command()
@click.argument('status', required=False, type=click.Choice(["status"]))
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def ztp(status, verbose):
    """Show Zero Touch Provisioning status"""
    if os.path.isfile('/usr/bin/ztp') is False:
        sys.exit("ZTP feature unavailable in this image version")

    cmd = ['ztp', 'status']
    if verbose:
       cmd += ["--verbose"]
    run_command(cmd, display_cmd=verbose)

#
# 'static anycast gateway' command ("show static-anycast-gateway")
#


@cli.command('static-anycast-gateway')
@clicommon.pass_db
def sag(db):
    """Show static anycast gateway information"""
    header = ['MacAddress', 'Interfaces']
    body = []

    sag_entry = db.cfgdb.get_entry('SAG', 'GLOBAL') or {}
    sag_mac = sag_entry.get('gateway_mac')
    intf_dict = db.cfgdb.get_table('VLAN_INTERFACE')
    enabled_vlans = [key for key, value in intf_dict.items()
                     if value.get('static_anycast_gateway') == 'true']

    if sag_mac:
        for vlan_name in enabled_vlans:
            if not body:
                body.append([sag_mac, vlan_name])
            else:
                body.append(['', vlan_name])

    click.echo("Static Anycast Gateway Information")
    if enabled_vlans and not sag_mac:
        click.echo("Warning: static-anycast-gateway is enabled on VLAN interfaces but "
                   "SAG gateway_mac is not configured")
    click.echo(tabulate(body, header, tablefmt='simple'))

#
# 'bmp' group ("show bmp ...")
#
@cli.group(cls=clicommon.AliasedGroup)
def bmp():
    """Show details of the bmp dataset"""
    pass


# 'bgp-neighbor-table' subcommand ("show bmp bgp-neighbor-table")
@bmp.command('bgp-neighbor-table')
@clicommon.pass_db
def bmp_neighbor_table(db):
    """Show bmp bgp-neighbor-table information"""
    bmp_headers = ["Neighbor_Address", "Peer_Address", "Peer_ASN", "Peer_RD", "Peer_Port",
                   "Local_Address", "Local_ASN", "Local_Port", "Advertised_Capabilities", "Received_Capabilities"]

    # BGP_NEIGHBOR_TABLE|10.0.1.2
    bmp_keys = db.db.keys(BMP_STATE_DB, "BGP_NEIGHBOR_TABLE|*")

    click.echo("Total number of bmp neighbors: {}".format(0 if bmp_keys is None else len(bmp_keys)))

    bmp_body = []
    if bmp_keys is not None:
        for key in bmp_keys:
            values = db.db.get_all(BMP_STATE_DB, key)
            bmp_body.append([
                values["peer_addr"],  # Neighbor_Address
                values["peer_addr"],
                values["peer_asn"],
                values["peer_rd"],
                values["remote_port"],
                values["local_ip"],
                values["local_asn"],
                values["local_port"],
                values["sent_cap"],
                values["recv_cap"]
            ])

    click.echo(tabulate(bmp_body, bmp_headers))


# 'bmp-rib-out-table' subcommand ("show bmp bgp-rib-out-table")
@bmp.command('bgp-rib-out-table')
@clicommon.pass_db
def bmp_rib_out_table(db):
    """Show bmp bgp-rib-out-table information"""
    bmp_headers = ["Neighbor_Address", "NLRI", "Origin", "AS_Path", "Origin_AS", "Next_Hop", "Local_Pref",
                   "Originator_ID",  "Community_List", "Ext_Community_List"]

    # BGP_RIB_OUT_TABLE|192.181.168.0/25|10.0.0.59
    bmp_keys = db.db.keys(BMP_STATE_DB, "BGP_RIB_OUT_TABLE|*")
    delimiter = db.db.get_db_separator(BMP_STATE_DB)

    click.echo("Total number of bmp bgp-rib-out-table: {}".format(0 if bmp_keys is None else len(bmp_keys)))

    bmp_body = []
    if bmp_keys is not None:
        for key in bmp_keys:
            key_values = key.split(delimiter)
            if len(key_values) < 3:
                continue
            values = db.db.get_all(BMP_STATE_DB, key)
            bmp_body.append([
                key_values[2],  # Neighbor_Address
                key_values[1],  # NLRI
                values["origin"],
                values["as_path"],
                values["origin_as"],
                values["next_hop"],
                values["local_pref"],
                values["originator_id"],
                values["community_list"],
                values["ext_community_list"]
            ])

    click.echo(tabulate(bmp_body, bmp_headers))


# 'bgp-rib-in-table' subcommand ("show bmp bgp-rib-in-table")
@bmp.command('bgp-rib-in-table')
@clicommon.pass_db
def bmp_rib_in_table(db):
    """Show bmp bgp-rib-in-table information"""
    bmp_headers = ["Neighbor_Address", "NLRI", "Origin", "AS_Path", "Origin_AS", "Next_Hop", "Local_Pref",
                   "Originator_ID",  "Community_List", "Ext_Community_List"]

    # BGP_RIB_IN_TABLE|20c0:ef50::/64|10.0.0.57
    bmp_keys = db.db.keys(BMP_STATE_DB, "BGP_RIB_IN_TABLE|*")
    delimiter = db.db.get_db_separator(BMP_STATE_DB)

    click.echo("Total number of bmp bgp-rib-in-table: {}".format(0 if bmp_keys is None else len(bmp_keys)))

    bmp_body = []
    if bmp_keys is not None:
        for key in bmp_keys:
            key_values = key.split(delimiter)
            if len(key_values) < 3:
                continue
            values = db.db.get_all(BMP_STATE_DB, key)
            bmp_body.append([
                key_values[2],  # Neighbor_Address
                key_values[1],  # NLRI
                values["origin"],
                values["as_path"],
                values["origin_as"],
                values["next_hop"],
                values["local_pref"],
                values["originator_id"],
                values["community_list"],
                values["ext_community_list"]
            ])

    click.echo(tabulate(bmp_body, bmp_headers))


# 'tables' subcommand ("show bmp tables")
@bmp.command('tables')
@clicommon.pass_db
def tables(db):
    """Show bmp table status information"""
    bmp_headers = ["Table_Name", "Enabled"]
    bmp_body = []
    click.echo("BMP tables: ")
    bmp_keys = db.cfgdb.get_table('BMP')
    if bmp_keys['table']:
        bmp_body.append(['bgp_neighbor_table', bmp_keys['table']['bgp_neighbor_table']])
        bmp_body.append(['bgp_rib_in_table', bmp_keys['table']['bgp_rib_in_table']])
        bmp_body.append(['bgp_rib_out_table', bmp_keys['table']['bgp_rib_out_table']])
    click.echo(tabulate(bmp_body, bmp_headers))


#
# 'bfd' group ("show bfd ...")
#
@cli.group(cls=clicommon.AliasedGroup)
def bfd():
    """Show details of the bfd sessions"""
    pass

# 'summary' subcommand ("show bfd summary")
@bfd.command()
@clicommon.pass_db
@click.option('--namespace', '-n', 'namespace', default=None, type=str, show_default=True,
              help='Namespace name or all', callback=multi_asic_util.multi_asic_namespace_validation_callback)
def summary(db, namespace):
    """Show bfd session information"""
    bfd_headers = ["Peer Addr", "Interface", "Vrf", "State", "Type", "Local Addr",
                "TX Interval", "RX Interval", "Multiplier", "Multihop", "Local Discriminator"]

    if namespace is None:
        if multi_asic.is_multi_asic():
            namespace_list = multi_asic.get_namespace_list()
        else:
            namespace_list = [constants.DEFAULT_NAMESPACE]
    else:
        namespace_list = [namespace]

    total_bfd_sessions = 0
    bfd_body = []
    for ns in namespace_list:
        bfd_keys = db.db_clients[ns].keys(db.db.STATE_DB, "BFD_SESSION_TABLE|*")
        if bfd_keys is None:
            continue
        total_bfd_sessions += len(bfd_keys)
        for key in bfd_keys:
            key_values = key.split('|')
            values = db.db_clients[ns].get_all(db.db.STATE_DB, key)
            if "local_discriminator" not in values.keys():
                values["local_discriminator"] = "NA"
            bfd_body.append([key_values[3], key_values[2], key_values[1], values["state"], values["type"], values["local_addr"],
                                values["tx_interval"], values["rx_interval"], values["multiplier"], values["multihop"], values["local_discriminator"]])

    click.echo("Total number of BFD sessions: {}".format(total_bfd_sessions))
    click.echo(tabulate(bfd_body, bfd_headers))


# 'peer' subcommand ("show bfd peer ...")
@bfd.command()
@clicommon.pass_db
@click.argument('peer_ip', required=True)
@click.option('--namespace', '-n', 'namespace', default=None, type=str, show_default=True,
              help='Namespace name or all', callback=multi_asic_util.multi_asic_namespace_validation_callback)
def peer(db, peer_ip, namespace):
    """Show bfd session information for BFD peer"""
    bfd_headers = ["Peer Addr", "Interface", "Vrf", "State", "Type", "Local Addr",
                "TX Interval", "RX Interval", "Multiplier", "Multihop", "Local Discriminator"]

    if namespace is None:
        namespace = constants.DEFAULT_NAMESPACE

    bfd_keys = db.db_clients[namespace].keys(db.db.STATE_DB, "BFD_SESSION_TABLE|*|{}".format(peer_ip))
    delimiter = db.db_clients[namespace].get_db_separator(db.db.STATE_DB)

    if bfd_keys is None or len(bfd_keys) == 0:
        click.echo("No BFD sessions found for peer IP {}".format(peer_ip))
        return

    click.echo("Total number of BFD sessions for peer IP {}: {}".format(peer_ip, len(bfd_keys)))

    bfd_body = []
    if bfd_keys is not None:
        for key in bfd_keys:
            key_values = key.split(delimiter)
            values = db.db_clients[namespace].get_all(db.db.STATE_DB, key)
            if "local_discriminator" not in values.keys():
                values["local_discriminator"] = "NA"
            bfd_body.append([key_values[3], key_values[2], key_values[1], values.get("state"), values.get("type"), values.get("local_addr"),
                                values.get("tx_interval"), values.get("rx_interval"), values.get("multiplier"), values.get("multihop"), values.get("local_discriminator")])

    click.echo(tabulate(bfd_body, bfd_headers))


# 'suppress-fib-pending' subcommand ("show suppress-fib-pending")
@cli.command('suppress-fib-pending')
@clicommon.pass_db
def suppress_pending_fib(db):
    """ Show the status of suppress pending FIB feature """

    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()
        masic = True
    else:
        namespace_list = [multi_asic.DEFAULT_NAMESPACE]
        masic = False

    for ns in namespace_list:
        config_db = db.cfgdb_clients[ns]
        field_values = config_db.get_entry('DEVICE_METADATA', 'localhost')
        state = field_values.get('suppress-fib-pending', 'disabled').title()

        if masic:
            click.echo("{}: {}".format(ns, state))
        else:
            click.echo("{}".format(state))


# asic-sdk-health-event subcommand ("show asic-sdk-health-event")
@cli.group(cls=clicommon.AliasedGroup)
def asic_sdk_health_event():
    """"""
    pass


@asic_sdk_health_event.command()
@clicommon.pass_db
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
def suppress_configuration(db, namespace):
    """ Show the suppress configuration """
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()
        masic = True
    else:
        namespace_list = [multi_asic.DEFAULT_NAMESPACE]
        masic = False

    header = ['Severity', 'Suppressed category-list', "Max events"]
    body = []

    supported = False

    for ns in namespace_list:
        if namespace and namespace != ns:
            continue

        state_db = db.db_clients[ns]
        if "true" != state_db.get(db.db.STATE_DB, "SWITCH_CAPABILITY|switch", "ASIC_SDK_HEALTH_EVENT"):
            continue

        supported = True

        if masic:
            click.echo("{}:".format(ns));

        config_db = db.cfgdb_clients[ns]
        suppressSeverities = config_db.get_table('SUPPRESS_ASIC_SDK_HEALTH_EVENT')

        for severity in natsorted(suppressSeverities):
            body.append([severity,
                         ','.join(suppressSeverities[severity].get('categories', ['none'])),
                         suppressSeverities[severity].get('max_events', 'unlimited')])

        click.echo(tabulate(body, header))

    if not supported:
        ctx = click.get_current_context()
        ctx.fail("ASIC/SDK health event is not supported on the platform")


@asic_sdk_health_event.command()
@clicommon.pass_db
@click.option('--namespace', '-n', 'namespace', default=None, show_default=True,
              type=click.Choice(multi_asic_util.multi_asic_ns_choices()), help='Namespace name or all')
def received(db, namespace):
    """ Show the received ASIC/SDK health event """
    if multi_asic.get_num_asics() > 1:
        namespace_list = multi_asic.get_namespaces_from_linux()
        masic = True
    else:
        namespace_list = [multi_asic.DEFAULT_NAMESPACE]
        masic = False

    header = ['Date', 'Severity', 'Category', 'Description']
    body = []

    supported = False

    for ns in namespace_list:
        if namespace and namespace != ns:
            continue

        state_db = db.db_clients[ns]
        if "true" != state_db.get(db.db.STATE_DB, "SWITCH_CAPABILITY|switch", "ASIC_SDK_HEALTH_EVENT"):
            continue

        supported = True

        if masic:
            click.echo("{}:".format(ns));

        event_keys = state_db.keys(db.db.STATE_DB, "ASIC_SDK_HEALTH_EVENT_TABLE|*")

        for key in natsorted(event_keys):
            event = state_db.get_all(state_db.STATE_DB, key)
            body.append([key.split('|')[1], event.get('severity'), event.get('category'), event.get('description')])

        click.echo(tabulate(body, header))

    if not supported:
        ctx = click.get_current_context()
        ctx.fail("ASIC/SDK health event is not supported on the platform")


#
# 'serial_console' command group ("show serial_console ...")
#
@cli.group('serial_console', invoke_without_command=True)
@clicommon.pass_db
def serial_console(db):
    """Show serial_console configuration"""

    serial_console_table = db.cfgdb.get_entry('SERIAL_CONSOLE', 'POLICIES')

    hdrs = ['inactivity-timeout', 'sysrq-capabilities']
    data = []

    data.append(serial_console_table.get('inactivity_timeout', '900 <default>'))
    data.append(serial_console_table.get('sysrq_capabilities', 'disabled <default>'))

    configuration = [data]
    click.echo(tabulate(configuration, headers=hdrs, tablefmt='simple', missingval=''))


#
# 'ssh' command group ("show ssh ...")
#
@cli.group('ssh', invoke_without_command=True)
@clicommon.pass_db
def ssh(db):
    """Show ssh configuration"""

    serial_console_table = db.cfgdb.get_entry('SSH_SERVER', 'POLICIES')

    hdrs = ['inactivity-timeout', 'max-sessions']
    data = []

    data.append(serial_console_table.get('inactivity_timeout', '900 <default>'))
    data.append(serial_console_table.get('max_session', '0 <default>'))

    configuration = [data]
    click.echo(tabulate(configuration, headers=hdrs, tablefmt='simple', missingval=''))


#
# 'banner' command group ("show banner ...")
#
@cli.group('banner', invoke_without_command=True)
@clicommon.pass_db
def banner(db):
    """Show banner messages"""

    banner_table = db.cfgdb.get_entry('BANNER_MESSAGE', 'global')

    hdrs = ['state', 'login', 'motd', 'logout']
    data = []

    for key in hdrs:
        data.append(banner_table.get(key, '').replace('\\n', '\n'))

    messages = [data]
    click.echo(tabulate(messages, headers=hdrs, tablefmt='simple', missingval=''))


#
# 'switch-fast-linkup' command group ("show switch-fast-linkup ...")
#
@cli.group(cls=clicommon.AliasedGroup, name='switch-fast-linkup', context_settings=CONTEXT_SETTINGS)
@click.pass_context
def switch_fast_linkup_group(ctx):
    """Show fast link-up feature configuration (global)"""
    pass


@switch_fast_linkup_group.command(name='global')
@click.option('--json', 'json_output', is_flag=True, default=False, help='JSON output')
@clicommon.pass_db
def show_fast_linkup_global(db, json_output):
    data = db.cfgdb.get_entry('SWITCH_FAST_LINKUP', 'GLOBAL') or {}
    if json_output:
        click.echo(json.dumps(data, indent=2))
        return
    rows = [[k, v] for k, v in data.items()]
    click.echo(tabulate(rows, headers=['Field', 'Value'], tablefmt='grid'))


# Load plugins and register them
helper = util_base.UtilHelper()
helper.load_and_register_plugins(plugins, cli)

if __name__ == '__main__':
    cli()
