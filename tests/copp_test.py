import argparse
import importlib
import pytest
import os
import logging
import show.main as show
from utilities_common import general, redis_transport
from utilities_common.db import Db
from utilities_common.general import load_module_from_source
from .mock_tables import dbconnector
from unittest.mock import mock_open, patch

from click.testing import CliRunner
from .utils import get_result_and_return_code

test_path = os.path.dirname(os.path.abspath(__file__))
input_path = os.path.join(test_path, "copp_input")
mock_config_path = os.path.join(input_path, "mock_config")
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")

mock_db_path = os.path.join(test_path, "mock_tables")

logger = logging.getLogger(__name__)

# show copp configuration
show_copp_expected_output = """\
TrapId           Trap Group     Action      CBS    CIR  Meter Type    Mode    HW Status
---------------  -------------  --------  -----  -----  ------------  ------  -------------
arp_req          queue4_group2  copy        600    600  packets       sr_tcm  not-installed
arp_resp         queue4_group2  copy        600    600  packets       sr_tcm  not-installed
bgp              queue4_group1  trap       2000   2000  packets       sr_tcm  installed
bgpv6            queue4_group1  trap       2000   2000  packets       sr_tcm  not-installed
dest_nat_miss    queue1_group2  trap        600    600  packets       sr_tcm  not-installed
dhcp             queue4_group3  trap        100    100  packets       sr_tcm  not-installed
dhcpv6           queue4_group3  trap        100    100  packets       sr_tcm  not-installed
eapol            queue4_group1  trap       2000   2000  packets       sr_tcm  not-installed
ip2me            queue1_group1  trap       6000   6000  packets       sr_tcm  not-installed
lacp             queue4_group1  trap       2000   2000  packets       sr_tcm  not-installed
lldp             queue4_group3  trap        100    100  packets       sr_tcm  not-installed
neigh_discovery  queue4_group2  copy        600    600  packets       sr_tcm  not-installed
sample_packet    queue2_group1  trap       1000   1000  packets       sr_tcm  not-installed
src_nat_miss     queue1_group2  trap        600    600  packets       sr_tcm  not-installed
udld             queue4_group3  trap        100    100  packets       sr_tcm  not-installed
"""

# show copp configuration detailed --group queue4_group1
show_copp_detailed_queue4_group1_expected_output = """\
Trap Id(s).................. bgp,bgpv6,lacp,eapol
Trap Action................. trap
Trap Priority............... 4
Queue....................... 4
CBS......................... 2000
CIR......................... 2000
Meter Type.................. packets
Mode........................ sr_tcm
Yellow Action............... forward
Green Action................ forward
Red Action.................. drop
"""

# show copp configuration detailed --group queue1_group3
show_copp_detailed_queue1_group3_expected_output = ""

# show copp configuration detailed --trapid bgp
show_copp_detailed_bgp_trap_expected_output = """\
Trap Group.................. queue4_group1
Trap Action................. trap
Trap Priority............... 4
Queue....................... 4
CBS......................... 2000
CIR......................... 2000
Meter Type.................. packets
Mode........................ sr_tcm
Yellow Action............... forward
Green Action................ forward
Red Action.................. drop
HW Status................... installed
"""

# show copp configuration detailed --trapid neighbor_miss
show_copp_detailed_neighbor_miss_trap_expected_output = ""

# show copp configuration detailed --group queue1_group3 --trapid neighbor_miss
show_copp_detailed_invalid_both_options_expected_output = """\
Either trapid or group must be provided, but not both.
"""

# show copp configuration detailed
show_copp_detailed_invalid_no_option_output = """\
Either trapid or group must be provided.
"""

show_copp_stats_expected_output = """\
Trap Group       Total Pkts    Total Bytes    Green Pkts    Green Bytes  Yellow Pkts    Yellow Bytes    Red Pkts    Red Bytes
-------------  ------------  -------------  ------------  -------------  -------------  --------------  ----------  -----------
default                   5            438             5            438  0              0               0           0
queue4_group1           470         515344           470         515344  0              0               0           0
queue4_group2            32           2464            16           1232  0              0               16          1232
queue4_group3            64           4928            64           4928  N/A            N/A             N/A         N/A
"""  # noqa: E501

