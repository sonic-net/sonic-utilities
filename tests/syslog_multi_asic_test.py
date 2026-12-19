import mock
import os
import pytest
from click.testing import CliRunner
from importlib import reload
from utilities_common.db import Db

show_all_config = """SERVICE    INTERVAL    BURST
---------  ----------  -------
database   200         20000
pmon       100         10000


Namespace asic0:
SERVICE    INTERVAL    BURST
---------  ----------  -------
bgp        111         33333
database   222         22222


Namespace asic1:
SERVICE    INTERVAL    BURST
---------  ----------  -------
bgp        444         44444
database   555         55555
"""

show_global_ns_config = """SERVICE    INTERVAL    BURST
---------  ----------  -------
database   200         20000
pmon       100         10000
"""

show_asic0_ns_config = """Namespace asic0:
SERVICE    INTERVAL    BURST
---------  ----------  -------
bgp        111         33333
database   222         22222
"""

show_all_ns_database_config = """SERVICE    INTERVAL    BURST
---------  ----------  -------
database   200         20000


Namespace asic0:
SERVICE    INTERVAL    BURST
---------  ----------  -------
database   222         22222


Namespace asic1:
SERVICE    INTERVAL    BURST
---------  ----------  -------
database   555         55555
"""

show_global_ns_database_config = """SERVICE    INTERVAL    BURST
---------  ----------  -------
database   200         20000
"""

show_asic0_ns_database_config = """Namespace asic0:
SERVICE    INTERVAL    BURST
---------  ----------  -------
database   222         22222
"""


@pytest.fixture(scope='module')
def setup_cmd_module():
    os.environ['UTILITIES_UNIT_TESTING'] = "2"
    os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"

    # Mock to multi ASIC
    from .mock_tables import mock_multi_asic
    from .mock_tables import dbconnector
    reload(mock_multi_asic)
    dbconnector.load_namespace_config()

    import show.main as show
    import config.main as config
    
    # Refresh syslog module for show and config
    import show.syslog as show_syslog
    reload(show_syslog)
    show.cli.add_command(show_syslog.syslog)
    
    import config.syslog as config_syslog
    reload(config_syslog)
    config.config.add_command(config_syslog.syslog)
    
    yield show, config
    
    # Mock back to single ASIC
    os.environ.pop('UTILITIES_UNIT_TESTING', None)
    os.environ.pop('UTILITIES_UNIT_TESTING_TOPOLOGY', None)
    from .mock_tables import mock_single_asic
    reload(mock_single_asic)
    
    # Refresh syslog module for show and config
    reload(show_syslog)
    show.cli.add_command(show_syslog.syslog)
    
    reload(config_syslog)
    config.config.add_command(config_syslog.syslog)


