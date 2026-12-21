import datetime
import importlib
from functools import wraps
import json
import os
import sys

import click
from natsort import natsorted
from sonic_py_common import multi_asic
from sonic_py_common.multi_asic import get_external_ports
from swsscommon.swsscommon import SonicV2Connector
from tabulate import tabulate
from utilities_common import multi_asic as multi_asic_util
from utilities_common import constants
from utilities_common.db import Db
from utilities_common.general import load_db_config
from utilities_common.redis_transport import RedisPolicyGroup, cli_uses_unix_socket
from sonic_py_common import logger
from pfcwd.hw_range import (  # noqa: F401 -- also used as pfcwd.main.<name>
    DETECTION_TIME_RANGE, RESTORATION_TIME_RANGE, HW_TIMERS, parse_hw_recovery_limits,
    configurable_limits, parse_timer, timers_outside_range, hw_range_updates)

SYSLOG_IDENTIFIER = "config"

log = logger.Logger(SYSLOG_IDENTIFIER)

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
        importlib.reload(mock_tables.mock_multi_asic)
        mock_tables.dbconnector.load_namespace_config()

except KeyError:
    pass

# Default configuration
MAX_POLL_INTERVAL_TIME = 1000
DEFAULT_DETECTION_TIME = 200
DEFAULT_RESTORATION_TIME = 200
DEFAULT_POLL_INTERVAL = 200
DEFAULT_PORT_NUM = 32
DEFAULT_ACTION = 'drop'
DEFAULT_PFC_HISTORY_STATUS = "disable"

STATS_DESCRIPTION = [
    ('STORM DETECTED/RESTORED', 'PFC_WD_QUEUE_STATS_DEADLOCK_DETECTED', 'PFC_WD_QUEUE_STATS_DEADLOCK_RESTORED'),
    ('TX OK/DROP',              'PFC_WD_QUEUE_STATS_TX_PACKETS',        'PFC_WD_QUEUE_STATS_TX_DROPPED_PACKETS'),
    ('RX OK/DROP',              'PFC_WD_QUEUE_STATS_RX_PACKETS',        'PFC_WD_QUEUE_STATS_RX_DROPPED_PACKETS'),
    ('TX LAST OK/DROP',         'PFC_WD_QUEUE_STATS_TX_PACKETS_LAST',   'PFC_WD_QUEUE_STATS_TX_DROPPED_PACKETS_LAST'),
    ('RX LAST OK/DROP',         'PFC_WD_QUEUE_STATS_RX_PACKETS_LAST',   'PFC_WD_QUEUE_STATS_RX_DROPPED_PACKETS_LAST'),
]

CONFIG_DESCRIPTION = [
    ('ACTION',           'action',           'drop'),
    ('DETECTION TIME',   'detection_time',   'N/A'),
    ('RESTORATION TIME', 'restoration_time', 'infinite'),
    ('HISTORY',          'pfc_stat_history', 'disable')
]

STATS_HEADER = ('QUEUE', 'STATUS',) + list(zip(*STATS_DESCRIPTION))[0]
CONFIG_HEADER = ('PORT',) + list(zip(*CONFIG_DESCRIPTION))[0]

HISTORY_DISPLAY_LIMIT = 5
HISTORY_HEADER = ('QUEUE', '#', 'DETECTED', 'RESTORED', 'DURATION(ms)', 'TX/TX-DROP', 'RX/RX-DROP')
# orchagent stores storm times as microseconds since the epoch; they are shown
# as ISO-8601 UTC, e.g. 2025-10-21T02:26:40.000000Z
HISTORY_TIMESTAMP_FORMAT = '%Y-%m-%dT%H:%M:%S.%fZ'
EPOCH = datetime.datetime(1970, 1, 1)

CONFIG_DB_PFC_WD_TABLE_NAME = 'PFC_WD'
STATE_DB_PFC_WD_STATE_TABLE = 'PFC_WD_STATE_TABLE'
STATE_DB_PFC_WD_STORM_HISTORY_TABLE = 'PFC_WD_STORM_HISTORY'
STATE_DB_PFC_WD_HW_STATE_TABLE = 'PFC_WD_HW_STATE'
UNAVAILABLE_REASON = 'The GLOBAL SAI capability check prevented PFC watchdog initialization.'
PORT_QOS_MAP =  "PORT_QOS_MAP"


def _pass_writer_db(function):
    @click.pass_context
    @wraps(function)
    def wrapper(ctx, *args, **kwargs):
        db = ctx.find_object(Db)
        if db is None:
            db = Db(authenticate=True, use_tcp=False)
            ctx.obj = db
        return ctx.invoke(function, db, *args, **kwargs)
    return wrapper


def _connect_reader(db_name, namespace):
    db = SonicV2Connector(
        use_unix_socket_path=cli_uses_unix_socket(db_name, namespace),
        namespace=namespace,
    )
    db.connect(db_name)
    return db


def _run_on_reader_asics(function):
    run_with_db = multi_asic_util.run_on_multi_asic(function)

    @wraps(function)
    def wrapper(self, *args, **kwargs):
        if self.multi_asic.db is not None:
            return run_with_db(self, *args, **kwargs)
        for namespace in self.multi_asic.get_ns_list_based_on_options():
            self.multi_asic.current_namespace = namespace
            self.config_db = multi_asic.connect_config_db_for_ns(
                namespace, use_tcp=not cli_uses_unix_socket("CONFIG_DB", namespace),
            )
            self.db = _connect_reader("COUNTERS_DB", namespace)
            self._state_reader = _connect_reader("STATE_DB", namespace)
            function(self, *args, **kwargs)
    return wrapper


def _external_ports(config_db, port_names, namespace):
    if config_db is None:
        return get_external_ports(port_names, namespace)
    port_config = config_db.get_table("PORT")
    external_role = multi_asic.EXTERNAL_PORT
    return {
        port for port in port_names
        if port in port_config and port_config[port].get(multi_asic.PORT_ROLE, external_role) == external_role
    }


# Main entrypoint
@click.group(cls=RedisPolicyGroup)
def cli():
    """ SONiC PFC Watchdog """
    load_db_config()


def get_all_queues(db, namespace=None, display=constants.DISPLAY_ALL, config_db=None):
    queue_names = db.get_all(db.COUNTERS_DB, 'COUNTERS_QUEUE_NAME_MAP')
    queues = list(queue_names.keys()) if queue_names else {}
    if display == constants.DISPLAY_ALL:
        return natsorted(queues)
    # filter the backend ports
    display_ports = [q.split(":")[0] for q in queues]
    display_ports = _external_ports(config_db, display_ports, namespace)
    queues = [q for q in queues if q.split(":")[0] in display_ports]
    return natsorted(queues)