show_copp_stats_multi_asic_expected_output = """\
ASIC ID    Trap Group       Total Pkts    Total Bytes    Green Pkts    Green Bytes  Yellow Pkts    Yellow Bytes    Red Pkts    Red Bytes
---------  -------------  ------------  -------------  ------------  -------------  -------------  --------------  ----------  -----------
asic0      default                  10            876            10            876  N/A            N/A             N/A         N/A
asic0      queue4_group1           235         257672           235         257672  N/A            N/A             N/A         N/A
asic0      queue4_group2            16           1232             8            616  N/A            N/A             N/A         N/A
asic1      default                  15           1314            15           1314  N/A            N/A             N/A         N/A
asic1      queue4_group1           300         328800           300         328800  N/A            N/A             N/A         N/A
asic1      queue4_group2            20           1540            10            770  N/A            N/A             N/A         N/A
"""  # noqa: E501

show_copp_stats_asic0_expected_output = """\
ASIC ID    Trap Group       Total Pkts    Total Bytes    Green Pkts    Green Bytes  Yellow Pkts    Yellow Bytes    Red Pkts    Red Bytes
---------  -------------  ------------  -------------  ------------  -------------  -------------  --------------  ----------  -----------
asic0      default                  10            876            10            876  N/A            N/A             N/A         N/A
asic0      queue4_group1           235         257672           235         257672  N/A            N/A             N/A         N/A
asic0      queue4_group2            16           1232             8            616  N/A            N/A             N/A         N/A
"""  # noqa: E501

show_copp_stats_asic1_expected_output = """\
ASIC ID    Trap Group       Total Pkts    Total Bytes    Green Pkts    Green Bytes  Yellow Pkts    Yellow Bytes    Red Pkts    Red Bytes
---------  -------------  ------------  -------------  ------------  -------------  -------------  --------------  ----------  -----------
asic1      default                  15           1314            15           1314  N/A            N/A             N/A         N/A
asic1      queue4_group1           300         328800           300         328800  N/A            N/A             N/A         N/A
asic1      queue4_group2            20           1540            10            770  N/A            N/A             N/A         N/A
"""  # noqa: E501

show_copp_stats_expected_output_after_clear = """\
ASIC ID    Trap Group       Total Pkts    Total Bytes    Green Pkts    Green Bytes  Yellow Pkts    Yellow Bytes    Red Pkts    Red Bytes
---------  -------------  ------------  -------------  ------------  -------------  -------------  --------------  ----------  -----------
asic0      default                   0              0             0              0  N/A            N/A             N/A         N/A
asic0      queue4_group1             0              0             0              0  N/A            N/A             N/A         N/A
asic0      queue4_group2             0              0             0              0  N/A            N/A             N/A         N/A
asic1      default                   0              0             0              0  N/A            N/A             N/A         N/A
asic1      queue4_group1             0              0             0              0  N/A            N/A             N/A         N/A
asic1      queue4_group2             0              0             0              0  N/A            N/A             N/A         N/A
"""  # noqa: E501


def delete_copp_stat_cache():
    """Delete cached COPP stats data for single-ASIC tests"""
    cmd = ['coppstat', '-d']
    get_result_and_return_code(cmd)


