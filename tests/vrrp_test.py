import os
from unittest import mock

from click.testing import CliRunner

import config.main as config
from utilities_common.db import Db
import utilities_common.bgp_util as bgp_util


class TestConfigVRRP(object):
    _old_run_bgp_command = None

    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        cls._old_run_bgp_command = bgp_util.run_bgp_command
        bgp_util.run_bgp_command = mock.MagicMock(
            return_value=cls.mock_run_bgp_command())
        print("SETUP")

    @classmethod
    def teardown_class(cls):
        bgp_util.run_bgp_command = cls._old_run_bgp_command
        print("TEARDOWN")

    ''' Tests for VRRPv4 and VRRPv6  '''

    def mock_run_bgp_command():
        return ""

    def test_add_del_vrrp_instance_without_vip(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet60 9.9.9.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet60", "9.9.9.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '9.9.9.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp remove Ethernet60 7
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet60", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert "Ethernet60 dose not configured the vrrp instance 7!" in result.output
        assert result.exit_code != 0

        # config int vrrp add Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')

        # config int vrrp add Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert "Ethernet64 has already configured the vrrp instance 8!" in result.output
        assert result.exit_code != 0

        # config int vrrp add Ethernet60 7
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet60", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '7') in db.cfgdb.get_table('VRRP')

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # config int vrrp remove Ethernet60 7
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet60", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '7') not in db.cfgdb.get_table('VRRP')

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernt64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet2", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernt64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet2", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet60 9.9.9.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet60", "9.9.9.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet60', '9.9.9.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_add_del_vrrp6_instance_without_vip(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 100::64/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "100::64/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '100::64/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet60 99::64/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet60", "99::64/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '99::64/64') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp6 add Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')

        # config int vrrp6 add Ethernet60 7
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernet60", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '7') in db.cfgdb.get_table('VRRP6')

        # config int vrrp6 add Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert "Ethernet64 has already configured the Vrrpv6 instance 8!" in result.output
        assert result.exit_code != 0

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernt64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernet2", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config int vrrp6 remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP6')

        # config int ip remove Ethernet64 100::64/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "100::64/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '100::64/64') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet60 99::64/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet60", "99::64/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet60', '99::64/64') not in db.cfgdb.get_table('INTERFACE')

    def test_add_del_vrrp_instance(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet60 9.9.9.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet60", "9.9.9.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '9.9.9.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet68 8.8.8.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet68", "8.8.8.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '8.8.8.1/24') in db.cfgdb.get_table('INTERFACE')

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernt64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet2", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config int vrrp ip add Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8']

        # config int vrrp ip add Ethernet64 8 10.10.10.16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8', '10.10.10.16']

        # config int vrrp ip add Ethernet68 7 8.8.8.16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "8.8.8.16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '7') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet68', '7']['vip'] == ['8.8.8.16']

        # config int vrrp ip add Ethernet68 7 8.8.8.16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "8.8.8.16"], obj=obj)
        print(result.exit_code, result.output)
        assert "8.8.8.16 has already configured" in result.output
        assert result.exit_code != 0

        # config int vrrp ip add Ethernet68 7 0.0.0.0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "0.0.0.0"], obj=obj)
        print(result.exit_code, result.output)
        assert "IPv4 address 0.0.0.0 is Zero" in result.output
        assert result.exit_code != 0

        # config int vrrp ip add Ethernet68 7 777.256.1.1
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "777.256.1.1"], obj=obj)
        print(result.exit_code, result.output)
        assert "IP address 777.256.1.1 is not valid" in result.output
        assert result.exit_code != 0

        # config int vrrp ip add Ethernet68 7 224.0.0.41
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "224.0.0.41"], obj=obj)
        print(result.exit_code, result.output)
        assert "IP address 224.0.0.41 is multicast" in result.output
        assert result.exit_code != 0

        # config int vrrp ip add Ethernet68 7 8.8.8.6
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "8.8.8.6"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP')['Ethernet68', '7']['vip'] == ['8.8.8.16', '8.8.8.6']

        # config int vrrp ip add Ethernet68 7 6.6.6.7/24
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet68", "7", "6.6.6.7/24"], obj=obj)
        print(result.exit_code, result.output)
        assert "IP address 6.6.6.7/24 must not include a mask." in result.output
        assert result.exit_code != 0
        assert db.cfgdb.get_table('VRRP')['Ethernet68', '7']['vip'] == ['8.8.8.16', '8.8.8.6']

        # config int vrrp ip remove Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.16']

        # config int vrrp ip remove Ethernet64 8 10.10.10.16/24
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet64", "8", "10.10.10.16/24"], obj=obj)
        print(result.exit_code, result.output)
        assert "IP address 10.10.10.16/24 must not include a mask." in result.output
        assert result.exit_code != 0
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.16']

        # config int vrrp ip remove Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert "10.10.10.8 is not configured on the vrrp instance" in result.output
        assert result.exit_code != 0

        # config int vrrp ip remove Ethernet64 8 10.10.10.888
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet64", "8", "10.10.10.888"], obj=obj)
        print(result.exit_code, result.output)
        assert "IP address is not valid:" in result.output
        assert result.exit_code != 0

        # config int vrrp ip remove Ethernet64 8 10.10.10.16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet64", "8", "10.10.10.16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert 'vip' not in db.cfgdb.get_table('VRRP')['Ethernet64', '8']

        # config int vrrp ip add Ethernet64 8 10.10.10.16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.16']

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernt64", "8", "10.10.10.16"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet2", "8", "10.10.10.16"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config int vrrp remove Ethernet60 9
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["remove"],
                               ["Ethernet60", "9", "10.10.10.16"], obj=obj)
        print(result.exit_code, result.output)
        assert "10.10.10.16 is not configured on the vrrp instance" in result.output
        assert result.exit_code != 0

        # Parent IP remove is blocked while Ethernet68 still owns VRRP VIPs
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet68", "8.8.8.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert "Cannot remove IP 8.8.8.1/24 from interface Ethernet68" in result.output
        assert ('Ethernet68', '8.8.8.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp remove Ethernet68 7
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet68", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '7') not in db.cfgdb.get_table('VRRP')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet60 9.9.9.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet60", "9.9.9.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet60', '9.9.9.1/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet68 8.8.8.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet68", "8.8.8.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet68', '8.8.8.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_add_del_vrrp6_instance(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 100::1/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "100::1/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '100::1/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet60 99::1/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet60", "99::1/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet60', '99::1/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet68 88::1/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet68", "88::1/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '88::1/64') in db.cfgdb.get_table('INTERFACE')

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernt64", "8", "100::8"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet2", "8", "100::8"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config int vrrp6 ipv6 add Ethernet64 8 100::8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "100::8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['100::8']

        # config int vrrp6 ipv6 add Ethernet64 8 100::16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "100::16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['100::8', '100::16']

        # config int vrrp6 ipv6 add Ethernet68 7 88::16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet68", "7", "88::16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '7') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet68', '7']['vip'] == ['88::16']

        # config int vrrp6 ipv6 add Ethernet68 7 88::16
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet68", "7", "88::16"], obj=obj)
        print(result.exit_code, result.output)
        assert "88::16 has already configured" in result.output
        assert result.exit_code != 0

        # config int vrrp6 ipv6 add Ethernet68 7 ::
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet68", "7", "::"], obj=obj)
        print(result.exit_code, result.output)
        assert "IPv6 address :: is unspecified" in result.output
        assert result.exit_code != 0

        # config int vrrp6 ipv6 add Ethernet68 7 785h::12
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet68", "7", "785h::12"], obj=obj)
        print(result.exit_code, result.output)
        assert "IP address 785h::12 is not valid" in result.output
        assert result.exit_code != 0

        # config int vrrp6 ipv6 add Ethernet68 7 88::2
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet68", "7", "88::2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP6')['Ethernet68', '7']['vip'] == ['88::16', '88::2']

        # config int vrrp6 ipv6 add Ethernet68 7 88::3/64
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet68", "7", "88::3/64"], obj=obj)
        print(result.exit_code, result.output)
        assert "IPv6 address 88::3/64 must not include a mask." in result.output
        assert result.exit_code != 0
        assert db.cfgdb.get_table('VRRP6')['Ethernet68', '7']['vip'] == ['88::16', '88::2']

        # config int vrrp6 ipv6 remove Ethernet64 8 100::8
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet64", "8", "100::8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['100::16']

        # config int vrrp6 ipv6 remove Ethernet64 8 100::16/64
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet64", "8", "100::16/64"], obj=obj)
        print(result.exit_code, result.output)
        assert "IPv6 address 100::16/64 must not include a mask." in result.output
        assert result.exit_code != 0
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['100::16']

        # config int vrrp6 ipv6 remove Ethernet64 8 100::8
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet64", "8", "100::8"], obj=obj)
        print(result.exit_code, result.output)
        assert "100::8 is not configured on the Vrrpv6 instance 8!" in result.output
        assert result.exit_code != 0

        # config int vrrp6 ipv6 remove Ethernet64 8 100::16
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet64", "8", "100::16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert 'vip' not in db.cfgdb.get_table('VRRP6')['Ethernet64', '8']

        # config int vrrp6 ipv6 add Ethernet64 8 100::16
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
            ["Ethernet64", "8", "100::16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['100::16']

        # config int vrrp6 remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP6')

        # check interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernt64", "8", "100::16"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet2", "8", "100::16"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config int vrrp remove Ethernet60 9
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet60", "9", "100::16"], obj=obj)
        print(result.exit_code, result.output)
        assert "100::16 is not configured on the Vrrpv6 instance 9" in result.output
        assert result.exit_code != 0

        # config int vrrp6 ipv6 remove Ethernet64 8 88cg::2
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["remove"],
            ["Ethernet64", "8", "88cg::2"], obj=obj)
        print(result.exit_code, result.output)
        assert "IPv6 address is not valid:" in result.output
        assert result.exit_code != 0

        # Parent IP remove is blocked while Ethernet68 still owns VRRP6 VIPs
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet68", "88::1/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert "Cannot remove IP 88::1/64 from interface Ethernet68" in result.output
        assert ('Ethernet68', '88::1/64') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp6 remove Ethernet68 7
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet68", "7"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '7') not in db.cfgdb.get_table('VRRP6')

        # config int ip remove Ethernet64 100::1/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "100::1/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '100::1/64') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet60 99::1/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet60", "99::1/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet60', '99::1/64') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet68 88::1/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet68", "88::1/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet68', '88::1/64') not in db.cfgdb.get_table('INTERFACE')

    def test_add_del_vrrp_instance_track_intf(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet72 10.10.10.5/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet72", "10.10.10.5/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet72', '10.10.10.5/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet76 10.10.10.6/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet76", "10.10.10.6/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet76', '10.10.10.6/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet80 10.10.10.7/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet80", "10.10.10.7/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet80', '10.10.10.7/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp ip add Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8']

        # check interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernt64", "8", "Ethernet72", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet2", "8", "Ethernet72", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernt5", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "'track_interface' is not valid." in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet2", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config interface vrrp track_interface add Ethernet64 8 Ethernet72 20
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet72", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet72') in db.cfgdb.get_table('VRRP_TRACK')
        assert db.cfgdb.get_table('VRRP_TRACK')['Ethernet64', '8', 'Ethernet72']['priority_decrement'] == '20'

        # config interface vrrp track_interface add Ethernet64 8 Ethernet76 30
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet76", "30"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet76') in db.cfgdb.get_table('VRRP_TRACK')
        assert db.cfgdb.get_table('VRRP_TRACK')['Ethernet64', '8', 'Ethernet76']['priority_decrement'] == '30'

        # config interface vrrp track_interface add Ethernet64 8 Ethernet76 25
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet76", "25"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet76') in db.cfgdb.get_table('VRRP_TRACK')
        assert db.cfgdb.get_table('VRRP_TRACK')['Ethernet64', '8', 'Ethernet76']['priority_decrement'] == '25'

        # config interface vrrp track_interface add Ethernet64 8 Ethernet80 80
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet80", "80"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config interface vrrp track_interface add Ethernet80 7 Ethernet72 40
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["add"],
            ["Ethernet80", "7", "Ethernet72", "40"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp instance 7 not found on interface Ethernet80" in result.output
        assert result.exit_code != 0

        # config interface vrrp track_interface remove Ethernet64 8 Ethernet76
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernet76"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet76') not in db.cfgdb.get_table('VRRP_TRACK')

        # config interface vrrp track_interface remove Ethernet64 8 Ethernet72
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet72') not in db.cfgdb.get_table('VRRP_TRACK')

        # check interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernt64", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernet2", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernt5"], obj=obj)
        print(result.exit_code, result.output)
        assert "'track_interface' is not valid." in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernet2"], obj=obj)
        print(result.exit_code, result.output)
        assert "Ethernet2 is not configured on the vrrp instance 8" in result.output
        assert result.exit_code != 0

        # config interface vrrp track_interface remove Ethernet80 7 Ethernet72
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp"].commands["track_interface"].commands["remove"],
            ["Ethernet80", "7", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp instance 7 not found on interface Ethernet80" in result.output
        assert result.exit_code != 0

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # config int ip remove Ethernet80 10.10.10.7/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet80", "10.10.10.7/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet80', '10.10.10.7/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet76 10.10.10.6/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet76", "10.10.10.6/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet76', '10.10.10.6/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet72 10.10.10.5/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet72", "10.10.10.5/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet72', '10.10.10.5/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_add_del_vrrp6_instance_track_intf(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 100::64/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "100::64/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '100::64/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet72 100::5/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet72", "100::5/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet72', '100::5/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet76 100::6/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet76", "100::6/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet76', '100::6/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet80 100::7/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet80", "100::7/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet80', '100::7/64') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp6 ipv6 add Ethernet64 8 100::1
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "100::1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['100::1']

        # check interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernt64", "8", "Ethernet", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet2", "8", "Ethernet72", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernt5", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "'track_interface' is not valid." in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet2", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # config interface vrrp6 track_interface add Ethernet80 8 Ethernet72 20
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet80", "8", "Ethernet72", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp6 instance 8 not found on interface Ethernet80" in result.output
        assert result.exit_code != 0

        # config interface vrrp6 track_interface add Ethernet64 8 Ethernet72 20
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet72", "20"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet72') in db.cfgdb.get_table('VRRP6_TRACK')
        assert db.cfgdb.get_table('VRRP6_TRACK')['Ethernet64', '8', 'Ethernet72']['priority_decrement'] == '20'

        # config interface vrrp6 track_interface add Ethernet64 8 Ethernet76 30
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet76", "30"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet76') in db.cfgdb.get_table('VRRP6_TRACK')
        assert db.cfgdb.get_table('VRRP6_TRACK')['Ethernet64', '8', 'Ethernet76']['priority_decrement'] == '30'

        # config interface vrrp6 track_interface add Ethernet64 8 Ethernet80 80
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["add"],
            ["Ethernet64", "8", "Ethernet80", "80"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config interface vrrp6 track_interface remove Ethernet64 8 Ethernet6
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernet76"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet76') not in db.cfgdb.get_table('VRRP6_TRACK')

        # config interface vrrp6 track_interface remove Ethernet64 8 Ethernet72
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8', 'Ethernet72') not in db.cfgdb.get_table('VRRP6_TRACK')

        # config interface vrrp6 track_interface remove Ethernet80 8 Ethernet72
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernet80", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp6 instance 8 not found on interface Ethernet80" in result.output
        assert result.exit_code != 0

        # check interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernt64", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernet2", "8", "Ethernet72"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernt5"], obj=obj)
        print(result.exit_code, result.output)
        assert "'track_interface' is not valid." in result.output
        assert result.exit_code != 0

        # check track_interface_name is valid
        result = runner.invoke(
            config.config.commands["interface"].commands["vrrp6"].commands["track_interface"].commands["remove"],
            ["Ethernet64", "8", "Ethernet2"], obj=obj)
        print(result.exit_code, result.output)
        assert "Ethernet2 is not configured on the vrrp6 instance 8" in result.output
        assert result.exit_code != 0

        # config int vrrp6 remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP6')

        # config int ip remove Ethernet80 100::7/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet80", "100::7/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet80', '100::7/64') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet76 100::6/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet76", "100::6/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet76', '100::6/64') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet72 100::5/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet72", "100::5/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet72', '100::5/64') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet64 100::64/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "100::64/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '100::64/64') not in db.cfgdb.get_table('INTERFACE')

    def test_enable_disable_vrrp_instance_preempt(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp ip add Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["preempt"],
                               ["Ethernt64", "8", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["preempt"],
                               ["Ethernet2", "8", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["preempt"],
                               ["Ethernet64", "9", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp vrrp preempt Ethernet64 8 disabled
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["preempt"],
                               ["Ethernet64", "8", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['preempt'] == 'disabled'

        # config interface vrrp preempt Ethernet64 8 enabled
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["preempt"],
                               ["Ethernet64", "8", "enabled"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['preempt'] == 'enabled'

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_enable_disable_vrrp6_instance_preempt(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10::8/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10::8/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10::8/64') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp6 ipv6 add Ethernet64 8 10::1
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "10::1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['10::1']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["preempt"],
                               ["Ethernt64", "8", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["preempt"],
                               ["Ethernet2", "8", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp6 instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["preempt"],
                               ["Ethernet64", "9", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert "Vrrpv6 instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp6 preempt Ethernet64 8 disabled
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["preempt"],
                               ["Ethernet64", "8", "disabled"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['preempt'] == 'disabled'

        # config interface vrrp6 preempt Ethernet64 8 enabled
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["preempt"],
                               ["Ethernet64", "8", "enabled"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['preempt'] == 'enabled'

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP6')

        # config int ip remove Ethernet64 10::8/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10::8/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10::8/64') not in db.cfgdb.get_table('INTERFACE')

    def test_shutdown_startup_vrrp_instance(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["shutdown"],
                               ["Ethernt64", "8"], obj=obj)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["shutdown"],
                               ["Ethernet2", "8"], obj=obj)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["shutdown"],
                               ["Ethernet64", "9"], obj=obj)
        assert "vrrp instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["shutdown"],
                               ["Ethernet64", "8"], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['admin_status'] == 'down'

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["startup"],
                               ["Ethernet64", "8"], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['admin_status'] == 'up'

    def test_shutdown_startup_vrrp6_instance(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10::8/64"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "10::1"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["shutdown"],
                               ["Ethernt64", "8"], obj=obj)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["shutdown"],
                               ["Ethernet2", "8"], obj=obj)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["shutdown"],
                               ["Ethernet64", "9"], obj=obj)
        assert "Vrrpv6 instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["shutdown"],
                               ["Ethernet64", "8"], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['admin_status'] == 'down'

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["startup"],
                               ["Ethernet64", "8"], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['admin_status'] == 'up'

    def test_config_vrrp_instance_adv_interval(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp ip add Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["adv_interval"],
                               ["Ethernt64", "8", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["adv_interval"],
                               ["Ethernet2", "8", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["adv_interval"],
                               ["Ethernet64", "9", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp vrrp adv_interval Ethernet64 8 2
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["adv_interval"],
                               ["Ethernet64", "8", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['adv_interval'] == '2'

        # config interface vrrp vrrp adv_interval Ethernet64 8 500
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["adv_interval"],
                               ["Ethernet64", "8", "500"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_config_vrrp6_instance_adv_interval(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10::8/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10::8/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10::8/64') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp6 ipv6 add Ethernet64 8 10::1
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "10::1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['10::1']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["adv_interval"],
                               ["Ethernt64", "8", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["adv_interval"],
                               ["Ethernet2", "8", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["adv_interval"],
                               ["Ethernet64", "9", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert "Vrrpv6 instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp6 adv_interval Ethernet64 8 2
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["adv_interval"],
                               ["Ethernet64", "8", "2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['adv_interval'] == '2'

        # config interface vrrp6 adv_interval Ethernet64 8 500
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["adv_interval"],
                               ["Ethernet64", "8", "500"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config int vrrp6 remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP6')

        # config int ip remove Ethernet64 10::8/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10::8/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10::8/64') not in db.cfgdb.get_table('INTERFACE')

    def test_config_vrrp_instance_priority(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp ip add Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["priority"],
                               ["Ethernt64", "8", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["priority"],
                               ["Ethernet2", "8", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["priority"],
                               ["Ethernet64", "9", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp priority Ethernet64 8 150
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["priority"],
                               ["Ethernet64", "8", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['priority'] == '150'

        # config interface vrrp priority Ethernet64 8 256
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["priority"],
                               ["Ethernet64", "8", "256"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_config_vrrp6_instance_priority(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10::8/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10::8/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10::8/64') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp6 ipv6 add Ethernet64 8 10::1
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "8", "10::1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['vip'] == ['10::1']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["priority"],
                               ["Ethernt64", "8", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["priority"],
                               ["Ethernet2", "8", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["priority"],
                               ["Ethernet64", "9", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert "Vrrpv6 instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp6 priority Ethernet64 8 150
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["priority"],
                               ["Ethernet64", "8", "150"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP6')
        assert db.cfgdb.get_table('VRRP6')['Ethernet64', '8']['priority'] == '150'

        # config interface vrrp priority Ethernet64 8 256
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["priority"],
                               ["Ethernet64", "8", "256"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config int vrrp6 remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP6')

        # config int ip remove Ethernet64 10::8/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10::8/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10::8/64') not in db.cfgdb.get_table('INTERFACE')

    def test_config_vrrp_instance_version(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int vrrp ip add Ethernet64 8 10.10.10.8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "8", "10.10.10.8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['vip'] == ['10.10.10.8']

        # check interface_name is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["version"],
                               ["Ethernt64", "8", "3"], obj=obj)
        print(result.exit_code, result.output)
        assert "'interface_name' is not valid" in result.output
        assert result.exit_code != 0

        # check interface is Router interface
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["version"],
                               ["Ethernet2", "8", "3"], obj=obj)
        print(result.exit_code, result.output)
        assert "Router Interface 'Ethernet2' not found" in result.output
        assert result.exit_code != 0

        # check the vrrp instance is valid
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["version"],
                               ["Ethernet64", "9", "3"], obj=obj)
        print(result.exit_code, result.output)
        assert "vrrp instance 9 not found on interface Ethernet64" in result.output
        assert result.exit_code != 0

        # config interface vrrp version Ethernet64 8 3
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["version"],
                               ["Ethernet64", "8", "3"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') in db.cfgdb.get_table('VRRP')
        assert db.cfgdb.get_table('VRRP')['Ethernet64', '8']['version'] == '3'

        # config interface vrrp version Ethernet64 8 1
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["version"],
                               ["Ethernet64", "8", "1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0

        # config int vrrp remove Ethernet64 8
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["remove"],
                               ["Ethernet64", "8"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '8') not in db.cfgdb.get_table('VRRP')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

    def test_ip_remove_vrrp_owned_prefix_v4(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "1.0.0.1/24"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "1.0.0.2/16"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet64", "2"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "2", "1.0.0.10"], obj=obj)
        assert result.exit_code == 0

        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "1.0.0.2/16"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '1.0.0.2/16') not in db.cfgdb.get_table('INTERFACE')
            assert ('Ethernet64', '1.0.0.1/24') in db.cfgdb.get_table('INTERFACE')

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet64", "1.0.0.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert "Cannot remove IP 1.0.0.1/24 from interface Ethernet64" in result.output
        assert "VRRP VIP 1.0.0.10 (VR Id: 2) is associated with this prefix." in result.output
        assert ('Ethernet64', '1.0.0.1/24') in db.cfgdb.get_table('INTERFACE')

    def test_ip_remove_any_address_on_vrrp_owned_prefix_blocked_v4(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        for addr in ["1.0.0.1/24", "1.0.0.2/24"]:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                                   ["Ethernet64", addr], obj=obj)
            assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet64", "2"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "2", "1.0.0.10"], obj=obj)
        assert result.exit_code == 0

        for addr in ["1.0.0.1/24", "1.0.0.2/24"]:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", addr], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code != 0
            assert "Cannot remove IP {} from interface Ethernet64".format(addr) in result.output
            assert "VRRP VIP 1.0.0.10 (VR Id: 2) is associated with this prefix." in result.output

        interface_table = db.cfgdb.get_table('INTERFACE')
        assert ('Ethernet64', '1.0.0.1/24') in interface_table
        assert ('Ethernet64', '1.0.0.2/24') in interface_table

    def test_ip_remove_any_address_on_vrrp_owned_prefix_blocked_v6(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        for addr in ["2001:db8::1/64", "2001:db8::2/64"]:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                                ["Ethernet64", addr], obj=obj)
            assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                            ["Ethernet64", "2"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                            ["Ethernet64", "2", "2001:db8::10"], obj=obj)
        assert result.exit_code == 0

        for addr in ["2001:db8::1/64", "2001:db8::2/64"]:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                ["Ethernet64", addr], obj=obj)
            assert result.exit_code != 0
            assert "Cannot remove IP {} from interface Ethernet64".format(addr) in result.output
            assert "VRRP6 VIP 2001:db8::10 (VR Id: 2) is associated with this prefix." in result.output

        interface_table = db.cfgdb.get_table('INTERFACE')
        assert ('Ethernet64', '2001:db8::1/64') in interface_table
        assert ('Ethernet64', '2001:db8::2/64') in interface_table

    def test_ip_remove_only_covering_prefix_blocked_v4(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "1.0.0.2/16"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["add"],
                               ["Ethernet64", "2"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp"].commands["ip"].commands["add"],
                               ["Ethernet64", "2", "1.0.0.10"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet64", "1.0.0.2/16"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert "Cannot remove IP 1.0.0.2/16 from interface Ethernet64" in result.output
        assert ('Ethernet64', '1.0.0.2/16') in db.cfgdb.get_table('INTERFACE')

    def test_ip_remove_vrrp_owned_prefix_v6(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "2001:db8::1/64"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "2001:db8::2/32"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernet64", "2"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "2", "2001:db8::10"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "2001:db8::2/32"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '2001:db8::2/32') not in db.cfgdb.get_table('INTERFACE')
            assert ('Ethernet64', '2001:db8::1/64') in db.cfgdb.get_table('INTERFACE')

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet64", "2001:db8::1/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert "Cannot remove IP 2001:db8::1/64 from interface Ethernet64" in result.output
        assert "VRRP6 VIP 2001:db8::10 (VR Id: 2) is associated with this prefix." in result.output
        assert ('Ethernet64', '2001:db8::1/64') in db.cfgdb.get_table('INTERFACE')

    def test_ip_remove_v4_allowed_when_only_vrrp6(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "1.0.0.1/24"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Ethernet64", "2001:db8::1/64"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["add"],
                               ["Ethernet64", "2"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["interface"].commands["vrrp6"].commands["ipv6"].commands["add"],
                               ["Ethernet64", "2", "2001:db8::10"], obj=obj)
        assert result.exit_code == 0

        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Ethernet64", "1.0.0.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '1.0.0.1/24') not in db.cfgdb.get_table('INTERFACE')
