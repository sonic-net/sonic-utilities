import click
from sonic_py_common import multi_asic
import utilities_common.cli as clicommon
import utilities_common.multi_asic as multi_asic_util
from natsort import natsorted
from utilities_common.redis_transport import cli_uses_unix_socket
from swsscommon.swsscommon import SonicV2Connector, ConfigDBConnector
from tabulate import tabulate

#
# 'vxlan' command ("show vxlan")
#
@click.group(cls=clicommon.AliasedGroup)
@multi_asic_util.multi_asic_click_option_namespace
def vxlan(namespace):
    """Show vxlan related information"""
    pass

@vxlan.command()
@click.argument('vxlan_name', required=True)
def name(vxlan_name):
    """Show vxlan name <vxlan_name> information"""
    namespace = multi_asic_util.get_namespace_from_ctx()
    header = ['vxlan tunnel name', 'source ip', 'destination ip', 'tunnel map name', 'tunnel map mapping(vni -> vlan)']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        table = []
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        # Fetching data from config_db for VXLAN TUNNEL
        vxlan_data = config_db.get_entry('VXLAN_TUNNEL', vxlan_name)

        if vxlan_data:
            r = []
            r.append(vxlan_name)
            r.append(vxlan_data.get('src_ip'))
            r.append(vxlan_data.get('dst_ip'))
            vxlan_map_keys = config_db.keys(
                config_db.CONFIG_DB,
                'VXLAN_TUNNEL_MAP{}{}{}*'.format(
                    config_db.KEY_SEPARATOR, vxlan_name, config_db.KEY_SEPARATOR))
            if vxlan_map_keys:
                for key in natsorted(vxlan_map_keys):
                    vxlan_map_mapping = config_db.get_all(config_db.CONFIG_DB, key)
                    r.append(key.split(config_db.KEY_SEPARATOR, 2)[2])
                    r.append("{} -> {}".format(vxlan_map_mapping.get('vni'), vxlan_map_mapping.get('vlan')))
                    table.append(r)
                    r = []
                    r.append(' ')
                    r.append(' ')
                    r.append(' ')
            else:
                table.append(r)

        click.echo(tabulate(table, header))

@vxlan.command()
def tunnel():
    """Show vxlan tunnel information"""
    namespace = multi_asic_util.get_namespace_from_ctx()
    header = ['vxlan tunnel name', 'source ip', 'destination ip', 'tunnel map name', 'tunnel map mapping(vni -> vlan)']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        table = []
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        # Fetching data from config_db for VXLAN TUNNEL
        vxlan_data = config_db.get_table('VXLAN_TUNNEL')
        vxlan_keys = natsorted(list(vxlan_data.keys()))

        for k in vxlan_keys:
            r = []
            r.append(k)
            r.append(vxlan_data[k].get('src_ip'))
            r.append(vxlan_data[k].get('dst_ip'))
            vxlan_map_keys = config_db.keys(
                config_db.CONFIG_DB,
                'VXLAN_TUNNEL_MAP{}{}{}*'.format(
                    config_db.KEY_SEPARATOR, k, config_db.KEY_SEPARATOR))
            if vxlan_map_keys:
                for key in natsorted(vxlan_map_keys):
                    vxlan_map_mapping = config_db.get_all(config_db.CONFIG_DB, key)
                    r.append(key.split(config_db.KEY_SEPARATOR, 2)[2])
                    r.append("{} -> {}".format(vxlan_map_mapping.get('vni'), vxlan_map_mapping.get('vlan')))
                    table.append(r)
                    r = []
                    r.append(' ')
                    r.append(' ')
                    r.append(' ')
            else:
                table.append(r)

        click.echo(tabulate(table, header))

