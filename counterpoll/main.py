import click
import os
from sonic_py_common import device_info, multi_asic, logger
import utilities_common.multi_asic as multi_asic_util
from utilities_common.llr import is_llr_capable
from tabulate import tabulate
from flow_counter_util.route import exit_if_route_flow_counter_not_support
from utilities_common.redis_transport import cli_uses_unix_socket
from swsscommon.swsscommon import ConfigDBConnector, SonicDBConfig
from swsscommon.swsscommon import CFG_FLEX_COUNTER_TABLE_NAME as CFG_FLEX_COUNTER_TABLE

log = logger.Logger("counterpoll")

BUFFER_POOL_WATERMARK = "BUFFER_POOL_WATERMARK"
PORT_BUFFER_DROP = "PORT_BUFFER_DROP"
PORT_PHY_ATTR = "PORT_PHY_ATTR"
GBPORT = "GBPORT"
PG_DROP = "PG_DROP"
ACL = "ACL"
ENI = "ENI"
HA_SET = "HA_SET"
DISABLE = "disable"
ENABLE = "enable"
DEFLT_60_SEC= "default (60000)"
DEFLT_10_SEC= "default (10000)"
DEFLT_1_SEC = "default (1000)"
DEFAULT_NAMESPACE = ''


def is_dpu(db):
    """ Check if the device is DPU """
    platform_info = device_info.get_platform_info(db)
    if platform_info.get('switch_type') == 'dpu':
        return True
    else:
        return False


def connect_to_db(namespace):
    if not namespace:
        namespace = DEFAULT_NAMESPACE
    else:
        if not SonicDBConfig.isGlobalInit():
            SonicDBConfig.initializeGlobalConfig()
    configdb = ConfigDBConnector(use_unix_socket_path=True, namespace=str(namespace), authenticate=True)
    configdb.connect()
    return configdb


def get_valid_namespace_choices():
    current_ns = multi_asic.get_current_namespace()
    if current_ns:
        return [current_ns]

    return multi_asic.get_namespace_list() + [DEFAULT_NAMESPACE]


@click.group()
def cli():
    """ SONiC Static Counter Poll configurations """


# Queue counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def queue(ctx, namespace):
    """ Queue counter commands """
    ctx.obj = connect_to_db(namespace)


@queue.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def queue_interval(ctx, poll_interval):
    """ Set queue counter query interval """
    queue_info = {}
    if poll_interval is not None:
        queue_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "QUEUE", queue_info)


@queue.command(name='enable')
@click.pass_context
def queue_enable(ctx):
    """ Enable queue counter query """
    queue_info = {}
    queue_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "QUEUE", queue_info)


@queue.command(name='disable')
@click.pass_context
def queue_disable(ctx):
    """ Disable queue counter query """
    queue_info = {}
    queue_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "QUEUE", queue_info)


# Port counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def port(ctx, namespace):
    """ Port counter commands """
    ctx.obj = connect_to_db(namespace)


@port.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def port_interval(ctx, poll_interval):
    """ Set port counter query interval """
    port_info = {}
    if poll_interval is not None:
        port_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "PORT", port_info)


@port.command(name='enable')
@click.pass_context
def port_enable(ctx):
    """ Enable port counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "PORT", port_info)


@port.command(name='disable')
@click.pass_context
def port_disable(ctx):
    """ Disable port counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "PORT", port_info)


# Gearbox port counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def gbport(ctx, namespace):
    """ Gearbox port counter commands """
    ctx.obj = connect_to_db(namespace)


@gbport.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 300000))
@click.pass_context
def gbport_interval(ctx, poll_interval):
    """ Set gearbox port counter query interval """
    port_info = {}
    if poll_interval is not None:
        port_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", GBPORT, port_info)


@gbport.command(name='enable')
@click.pass_context
def gbport_enable(ctx):
    """ Enable gearbox port counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = ENABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", GBPORT, port_info)


@gbport.command(name='disable')
@click.pass_context
def gbport_disable(ctx):
    """ Disable gearbox port counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = DISABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", GBPORT, port_info)


# Port buffer drop counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def port_buffer_drop(ctx, namespace):
    """ Port buffer drop  counter commands """
    ctx.obj = connect_to_db(namespace)