def get_all_ports(db, namespace=None, display=constants.DISPLAY_ALL, config_db=None):
    all_port_names = db.get_all(db.COUNTERS_DB, 'COUNTERS_PORT_NAME_MAP')

    # Get list of physical ports
    port_names = {}
    for i in all_port_names:
        if i.startswith('Ethernet'):
            port_names[i] = all_port_names[i]
    display_ports = list(port_names.keys())
    if display == constants.DISPLAY_EXTERNAL:
        display_ports = _external_ports(config_db, display_ports, namespace)
    return natsorted(display_ports)


def get_server_facing_ports(db):
    candidates = db.get_table('DEVICE_NEIGHBOR')
    server_facing_ports = []
    for port in candidates:
        neighbor = db.get_entry(
            'DEVICE_NEIGHBOR_METADATA', candidates[port]['name']
        )
        if neighbor and neighbor['type'].lower() == 'server':
            server_facing_ports.append(port)
    if not server_facing_ports:
        server_facing_ports = [p[1] for p in db.get_table('VLAN_MEMBER')]
    return server_facing_ports


def get_bp_ports(db):
    """    Get all the backplane ports.    """
    candidates = db.get_table('PORT')
    bp_ports = []
    for port in candidates:
        if candidates[port].get('admin_status') == 'up' \
           and candidates[port].get('role') == 'Int':
            bp_ports.append(port)
    return bp_ports


def start_default_ports(config_db):
    """Return the ports start_default configures: the neighbour and backplane ports."""
    external_ports = list(config_db.get_table('DEVICE_NEIGHBOR').keys())
    return natsorted(set(external_ports + get_bp_ports(config_db)))


def count_pfc_enabled_ports(config_db, ports):
    """Count the ports that PFC watchdog will actually be configured on.

    verify_pfc_enable_status_per_port() skips any port that has no 'pfc_enable' in
    PORT_QOS_MAP, so these are the ports that receive a PFC_WD entry and contribute
    watchdog polling load. Counting every PORT entry instead would inflate the timers
    on behalf of ports that never get a watchdog.

    Args:
        config_db (obj): CONFIG_DB connector.
        ports (list): Candidate ports, i.e. the external and backplane ports.

    Returns:
        int: Number of the given ports that have PFC enabled.
    """
    port_qos_map = config_db.get_table(PORT_QOS_MAP)
    return sum(
        1 for port in ports
        if port_qos_map.get(port, {}).get('pfc_enable') is not None
    )


def start_default_pfc_ports(config_db):
    """Return the ports start_default writes a PFC_WD row for: start_default_ports() with PFC enabled."""
    port_qos_map = config_db.get_table(PORT_QOS_MAP)
    return [port for port in start_default_ports(config_db)
            if port_qos_map.get(port, {}).get('pfc_enable') is not None]