@vxlan.command()
def interface():
    """Show VXLAN VTEP Information"""
    namespace = multi_asic_util.get_namespace_from_ctx()

    click.secho('VTEP Information:\n', bold=True, underline=True)

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        # Fetching VTEP keys from config DB
        vxlan_table = config_db.get_table('VXLAN_TUNNEL')
        vxlan_keys = vxlan_table.keys()
        vtep_sip = '0.0.0.0'
        if vxlan_keys is not None:
            for key in natsorted(vxlan_keys):
                key1 = key.split('|', 1)
                vtepname = key1.pop()
                if 'src_ip' in vxlan_table[key]:
                    vtep_sip = vxlan_table[key]['src_ip']
                if vtep_sip != '0.0.0.0':
                    output = '\tVTEP Name : ' + vtepname + ', SIP  : ' + vxlan_table[key]['src_ip']
                else:
                    output = '\tVTEP Name : ' + vtepname

                click.echo(output)

        if vtep_sip != '0.0.0.0':
            vxlan_table = config_db.get_table('VXLAN_EVPN_NVO')
            vxlan_keys = vxlan_table.keys()
            if vxlan_keys is not None:
                for key in natsorted(vxlan_keys):
                    key1 = key.split('|', 1)
                    vtepname = key1.pop()
                    output = '\tNVO Name  : ' + vtepname + ',  VTEP : ' + vxlan_table[key]['source_vtep']
                    click.echo(output)

            vxlan_keys = config_db.keys('CONFIG_DB', "LOOPBACK_INTERFACE|*")
            loopback = 'Not Configured'
            if vxlan_keys is not None:
                for key in natsorted(vxlan_keys):
                    key1 = key.split('|', 2)
                    if len(key1) == 3 and key1[2] == vtep_sip + '/32':
                        loopback = key1[1]
                        break
                output = '\tSource interface  : ' + loopback
                if vtep_sip != '0.0.0.0':
                    click.echo(output)


@vxlan.command()
@click.argument('count', required=False)
def vlanvnimap(count):
    """Show VLAN VNI Mapping Information"""
    namespace = multi_asic_util.get_namespace_from_ctx()

    header = ['VLAN', 'VNI']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        body = []
        total_count = 0
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        if count is not None:
            vxlan_keys = config_db.keys('CONFIG_DB', "VXLAN_TUNNEL_MAP|*")

            if not vxlan_keys:
                total_count = 0
            else:
                total_count = len(vxlan_keys)
        else:
            vxlan_table = config_db.get_table('VXLAN_TUNNEL_MAP')
            vxlan_keys = vxlan_table.keys()
            if vxlan_keys is not None:
                for key in natsorted(vxlan_keys):
                    body.append([vxlan_table[key]['vlan'], vxlan_table[key]['vni']])
                    total_count += 1

        if count is not None:
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)
        else:
            click.echo(tabulate(body, header, tablefmt="grid"))
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)

@vxlan.command()
def vrfvnimap():
    """Show VRF VNI Mapping Information"""
    namespace = multi_asic_util.get_namespace_from_ctx()

    header = ['VRF', 'VNI']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        body = []
        num = 0
        config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        config_db.connect()

        vrf_table = config_db.get_table('VRF')
        vrf_keys = vrf_table.keys()
        if vrf_keys is not None:
            for key in natsorted(vrf_keys):
                if ('vni' in vrf_table[key] and
                        str(vrf_table[key]['vni']) != '0'):
                    body.append([key, vrf_table[key]['vni']])
                    num += 1

        click.echo(tabulate(body, header, tablefmt="grid"))
        output = 'Total count : '
        output += ('%s\n' % (str(num)))
        click.echo(output)


@vxlan.command()
@click.argument('count', required=False)
def remotevtep(count):
    """Show All Remote VTEP Information"""
    namespace = multi_asic_util.get_namespace_from_ctx()

    if (count is not None) and (count != 'count'):
        click.echo("Unacceptable argument {}".format(count))
        return

    header = ['SIP', 'DIP', 'Creation Source', 'OperStatus']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        body = []
        total_count = 0
        db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        db.connect(db.STATE_DB)

        vxlan_keys = db.keys(db.STATE_DB, 'VXLAN_TUNNEL_TABLE|*')

        if vxlan_keys is not None:
            if count is not None:
                total_count = len(vxlan_keys)
            else:
                for key in natsorted(vxlan_keys):
                    vxlan_table = db.get_all(db.STATE_DB, key)
                    if vxlan_table is None:
                        continue
                    body.append([
                        vxlan_table['src_ip'], vxlan_table['dst_ip'],
                        vxlan_table['tnl_src'], 'oper_' + vxlan_table['operstatus']
                    ])
                    total_count += 1

        if count is not None:
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)
        else:
            click.echo(tabulate(body, header, tablefmt="grid"))
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)