@port_buffer_drop.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(30000, 300000))
@click.pass_context
def port_buffer_drop_interval(ctx, poll_interval):
    """ Set port_buffer_drop counter query interval
    This counter group causes high CPU usage when polled,
    hence the allowed interval is between 30s and 300s.
    This is a short term solution and
    should be changed once the performance is enhanced """
    port_info = {}
    if poll_interval:
        port_info['POLL_INTERVAL'] = poll_interval
    if os.geteuid() != 0 and os.environ.get("UTILITIES_UNIT_TESTING", "0") == "1":
        ctx.obj = connect_to_db(DEFAULT_NAMESPACE)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PORT_BUFFER_DROP, port_info)


@port_buffer_drop.command(name='enable')
@click.pass_context
def port_buffer_drop_enable(ctx):
    """ Enable port counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = ENABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PORT_BUFFER_DROP, port_info)


@port_buffer_drop.command(name='disable')
@click.pass_context
def port_buffer_drop_disable(ctx):
    """ Disable port counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = DISABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PORT_BUFFER_DROP, port_info)


# PHY counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def phy(ctx, namespace):
    """ PHY counter commands """
    ctx.obj = connect_to_db(namespace)


@phy.command()
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def interval(ctx, poll_interval):  # noqa: F811
    """ Set PHY counter query interval """
    port_info = {}
    port_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PORT_PHY_ATTR, port_info)


@phy.command()
@click.pass_context
def enable(ctx):  # noqa: F811
    """ Enable PHY counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = ENABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PORT_PHY_ATTR, port_info)


@phy.command()
@click.pass_context
def disable(ctx):  # noqa: F811
    """ Disable PHY counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = DISABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PORT_PHY_ATTR, port_info)


# Ingress PG drop packet stat
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def pg_drop(ctx, namespace):
    """  Ingress PG drop counter commands """
    ctx.obj = connect_to_db(namespace)


@pg_drop.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def pg_drop_interval(ctx, poll_interval):
    """
    Set pg_drop packets counter query interval
    interval is between 1s and 30s.
    """
    port_info = {}
    port_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PG_DROP, port_info)