def default_multiplier(port_num):
    """Return how much start_default scales the software watchdog's timers for port_num ports."""
    return max(1, (port_num - 1) // DEFAULT_PORT_NUM + 1)


def sw_default_multipliers(config_db):
    """Return the multipliers software-mode start_default can have used for this config:
    the one from the PFC-enabled ports it configures, and also the one from every PORT
    entry, which older start_default used.
    """
    pfc_ports = len(start_default_pfc_ports(config_db))
    return {default_multiplier(pfc_ports), default_multiplier(len(config_db.get_table('PORT')))}


def sw_default_multiplier(table, multipliers, ports):
    """Return the multiplier if `table` is exactly software-mode start_default output for
    `ports`, otherwise None.

    Args:
        table (dict): The PFC_WD table, keyed by port name and "GLOBAL".
        multipliers (set): The multipliers this box allows, from sw_default_multipliers().
        ports (list): The ports start_default configures, from start_default_pfc_ports().
    """
    global_entry = table.get("GLOBAL", {})
    if set(global_entry) != {'POLL_INTERVAL'}:
        return None

    if set(table) - {"GLOBAL"} != set(ports):
        return None

    port_entries = [entry for key, entry in table.items() if key != "GLOBAL"]
    if not port_entries:
        return None

    port_fields = {'detection_time', 'restoration_time', 'action', 'pfc_stat_history'}
    timers = set()
    for entry in port_entries:
        if not set(entry) <= port_fields or entry.get('action') != DEFAULT_ACTION:
            return None
        timers.add((entry.get('detection_time'), entry.get('restoration_time')))

    if len(timers) != 1:
        return None

    try:
        detection_time, restoration_time = (int(t) for t in timers.pop())
    except (TypeError, ValueError):
        return None

    multiply = detection_time // DEFAULT_DETECTION_TIME
    if multiply not in multipliers or detection_time != DEFAULT_DETECTION_TIME * multiply or \
            restoration_time != DEFAULT_RESTORATION_TIME * multiply:
        return None

    # start_default did not always cap the poll interval
    poll_interval = DEFAULT_POLL_INTERVAL * multiply
    if global_entry['POLL_INTERVAL'] not in (str(min(poll_interval, MAX_POLL_INTERVAL_TIME)), str(poll_interval)):
        return None

    return multiply


def remove_poll_interval(config_db):
    """Remove a POLL_INTERVAL the software watchdog left in PFC_WD|GLOBAL; the hardware
    watchdog does not use it. Returns whether there was one."""
    global_entry = config_db.get_entry(CONFIG_DB_PFC_WD_TABLE_NAME, "GLOBAL")
    if 'POLL_INTERVAL' not in global_entry:
        return False

    del global_entry['POLL_INTERVAL']
    config_db.set_entry(CONFIG_DB_PFC_WD_TABLE_NAME, "GLOBAL", global_entry or None)
    return True


def apply_hw_range(config_db, limits):
    """Make a PFC_WD table hold only what the hardware watchdog programs: port timers outside
    the limits get the nearest bound, and a software POLL_INTERVAL is removed.

    Each port is written once, so orchagent re-applies it once. Returns the per-port updates.
    """
    updates = hw_range_updates(config_db.get_table(CONFIG_DB_PFC_WD_TABLE_NAME), limits)
    for port, fields in updates.items():
        config_db.mod_entry(CONFIG_DB_PFC_WD_TABLE_NAME, port, fields)
    remove_poll_interval(config_db)
    return updates


class PfcwdCli(object):
    def __init__(
        self, db=None, namespace=None, display=constants.DISPLAY_ALL
    ):
        self.db = None
        self.config_db = None
        self._state_reader = None
        self.multi_asic = multi_asic_util.MultiAsic(
            display, namespace, db
        )
        self.table = []
        self.all_ports = []
        self.history = []
        self.is_hardware_mode = False
        self.json_ports = {}
        self.json_globals = {}
        self.json_output_mode = False
        self.global_display = []
        self.storm_status_unavailable = False

    @property
    def state_db(self):
        return self._state_reader if self._state_reader is not None else self.db

    @_run_on_reader_asics
    def collect_stats(self, empty, queues):
        table = []

        if self.hw_capable() == 'UNAVAILABLE':
            self.storm_status_unavailable = True
            return
        if len(queues) == 0:
            queues = get_all_queues(
                self.db,
                self.multi_asic.current_namespace,
                self.multi_asic.display_option, config_db=self.config_db
            )
        hw_mode = self.is_hw_mode()

        for queue in queues:
            stats_list = []
            queue_oid = self.db.get(
                self.db.COUNTERS_DB, 'COUNTERS_QUEUE_NAME_MAP', queue
            )
            if queue_oid is None:
                continue
            stats = self.db.get_all(
                self.db.COUNTERS_DB, 'COUNTERS:' + queue_oid
            )
            if stats is None:
                continue
            for stat in STATS_DESCRIPTION:
                # The hardware watchdog does not count RX
                if hw_mode and stat[0].startswith('RX'):
                    stats_list.append('N/A')
                    continue
                line = stats.get(stat[1], '0') + '/' + stats.get(stat[2], '0')
                stats_list.append(line)
            if any(line not in ('0/0', 'N/A') for line in stats_list) or empty:
                table.append(
                    [queue, stats.get('PFC_WD_STATUS', 'N/A')] + stats_list
                )

        self.table += table

    def show_stats(self, empty, queues, check_storm=False):
        del self.table[:]
        self.storm_status_unavailable = False
        self.collect_stats(empty or check_storm, queues)

        if check_storm:
            # Check for storms and exit accordingly - no output needed
            storms_detected = any(row[1] == 'stormed' for row in self.table if len(row) > 1)
            if storms_detected:
                sys.exit(1)
            sys.exit(2 if self.storm_status_unavailable else 0)

        if self.storm_status_unavailable:
            click.echo("PFC watchdog unavailable. " + UNAVAILABLE_REASON)
            if not self.table:
                return

        click.echo(tabulate(
            self.table, STATS_HEADER, stralign='right', numalign='right',
            tablefmt='simple'
        ))

    @staticmethod
    def history_time(value):
        """Microseconds since the epoch to ISO-8601 UTC; None if unparsable."""
        if not (isinstance(value, str) and value.isascii() and value.isdigit()):
            return None
        seconds, micros = divmod(int(value), 1000000)
        try:
            when = EPOCH + datetime.timedelta(seconds=seconds, microseconds=micros)
        except OverflowError:
            return None
        return when.strftime(HISTORY_TIMESTAMP_FORMAT)

    @_run_on_reader_asics
    def collect_history(self, queues):
        # Ports come from CONFIG_DB rather than COUNTERS_QUEUE_NAME_MAP, which stays
        # empty after a cold start until queue counters are registered
        ports = list(self.config_db.get_keys('PORT'))
        if self.multi_asic.display_option != constants.DISPLAY_ALL:
            ports = _external_ports(self.config_db, ports, self.multi_asic.current_namespace)
        ports = set(ports)
        prefix = STATE_DB_PFC_WD_STORM_HISTORY_TABLE + '|'

        for key in self.state_db.keys(self.state_db.STATE_DB, prefix + '*') or []:
            # Key is <port>|<queue index>
            parts = key[len(prefix):].split('|')
            if len(parts) != 2:
                continue
            if not (parts[1].isascii() and parts[1].isdigit()):
                continue
            queue = parts[0] + ':' + parts[1]
            if parts[0] not in ports:
                continue
            # A filter names a queue (Ethernet0:3) or every queue of a port (Ethernet0)
            if queues and queue not in queues and parts[0] not in queues:
                continue
            entry = self.state_db.get_all(self.state_db.STATE_DB, key) or {}
            for field, detected in entry.items():
                # One storm per storm_<N>_detected field; N is the ordinal
                if not field.startswith('storm_'):
                    continue
                if not field.endswith('_detected'):
                    continue
                ordinal = field[len('storm_'):-len('_detected')]
                if not (ordinal.isascii() and ordinal.isdigit()):
                    continue
                detected_iso = self.history_time(detected)
                if detected_iso is None:
                    continue
                storm = 'storm_' + ordinal + '_'
                self.history.append({
                    'queue': queue,
                    'ordinal': int(ordinal),
                    'detected': detected_iso,
                    '_detected_us': int(detected),
                    'restored': self.history_time(entry.get(storm + 'restored')),
                    'interrupted': self.history_time(entry.get(storm + 'interrupted')),
                    'duration_ms': entry.get(storm + 'duration_ms'),
                    'tx_packets': entry.get(storm + 'tx_packets'),
                    'tx_dropped': entry.get(storm + 'tx_dropped'),
                    'rx_packets': entry.get(storm + 'rx_packets'),
                    'rx_dropped': entry.get(storm + 'rx_dropped'),
                    # Stamped by orchagent when the storm was detected
                    'recovery_mechanism': (entry.get(storm + 'mechanism') or 'unknown').lower(),
                })

    def show_history(self, queues=(), count=None, json_output=False):
        self.history = []
        self.collect_history(queues)

        # Newest first by detection time; queue name then ordinal break ties.
        self.history.sort(key=lambda e: (e['queue'], -e['ordinal']))
        self.history.sort(key=lambda e: e['_detected_us'], reverse=True)
        # A queue filter shows every stored storm of those queues unless --count is given
        if count is None and not queues:
            count = HISTORY_DISPLAY_LIMIT
        if count is not None:
            self.history = self.history[:count]

        if json_output:
            self.show_history_json()
            return

        def cell(value):
            return '-' if value is None else value

        rows = []
        for e in self.history:
            if e['restored'] is None:
                # Still in progress, or its handling ended without a restoration (interrupted)
                restored = 'interrupted' if e['interrupted'] is not None else '-'
                duration, tx, rx = '-', '-/-', '-/-'
            else:
                restored = e['restored']
                duration = cell(e['duration_ms'])
                tx = cell(e['tx_packets']) + '/' + cell(e['tx_dropped'])
                rx = cell(e['rx_packets']) + '/' + cell(e['rx_dropped'])
            rows.append([
                e['queue'], str(e['ordinal']), e['detected'], restored,
                duration, tx, rx
            ])

        click.echo(tabulate(
            rows, HISTORY_HEADER, stralign='right', numalign='right',
            tablefmt='simple'
        ))

    def show_history_json(self):
        # The listed storms' common mechanism, or 'mixed' when they differ
        mechanisms = {e['recovery_mechanism'] for e in self.history}
        if len(mechanisms) == 1:
            mechanism = mechanisms.pop()
        else:
            mechanism = 'mixed' if mechanisms else 'unknown'

        def to_int(value):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None

        storms = []
        for e in self.history:
            storms.append({
                'queue': e['queue'],
                'ordinal': e['ordinal'],
                'detected': e['detected'],
                'restored': e['restored'],
                'interrupted': e['interrupted'],
                'duration_ms': to_int(e['duration_ms']),
                'tx_packets': to_int(e['tx_packets']),
                'tx_dropped_packets': to_int(e['tx_dropped']),
                'rx_packets': to_int(e['rx_packets']),
                'rx_dropped_packets': to_int(e['rx_dropped']),
                'recovery_mechanism': e['recovery_mechanism'],
            })

        click.echo(json.dumps(
            {'recovery_mechanism': mechanism, 'storms': storms},
            indent=4, sort_keys=True
        ))

    @multi_asic_util.run_on_multi_asic
    def get_all_namespace_ports(self):
        ports = get_all_ports(
            self.db, self.multi_asic.current_namespace,
            self.multi_asic.display_option
        )
        self.all_ports.extend(ports)

    def get_invalid_ports(self, ports=[]):
        if len(ports) == 0:
            return []
        self.get_all_namespace_ports()
        port_set = set(ports)
        # "all" is a valid option, remove before performing set diff
        port_set.discard("all")
        return port_set - set(self.all_ports)

    @_run_on_reader_asics
    def collect_config(self, ports):
        if self.hw_capable() == 'UNAVAILABLE':
            self.json_globals.update(mode='unavailable', HW_CAPABLE='UNAVAILABLE', reason=UNAVAILABLE_REASON)
            self.global_display.append('Recovery mode: unavailable. ' + UNAVAILABLE_REASON)
            return
        table = []

        if len(ports) == 0:
            ports = get_all_ports(
                self.db, self.multi_asic.current_namespace,
                self.multi_asic.display_option, config_db=self.config_db
            )

        hw_limits = self.get_hw_recovery_limits()
        hw_mode = hw_limits is not None
        if hw_mode:
            self.is_hardware_mode = True

        glob_entry = self.config_db.get_entry(
            CONFIG_DB_PFC_WD_TABLE_NAME, 'GLOBAL'
        )
        if self.is_global_mode():
            self.collect_global_config(ports, glob_entry, hw_limits)
            return
        for key, field in (('poll_interval', 'POLL_INTERVAL'),
                           ('big_red_switch', 'BIG_RED_SWITCH')):
            if self.multi_asic.is_multi_asic:
                # PFC_WD|GLOBAL is per ASIC
                self.json_globals.setdefault(key, {})[
                    self.multi_asic.current_namespace] = glob_entry.get(field)
            else:
                self.json_globals[key] = glob_entry.get(field)
        if hw_mode and 'hw_detection_time_ms' not in self.json_globals:
            ranges = configurable_limits(hw_limits)
            for field, _, _ in HW_TIMERS:
                low, high = ranges.get(field, (None, None))
                self.json_globals['hw_{}_ms'.format(field)] = {'min': low, 'max': high}

        for port in ports:
            config_entry = self.config_db.get_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, port
            )
            if config_entry is None or config_entry == {}:
                continue
            if hw_mode:
                hw_state = self.state_db.get_all(
                    self.state_db.STATE_DB,
                    STATE_DB_PFC_WD_HW_STATE_TABLE + '|' + port
                ) or {}
            config_list = []
            for config in CONFIG_DESCRIPTION:
                line = config_entry.get(config[1], config[2])
                config_list.append(line)
            table.append([port] + config_list)

            port_json = {
                'action': config_entry.get('action'),
                'detection_time': config_entry.get('detection_time'),
                'restoration_time': config_entry.get('restoration_time'),
                'pfc_stat_history': config_entry.get('pfc_stat_history'),
            }
            if hw_mode:
                port_json['hw_detection_time'] = hw_state.get('hw_detection_time')
                port_json['hw_restoration_time'] = hw_state.get('hw_restoration_time')
                port_json['hw_status'] = hw_state.get('status')
            self.json_ports[port] = port_json

        if not hw_mode and 'detection_time' in glob_entry:
            self.json_globals['global'] = {field: glob_entry.get(field) for field in
                                           ('detection_time', 'restoration_time', 'action')}
        if not hw_mode and not self.json_output_mode and 'detection_time' in glob_entry:
            self.global_display.append(
                "Global: detection time {}ms, restoration time {}ms, action {} (not used on this platform)".format(
                    glob_entry.get('detection_time'), glob_entry.get('restoration_time'),
                    glob_entry.get('action', DEFAULT_ACTION)))

        poll_interval = glob_entry.get('POLL_INTERVAL')

        current_ns = self.multi_asic.current_namespace
        asic_namesapce = \
            "" if current_ns is None or current_ns == "" else " on {}".format(
                current_ns
            )
        # The hardware watchdog ignores PFC_WD|GLOBAL
        show_global = not self.json_output_mode and not hw_mode
        if poll_interval is not None and show_global:
            click.echo(
                "Changed polling interval to {}ms{}".format(
                    poll_interval, asic_namesapce
                )
            )

        big_red_switch = glob_entry.get('BIG_RED_SWITCH')

        if big_red_switch is not None and show_global:
            click.echo("BIG_RED_SWITCH status is {}{}".format(
                big_red_switch, asic_namesapce
            ))

        self.table += table

    def config(self, ports, json_output=False):
        del self.table[:]
        self.is_hardware_mode = False
        self.json_ports = {}
        self.json_globals = {}
        self.json_output_mode = json_output
        self.global_display = []
        self.collect_config(ports)
        if json_output:
            result = {
                'mode': 'hardware' if self.is_hardware_mode else 'software',
                'ports': self.json_ports,
            }
            result.update(self.json_globals)
            click.echo(json.dumps(result, indent=4, sort_keys=True))
            return
        if self.is_hardware_mode:
            # Hardware values are shown by --json only
            click.echo("Recovery mode: hardware")
        for line in self.global_display:
            click.echo(line)
        click.echo(tabulate(
            self.table, CONFIG_HEADER, stralign='right', numalign='right',
            tablefmt='simple'
        ))

    def start(self, action, restoration_time, ports, detection_time, pfc_stat_history):
        invalid_ports = self.get_invalid_ports(ports)
        if len(invalid_ports):
            click.echo("Failed to run command, invalid options:")
            for opt in invalid_ports:
                click.echo(opt)
            sys.exit(1)
        self.start_cmd(action, restoration_time, ports, detection_time, pfc_stat_history)

    def pfc_stat_history(self, pfc_stat_history, ports):
        invalid_ports = self.get_invalid_ports(ports)
        if len(invalid_ports):
            click.echo("Failed to run command, invalid options:")
            for opt in invalid_ports:
                click.echo(opt)
            sys.exit(1)
        self.pfc_stat_history_cmd(pfc_stat_history, ports)

    def verify_pfc_enable_status_per_port(self, port, pfcwd_info, overwrite=True):
        pfc_status = self.config_db.get_entry(PORT_QOS_MAP, port).get('pfc_enable')
        if pfc_status is None:
            log.log_warning("SKIPPED: PFC is not enabled on port: {}".format(port), also_print_to_console=True)
            return

        if overwrite:
            # don't clear existing pfc history setting unless set explicitly
            cur_pfc_history = self.config_db.get_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, port
            ).get("pfc_stat_history", DEFAULT_PFC_HISTORY_STATUS)

            pfcwd_info.setdefault("pfc_stat_history", cur_pfc_history)

            self.config_db.mod_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, port, None
            )
            self.config_db.set_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, port, pfcwd_info
            )
        else:
            self.config_db.mod_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, port, pfcwd_info
            )

    def configure_ports(self, ports, pfcwd_info, overwrite=True):
        all_ports = get_all_ports(
            self.db, self.multi_asic.current_namespace,
            self.multi_asic.display_option
        )

        if len(ports) == 0:
            ports = all_ports

        # each port gets its own copy: with overwrite the callee fills in the port's own
        # pfc_stat_history, which must not carry over to the next port
        for port in ports:
            if port == "all":
                for p in all_ports:
                    self.verify_pfc_enable_status_per_port(p, dict(pfcwd_info), overwrite)
            else:
                if port not in all_ports:
                    continue
                self.verify_pfc_enable_status_per_port(port, dict(pfcwd_info), overwrite)

    @multi_asic_util.run_on_multi_asic
    def start_cmd(self, action, restoration_time, ports, detection_time, pfc_stat_history):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")

        if self.is_global_mode():
            self.start_global_port(action, restoration_time, ports, detection_time, pfc_stat_history)
            return

        hw_limits = self.get_hw_recovery_limits()
        hw_ranges = configurable_limits(hw_limits) if hw_limits is not None else {}

        # Validate only on the ASIC that holds the requested ports
        if hw_limits is not None and len(ports) != 0 and "all" not in ports:
            local_ports = get_all_ports(
                self.db, self.multi_asic.current_namespace,
                self.multi_asic.display_option
            )
            ports = [port for port in ports if port in local_ports]
            if not ports:
                return

        pfcwd_info = {
            'detection_time': detection_time,
        }
        if action is not None:
            pfcwd_info['action'] = action
        if restoration_time is not None:
            pfcwd_info['restoration_time'] = restoration_time
        else:
            restoration_time = 2 * detection_time
            restoration_max = hw_ranges.get('restoration_time', (None, None))[1]
            # Keep the default within the hardware range
            if restoration_max is not None and restoration_time > restoration_max:
                restoration_time = restoration_max
                click.echo(
                    "restoration time not defined; default to the hardware "
                    "maximum: {} ms".format(restoration_time)
                )
            else:
                click.echo(
                    "restoration time not defined; default to 2 times "
                    "detection time: {} ms".format(restoration_time)
                )
            pfcwd_info['restoration_time'] = restoration_time
        if pfc_stat_history:
            pfcwd_info["pfc_stat_history"] = "enable"

        if hw_limits is not None:
            outside, _ = timers_outside_range(pfcwd_info, hw_ranges)
            for field, value in outside.items():
                low, high = hw_ranges[field]
                click.echo(
                    "Error: {} {}ms is outside hardware supported "
                    "range [{}-{}]ms".format(field, value, low, high),
                    err=True
                )
                sys.exit(1)

            # orchagent programs a port without an action as drop
            self.check_hw_action(action or DEFAULT_ACTION, ports)
        else:
            # Detection and restoration times must not be smaller than the
            # currently configured polling interval.
            poll_interval_value = self.config_db.get_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, 'GLOBAL'
            ).get('POLL_INTERVAL')
            if poll_interval_value is not None:
                try:
                    poll_interval_int = int(poll_interval_value)
                except (ValueError, TypeError):
                    poll_interval_int = None
                if poll_interval_int is not None:
                    if detection_time < poll_interval_int:
                        click.echo(
                            "unable to use detection time = {}ms, value is "
                            "smaller than the configured polling interval "
                            "({}ms), please choose a larger detection time".format(
                                detection_time, poll_interval_int
                            ), err=True
                        )
                        sys.exit(1)
                    if pfcwd_info['restoration_time'] < poll_interval_int:
                        click.echo(
                            "unable to use restoration time = {}ms, value is "
                            "smaller than the configured polling interval "
                            "({}ms), please choose a larger restoration time".format(
                                pfcwd_info['restoration_time'], poll_interval_int
                            ), err=True
                        )
                        sys.exit(1)

        self.configure_ports(ports, pfcwd_info, overwrite=True)

        if hw_limits is not None:
            click.echo("Configuration submitted. Run 'show pfcwd config' to verify hardware programming.")

    def check_hw_action(self, action, ports):
        """Exit unless the hardware can take `action` for `ports`."""
        current_action = self.get_hw_global_action()
        if not current_action or current_action == action:
            return

        # One action for all ports; orchagent changes it only on the sole configured port
        if len(ports) == 0 or "all" in ports:
            ports = get_all_ports(
                self.db, self.multi_asic.current_namespace,
                self.multi_asic.display_option
            )
        configured_ports = set(self.config_db.get_table(CONFIG_DB_PFC_WD_TABLE_NAME)) - {'GLOBAL'}
        ports_with_old_action = configured_ports - set(ports) if len(ports) == 1 else configured_ports
        if ports_with_old_action:
            click.echo(
                "Error: Action mismatch. Hardware PFC watchdog requires all ports "
                "to use the same action.\n"
                "Current global action: {}\n"
                "Requested action: {}\n"
                "Ports with current action: {}\n"
                "Please use action '{}' or remove all existing ports first.".format(
                    current_action,
                    action,
                    ', '.join(sorted(ports_with_old_action)),
                    current_action
                ),
                err=True
            )
            sys.exit(1)

    def get_pfcwd_state(self):
        return self.state_db.get_all(
            self.state_db.STATE_DB, STATE_DB_PFC_WD_STATE_TABLE + '|PFC_WD'
        ) or {}

    def hw_capable(self):
        return self.get_pfcwd_state().get('HW_CAPABLE')

    def is_global_mode(self):
        return self.hw_capable() == 'GLOBAL'

    def start_global_port(self, action, restoration_time, ports, detection_time, history):
        restoration_time = restoration_time if restoration_time is not None else 2 * detection_time
        if not 100 <= detection_time <= 5000 or not 100 <= restoration_time <= 60000:
            raise click.ClickException("Port timers must be within the software configuration ranges")
        info = {'detection_time': detection_time, 'restoration_time': restoration_time}
        if action is not None:
            info['action'] = action
        if history:
            info['pfc_stat_history'] = 'enable'
        click.echo("Warning: Port timers and action are not used. The GLOBAL timers and action are used.")
        if action == 'alert':
            click.echo("Warning: The GLOBAL action mitigates this port, including ports configured with alert.")
        glob = self.config_db.get_entry(CONFIG_DB_PFC_WD_TABLE_NAME, 'GLOBAL')
        if 'detection_time' not in glob or 'restoration_time' not in glob:
            click.echo("Warning: No queue is watched until the GLOBAL timer is set.")
        self.configure_ports(ports, info, overwrite=True)

    @multi_asic_util.run_on_multi_asic
    def global_config(self, detection_time, restoration_time, action, remove):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")
        global_mode = self.is_global_mode()
        entry = dict(self.config_db.get_entry(CONFIG_DB_PFC_WD_TABLE_NAME, 'GLOBAL') or {})
        if remove:
            if global_mode:
                ports = get_all_ports(self.db, self.multi_asic.current_namespace, self.multi_asic.display_option)
                if self.get_stormed_queues(ports):
                    raise click.ClickException("Cannot remove the GLOBAL timer while queues are in stormed state")
                click.echo("Warning: No queue is watched until the GLOBAL timer is set again.")
            for field in ('detection_time', 'restoration_time', 'action'):
                entry.pop(field, None)
            self.config_db.set_entry(CONFIG_DB_PFC_WD_TABLE_NAME, 'GLOBAL', entry or None)
            return
        if self.hw_capable() == 'UNAVAILABLE':
            raise click.ClickException(UNAVAILABLE_REASON)
        if self.is_hw_mode() and not global_mode:
            raise click.ClickException("GLOBAL timers are not supported on this hardware watchdog platform")
        if (detection_time is None) != (restoration_time is None):
            raise click.ClickException("Detection and restoration times must be set together")
        if detection_time is None and action is None:
            raise click.ClickException("Specify both timers or an action")
        if action not in (None, 'drop', 'forward'):
            raise click.ClickException("GLOBAL action must be drop or forward")
        ranges = {'detection_time': (20, 7500), 'restoration_time': (20, 60000)}
        if global_mode:
            limits = self.get_hw_recovery_limits()
            if limits is not None:
                ranges.update(configurable_limits(limits, global_mode=True))
        if detection_time is not None:
            for field, value in (('detection_time', detection_time), ('restoration_time', restoration_time)):
                low, high = ranges[field]
                if not low <= value <= high:
                    raise click.ClickException(
                        "{} {}ms is outside supported range [{}-{}]ms".format(field, value, low, high)
                    )
                entry[field] = value
        if action is not None:
            entry['action'] = action
        elif 'action' not in entry:
            entry['action'] = DEFAULT_ACTION
        if not global_mode:
            click.echo("Warning: Only HW_CAPABLE GLOBAL uses the GLOBAL timers and action.")
        self.config_db.mod_entry(CONFIG_DB_PFC_WD_TABLE_NAME, 'GLOBAL', entry)

    def collect_global_config(self, ports, glob, limits):
        self.is_hardware_mode = True
        self.json_globals['HW_CAPABLE'] = 'GLOBAL'
        self.json_globals['global'] = {field: glob.get(field) for field in
                                       ('detection_time', 'restoration_time', 'action')}
        state = self.get_hw_state() or {}
        self.json_globals['DLR_PACKET_ACTION'] = state.get('DLR_PACKET_ACTION')
        ranges = configurable_limits(limits, global_mode=True) if limits else {}
        for field, _, _ in HW_TIMERS:
            low, high = ranges.get(field, (None, None))
            self.json_globals['hw_{}_ms'.format(field)] = {'min': low, 'max': high}
        configured = 'detection_time' in glob and 'restoration_time' in glob
        if configured:
            self.global_display.append("Global: detection time {}ms, restoration time {}ms, action {}".format(
                glob['detection_time'], glob['restoration_time'], glob.get('action', DEFAULT_ACTION)))
        else:
            self.global_display.append("Global: not set")
        if ranges:
            self.global_display.append("Hardware range: detection {}-{}ms, restoration {}-{}ms".format(
                *ranges.get('detection_time', ('N/A', 'N/A')), *ranges.get('restoration_time', ('N/A', 'N/A'))))
        else:
            self.global_display.append("Hardware range: unavailable")
        for port in ports:
            config = self.config_db.get_entry(CONFIG_DB_PFC_WD_TABLE_NAME, port)
            if not config:
                continue
            self.json_ports[port] = {field: config.get(field) for _, field, _ in CONFIG_DESCRIPTION}
            row = [config.get(field, default) for _, field, default in CONFIG_DESCRIPTION[:3]]
            self.table.append([port] + (row if configured else ['N/A'] * 3) + ['N/A'])

    def is_hw_mode(self):
        return self.get_hw_state() is not None

    def refuse_in_hw_mode(self):
        if self.is_hw_mode():
            click.echo(
                "Error: This command is not supported with hardware based PFC watchdog",
                err=True
            )
            sys.exit(1)

    def get_hw_state(self):
        """Return the STATE_DB PFC_WD_STATE_TABLE|PFC_WD entry in hardware mode, else None."""
        entry = self.state_db.get_all(
            self.state_db.STATE_DB, STATE_DB_PFC_WD_STATE_TABLE + '|PFC_WD'
        ) or {}
        if entry.get('HW_CAPABLE') == 'UNAVAILABLE' or entry.get('RECOVERY_MECHANISM', '').upper() != 'HARDWARE':
            return None
        return entry

    def get_hw_recovery_limits(self):
        """Return the hardware timer limits (None if unreported), or None outside hardware mode."""
        return parse_hw_recovery_limits(self.get_hw_state())

    def get_hw_global_action(self):
        """Return the hardware action, or None if unknown or not in hardware mode."""
        entry = self.get_hw_state()
        if entry is None:
            return None
        action = entry.get('DLR_PACKET_ACTION', '')
        if action.upper() in ['UNKNOWN', '']:
            return None
        return action.lower()

    @multi_asic_util.run_on_multi_asic
    def interval(self, poll_interval):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")

        self.refuse_in_hw_mode()

        pfcwd_info = {}
        if poll_interval is not None:
            pfcwd_table = self.config_db.get_table(CONFIG_DB_PFC_WD_TABLE_NAME)
            entry_min = MAX_POLL_INTERVAL_TIME
            for entry in pfcwd_table:
                if("Ethernet" not in entry):
                    continue
                detection_time_entry_value = int(self.config_db.get_entry(
                    CONFIG_DB_PFC_WD_TABLE_NAME, entry
                ).get('detection_time'))
                restoration_time_entry_value = int(self.config_db.get_entry(
                    CONFIG_DB_PFC_WD_TABLE_NAME, entry
                ).get('restoration_time'))
                if ((detection_time_entry_value is not None) and
                    (detection_time_entry_value < entry_min)
                ):
                    entry_min = detection_time_entry_value
                    entry_min_str = "detection time"
                if ((restoration_time_entry_value is not None) and
                    (restoration_time_entry_value < entry_min)
                ):
                    entry_min = restoration_time_entry_value
                    entry_min_str = "restoration time"
            if entry_min < poll_interval:
                click.echo(
                   "unable to use polling interval = {}ms, value is "
                   "bigger than one of the configured {} values, "
                   "please choose a smaller polling_interval".format(
                        poll_interval, entry_min_str
                    ), err=True
                )
                sys.exit(1)

            pfcwd_info['POLL_INTERVAL'] = poll_interval
            self.config_db.mod_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, "GLOBAL", pfcwd_info
            )

    def get_stormed_queues(self, ports):
        """Return the queues (port:index) of the given ports that are stormed."""
        stormed_queues = []

        all_queues = get_all_queues(
            self.db,
            self.multi_asic.current_namespace,
            self.multi_asic.display_option
        )

        for queue in all_queues:
            port_name = queue.split(':')[0]
            if port_name not in ports:
                continue

            queue_oid = self.db.get(
                self.db.COUNTERS_DB, 'COUNTERS_QUEUE_NAME_MAP', queue
            )
            if queue_oid is None:
                continue

            stats = self.db.get_all(
                self.db.COUNTERS_DB, 'COUNTERS:' + queue_oid
            )
            if stats is None:
                continue

            status = stats.get('PFC_WD_STATUS', '')
            if status == 'stormed':
                stormed_queues.append(queue)

        return stormed_queues

    @multi_asic_util.run_on_multi_asic
    def stop(self, ports):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")

        all_ports = get_all_ports(
            self.db, self.multi_asic.current_namespace,
            self.multi_asic.display_option
        )

        if len(ports) == 0:
            ports = all_ports

        if self.is_hw_mode():
            stormed_queues = self.get_stormed_queues(ports)
            if stormed_queues:
                click.echo(
                    "Error: Cannot stop PFC watchdog while queues are in stormed state.\n"
                    "Stormed queues: {}".format(', '.join(stormed_queues)),
                    err=True
                )
                sys.exit(1)

        for port in ports:
            if port not in all_ports:
                continue
            self.config_db.mod_entry(CONFIG_DB_PFC_WD_TABLE_NAME, port, None)

    @multi_asic_util.run_on_multi_asic
    def start_default(self):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")
        enable = self.config_db.get_entry('DEVICE_METADATA', 'localhost').get(
            'default_pfcwd_status'
        )

        # Get active ports from Config DB
        active_ports = start_default_ports(self.config_db)

        if not enable or enable.lower() != "enable":
            return

        port_num = count_pfc_enabled_ports(self.config_db, active_ports)

        # Use one STATE_DB snapshot for the mode and the per-port hardware limits.
        state = self.get_pfcwd_state()
        global_mode = state.get('HW_CAPABLE') == 'GLOBAL'
        hw_limits = parse_hw_recovery_limits(state) if state.get('HW_CAPABLE') != 'UNAVAILABLE' else None
        hw_mode = hw_limits is not None and not global_mode

        # Only per-port hardware recovery clamps the port timers to the SAI limits.
        if hw_mode:
            self.check_hw_action(DEFAULT_ACTION, active_ports)
            # Move each default into the range the hardware supports
            ranges = configurable_limits(hw_limits)

            def within_range(field, value):
                low, high = ranges.get(field, (value, value))
                return min(max(value, low), high)

            detection_time = within_range('detection_time', DEFAULT_DETECTION_TIME)
            restoration_time = within_range('restoration_time', DEFAULT_RESTORATION_TIME)
        else:
            # Parameter values positively correlate to the number of ports.
            multiply = default_multiplier(port_num)
            detection_time = DEFAULT_DETECTION_TIME * multiply
            restoration_time = DEFAULT_RESTORATION_TIME * multiply
            poll_interval = DEFAULT_POLL_INTERVAL * multiply
            if poll_interval > MAX_POLL_INTERVAL_TIME:
                poll_interval = MAX_POLL_INTERVAL_TIME

        # pfc_stat_history is left out so each port keeps its own setting (default disable)
        pfcwd_info = {
            'detection_time': detection_time,
            'restoration_time': restoration_time,
            'action': DEFAULT_ACTION,
        }

        for port in active_ports:
            self.verify_pfc_enable_status_per_port(port, dict(pfcwd_info), overwrite=True)

        if not hw_mode:
            pfcwd_info = {'POLL_INTERVAL': poll_interval}
            if global_mode:
                pfcwd_info.update(detection_time=DEFAULT_DETECTION_TIME,
                                  restoration_time=DEFAULT_RESTORATION_TIME, action=DEFAULT_ACTION)
            self.config_db.mod_entry(
                CONFIG_DB_PFC_WD_TABLE_NAME, "GLOBAL", pfcwd_info
            )
        else:
            remove_poll_interval(self.config_db)

    @multi_asic_util.run_on_multi_asic
    def counter_poll(self, counter_poll):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")
        pfcwd_info = {}
        pfcwd_info['FLEX_COUNTER_STATUS'] = counter_poll
        self.config_db.mod_entry("FLEX_COUNTER_TABLE", "PFCWD", pfcwd_info)

    @multi_asic_util.run_on_multi_asic
    def big_red_switch(self, big_red_switch):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")

        self.refuse_in_hw_mode()

        pfcwd_info = {}
        if big_red_switch is not None:
            pfcwd_info['BIG_RED_SWITCH'] = big_red_switch
        self.config_db.mod_entry(
            CONFIG_DB_PFC_WD_TABLE_NAME, "GLOBAL",
            pfcwd_info
        )

    @multi_asic_util.run_on_multi_asic
    def pfc_stat_history_cmd(self, pfc_stat_history, ports):
        if os.geteuid() != 0:
            sys.exit("Root privileges are required for this operation")

        pfcwd_info = {
            'pfc_stat_history': pfc_stat_history
        }
        self.configure_ports(ports, pfcwd_info, overwrite=False)

