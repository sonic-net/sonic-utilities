import os
from unittest import mock

from click.testing import CliRunner
from jsonpatch import JsonPatchConflict

import config.main as config
import show.main as show
from generic_config_updater.services_validator import pmon_daemon_validator
from utilities_common.db import Db

TABLE = 'PMON_DAEMON'
STATE_TABLE = 'PMON_DAEMON_TABLE'
APPLY = 'Restart pmon to apply: sudo systemctl restart pmon'


def state(implementation, source, platform_api='', reason=''):
    return {'implementation': implementation, 'platform_api': platform_api, 'source': source, 'reason': reason}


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

    @mock.patch('config.validated_config_db_connector.device_info.is_yang_config_validation_enabled',
                mock.Mock(return_value=True))
    @mock.patch('config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry',
                mock.Mock(side_effect=ValueError('invalid')))
    def test_yang_validation_failure(self):
        result = self.invoke(make_db(), 'implementation', 'ycabled', 'rust')
        assert result.exit_code != 0
        assert 'Invalid ConfigDB. Error: invalid' in result.output

    @mock.patch('config.validated_config_db_connector.device_info.is_yang_config_validation_enabled',
                mock.Mock(return_value=True))
    @mock.patch('config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry',
                mock.Mock(side_effect=JsonPatchConflict))
    def test_yang_patch_conflict(self):
        result = self.invoke(make_db(), 'implementation', 'ycabled', 'rust')
        assert result.exit_code != 0
        assert 'Invalid ConfigDB' in result.output


class TestShowPmonDaemon(object):

    def show(self, db):
        result = CliRunner().invoke(show.cli.commands['pmon-daemon'], [], obj=db)
        assert result.exit_code == 0, result.output
        return result.output

    def test_show(self):
        db = make_db(
            running=dict(RUNNING,
                         psud=state('rust', 'config_db', 'pyo3'),
                         stormond=state('python', 'config_db', reason='rust_not_installed'),
                         xcvrd=state('', 'config_db', reason='not_switchable')),
            configured={'psud': {'implementation': 'rust', 'platform_api': 'pyo3'},
                        'stormond': {'implementation': 'rust'},
                        'xcvrd': {'implementation': 'rust'}})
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
        # Each entry changed after pmon started.
        cases = [
            {'ycabled': {'implementation': 'rust'}},
            {'psud': {'implementation': 'python'}},
            {'psud': {'platform_api': 'pyo3'}},
        ]
        for configured in cases:
            output = self.show(make_db(configured=configured))
            assert output.endswith('\nPMON_DAEMON has changed since pmon started.'
                                   ' Restart pmon to apply: sudo systemctl restart pmon\n'), configured
        # An entry pmon applied is not pending, nor one it applied to psud.
        db = make_db(running=dict(RUNNING, psud=state('rust', 'config_db', 'native')),
                     configured={'psud': {'implementation': 'rust'}})
        assert 'Restart pmon' not in self.show(db)
        # Nor a platform API pmon ignores, for a daemon that has none to choose.
        db = make_db(running=dict(RUNNING, ycabled=state('rust', 'config_db')),
                     configured={'ycabled': {'implementation': 'rust', 'platform_api': 'native'}})
        assert 'Restart pmon' not in self.show(db)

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

    @mock.patch('generic_config_updater.services_validator._service_restart', return_value=False)
    def test_restart_failure(self, restart):
        assert not pmon_daemon_validator({}, {'PMON_DAEMON': {'psud': {'implementation': 'rust'}}}, None)