@pg_drop.command(name='enable')
@click.pass_context
def pg_drop_enable(ctx):
    """ Enable pg_drop counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = ENABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PG_DROP, port_info)


@pg_drop.command(name='disable')
@click.pass_context
def pg_drop_disable(ctx):
    """ Disable pg_drop counter query """
    port_info = {}
    port_info['FLEX_COUNTER_STATUS'] = DISABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", PG_DROP, port_info)


# RIF counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def rif(ctx, namespace):
    """ RIF counter commands """
    ctx.obj = connect_to_db(namespace)


@rif.command(name='interval')
@click.argument('poll_interval')
@click.pass_context
def rif_interval(ctx, poll_interval):
    """ Set rif counter query interval """
    rif_info = {}
    if poll_interval is not None:
        rif_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "RIF", rif_info)


@rif.command(name='enable')
@click.pass_context
def rif_enable(ctx):
    """ Enable rif counter query """
    rif_info = {}
    rif_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "RIF", rif_info)


@rif.command(name='disable')
@click.pass_context
def rif_disable(ctx):
    """ Disable rif counter query """
    rif_info = {}
    rif_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "RIF", rif_info)


# Watermark counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def watermark(ctx, namespace):
    """ Watermark counter commands """
    ctx.obj = connect_to_db(namespace)


@watermark.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 60000))
@click.pass_context
def watermark_interval(ctx, poll_interval):
    """ Set watermark counter query interval for both queue and PG watermarks """
    queue_wm_info = {}
    pg_wm_info = {}
    buffer_pool_wm_info = {}
    if poll_interval is not None:
        queue_wm_info['POLL_INTERVAL'] = poll_interval
        pg_wm_info['POLL_INTERVAL'] = poll_interval
        buffer_pool_wm_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "QUEUE_WATERMARK", queue_wm_info)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "PG_WATERMARK", pg_wm_info)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", BUFFER_POOL_WATERMARK, buffer_pool_wm_info)


@watermark.command(name='enable')
@click.pass_context
def watermark_enable(ctx):
    """ Enable watermark counter query """
    fc_info = {}
    fc_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "QUEUE_WATERMARK", fc_info)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "PG_WATERMARK", fc_info)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", BUFFER_POOL_WATERMARK, fc_info)


@watermark.command(name='disable')
@click.pass_context
def watermark_disable(ctx):
    """ Disable watermark counter query """
    fc_info = {}
    fc_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "QUEUE_WATERMARK", fc_info)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "PG_WATERMARK", fc_info)
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", BUFFER_POOL_WATERMARK, fc_info)


# ACL counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def acl(ctx, namespace):
    """  ACL counter commands """
    ctx.obj = connect_to_db(namespace)


@acl.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def acl_interval(ctx, poll_interval):
    """
    Set ACL counters query interval
    interval is between 1s and 30s.
    """
    fc_group_cfg = {}
    fc_group_cfg['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", ACL, fc_group_cfg)


@acl.command(name='enable')
@click.pass_context
def acl_enable(ctx):
    """ Enable ACL counter query """
    fc_group_cfg = {}
    fc_group_cfg['FLEX_COUNTER_STATUS'] = ENABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", ACL, fc_group_cfg)


@acl.command(name='disable')
@click.pass_context
def acl_disable(ctx):
    """ Disable ACL counter query """
    fc_group_cfg = {}
    fc_group_cfg['FLEX_COUNTER_STATUS'] = DISABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", ACL, fc_group_cfg)


# Tunnel counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def tunnel(ctx, namespace):
    """ Tunnel counter commands """
    ctx.obj = connect_to_db(namespace)


@tunnel.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def tunnel_interval(ctx, poll_interval):
    """ Set tunnel counter query interval """
    tunnel_info = {}
    tunnel_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "TUNNEL", tunnel_info)


@tunnel.command(name='enable')
@click.pass_context
def tunnel_enable(ctx):
    """ Enable tunnel counter query """
    tunnel_info = {}
    tunnel_info['FLEX_COUNTER_STATUS'] = ENABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "TUNNEL", tunnel_info)


@tunnel.command(name='disable')
@click.pass_context
def tunnel_disable(ctx):
    """ Disable tunnel counter query """
    tunnel_info = {}
    tunnel_info['FLEX_COUNTER_STATUS'] = DISABLE
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "TUNNEL", tunnel_info)


# Trap flow counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def flowcnt_trap(ctx, namespace):
    """ Trap flow counter commands """
    ctx.obj = connect_to_db(namespace)


@flowcnt_trap.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def flowcnt_trap_interval(ctx, poll_interval):
    """ Set trap flow counter query interval """
    fc_info = {}
    fc_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "FLOW_CNT_TRAP", fc_info)


@flowcnt_trap.command(name='enable')
@click.pass_context
def flowcnt_trap_enable(ctx):
    """ Enable trap flow counter query """
    fc_info = {}
    fc_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "FLOW_CNT_TRAP", fc_info)


@flowcnt_trap.command(name='disable')
@click.pass_context
def flowcnt_trap_disable(ctx):
    """ Disable trap flow counter query """
    fc_info = {}
    fc_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "FLOW_CNT_TRAP", fc_info)


# Route flow counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def flowcnt_route(ctx, namespace):
    """ Route flow counter commands """
    ctx.obj = connect_to_db(namespace)
    exit_if_route_flow_counter_not_support(namespace)


@flowcnt_route.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def flowcnt_route_interval(ctx, poll_interval):
    """ Set route flow counter query interval """
    fc_info = {}
    fc_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "FLOW_CNT_ROUTE", fc_info)


@flowcnt_route.command(name='enable')
@click.pass_context
def flowcnt_route_enable(ctx):
    """ Enable route flow counter query """
    fc_info = {}
    fc_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "FLOW_CNT_ROUTE", fc_info)


@flowcnt_route.command(name='disable')
@click.pass_context
def flowcnt_route_disable(ctx):
    """ Disable route flow counter query """
    fc_info = {}
    fc_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "FLOW_CNT_ROUTE", fc_info)


# ENI counter commands
@click.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def eni(ctx, namespace):
    """ ENI counter commands """
    ctx.obj = connect_to_db(namespace)


@eni.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def eni_interval(ctx, poll_interval):
    """ Set eni counter query interval """
    eni_info = {}
    eni_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", ENI, eni_info)


@eni.command(name='enable')
@click.pass_context
def eni_enable(ctx):
    """ Enable eni counter query """
    eni_info = {}
    eni_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", ENI, eni_info)


@eni.command(name='disable')
@click.pass_context
def eni_disable(ctx):
    """ Disable eni counter query """
    eni_info = {}
    eni_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", ENI, eni_info)


# HA set counter commands
@click.group()
@click.pass_context
def ha_set(ctx):
    """ HA set counter commands """
    ctx.obj = ConfigDBConnector(use_unix_socket_path=True, authenticate=True)
    ctx.obj.connect()


@ha_set.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def ha_set_interval(ctx, poll_interval):
    """ Set HA set counter query interval """
    ha_set_info = {}
    ha_set_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", HA_SET, ha_set_info)


@ha_set.command(name='enable')
@click.pass_context
def ha_set_enable(ctx):
    """ Enable HA set counter query """
    ha_set_info = {}
    ha_set_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", HA_SET, ha_set_info)


@ha_set.command(name='disable')
@click.pass_context
def ha_set_disable(ctx):
    """ Disable HA set counter query """
    ha_set_info = {}
    ha_set_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", HA_SET, ha_set_info)


# WRED queue counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def wredqueue(ctx, namespace):
    """ WRED queue counter commands """
    ctx.obj = connect_to_db(namespace)


@wredqueue.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def wredqueue_interval(ctx, poll_interval):
    """ Set wred queue counter query interval """
    wred_queue_info = {}
    wred_queue_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "WRED_ECN_QUEUE", wred_queue_info)


@wredqueue.command(name='enable')
@click.pass_context
def wredqueue_enable(ctx):
    """ Enable wred queue counter query """
    wred_queue_info = {}
    wred_queue_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "WRED_ECN_QUEUE", wred_queue_info)


@wredqueue.command(name='disable')
@click.pass_context
def wredqueue_disable(ctx):
    """ Disable wred queue counter query """
    wred_queue_info = {}
    wred_queue_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "WRED_ECN_QUEUE", wred_queue_info)


# WRED port counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def wredport(ctx, namespace):
    """ WRED port counter commands """
    ctx.obj = connect_to_db(namespace)


@wredport.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def wredport_interval(ctx, poll_interval):
    """ Set wred port counter query interval """
    wred_port_info = {}
    wred_port_info['POLL_INTERVAL'] = poll_interval
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "WRED_ECN_PORT", wred_port_info)


@wredport.command(name='enable')
@click.pass_context
def wredport_enable(ctx):
    """ Enable wred port counter query """
    wred_port_info = {}
    wred_port_info['FLEX_COUNTER_STATUS'] = 'enable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "WRED_ECN_PORT", wred_port_info)


@wredport.command(name='disable')
@click.pass_context
def wredport_disable(ctx):
    """ Disable wred port counter query """
    wred_port_info = {}
    wred_port_info['FLEX_COUNTER_STATUS'] = 'disable'
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "WRED_ECN_PORT", wred_port_info)


# SRv6 counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def srv6(ctx, namespace):
    """ SRv6 counter commands """
    ctx.obj = connect_to_db(namespace)


@srv6.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def srv6_interval(ctx, poll_interval):
    """ Set SRv6 counter query interval """
    srv6_info = {'POLL_INTERVAL': poll_interval}
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "SRV6", srv6_info)


@srv6.command(name='enable')
@click.pass_context
def srv6_enable(ctx):
    """ Enable SRv6 counter query """
    srv6_info = {'FLEX_COUNTER_STATUS': ENABLE}
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "SRV6", srv6_info)


@srv6.command(name='disable')
@click.pass_context
def srv6_disable(ctx):
    """ Disable SRv6 counter query """
    srv6_info = {'FLEX_COUNTER_STATUS': DISABLE}
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "SRV6", srv6_info)


# ICMP echo session counter commands. Drives the ICMP_SESSION row of
# FLEX_COUNTER_TABLE which orchagent's flexcounterorch watches to toggle
# ICMP echo session stat collection (selective or native back-end,
# chosen per platform).
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def icmp(ctx, namespace):
    """ ICMP echo session counter commands """
    ctx.obj = connect_to_db(namespace)


@icmp.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(1000, 30000))
@click.pass_context
def icmp_interval(ctx, poll_interval):
    """ Set ICMP echo session counter query interval """
    icmp_info = {'POLL_INTERVAL': poll_interval}
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "ICMP_SESSION", icmp_info)


@icmp.command(name='enable')
@click.pass_context
def icmp_enable(ctx):
    """ Enable ICMP echo session counter query """
    icmp_info = {'FLEX_COUNTER_STATUS': ENABLE}
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "ICMP_SESSION", icmp_info)


@icmp.command(name='disable')
@click.pass_context
def icmp_disable(ctx):
    """ Disable ICMP echo session counter query """
    icmp_info = {'FLEX_COUNTER_STATUS': DISABLE}
    ctx.obj.mod_entry("FLEX_COUNTER_TABLE", "ICMP_SESSION", icmp_info)


# Switch counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
@click.pass_context
def switch(ctx, namespace):
    """ Switch counter commands """
    ctx.obj = connect_to_db(namespace)
    pass


@switch.command(name='interval')
@click.argument("poll_interval", type=click.IntRange(1000, 60000))
@click.pass_context
def switch_interval(ctx, poll_interval):
    """ Set switch counter query interval """
    table = CFG_FLEX_COUNTER_TABLE
    key = "SWITCH"

    data = {
        "POLL_INTERVAL": poll_interval
    }

    ctx.obj.mod_entry(table, key, data)


@switch.command(name='enable')
@click.pass_context
def switch_enable(ctx):
    """ Enable switch counter query """
    table = CFG_FLEX_COUNTER_TABLE
    key = "SWITCH"

    data = {
        "FLEX_COUNTER_STATUS": ENABLE
    }

    ctx.obj.mod_entry(table, key, data)


@switch.command(name='disable')
@click.pass_context
def switch_disable(ctx):
    """ Disable switch counter query """
    table = CFG_FLEX_COUNTER_TABLE
    key = "SWITCH"

    data = {
        "FLEX_COUNTER_STATUS": DISABLE
    }

    ctx.obj.mod_entry(table, key, data)


# LLR counter commands
@cli.group()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=multi_asic_util.LazyChoice(get_valid_namespace_choices),
              default=multi_asic.get_current_namespace())
@click.pass_context
def llr(ctx, namespace):
    """ LLR port counter commands """
    if not is_llr_capable(namespace):
        click.echo("Error: LLR is not supported on this platform.")
        raise SystemExit(1)
    ctx.obj = connect_to_db(namespace)


@llr.command(name='interval')
@click.argument('poll_interval', type=click.IntRange(100, 30000))
@click.pass_context
def llr_interval(ctx, poll_interval):
    """ Set LLR port counter query interval """
    ctx.obj.mod_entry(CFG_FLEX_COUNTER_TABLE, "LLR", {"POLL_INTERVAL": poll_interval})


@llr.command(name='enable')
@click.pass_context
def llr_enable(ctx):
    """ Enable LLR port counter query """
    ctx.obj.mod_entry(CFG_FLEX_COUNTER_TABLE, "LLR", {"FLEX_COUNTER_STATUS": ENABLE})


@llr.command(name='disable')
@click.pass_context
def llr_disable(ctx):
    """ Disable LLR port counter query """
    ctx.obj.mod_entry(CFG_FLEX_COUNTER_TABLE, "LLR", {"FLEX_COUNTER_STATUS": DISABLE})


@cli.command()
@click.option('-n', '--namespace', help='Namespace name',
              required=False,
              type=click.Choice(get_valid_namespace_choices()),
              default=multi_asic.get_current_namespace())
def show(namespace):
    """ Show the counter configuration """
    configdb = connect_to_db(namespace)
    queue_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'QUEUE')
    port_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'PORT')
    port_drop_info = configdb.get_entry('FLEX_COUNTER_TABLE', PORT_BUFFER_DROP)
    gbport_info = configdb.get_entry('FLEX_COUNTER_TABLE', GBPORT)
    port_phy_attr_info = configdb.get_entry('FLEX_COUNTER_TABLE', PORT_PHY_ATTR)
    rif_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'RIF')
    queue_wm_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'QUEUE_WATERMARK')
    pg_wm_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'PG_WATERMARK')
    pg_drop_info = configdb.get_entry('FLEX_COUNTER_TABLE', PG_DROP)
    buffer_pool_wm_info = configdb.get_entry('FLEX_COUNTER_TABLE', BUFFER_POOL_WATERMARK)
    acl_info = configdb.get_entry('FLEX_COUNTER_TABLE', ACL)
    tunnel_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'TUNNEL')
    trap_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'FLOW_CNT_TRAP')
    route_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'FLOW_CNT_ROUTE')
    copp_stats_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'COPP_STATS')
    eni_info = configdb.get_entry('FLEX_COUNTER_TABLE', ENI)
    ha_set_info = configdb.get_entry('FLEX_COUNTER_TABLE', HA_SET)
    wred_queue_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'WRED_ECN_QUEUE')
    wred_port_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'WRED_ECN_PORT')
    srv6_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'SRV6')
    icmp_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'ICMP_SESSION')
    switch_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'SWITCH')
    llr_info = configdb.get_entry('FLEX_COUNTER_TABLE', 'LLR')

    header = ("Type", "Interval (in ms)", "Status")
    data = []
    if queue_info:
        data.append(["QUEUE_STAT", queue_info.get("POLL_INTERVAL", DEFLT_10_SEC), queue_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if port_info:
        data.append(["PORT_STAT", port_info.get("POLL_INTERVAL", DEFLT_1_SEC), port_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if gbport_info:
        data.append(["GB_PORT_STAT", gbport_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                     gbport_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if port_drop_info:
        data.append([PORT_BUFFER_DROP, port_drop_info.get("POLL_INTERVAL", DEFLT_60_SEC), port_drop_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if port_phy_attr_info:
        data.append(["PHY", port_phy_attr_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                     port_phy_attr_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if rif_info:
        data.append(["RIF_STAT", rif_info.get("POLL_INTERVAL", DEFLT_1_SEC), rif_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if queue_wm_info:
        data.append(["QUEUE_WATERMARK_STAT", queue_wm_info.get("POLL_INTERVAL", DEFLT_60_SEC), queue_wm_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if pg_wm_info:
        data.append(["PG_WATERMARK_STAT", pg_wm_info.get("POLL_INTERVAL", DEFLT_60_SEC), pg_wm_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if pg_drop_info:
        data.append(['PG_DROP_STAT', pg_drop_info.get("POLL_INTERVAL", DEFLT_10_SEC), pg_drop_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if buffer_pool_wm_info:
        data.append(["BUFFER_POOL_WATERMARK_STAT", buffer_pool_wm_info.get("POLL_INTERVAL", DEFLT_60_SEC), buffer_pool_wm_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if acl_info:
        data.append([ACL, acl_info.get("POLL_INTERVAL", DEFLT_10_SEC), acl_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if tunnel_info:
        data.append(["TUNNEL_STAT", tunnel_info.get("POLL_INTERVAL", DEFLT_10_SEC), tunnel_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if trap_info:
        data.append(["FLOW_CNT_TRAP_STAT", trap_info.get("POLL_INTERVAL", DEFLT_10_SEC), trap_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if route_info:
        data.append(["FLOW_CNT_ROUTE_STAT", route_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                     route_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if copp_stats_info:
        data.append(["COPP_STAT", copp_stats_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                     copp_stats_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if wred_queue_info:
        data.append(["WRED_ECN_QUEUE_STAT", wred_queue_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                    wred_queue_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if wred_port_info:
        data.append(["WRED_ECN_PORT_STAT", wred_port_info.get("POLL_INTERVAL", DEFLT_1_SEC),
                    wred_port_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if srv6_info:
        data.append(["SRV6_STAT", srv6_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                    srv6_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if icmp_info:
        data.append(["ICMP_SESSION_STAT", icmp_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                    icmp_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if switch_info:
        data.append([
            "SWITCH_STAT",
            switch_info.get("POLL_INTERVAL", DEFLT_60_SEC),
            switch_info.get("FLEX_COUNTER_STATUS", DISABLE)
        ])
    if llr_info:
        data.append(["LLR_STAT",
                     llr_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                     llr_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    dpu = is_dpu(configdb)
    if dpu and eni_info:
        data.append(["ENI_STAT", eni_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                    eni_info.get("FLEX_COUNTER_STATUS", DISABLE)])
    if dpu and ha_set_info:
        data.append(["HA_SET_STAT", ha_set_info.get("POLL_INTERVAL", DEFLT_10_SEC),
                    ha_set_info.get("FLEX_COUNTER_STATUS", DISABLE)])

    click.echo(tabulate(data, headers=header, tablefmt="simple", missingval=""))

"""
The list of dynamic commands that are added on a specific condition.
Format:
    (click group/command, callback function)
"""
dynamic_commands = [
    (eni, is_dpu),
    (ha_set, is_dpu)
]


def register_dynamic_commands(cmds):
    """
    Dynamically register commands based on condition callback.
    """
    try:
        db = ConfigDBConnector(use_unix_socket_path=cli_uses_unix_socket())
        db.connect()
    except RuntimeError as e:
        # Runs at import time. swsscommon raises RuntimeError when CONFIG_DB is
        # unreachable (e.g. build-time completion generation in a redis-less
        # container). Skip DPU-only dynamic commands rather than fail the import,
        # else the completion file is never generated.
        log.log_warning(
            "CONFIG_DB not available at import, skipping DPU dynamic commands "
            "(eni/ha_set): {}".format(e))
        return
    for cmd, cb in cmds:
        if cb(db):
            cli.add_command(cmd)


register_dynamic_commands(dynamic_commands)