# Show stats
class Show(object):
    # Show commands
    @cli.group()
    def show():
        """ Show PFC Watchdog information"""

    @show.command()
    @multi_asic_util.multi_asic_click_options
    @click.option('-e', '--empty', is_flag=True)
    @click.option('--check-storm', is_flag=True,
                  help='Exit 0 for no storm, 1 for an active storm, or 2 if storm status is unavailable.')
    @click.option('--history', is_flag=True,
                  help='Show recent PFC storms, newest first: the 5 most recent on the switch, '
                       'or every stored storm of the given queues or ports')
    @click.option('--count', type=click.IntRange(min=1), default=None,
                  help='Number of storms to show (with --history)')
    @click.option('--json', 'json_output', is_flag=True, help='JSON output (with --history)')
    @click.argument('queues', nargs=-1)
    @click.pass_context
    def stats(ctx, namespace, display, empty, check_storm, history, count, json_output, queues):
        """ Show PFC Watchdog stats per queue """
        if count is not None and not history:
            raise click.UsageError("--count requires --history")
        if history and empty:
            raise click.UsageError("--history and --empty are mutually exclusive")
        if history and check_storm:
            raise click.UsageError("--history and --check-storm are mutually exclusive")
        if json_output and not history:
            raise click.UsageError("--json requires --history")
        if (len(queues)):
            display = constants.DISPLAY_ALL
        db = ctx.find_object(Db)
        if history:
            PfcwdCli(db, namespace, display).show_history(queues, count, json_output)
            return
        PfcwdCli(db, namespace, display).show_stats(empty, queues, check_storm)

    # Show config
    @show.command()
    @multi_asic_util.multi_asic_click_options
    @click.option('--json', 'json_output', is_flag=True, help="Display output in JSON format")
    @click.argument('ports', nargs=-1)
    @click.pass_context
    def config(ctx, namespace, display, ports, json_output):
        """ Show PFC Watchdog configuration """
        PfcwdCli(ctx.find_object(Db), namespace, display).config(ports, json_output)


