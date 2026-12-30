import os
from unittest import mock

import jsonpatch
import pytest
from click.testing import CliRunner
from jsonpatch import JsonPatchConflict

import config.main as config
import show.main as show
from generic_config_updater.change_applier import ChangeApplier
from generic_config_updater.gu_common import GenericConfigUpdaterError, JsonChange
from generic_config_updater.services_validator import pmon_daemon_validator
from utilities_common.db import Db

TABLE = 'PMON_DAEMON'
STATE_TABLE = 'PMON_DAEMON_TABLE'
APPLY = 'Restart pmon to apply: sudo systemctl restart pmon'


def state(implementation, source, platform_api='', reason='', read=None):
    """A STATE_DB row; read is the PMON_DAEMON entry pmon read when it started."""
    read = read or {}
    return {'implementation': implementation, 'platform_api': platform_api, 'source': source, 'reason': reason,
            'config_db_implementation': read.get('implementation', ''),
            'config_db_platform_api': read.get('platform_api', '')}


# What pmon reports on a DualToR switch whose platform runs psud in Rust.
RUNNING = {
    'psud': state('rust', 'platform', 'native'),
    'thermalctld': state('python', 'default'),
    'ycabled': state('python', 'default'),
}


def make_db(running=RUNNING, configured=None):
    db = Db()
    for daemon, fields in running.items():
        for field, value in fields.items():
            db.db.set(db.db.STATE_DB, '{}|{}'.format(STATE_TABLE, daemon), field, value)
    for daemon, entry in (configured or {}).items():
        db.cfgdb.set_entry(TABLE, daemon, entry)
    return db