class TestCoPP:
    @classmethod
    def setup_class(cls):
        logger.info("Setup class: {}".format(cls.__name__))
        os.environ["PATH"] += os.pathsep + scripts_path
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db')
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db')

        # Path to the mock copp_cfg.json file in the test directory
        cls.mock_copp_cfg_path = os.path.join(mock_config_path, 'mock_copp_cfg.json')

        real_open = open

        # Read the content of the mock copp_cfg.json file
        with open(cls.mock_copp_cfg_path, 'r') as f:
            cls.mock_file_content = f.read()

        # logger.debug("Mock CoPP configuration file content: \n{}".format(cls.mock_file_content))

        # Custom mock function to selectively mock file opens
        def custom_open(file, *args, **kwargs):
            if os.path.basename(file) == 'copp_cfg.json':
                return mock_open(read_data=cls.mock_file_content)(file, *args, **kwargs)
            else:
                return real_open(file, *args, **kwargs)

        # Mock the open function to simulate the file content
        cls.patcher = patch('builtins.open', custom_open)
        cls.patcher.start()
        delete_copp_stat_cache()

    @classmethod
    def teardown_class(cls):
        logger.info("Teardown class: {}".format(cls.__name__))
        delete_copp_stat_cache()
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        dbconnector.dedicated_dbs.clear()
        cls.patcher.stop()

    # ---------- SHOW CoPP ---------- #

    def test_show_copp_configuration(self):
        db = Db()
        runner = CliRunner()

        result = runner.invoke(
            show.cli.commands["copp"].commands["configuration"], obj=db
        )

        logger.debug("\n" + result.output)
        logger.debug(result.exit_code)

        assert result.exit_code == 0
        assert result.output == show_copp_expected_output

    @pytest.mark.parametrize("trap_name", ["neighbor_miss", "bgp"])
    def test_show_copp_configuration_detailed_trap_id(self, trap_name):
        db = Db()
        runner = CliRunner()

        result = runner.invoke(
            show.cli.commands["copp"].commands["configuration"].commands["detailed"],
            ["--trapid", trap_name], obj=db
        )

        logger.debug("\n" + result.output)
        logger.debug(result.exit_code)

        assert result.exit_code == 0
        if trap_name == "bgp":
            assert result.output == show_copp_detailed_bgp_trap_expected_output
        elif trap_name == "neighbor_miss":
            assert result.output == show_copp_detailed_neighbor_miss_trap_expected_output

    @pytest.mark.parametrize("group_name", ["queue4_group1", "queue1_group3"])
    def test_show_copp_configuration_detailed_group(self, group_name):
        db = Db()
        runner = CliRunner()

        result = runner.invoke(
            show.cli.commands["copp"].commands["configuration"].commands["detailed"],
            ["--group", group_name], obj=db
        )

        logger.debug("\n" + result.output)
        logger.debug(result.exit_code)

        assert result.exit_code == 0
        if group_name == "queue4_group1":
            assert result.output == show_copp_detailed_queue4_group1_expected_output
        elif group_name == "queue1_group3":
            assert result.output == show_copp_detailed_queue1_group3_expected_output

    def test_show_copp_configuration_detailed_invalid(self):
        db = Db()
        runner = CliRunner()

        result = runner.invoke(
            show.cli.commands["copp"].commands["configuration"].commands["detailed"],
            ["--group", "queue1_group3", "--trapid", "neighbor_miss"], obj=db
        )

        logger.debug("\n" + result.output)
        logger.debug(result.exit_code)

        assert result.exit_code == 0
        assert result.output == show_copp_detailed_invalid_both_options_expected_output

        result = runner.invoke(
            show.cli.commands["copp"].commands["configuration"].commands["detailed"], obj=db
        )

        logger.debug("\n" + result.output)
        logger.debug(result.exit_code)

        assert result.exit_code == 0
        assert result.output == show_copp_detailed_invalid_no_option_output

    def test_show_copp_stats(self):
        return_code, result = get_result_and_return_code(['coppstat'])
        print(result)
        assert return_code == 0
        assert result == show_copp_stats_expected_output


def delete_copp_cache():
    """Delete cached COPP stats data"""
    cmd = ['coppstat', '-d']
    get_result_and_return_code(cmd)


class TestCoppMultiAsic:
    @classmethod
    def setup_class(cls):
        logger.info("Setup class: {}".format(cls.__name__))
        os.environ["PATH"] += os.pathsep + scripts_path
        os.environ["UTILITIES_UNIT_TESTING"] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()
        delete_copp_cache()

    @classmethod
    def teardown_class(cls):
        logger.info("Teardown class: {}".format(cls.__name__))
        delete_copp_cache()
        os.environ["PATH"] = os.pathsep.join(
            os.environ["PATH"].split(os.pathsep)[:-1]
        )
        os.environ["UTILITIES_UNIT_TESTING"] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()

    def test_show_copp_stats_all_asics(self):
        """Test show copp stats across all ASICs"""
        return_code, result = get_result_and_return_code(['coppstat'])
        print(result)
        assert return_code == 0
        assert result == show_copp_stats_multi_asic_expected_output

    def test_show_copp_stats_asic0(self):
        """Test show copp stats for asic0 only"""
        return_code, result = get_result_and_return_code(['coppstat', '-n', 'asic0'])
        print(result)
        assert return_code == 0
        assert result == show_copp_stats_asic0_expected_output

    def test_show_copp_stats_asic1(self):
        """Test show copp stats for asic1 only"""
        return_code, result = get_result_and_return_code(['coppstat', '-n', 'asic1'])
        print(result)
        assert return_code == 0
        assert result == show_copp_stats_asic1_expected_output

    def test_show_copp_stats_clear(self):
        """Test clear copp stats on multi-ASIC platform"""
        return_code, result = get_result_and_return_code(['coppstat', '-c'])
        assert return_code == 0

        return_code, result = get_result_and_return_code(['coppstat'])
        print(result)
        assert return_code == 0
        assert result == show_copp_stats_expected_output_after_clear


