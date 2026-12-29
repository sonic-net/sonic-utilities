import click
import utilities_common.cli as clicommon
import utilities_common.multi_asic as multi_asic_util
from sonic_py_common import multi_asic
from utilities_common.redis_transport import cli_uses_unix_socket
from swsscommon.swsscommon import SonicV2Connector, ConfigDBConnector
from tabulate import tabulate


@click.group(name='warm_restart', cls=clicommon.AliasedGroup)
def warm_restart():
    """Show warm restart configuration and state"""
    pass


@warm_restart.command()
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.option('-s', '--redis-unix-socket-path', help='unix socket path for redis connection')
def state(namespace, redis_unix_socket_path):
    """Show warm restart state"""

    if redis_unix_socket_path:
        click.secho(
            "Warning: '-s|--redis-unix-socket-path' has no effect and is left for compatibility",
            fg="red", err=True)

    if namespace and namespace not in multi_asic.get_namespace_list():
        raise click.UsageError("Invalid namespace: {}".format(namespace))

    asic_namespaces = multi_asic.get_namespace_list()
    all_namespaces = asic_namespaces
    if multi_asic.is_multi_asic():
        all_namespaces = [multi_asic_util.constants.DEFAULT_NAMESPACE] + asic_namespaces
    if namespace is not None and namespace not in asic_namespaces:
        raise click.UsageError("Invalid namespace: {}".format(namespace))

    namespaces = [namespace] if namespace else all_namespaces

    for namespace in namespaces:
        if len(namespaces) > 1:
            namespace_str = namespace or "global"
            click.echo(f"\nFor namespace {namespace_str}:\n")

        show_warm_restart_state_for_namespace(namespace)


def show_warm_restart_state_for_namespace(namespace):
    db = SonicV2Connector(use_unix_socket_path=cli_uses_unix_socket(), namespace=namespace)
    db.connect(db.STATE_DB, False)   # Make one attempt only

    TABLE_NAME_SEPARATOR = '|'
    prefix = 'WARM_RESTART_TABLE' + TABLE_NAME_SEPARATOR
    _hash = '{}{}'.format(prefix, '*')
    table_keys = db.keys(db.STATE_DB, _hash)

    def remove_prefix(text, prefix):
        if text.startswith(prefix):
            return text[len(prefix):]
        return text

    table = []
    for tk in table_keys:
        entry = db.get_all(db.STATE_DB, tk)
        r = []
        r.append(remove_prefix(tk, prefix))
        if 'restore_count' not in entry:
            r.append("")
        else:
            r.append(entry['restore_count'])

        if 'state' not in entry:
            r.append("")
        else:
            r.append(entry['state'])

        table.append(r)

    header = ['name', 'restore_count', 'state']
    click.echo(tabulate(table, header))


@warm_restart.command()
@click.option('--namespace', '-n', 'namespace', default=None, help='Namespace name')
@click.option('-s', '--redis-unix-socket-path', help='unix socket path for redis connection')
def config(namespace, redis_unix_socket_path):
    """Show warm restart config"""
    kwargs = {}
    if redis_unix_socket_path:
        kwargs['unix_socket_path'] = redis_unix_socket_path

    if namespace is not None and redis_unix_socket_path:
        raise click.UsageError("Cannot specify both namespace and redis unix socket path")

    asic_namespaces = multi_asic.get_namespace_list()
    all_namespaces = asic_namespaces
    if multi_asic.is_multi_asic():
        all_namespaces = [multi_asic_util.constants.DEFAULT_NAMESPACE] + asic_namespaces
    if namespace is not None and namespace not in asic_namespaces:
        raise click.UsageError("Invalid namespace: {}".format(namespace))

    namespaces = [namespace] if namespace else all_namespaces

    for namespace in namespaces:
        if len(namespaces) > 1:
            namespace_str = namespace or "global"
            click.echo(f"\nFor namespace {namespace_str}:\n")

        show_warm_restart_config_for_namespace(namespace, **kwargs)


def show_warm_restart_config_for_namespace(namespace, **kwargs):
    config_db = ConfigDBConnector(
        use_unix_socket_path=bool(kwargs.get('unix_socket_path')) or cli_uses_unix_socket(),
        namespace=namespace,
        **kwargs,
    )
    config_db.connect(wait_for_init=False)
    data = config_db.get_table('WARM_RESTART')
    # Python dictionary keys() Method
    keys = list(data.keys())

    state_db = SonicV2Connector(
        use_unix_socket_path=cli_uses_unix_socket(),
        namespace=namespace,
    )
    state_db.connect(state_db.STATE_DB, False)   # Make one attempt only
    TABLE_NAME_SEPARATOR = '|'
    prefix = 'WARM_RESTART_ENABLE_TABLE' + TABLE_NAME_SEPARATOR
    _hash = '{}{}'.format(prefix, '*')
    # DBInterface keys() method
    enable_table_keys = state_db.keys(state_db.STATE_DB, _hash)

    def tablelize(keys, data, enable_table_keys, prefix):
        table = []

        if enable_table_keys is not None:
            for k in enable_table_keys:
                k = k.replace(prefix, "")
                if k not in keys:
                    keys.append(k)

        for k in keys:
            r = []
            r.append(k)

            enable_k = prefix + k
            if enable_table_keys is None or enable_k not in enable_table_keys:
                r.append("false")
            else:
                r.append(state_db.get(state_db.STATE_DB, enable_k, "enable"))

            # Every branch below must append exactly 4 values, one per column
            # after 'name' and 'enable', or tabulate misaligns the table.
            if k not in data:
                r.append("NULL")
                r.append("NULL")
                r.append("NULL")
                r.append("NULL")
            elif 'neighsyncd_timer' in data[k]:
                r.append("neighsyncd_timer")
                r.append(data[k]['neighsyncd_timer'])
                r.append("NULL")
                r.append("NULL")
            elif 'bgp_timer' in data[k] or 'bgp_eoiu' in data[k] or 'eoiu_hold_timer' in data[k]:
                if 'bgp_timer' in data[k]:
                    r.append("bgp_timer")
                    r.append(data[k]['bgp_timer'])
                else:
                    r.append("NULL")
                    r.append("NULL")
                if 'bgp_eoiu' in data[k]:
                    r.append(data[k]['bgp_eoiu'])
                else:
                    r.append("NULL")
                if 'eoiu_hold_timer' in data[k]:
                    r.append(data[k]['eoiu_hold_timer'])
                else:
                    r.append("NULL")
            elif 'teamsyncd_timer' in data[k]:
                r.append("teamsyncd_timer")
                r.append(data[k]['teamsyncd_timer'])
                r.append("NULL")
                r.append("NULL")
            else:
                r.append("NULL")
                r.append("NULL")
                r.append("NULL")
                r.append("NULL")

            table.append(r)

        return table

    header = ['name', 'enable', 'timer_name', 'timer_duration', 'eoiu_enable', 'eoiu_hold_timer']
    click.echo(tabulate(tablelize(keys, data, enable_table_keys, prefix), header))
    state_db.close(state_db.STATE_DB)