class TestSyslogRateLimitMultiAsic:
    def test_show_rate_limit_container(self, setup_cmd_module):
        show, _ = setup_cmd_module
        
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["syslog"].commands["rate-limit-container"],
            []
        )
        
        assert result.output == show_all_config
        assert result.exit_code == 0
        
        result = runner.invoke(
            show.cli.commands["syslog"].commands["rate-limit-container"], ["-n", "default"]
        )
        
        assert result.output == show_global_ns_config
        assert result.exit_code == 0
        
        result = runner.invoke(
            show.cli.commands["syslog"].commands["rate-limit-container"], ["-n", "asic0"]
        )
        
        assert result.output == show_asic0_ns_config
        assert result.exit_code == 0
        
        result = runner.invoke(
            show.cli.commands["syslog"].commands["rate-limit-container"], ["database"]
        )
        
        assert result.output == show_all_ns_database_config
        assert result.exit_code == 0
        
        result = runner.invoke(
            show.cli.commands["syslog"].commands["rate-limit-container"], ["database", "-n", "default"]
        )
        
        assert result.output == show_global_ns_database_config
        assert result.exit_code == 0
        
        result = runner.invoke(
            show.cli.commands["syslog"].commands["rate-limit-container"], ["database", "-n", "asic0"]
        )
        
        assert result.output == show_asic0_ns_database_config
        assert result.exit_code == 0

    def test_config_rate_limit_container(self, setup_cmd_module):
        _, config = setup_cmd_module
        
        runner = CliRunner()
        db = Db()
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-container"],
            ["database", "--interval", 1, "--burst", 100], obj=db
        )
        assert result.exit_code == 0
        for cfg_db in db.cfgdb_clients.values():
            data = cfg_db.get_entry('SYSLOG_CONFIG_FEATURE', 'database')
            assert data['rate_limit_burst'] == '100'
            assert data['rate_limit_interval'] == '1'
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-container"],
            ["bgp", "--interval", 1, "--burst", 100], obj=db
        )
        assert result.exit_code == 0
        for namespace, cfg_db in db.cfgdb_clients.items():
            if namespace != '':
                data = cfg_db.get_entry('SYSLOG_CONFIG_FEATURE', 'bgp')
                assert data['rate_limit_burst'] == '100'
                assert data['rate_limit_interval'] == '1'
            else:
                table = cfg_db.get_table('SYSLOG_CONFIG_FEATURE')
                assert 'bgp' not in table
                
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-container"],
            ["pmon", "--interval", 1, "--burst", 100], obj=db
        )
        assert result.exit_code == 0
        for namespace, cfg_db in db.cfgdb_clients.items():
            if namespace == '':
                data = cfg_db.get_entry('SYSLOG_CONFIG_FEATURE', 'pmon')
                assert data['rate_limit_burst'] == '100'
                assert data['rate_limit_interval'] == '1'
            else:
                table = cfg_db.get_table('SYSLOG_CONFIG_FEATURE')
                assert 'pmon' not in table
                
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-container"],
            ["pmon", "--interval", 2, "--burst", 200, "-n", "default"], obj=db
        )
        assert result.exit_code == 0
        cfg_db = db.cfgdb_clients['']
        data = cfg_db.get_entry('SYSLOG_CONFIG_FEATURE', 'pmon')
        assert data['rate_limit_burst'] == '200'
        assert data['rate_limit_interval'] == '2'
        
    @mock.patch('config.syslog.clicommon.run_command', mock.MagicMock(return_value=('', 0)))
    def test_enable_syslog_rate_limit_feature(self, setup_cmd_module):
        _, config = setup_cmd_module
        
        runner = CliRunner()
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['enable'], []
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['enable'],
            ['-n', 'default']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['enable'],
            ['-n', 'asic0']
        )

        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['enable'], ['database']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['enable'], 
            ['database', '-n', 'default']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['enable'], 
            ['database', '-n', 'asic0']
        )
        assert result.exit_code == 0
    
    @mock.patch('config.syslog.clicommon.run_command', mock.MagicMock(return_value=('', 0)))
    def test_disable_syslog_rate_limit_feature(self, setup_cmd_module):
        _, config = setup_cmd_module
        
        runner = CliRunner()
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['disable'], []
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['disable'],
            ['-n', 'default']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['disable'],
            ['-n', 'asic0']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['disable'], ['database']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['disable'], 
            ['database', '-n', 'default']
        )
        assert result.exit_code == 0
        
        result = runner.invoke(
            config.config.commands["syslog"].commands["rate-limit-feature"].commands['disable'], 
            ['database', '-n', 'asic0']
        )
        assert result.exit_code == 0

    @mock.patch('config.syslog.clicommon.run_command')
    def test_config_log_level(self, mock_run, setup_cmd_module):
        _, config = setup_cmd_module
        db = Db()
        runner = CliRunner()

        mock_run.return_value = ('something', 0)
        result = runner.invoke(
            config.config.commands["syslog"].commands["level"],
            ['-i', 'component', '-l', 'DEBUG', '-n', 'asic0'], obj=db
        )
        assert result.exit_code == 0
        cfg_db = db.cfgdb_clients['asic0']
        data = cfg_db.get_entry('LOGGER', 'component')
        assert data.get('LOGLEVEL') == 'DEBUG'

    @mock.patch('config.syslog.clicommon.run_command')
    def test_config_log_level_namespace_without_container(self, mock_run, setup_cmd_module):
        _, config = setup_cmd_module
        db = Db()
        runner = CliRunner()
        cfg_db = db.cfgdb_clients['asic0']
        cfg_db.set_entry('LOGGER', 'refresh1', {'require_manual_refresh': 'true'})
        mock_run.return_value = ('something', 0)

        # No --container/--program/--pid: only CONFIG_DB is updated, no signal is sent
        result = runner.invoke(
            config.config.commands["syslog"].commands["level"],
            ['-i', 'refresh1', '-l', 'DEBUG', '-n', 'asic0'], obj=db
        )
        assert result.exit_code == 0, result.output
        assert cfg_db.get_entry('LOGGER', 'refresh1').get('LOGLEVEL') == 'DEBUG'
        mock_run.assert_not_called()

        # --pid only: SIGHUP goes to the PID, not to a "None0" container
        result = runner.invoke(
            config.config.commands["syslog"].commands["level"],
            ['-i', 'refresh1', '-l', 'INFO', '-n', 'asic0', '--pid', '123'], obj=db
        )
        assert result.exit_code == 0, result.output
        mock_run.assert_called_once_with(['kill', '-s', 'SIGHUP', '123'], return_cmd=True)

        # --container still gets the ASIC suffix
        mock_run.reset_mock()
        result = runner.invoke(
            config.config.commands["syslog"].commands["level"],
            ['-i', 'refresh1', '-l', 'INFO', '-n', 'asic0', '--container', 'swss', '--pid', '123'], obj=db
        )
        assert result.exit_code == 0, result.output
        mock_run.assert_called_once_with(
            ['docker', 'exec', '-i', 'swss0', 'kill', '-s', 'SIGHUP', '123'], return_cmd=True)
