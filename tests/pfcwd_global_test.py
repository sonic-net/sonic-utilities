"""Test GLOBAL PFC watchdog configuration, status, and CLI validation."""

import json
from unittest.mock import patch

import pytest
from click.testing import CliRunner
from swsscommon import swsscommon
from utilities_common.db import Db
from .pfcwd_test import _orig_sonic_get_all


def global_state(self, db_id, key):
    if db_id == 'STATE_DB' and key == 'PFC_WD_STATE_TABLE|PFC_WD':
        return {'RECOVERY_MECHANISM': 'HARDWARE', 'HW_CAPABLE': 'GLOBAL',
                'DETECTION_TIME_MIN': '20', 'DETECTION_TIME_MAX': '7500',
                'RESTORATION_TIME_MIN': '20', 'RESTORATION_TIME_MAX': '4294967295',
                'DLR_PACKET_ACTION': 'drop'}
    return _orig_sonic_get_all(self, db_id, key)


@patch.object(swsscommon.SonicV2Connector, 'get_all', new=global_state)
def test_global_timer_roundtrip_and_remove():
    import pfcwd.main as pfcwd
    runner, db = CliRunner(), Db()
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = runner.invoke(pfcwd.cli.commands['global'],
                               ['set', '--detection-time', '20', '--restoration-time', '20'], obj=db)
        assert result.exit_code == 0, result.output
        result = runner.invoke(pfcwd.cli.commands['show'].commands['config'], ['--json'], obj=db)
        assert result.exit_code == 0, result.output
        data = json.loads(result.output)
        assert str(data['global']['detection_time']) == '20'
        assert data['HW_CAPABLE'] == 'GLOBAL'
        assert data['hw_restoration_time_ms']['max'] == 60000
        # The shared fixture contains a stormed queue. Removal must first refuse it.
        result = runner.invoke(pfcwd.cli.commands['global'], ['remove'], obj=db)
        assert result.exit_code != 0
        with patch.object(pfcwd.PfcwdCli, 'get_stormed_queues', return_value=[]):
            result = runner.invoke(pfcwd.cli.commands['global'], ['remove'], obj=db)
        assert result.exit_code == 0, result.output
        assert 'No queue is watched' in result.output


@patch.object(swsscommon.SonicV2Connector, 'get_all', new=global_state)
@pytest.mark.parametrize('args', [['set'], ['set', '--detection-time', '200'], ['set', '--restoration-time', '200'],
                                  ['set', '--action', 'alert'], ['remove', '--action', 'drop']])
def test_global_invalid_cli_rejected(args):
    import pfcwd.main as pfcwd
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = CliRunner().invoke(pfcwd.cli.commands['global'], args, obj=Db())
    assert result.exit_code != 0


@patch.object(swsscommon.SonicV2Connector, 'get_all', new=global_state)
def test_global_port_values_do_not_use_hardware_range():
    import pfcwd.main as pfcwd
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = CliRunner().invoke(pfcwd.cli.commands['start'],
                                    ['--action', 'alert', '--restoration-time', '400', 'Ethernet0', '200'], obj=Db())
    assert result.exit_code == 0, result.output
    assert 'GLOBAL action' in result.output


@patch.object(swsscommon.SonicV2Connector, 'get_all', new=global_state)
def test_global_show_without_timer():
    import pfcwd.main as pfcwd
    result = CliRunner().invoke(pfcwd.cli.commands['show'].commands['config'], obj=Db())
    assert result.exit_code == 0, result.output
    assert 'Global: not set' in result.output.splitlines()


def test_global_software_warning():
    import pfcwd.main as pfcwd
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = CliRunner().invoke(pfcwd.cli.commands['global'],
                                    ['set', '--detection-time', '200', '--restoration-time', '400'], obj=Db())
    assert result.exit_code == 0, result.output
    assert 'Only HW_CAPABLE GLOBAL' in result.output


def test_global_other_hardware_refused():
    import pfcwd.main as pfcwd
    from .pfcwd_test import _hw_get_all
    with patch.object(swsscommon.SonicV2Connector, 'get_all', new=_hw_get_all), \
         patch('pfcwd.main.os.geteuid', return_value=0):
        result = CliRunner().invoke(pfcwd.cli.commands['global'],
                                    ['set', '--detection-time', '200', '--restoration-time', '400'], obj=Db())
    assert result.exit_code != 0
    assert 'not supported' in result.output


@patch.object(swsscommon.SonicV2Connector, 'get_all', new=global_state)
def test_global_action_only_and_nonroot():
    import pfcwd.main as pfcwd
    runner, db = CliRunner(), Db()
    with patch('pfcwd.main.os.geteuid', return_value=1000):
        result = runner.invoke(pfcwd.cli.commands['global'], ['set', '--action', 'forward'], obj=db)
        assert result.exit_code != 0
        assert 'Root privileges' in result.output
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = runner.invoke(pfcwd.cli.commands['global'], ['set', '--action', 'forward'], obj=db)
        assert result.exit_code == 0, result.output
        result = runner.invoke(pfcwd.cli.commands['show'].commands['config'], ['--json'], obj=db)
        assert json.loads(result.output)['global']['action'] == 'forward'