from unittest.mock import patch as _patch  # noqa: E402 (after class for clarity)
import clear.main as _clear_main           # noqa: E402


class TestCoppStatsCapabilityGate:
    @classmethod
    def setup_class(cls):
        os.environ["UTILITIES_UNIT_TESTING"] = "2"

    @classmethod
    def teardown_class(cls):
        os.environ["UTILITIES_UNIT_TESTING"] = "0"

    @pytest.mark.parametrize('action', ['show', 'clear'])
    @pytest.mark.parametrize('use_socket', [False, True])
    def test_copp_capability_uses_cli_transport(self, tmp_path, monkeypatch, action, use_socket):
        policy = tmp_path / 'local.json'
        if use_socket:
            policy.write_text('[{"unix_socket": "/run/redis/redis.sock"}]')
        monkeypatch.setattr(redis_transport, 'REDIS_ENDPOINT_POLICY', policy)
        monkeypatch.delenv('SONIC_REDIS_TRANSPORT', raising=False)
        if action == 'show':
            command = show.cli.commands['copp'].commands['stats']
            command_runner = 'show.copp.clicommon.run_command'
            expected = ['coppstat']
        else:
            command = _clear_main.cli.commands['copp']
            command_runner = 'clear.main.run_command'
            expected = ['coppstat', '-c']

        with _patch.object(general.swsscommon, 'SonicV2Connector') as connector, \
             _patch(command_runner) as run:
            db = connector.return_value
            db.STATE_DB = 'STATE_DB'
            db.get.return_value = 'true'
            result = CliRunner().invoke(command)

        assert result.exit_code == 0, result.output
        connector.assert_called_once_with(use_unix_socket_path=use_socket, namespace='')
        db.connect.assert_called_once_with('STATE_DB')
        db.get.assert_called_once_with('STATE_DB', 'SWITCH_CAPABILITY|switch', 'COPP_POLICER_STATS_CAPABLE')
        run.assert_called_once_with(expected)

    def test_copp_capability_preserves_asic_namespace(self, monkeypatch):
        monkeypatch.setenv('SONIC_REDIS_TRANSPORT', 'unix')
        with _patch.object(general.swsscommon, 'SonicV2Connector') as connector:
            connector.return_value.get.return_value = 'true'
            assert general.is_copp_policer_stats_supported('asic1')
        connector.assert_called_once_with(use_unix_socket_path=True, namespace='asic1')

    def test_show_copp_stats_unsupported_platform(self):
        """When COPP_POLICER_STATS_CAPABLE is false, the CLI prints the
        not-supported message and does NOT invoke coppstat."""
        runner = CliRunner()
        with _patch("show.copp.is_copp_policer_stats_supported", return_value=False), \
             _patch("show.copp.clicommon.run_command") as mock_run:
            result = runner.invoke(show.cli.commands["copp"].commands["stats"])
        assert result.exit_code == 0
        assert "not supported" in result.output
        mock_run.assert_not_called()

    def test_show_copp_stats_supported_platform_invokes_coppstat(self):
        """When the capability is true, the CLI invokes coppstat."""
        runner = CliRunner()
        with _patch("show.copp.is_copp_policer_stats_supported", return_value=True), \
             _patch("show.copp.clicommon.run_command") as mock_run:
            result = runner.invoke(show.cli.commands["copp"].commands["stats"])
        assert result.exit_code == 0
        mock_run.assert_called_once()
        assert mock_run.call_args[0][0] == ["coppstat"]

    def test_show_copp_stats_passes_period(self):
        runner = CliRunner()
        with _patch("show.copp.is_copp_policer_stats_supported", return_value=True), \
             _patch("show.copp.clicommon.run_command") as mock_run:
            result = runner.invoke(show.cli.commands["copp"].commands["stats"], ["-p", "2"])
        assert result.exit_code == 0
        assert mock_run.call_args[0][0][:3] == ["coppstat", "-p", "2"]

    def test_show_copp_stats_rejects_negative_period(self):
        runner = CliRunner()
        with _patch("show.copp.is_copp_policer_stats_supported", return_value=True), \
             _patch("show.copp.clicommon.run_command") as mock_run:
            result = runner.invoke(show.cli.commands["copp"].commands["stats"], ["-p", "-1"])
        assert result.exit_code != 0
        mock_run.assert_not_called()

    def test_clear_copp_unsupported_platform(self):
        """sonic-clear copp gates on the same capability flag."""
        runner = CliRunner()
        with _patch("utilities_common.general.is_copp_policer_stats_supported",
                    return_value=False), \
             _patch("clear.main.run_command") as mock_run:
            result = runner.invoke(_clear_main.cli.commands["copp"])
        assert result.exit_code == 0
        assert "not supported" in result.output
        mock_run.assert_not_called()

    def test_clear_copp_supported_platform_invokes_coppstat(self):
        runner = CliRunner()
        with _patch("utilities_common.general.is_copp_policer_stats_supported",
                    return_value=True), \
             _patch("clear.main.run_command") as mock_run:
            result = runner.invoke(_clear_main.cli.commands["copp"])
        assert result.exit_code == 0
        mock_run.assert_called_once_with(["coppstat", "-c"])