# Start WD
class Start(object):
    @cli.command()
    @click.option(
        '--action', '-a', type=click.Choice(['drop', 'forward', 'alert'])
    )
    @click.option('--restoration-time', '-r', type=click.IntRange(*RESTORATION_TIME_RANGE))
    @click.option('--pfc-stat-history', is_flag=True)
    @click.argument('ports', nargs=-1)
    @click.argument('detection-time', type=click.IntRange(*DETECTION_TIME_RANGE))
    @_pass_writer_db
    def start(db, action, restoration_time, ports, detection_time, pfc_stat_history):
        """
        Start PFC watchdog on port(s). To config all ports, use all as input.

        Example:

        sudo pfcwd start --action drop all 400 --restoration-time 400 --pfc-stat-history enable

        """
        PfcwdCli(db).start(
            action, restoration_time, ports, detection_time, pfc_stat_history
        )


class Global(object):
    @cli.group('global')
    def global_config():
        """Configure switch-level PFC watchdog timers and action."""

    @global_config.command('set')
    @click.option('--detection-time', type=click.IntRange(20, 7500))
    @click.option('--restoration-time', type=click.IntRange(20, 60000))
    @click.option('--action', type=click.Choice(['drop', 'forward']))
    @_pass_writer_db
    def set_values(db, detection_time, restoration_time, action):
        """Set the timers or action."""
        PfcwdCli(db).global_config(detection_time, restoration_time, action, False)

    @global_config.command('remove')
    @_pass_writer_db
    def remove_values(db):
        """Remove the timers and action."""
        PfcwdCli(db).global_config(None, None, None, True)