def test_global_narrow_sai_range_rejected():
    import pfcwd.main as pfcwd

    def narrower(self, db_id, key):
        state = global_state(self, db_id, key)
        if db_id == 'STATE_DB' and key == 'PFC_WD_STATE_TABLE|PFC_WD':
            state['DETECTION_TIME_MIN'] = '100'
        return state

    with patch.object(swsscommon.SonicV2Connector, 'get_all', new=narrower), \
         patch('pfcwd.main.os.geteuid', return_value=0):
        result = CliRunner().invoke(pfcwd.cli.commands['global'],
                                    ['set', '--detection-time', '20', '--restoration-time', '200'], obj=Db())
    assert result.exit_code != 0
    assert '[100-7500]' in result.output


def test_global_software_remove_preserves_poll_interval():
    import pfcwd.main as pfcwd
    runner, db = CliRunner(), Db()
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = runner.invoke(pfcwd.cli.commands['global'],
                               ['set', '--detection-time', '200', '--restoration-time', '400'], obj=db)
        assert result.exit_code == 0
        result = runner.invoke(pfcwd.cli.commands['show'].commands['config'], obj=db)
        assert 'not used on this platform' in result.output
        result = runner.invoke(pfcwd.cli.commands['global'], ['remove'], obj=db)
        assert result.exit_code == 0, result.output
        assert 'Warning' not in result.output
        result = runner.invoke(pfcwd.cli.commands['show'].commands['config'], obj=db)
        assert 'Changed polling interval' in result.output
        assert 'Global:' not in result.output


@pytest.mark.parametrize('args,expected', [
    (['set', '--detection-time', '20', '--restoration-time', '400', '--action', 'forward'],
     ['pfcwd', 'global', 'set', '--detection-time', '20', '--restoration-time', '400', '--action', 'forward']),
    (['remove'], ['pfcwd', 'global', 'remove']),
])
def test_config_global_command_forwards_arguments(args, expected):
    import config.main as config
    with patch('config.main.clicommon.run_command') as run:
        result = CliRunner().invoke(config.config.commands['pfcwd'].commands['global'], args)
    assert result.exit_code == 0, result.output
    run.assert_called_once_with(expected, display_cmd=False)


def test_unavailable_overrides_retained_mode_and_counters():
    import pfcwd.main as pfcwd

    def unavailable(connector, db_id, key):
        state = global_state(connector, db_id, key)
        if db_id == 'STATE_DB' and key == 'PFC_WD_STATE_TABLE|PFC_WD':
            state['HW_CAPABLE'] = 'UNAVAILABLE'
        return state

    runner, db = CliRunner(), Db()
    show = pfcwd.cli.commands['show'].commands
    with patch.object(swsscommon.SonicV2Connector, 'get_all', new=unavailable), \
            patch('pfcwd.main.os.geteuid', return_value=0):
        result = runner.invoke(show['config'], ['--json'], obj=db)
        assert result.exit_code == 0, result.output
        data = json.loads(result.output)
        assert data['mode'] == 'unavailable'
        assert 'hw_detection_time_ms' not in data
        for cmd in ('config', 'stats'):
            result = runner.invoke(show[cmd], obj=db)
            assert result.exit_code == 0, result.output
            assert 'unavailable' in result.output
            assert 'Ethernet0' not in result.output
        assert runner.invoke(show['stats'], ['--check-storm'], obj=db).exit_code == 2
        result = runner.invoke(pfcwd.cli.commands['global'], ['set', '--action', 'drop'], obj=db)
        assert result.exit_code == 1
        assert pfcwd.UNAVAILABLE_REASON in result.output


@pytest.mark.parametrize('capable,expected', [
    ('GLOBAL', ('200', '200', 'drop')),
    (None, ('400', '500', 'forward')),
])
def test_start_default_uses_published_capability(capable, expected):
    from .pfcwd_test import TestPfcwd
    db = Db()
    db.cfgdb.mod_entry('PFC_WD', 'GLOBAL', {'detection_time': '400', 'restoration_time': '500',
                                            'action': 'forward'})
    state = {'RECOVERY_MECHANISM': 'HARDWARE', 'HW_CAPABLE': capable} if capable else {}
    with patch('pfcwd.main.PfcwdCli.get_pfcwd_state', return_value=state) as read_state, \
            patch('pfcwd.main.os.geteuid', return_value=0):
        result = TestPfcwd._run_start_default_with_ports(db, ['Ethernet0'])
    assert result.exit_code == 0, result.output
    read_state.assert_called_once_with()
    entry = db.cfgdb.get_entry('PFC_WD', 'GLOBAL')
    assert tuple(str(entry[k]) for k in ('detection_time', 'restoration_time', 'action')) == expected


@patch.object(swsscommon.SonicV2Connector, 'get_all', new=global_state)
def test_global_hardware_rejects_brs_and_storm_removal():
    import pfcwd.main as pfcwd
    runner, db = CliRunner(), Db()
    with patch('pfcwd.main.os.geteuid', return_value=0):
        result = runner.invoke(pfcwd.cli.commands['big_red_switch'], ['enable'], obj=db)
        assert result.exit_code == 1
        db.cfgdb.mod_entry('PFC_WD', 'GLOBAL', {'BIG_RED_SWITCH': 'enable'})
        result = runner.invoke(pfcwd.cli.commands['global'], ['remove'], obj=db)
        assert result.exit_code == 1
        assert 'stormed' in result.output