@vxlan.command()
@click.argument('remote_vtep_ip', required=True)
@click.argument('count', required=False)
def remotevni(remote_vtep_ip, count):
    """Show Vlans extended to the remote VTEP"""
    namespace = multi_asic_util.get_namespace_from_ctx()

    if (remote_vtep_ip != 'all') and (clicommon.is_ipaddress(remote_vtep_ip) is False):
        click.echo("Remote VTEP IP {} invalid format".format(remote_vtep_ip))
        return

    header = ['VLAN', 'RemoteVTEP', 'VNI']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        body = []
        total_count = 0
        db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        db.connect(db.APPL_DB)

        if remote_vtep_ip == 'all':
            vxlan_keys = db.keys(db.APPL_DB, 'VXLAN_REMOTE_VNI_TABLE:*')
        else:
            vxlan_keys = db.keys(db.APPL_DB, 'VXLAN_REMOTE_VNI_TABLE:*' + remote_vtep_ip + '*')

        if count is not None:
            if not vxlan_keys:
                total_count = 0
            else:
                total_count = len(vxlan_keys)
        else:
            if vxlan_keys is not None:
                for key in natsorted(vxlan_keys):
                    key1 = key.split(':')
                    rmtip = key1.pop()
                    vxlan_table = db.get_all(db.APPL_DB, key)
                    if vxlan_table is None:
                        continue
                    body.append([key1.pop(), rmtip, vxlan_table['vni']])
                    total_count += 1

        if count is not None:
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)
        else:
            click.echo(tabulate(body, header, tablefmt="grid"))
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)


@vxlan.command()
@click.argument('remote_vtep_ip', required=True)
@click.argument('count', required=False)
def remotemac(remote_vtep_ip, count):
    """Show MACs pointing to the remote VTEP"""
    namespace = multi_asic_util.get_namespace_from_ctx()

    if (remote_vtep_ip != 'all') and (clicommon.is_ipaddress(remote_vtep_ip) is False):
        click.echo("Remote VTEP IP {} invalid format".format(remote_vtep_ip))
        return

    header = ['VLAN', 'MAC', 'RemoteVTEP', 'VNI', 'Type']

    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)
    for ns in ns_list:
        if multi_asic.is_multi_asic() and len(ns_list) > 1:
            click.echo("\nNamespace: {}".format(ns))

        body = []
        total_count = 0
        db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
        db.connect(db.APPL_DB)

        vxlan_keys = db.keys(db.APPL_DB, 'VXLAN_FDB_TABLE:*')

        if vxlan_keys is not None:
            for key in natsorted(vxlan_keys):
                key1 = key.split(':', 2)
                mac = key1.pop()
                vlan = key1.pop()
                vxlan_table = db.get_all(db.APPL_DB, key)
                if vxlan_table is None:
                    continue
                rmtip = vxlan_table.get('remote_vtep')
                if remote_vtep_ip != 'all' and rmtip != remote_vtep_ip or rmtip is None:
                    continue
                if count is None:
                    body.append([vlan, mac, rmtip, vxlan_table['vni'], vxlan_table['type']])
                total_count += 1

        if count is not None and remote_vtep_ip == 'all':
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)
        else:
            if count is None:
                click.echo(tabulate(body, header, tablefmt="grid"))
            output = 'Total count : '
            output += ('%s\n' % (str(total_count)))
            click.echo(output)

@vxlan.command()
@click.argument('tunnel', required=False)
@click.option('-p', '--period')
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def counters(tunnel, period, verbose):
    """Show VxLAN counters"""
    namespace = multi_asic_util.get_namespace_from_ctx()
    ns_list = multi_asic_util.multi_asic_get_ns_list(namespace)

    # When a tunnel name is provided without a namespace, only run tunnelstat
    # in namespaces where the tunnel is configured or has counters. EVPN P2P
    # tunnels (EVPN_<remote_ip>) are created by vxlanorch and are in
    # COUNTERS_TUNNEL_NAME_MAP but not in CONFIG_DB.
    if namespace is None and tunnel is not None:
        filtered = []
        for ns in ns_list:
            config_db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
            config_db.connect()
            if config_db.get_entry('VXLAN_TUNNEL', tunnel):
                filtered.append(ns)
                continue
            counters_db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), namespace=ns)
            counters_db.connect(counters_db.COUNTERS_DB)
            if counters_db.get(counters_db.COUNTERS_DB, 'COUNTERS_TUNNEL_NAME_MAP', tunnel):
                filtered.append(ns)
        ns_list = filtered

        if not ns_list:
            click.echo("VXLAN tunnel {} not configured".format(tunnel))
            return

    for ns in ns_list:
        if multi_asic.is_multi_asic() and namespace is None:
            click.echo("\nNamespace: {}".format(ns))

        cmd = ['tunnelstat', '-T', 'vxlan']
        if period is not None:
            cmd += ['-p', str(period)]
        if tunnel is not None:
            cmd += ['-i', str(tunnel)]
        if ns:
            cmd = ['sudo', 'ip', 'netns', 'exec', str(ns)] + cmd

        clicommon.run_command(cmd, display_cmd=verbose)