# Set WD poll interval
class Interval(object):
    @cli.command()
    @click.argument('poll_interval', type=click.IntRange(100, MAX_POLL_INTERVAL_TIME))
    @_pass_writer_db
    def interval(db, poll_interval):
        """ Set PFC watchdog counter polling interval """
        PfcwdCli(db).interval(poll_interval)


# Stop WD
class Stop(object):
    @cli.command()
    @click.argument('ports', nargs=-1)
    @_pass_writer_db
    def stop(db, ports):
        """ Stop PFC watchdog on port(s) """
        PfcwdCli(db).stop(ports)


# Set WD default configuration on server facing ports when enable flag is on
class StartDefault(object):
    @cli.command("start_default")
    @_pass_writer_db
    def start_default(db):
        """ Start PFC WD by default configurations  """
        PfcwdCli(db).start_default()


# Enable/disable PFC WD counter polling
class CounterPoll(object):
    @cli.command('counter_poll')
    @click.argument('counter_poll', type=click.Choice(['enable', 'disable']))
    @_pass_writer_db
    def counter_poll(db, counter_poll):
        """ Enable/disable counter polling """
        PfcwdCli(db).counter_poll(counter_poll)


# Enable/disable PFC WD BIG_RED_SWITCH mode
class BigRedSwitch(object):
    @cli.command('big_red_switch')
    @click.argument('big_red_switch', type=click.Choice(['enable', 'disable']))
    @_pass_writer_db
    def big_red_switch(db, big_red_switch):
        """ Enable/disable BIG_RED_SWITCH mode """
        PfcwdCli(db).big_red_switch(big_red_switch)


# Enable/disable PFC WD PFC_STAT_HISTORY mode
class PfcStatHistory(object):
    @cli.command('pfc_stat_history')
    @click.argument('pfc_stat_history', type=click.Choice(['enable', 'disable']))
    @click.argument('ports', nargs=-1)
    @_pass_writer_db
    def pfc_stat_history(db, pfc_stat_history, ports):
        """ Enable/disable PFC Historical Statistics mode on ports"""
        PfcwdCli(db).pfc_stat_history(pfc_stat_history, ports)


def get_pfcwd_clis():
    cli.add_command(Global().global_config)
    cli.add_command(PfcStatHistory().pfc_stat_history)
    cli.add_command(BigRedSwitch().big_red_switch)
    cli.add_command(CounterPoll().counter_poll)
    cli.add_command(StartDefault().start_default)
    cli.add_command(Stop().stop)
    cli.add_command(Interval().interval)
    cli.add_command(Start().start)
    cli.add_command(Show().show)
    return cli


if __name__ == '__main__':
    cli = get_pfcwd_clis()
    cli()