coppstat = load_module_from_source('coppstat', os.path.join(scripts_path, 'coppstat'))


class TestCoppStatsPps:
    @staticmethod
    def _show(period, samples, capsys, poll_interval_ms=0):
        args = argparse.Namespace(period=period, namespace=None, delete=False, clear=False)
        stats = coppstat.CoppStats(args)
        stats.poll_interval_ms = poll_interval_ms
        with _patch.object(coppstat.CoppStats, '_get_stats_from_db', side_effect=samples), \
             _patch.object(coppstat.CoppStats, '_load', return_value=None), \
             _patch.object(coppstat.time, 'sleep') as mock_sleep:
            stats.show()
        return mock_sleep, capsys.readouterr().out.splitlines()

    def test_pps_from_two_samples(self, capsys):
        before = {'': {'default': ['100', '1000'] + ['0'] * 6, 'queue4_group3': ['N/A'] * 8}}
        after = {'': {'default': ['300', '3000'] + ['0'] * 6, 'queue4_group3': ['N/A'] * 8}}
        mock_sleep, out = self._show(2, [before, after], capsys, poll_interval_ms=2000)
        mock_sleep.assert_called_once_with(2)
        assert out[0] == "The rates are calculated within 2 seconds period"
        assert out[1].split()[-1] == "PPS"
        rows = {line.split()[0]: line.split() for line in out[3:]}
        assert rows['default'][1] == '300'
        assert rows['default'][-1] == '100.00/s'
        assert rows['queue4_group3'][-1] == 'N/A'

    def test_period_rounds_up_to_poll_interval(self, capsys):
        before = {'': {'default': ['0'] * 8}}
        after = {'': {'default': ['1000'] + ['0'] * 7}}
        mock_sleep, out = self._show(5, [before, after], capsys)
        mock_sleep.assert_called_once_with(10.0)
        assert out[-1].split()[-1] == '100.00/s'

    def test_pps_counter_reset_is_zero(self, capsys):
        before = {'': {'default': ['500'] + ['0'] * 7}}
        after = {'': {'default': ['20'] + ['0'] * 7}}
        _, out = self._show(10, [before, after], capsys)
        assert out[-1].split()[-1] == '0.00/s'

    def test_no_period_skips_pps(self, capsys):
        sample = {'': {'default': ['300'] + ['0'] * 7}}
        mock_sleep, out = self._show(0, [sample], capsys)
        mock_sleep.assert_not_called()
        assert 'PPS' not in out[0]