class TestConfigPmonDaemon(object):

    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = '1'

    @classmethod
    def teardown_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = '0'

    def invoke(self, db, *args, input=None):
        return CliRunner().invoke(config.config.commands['pmon-daemon'], list(args), obj=db, input=input)

    def test_implementation(self):
        db = make_db()
        result = self.invoke(db, 'implementation', 'ycabled', 'rust')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry(TABLE, 'ycabled') == {'implementation': 'rust'}
        assert result.output == 'ycabled: implementation set to rust\n' + APPLY + '\n'

    def test_implementation_keeps_the_platform_api(self):
        db = make_db(configured={'psud': {'platform_api': 'pyo3'}})
        result = self.invoke(db, 'implementation', 'psud', 'python')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry(TABLE, 'psud') == {'implementation': 'python', 'platform_api': 'pyo3'}

    def test_all(self):
        db = make_db()
        result = self.invoke(db, 'implementation', 'all', 'rust')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_table(TABLE) == {name: {'implementation': 'rust'} for name in RUNNING}
        # ycabled has no platform API to choose.
        result = self.invoke(db, 'platform-api', 'all', 'pyo3')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_table(TABLE) == {
            'psud': {'implementation': 'rust', 'platform_api': 'pyo3'},
            'thermalctld': {'implementation': 'rust', 'platform_api': 'pyo3'},
            'ycabled': {'implementation': 'rust'},
        }

    def test_default_removes_the_field_then_the_entry(self):
        db = make_db(configured={'psud': {'implementation': 'python', 'platform_api': 'pyo3'}})
        result = self.invoke(db, 'implementation', 'psud', 'default')
        assert result.exit_code == 0, result.output
        assert result.output == "psud: implementation set to the platform's choice\n" + APPLY + '\n'
        assert db.cfgdb.get_entry(TABLE, 'psud') == {'platform_api': 'pyo3'}
        result = self.invoke(db, 'platform-api', 'psud', 'default')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_table(TABLE) == {}

    def test_default_without_an_entry(self):
        db = make_db()
        result = self.invoke(db, 'implementation', 'psud', 'default')
        assert result.exit_code == 0, result.output
        assert result.output == 'No PMON_DAEMON entry sets implementation: nothing to change\n'

    def test_default_all_includes_daemons_pmon_does_not_switch(self):
        db = make_db(configured={'xcvrd': {'implementation': 'rust'}, 'ycabled': {'implementation': 'rust'}})
        result = self.invoke(db, 'implementation', 'all', 'default')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_table(TABLE) == {}

    def test_daemon_pmon_cannot_switch(self):
        db = make_db()
        result = self.invoke(db, 'implementation', 'xcvrd', 'rust')
        assert result.exit_code != 0
        assert 'xcvrd is not a daemon pmon runs and can switch here: choose from psud, thermalctld, ycabled' \
            in result.output
        assert db.cfgdb.get_table(TABLE) == {}

    def test_daemon_not_running(self):
        # pmon reports a configured daemon it does not run without an implementation.
        db = make_db(running=dict(RUNNING, chassisd=state('', 'config_db', reason='not_running')))
        result = self.invoke(db, 'implementation', 'chassisd', 'rust')
        assert result.exit_code != 0
        assert 'chassisd is not a daemon pmon runs' in result.output

    def test_pmon_has_not_reported(self):
        db = make_db(running={})
        result = self.invoke(db, 'implementation', 'ycabled', 'rust')
        assert result.exit_code != 0
        assert 'pmon has not reported a daemon it can switch; is pmon running?' in result.output

    def test_ycabled_has_no_platform_api(self):
        db = make_db()
        result = self.invoke(db, 'platform-api', 'ycabled', 'pyo3')
        assert result.exit_code != 0
        assert 'ycabled has no platform API to choose' in result.output

    def test_native_asks_first(self):
        db = make_db()
        result = self.invoke(db, 'platform-api', 'thermalctld', 'native', input='n\n')
        assert result.exit_code != 0
        assert db.cfgdb.get_table(TABLE) == {}
        result = self.invoke(db, 'platform-api', 'thermalctld', 'native', input='y\n')
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry(TABLE, 'thermalctld') == {'platform_api': 'native'}
        result = self.invoke(db, 'platform-api', 'psud', 'native', '--yes')
        assert result.exit_code == 0, result.output
        assert 'Continue?' not in result.output
        assert db.cfgdb.get_entry(TABLE, 'psud') == {'platform_api': 'native'}

    def test_invalid_implementation(self):
        result = self.invoke(make_db(), 'implementation', 'psud', 'go')
        assert result.exit_code == 2

    @mock.patch('config.pmon_daemon.device_info.is_yang_config_validation_enabled', mock.Mock(return_value=True))
    @mock.patch('config.pmon_daemon.GenericUpdater')
    def test_yang_validation(self, updater):
        """One GCU dry run validates the whole change, which is then written
        without GCU: GCU would run the PMON_DAEMON hook, restarting pmon."""
        db = make_db(configured={'psud': {'platform_api': 'pyo3'}})
        result = self.invoke(db, 'implementation', 'all', 'rust')
        assert result.exit_code == 0, result.output
        updater.return_value.apply_patch.assert_called_once()
        args, kwargs = updater.return_value.apply_patch.call_args
        assert args[0].patch == [{'op': 'add', 'path': '/PMON_DAEMON', 'value': {
            'psud': {'implementation': 'rust', 'platform_api': 'pyo3'},
            'thermalctld': {'implementation': 'rust'},
            'ycabled': {'implementation': 'rust'},
        }}]
        assert kwargs['dry_run'] is True
        assert db.cfgdb.get_table(TABLE) == args[0].patch[0]['value']
        # Removing the last entries removes the table.
        updater.reset_mock()
        result = self.invoke(db, 'implementation', 'all', 'default')
        assert result.exit_code == 0, result.output
        result = self.invoke(db, 'platform-api', 'psud', 'default')
        assert result.exit_code == 0, result.output
        assert updater.return_value.apply_patch.call_args[0][0].patch == [{'op': 'remove', 'path': '/PMON_DAEMON'}]
        assert db.cfgdb.get_table(TABLE) == {}

    @mock.patch('config.pmon_daemon.device_info.is_yang_config_validation_enabled', mock.Mock(return_value=True))
    def test_yang_validation_failure(self):
        for error in (ValueError('invalid'), JsonPatchConflict('conflict'), GenericConfigUpdaterError('failed')):
            db = make_db()
            with mock.patch('config.pmon_daemon.GenericUpdater') as updater:
                updater.return_value.apply_patch.side_effect = error
                result = self.invoke(db, 'implementation', 'ycabled', 'rust')
            assert result.exit_code != 0
            assert 'Invalid ConfigDB. Error: {}'.format(error) in result.output
            assert db.cfgdb.get_table(TABLE) == {}

    @mock.patch('config.pmon_daemon.device_info.is_yang_config_validation_enabled', mock.Mock(return_value=False))
    @mock.patch('config.pmon_daemon.GenericUpdater')
    def test_without_yang_validation(self, updater):
        db = make_db()
        result = self.invoke(db, 'implementation', 'ycabled', 'rust')
        assert result.exit_code == 0, result.output
        updater.assert_not_called()
        assert db.cfgdb.get_entry(TABLE, 'ycabled') == {'implementation': 'rust'}


class TestShowPmonDaemon(object):

    def show(self, db):
        result = CliRunner().invoke(show.cli.commands['pmon-daemon'], [], obj=db)
        assert result.exit_code == 0, result.output
        return result.output

    def test_show(self):
        configured = {'psud': {'implementation': 'rust', 'platform_api': 'pyo3'},
                      'stormond': {'implementation': 'rust'},
                      'xcvrd': {'implementation': 'rust'}}
        db = make_db(
            running=dict(RUNNING,
                         psud=state('rust', 'config_db', 'pyo3', read=configured['psud']),
                         stormond=state('python', 'config_db', reason='rust_not_installed',
                                        read=configured['stormond']),
                         xcvrd=state('', 'config_db', reason='not_switchable', read=configured['xcvrd'])),
            configured=configured)
        assert self.show(db) == '''\
Daemon       Configured    Configured API    Running    Running API    Source     Reason
-----------  ------------  ----------------  ---------  -------------  ---------  ------------------
psud         rust          pyo3              rust       pyo3           config_db
stormond     rust          -                 python     -              config_db  rust_not_installed
thermalctld  -             -                 python     -              default
xcvrd        rust          -                 -          -              config_db  not_switchable
ycabled      -             -                 python     -              default
'''

    def test_show_pending(self):
        pending = ('\nPMON_DAEMON has changed since pmon started.'
                   ' Restart pmon to apply: sudo systemctl restart pmon\n')
        native = {'implementation': 'rust', 'platform_api': 'native'}
        applied = dict(RUNNING, psud=state('rust', 'config_db', 'native', read=native))
        # running, configured now -> pending
        cases = [
            # Entries added since pmon started.
            (RUNNING, {'ycabled': {'implementation': 'rust'}}, True),
            (RUNNING, {'psud': {'platform_api': 'pyo3'}}, True),
            (RUNNING, {'chassisd': {'implementation': 'rust'}}, True),
            # An entry changed, or a field reset to the platform's choice, since.
            (applied, {'psud': {'implementation': 'python', 'platform_api': 'native'}}, True),
            (applied, {'psud': {'implementation': 'rust'}}, True),
            (applied, {}, True),
            # The entries pmon read, whatever it made of them.
            (applied, {'psud': native}, False),
            (dict(RUNNING, ycabled=state('rust', 'config_db', read=native)), {'ycabled': native}, False),
            (dict(RUNNING, xcvrd=state('', 'config_db', reason='not_switchable', read=native)),
             {'xcvrd': native}, False),
            (RUNNING, {}, False),
        ]
        for running, configured, expected in cases:
            output = self.show(make_db(running=running, configured=configured))
            assert output.endswith(pending) == expected, (running, configured)

    def test_show_nothing(self):
        assert self.show(make_db(running={})) == '''\
Daemon    Configured    Configured API    Running    Running API    Source    Reason
--------  ------------  ----------------  ---------  -------------  --------  --------
'''


class TestPmonDaemonValidator(object):

    @mock.patch('generic_config_updater.services_validator._service_restart', return_value=True)
    def test_restarts_pmon_on_change(self, restart):
        old = {'PMON_DAEMON': {'ycabled': {'implementation': 'rust'}}}
        assert pmon_daemon_validator(old, old, None)
        assert pmon_daemon_validator({}, {}, None)
        restart.assert_not_called()
        for upd in ({}, {'PMON_DAEMON': {'ycabled': {'implementation': 'python'}}}):
            assert pmon_daemon_validator(old, upd, None)
        assert restart.call_args_list == [mock.call('pmon'), mock.call('pmon')]

    @mock.patch('generic_config_updater.change_applier.set_config')
    @mock.patch('generic_config_updater.change_applier.get_config_db')
    @mock.patch('generic_config_updater.services_validator._service_restart')
    def test_patch_fails_when_pmon_does_not_restart(self, restart, get_config_db, set_config):
        """Through ChangeApplier and the shipped gcu_services_validator.conf.json."""
        change = JsonChange(jsonpatch.JsonPatch(
            [{'op': 'add', 'path': '/PMON_DAEMON', 'value': {'ycabled': {'implementation': 'rust'}}}]))
        ChangeApplier.updater_conf = None
        try:
            applier = ChangeApplier()
            restart.return_value = True
            assert applier.apply({}, change) == {'PMON_DAEMON': {'ycabled': {'implementation': 'rust'}}}
            restart.return_value = False
            with pytest.raises(GenericConfigUpdaterError, match='Failed to restart pmon to apply PMON_DAEMON'):
                applier.apply({}, change)
        finally:
            ChangeApplier.updater_conf = None
        assert restart.call_args_list == [mock.call('pmon'), mock.call('pmon')]
