import os
import traceback
from unittest import mock

import pytest
from mock import patch

from click.testing import CliRunner
from jsonpatch import JsonPatchConflict

import config.main as config
import show.main as show
import config.validated_config_db_connector as validated_config_db_connector
from utilities_common.db import Db
import utilities_common.bgp_util as bgp_util

ERROR_MSG = "Error: IP address is not valid"
NOT_EXIST_VLAN_ERROR_MSG ="does not exist"

INVALID_VRF_MSG ="""\
Usage: bind [OPTIONS] <interface_name> <vrf_name>
Try 'bind --help' for help.

Error: VRF Vrf2 does not exist!
"""

INVALID_MGMT_VRF_MSG ="""\
Usage: bind [OPTIONS] <interface_name> <vrf_name>
Try 'bind --help' for help.

Error: VRF mgmt does not exist!
"""

INVALID_VNET_MSG = """\
Usage: bind [OPTIONS] <interface_name> <vrf_name>
Try 'bind --help' for help.

Error: VNET Vnet_2000 does not exist!
"""

class TestConfigIP(object):
    _old_run_bgp_command = None

    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        cls._old_run_bgp_command = bgp_util.run_bgp_command
        bgp_util.run_bgp_command = mock.MagicMock(
            return_value=cls.mock_run_bgp_command())
        print("SETUP")

    ''' Tests for IPv4  '''

    def mock_run_bgp_command():
        return ""

    def test_add_vlan_interface_ipv4(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Vlan100 1.1.1.1/24  
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Vlan100", "1.1.1.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert NOT_EXIST_VLAN_ERROR_MSG in result.output

        # create vlan 4093
        result = runner.invoke(config.config.commands["vlan"].commands["add"], ["4093"], obj=db)
        # config int ip add Vlan4093 1.1.1.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Vlan4093", "1.1.1.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

        # config int ip add Vlan000000000000003 1.1.1.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Vlan000000000000003", "1.1.1.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert NOT_EXIST_VLAN_ERROR_MSG in result.output

        # config int ip add Vlan1.2 1.1.1.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Vlan1.2", "1.1.1.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert NOT_EXIST_VLAN_ERROR_MSG in result.output

        # config int ip add Ethernet12 1.1.1.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Ethernet12", "1.1.1.1/24"],
                obj=obj)
        print(result.exit_code, result.output)
        assert "Interface Ethernet12 is a member of vlan" in result.output

        # config int ip add Ethernet12.10 1.1.1.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Ethernet12.10", "1.1.1.1/24"],
                obj=obj)
        print(result.exit_code, result.output)
        assert "Interface Ethernet12 is a member of vlan" in result.output

        # config int ip add PortChannel1001 1.1.1.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["PortChannel1001", "1.1.1.1/24"],
                obj=obj)
        print(result.exit_code, result.output)
        assert "Interface PortChannel1001 is a member of vlan" in result.output

        # config int ip add PortChannel1001.10 1.1.1.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["PortChannel1001.10", "1.1.1.1/24"],
                obj=obj)
        print(result.exit_code, result.output)
        assert "Interface PortChannel1001 is a member of vlan" in result.output

    def test_add_del_interface_valid_ipv4(self, no_yang_references):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet64", "10.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet64', '10.10.10.1/24') in db.cfgdb.get_table('INTERFACE')

        # config int ip add Ethernet0.10 10.11.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet0.10", "10.11.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet0.10', '10.11.10.1/24') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip add Eth36.10 32.11.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Eth36.10", "32.11.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Eth36.10', '32.11.10.1/24') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip add PortChannel0001.10 32.11.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["PortChannel0001.10", "32.11.10.1/24"],
                obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('PortChannel0001.10', '32.11.10.1/24') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip add Po0001.11 32.11.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Po0001.11", "32.11.10.1/24"],
                obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Po0001.11', '32.11.10.1/24') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip remove Ethernet64 10.10.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet64", "10.10.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet64', '10.10.10.1/24') not in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet0.10 10.11.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet0.10", "10.11.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet0.10', '10.11.10.1/24') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip remove Eth36.10 32.11.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Eth36.10", "32.11.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Eth36.10', '32.11.10.1/24') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Eth36.10", "32.11.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Eth36.10', '32.11.10.1/24') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip remove PortChannel0001.10 10.11.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(
                    config.config.commands["interface"].commands["ip"].commands["remove"],
                    ["PortChannel0001.10", "10.11.10.1/24"],
                    obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('PortChannel0001.10', '10.11.10.1/24') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip remove Po0001.11 32.11.10.1/24
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Po0001.11", "32.11.10.1/24"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Po0001.11', '32.11.10.1/24') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip add vlan1000 10.21.20.1/24 as secondary
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Vlan1000", "10.11.20.1/24", "--secondary"], obj=obj)
        assert result.exit_code == 0
        assert ('Vlan1000', '10.11.20.1/24') in db.cfgdb.get_table('VLAN_INTERFACE')
        assert db.cfgdb.get_table('VLAN_INTERFACE')[('Vlan1000', '10.11.20.1/24')]['secondary'] == "true"

        # config int ip add vlan2000 10.21.20.1/24 as secondary
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Vlan2000", "10.21.20.1/24", "-s"], obj=obj)
        assert result.exit_code == 0
        assert ('Vlan2000', '10.21.20.1/24') in db.cfgdb.get_table('VLAN_INTERFACE')
        assert db.cfgdb.get_table('VLAN_INTERFACE')[('Vlan2000', '10.21.20.1/24')]['secondary'] == "true"

        # config int ip add vlan4000 10.16.20.1/24 as primary and make sure secondary is not present in table
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Vlan4000", "10.16.20.1/24"], obj=obj)
        assert result.exit_code == 0
        assert ('Vlan4000', '10.16.20.1/24') in db.cfgdb.get_table('VLAN_INTERFACE')
        assert 'secondary' not in db.cfgdb.get_table('VLAN_INTERFACE')[('Vlan4000', '10.16.20.1/24')]

        # create vlan 500
        result = runner.invoke(config.config.commands["vlan"].commands["add"], ["500"], obj=db)
        # config int ip add vlan500 10.21.20.1/24 as secondary - should fail as vlan500 is not added in table
        ERR_MSG = "Error: Primary for the interface Vlan500 is not set, so skipping adding the interface"
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"],
                               ["Vlan500", "10.21.20.1/24", "--secondary"], obj=obj)
        assert result.exit_code != 0
        assert ERR_MSG in result.output

    def test_add_interface_invalid_ipv4(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet64 10000.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet64", "10000.10.10.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert ERROR_MSG in result.output

    def test_add_interface_ipv4_invalid_mask(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet64 10.10.10.1/37
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet64", "10.10.10.1/37"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert ERROR_MSG in result.output

    def test_add_interface_ipv4_with_leading_zeros(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet68 10.10.10.002/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet68", "10.10.10.0002/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert ERROR_MSG in result.output

    def test_ip_add_on_interface_which_is_member_of_portchannel(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet32 100.10.10.1/24
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet32", "100.10.10.1/24"], obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Ethernet32 is configured as a member of portchannel.' in result.output

        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Ethernet32.10", "100.10.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Ethernet32 is configured as a member of portchannel.' in result.output

        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Eth32.10", "100.10.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Ethernet32 is configured as a member of portchannel.' in result.output

    def test_ip_add_on_interface_with_no_port(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        # config int ip add Ethernet51 100.10.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Ethernet51", "100.10.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Interface Ethernet51 does not exist' in result.output

        # config int ip add Ethernet51.10 100.10.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Ethernet51.10", "100.10.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Interface Ethernet51.10 does not exist' in result.output

        # config int ip add Eth51.10 32.11.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Eth51.10", "32.11.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Interface Eth51.10 does not exist' in result.output

        # config int ip add PortChanne51.10 32.11.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["PortChannel51.10", "32.11.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Interface PortChannel51.10 does not exist' in result.output

        # config int ip add Po51.10 32.11.10.1/24
        result = runner.invoke(
                config.config.commands["interface"].commands["ip"].commands["add"],
                ["Po51.10", "32.11.10.1/24"],
                obj=obj)
        assert result.exit_code != 0
        print(result.output)
        print(result.exit_code)
        assert 'Error: Interface Po51.10 does not exist' in result.output


    '''  Tests for IPv6 '''

    def test_add_del_interface_valid_ipv6(self, no_yang_references):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet72 2001:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet72", "2001:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet72', '2001:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34') in db.cfgdb.get_table('INTERFACE')

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet0.10", "1010:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet0.10', '1010:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Eth36.10", "3210:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Eth36.10', '3210:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        # config int ip remove Ethernet72 2001:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet72", "2001:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet72', '2001:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34') not in db.cfgdb.get_table('INTERFACE')

        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet0.10", "1010:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet0.10', '1010:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Eth36.10", "3210:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Eth36.10', '3210:1db8:11a3:19d7:1f34:8a2e:17a0:765d/34') not in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

    def test_del_interface_case_sensitive_ipv6(self, no_yang_references):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        obj['config_db'].set_entry('INTERFACE', ('Ethernet72', 'FC00::1/126'), {})
        assert ('Ethernet72', 'FC00::1/126') in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet72 FC00::1/126
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet72", "FC00::1/126"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet72', 'FC00::1/126') not in db.cfgdb.get_table('INTERFACE')

    def test_add_interface_invalid_ipv6(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet72 20001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/34
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet72", "20001:0db8:11a3:19d7:1f34:8a2e:17a0:765d/34"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert ERROR_MSG in result.output

    def test_add_interface_ipv6_invalid_mask(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet72 2001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/200
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet72", "2001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/200"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert ERROR_MSG in result.output

    def test_add_del_interface_ipv6_with_leading_zeros(self, no_yang_references):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet68 2001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/34
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet68", "2001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/34"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '2001:db8:11a3:9d7:1f34:8a2e:7a0:765d/34') in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet68 2001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/34
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet68", "2001:0db8:11a3:09d7:1f34:8a2e:07a0:765d/34"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet68', '2001:db8:11a3:9d7:1f34:8a2e:7a0:765d/34') not in db.cfgdb.get_table('INTERFACE')

    def test_add_del_interface_shortened_ipv6_with_leading_zeros(self, no_yang_references):
        db = Db()
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # config int ip add Ethernet68 3000::001/64
        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["add"], ["Ethernet68", "3000::001/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Ethernet68', '3000::1/64') in db.cfgdb.get_table('INTERFACE')

        # config int ip remove Ethernet68 3000::001/64
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"], ["Ethernet68", "3000::001/64"], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert mock_run_command.call_count == 1
            assert ('Ethernet68', '3000::1/64') not in db.cfgdb.get_table('INTERFACE')

    @pytest.mark.parametrize("operation", ["remove", "unbind", "del"])
    def test_referenced_loopback_survives_implicit_deletion(self, empty_config_db, operation):
        db = empty_config_db.cfgdb
        obj = {"config_db": db, "namespace": ""}
        db.set_entry("VRF", "Vrf1", {"NULL": "NULL"})
        binding = {"vrf_name": "Vrf1"} if operation != "remove" else {"NULL": "NULL"}
        db.set_entry("LOOPBACK_INTERFACE", "Loopback1", binding)
        address = ("Loopback1", "2001:0DB8::1/128")
        db.set_entry("LOOPBACK_INTERFACE", address, {"NULL": "NULL"})
        db.set_entry("NTP", "global", {"src_intf": ["Loopback1"]})
        interface = config.config.commands["interface"].commands
        command, args = {
            "remove": (interface["ip"].commands["remove"], ["Loopback1", "2001:db8::1/128"]),
            "unbind": (interface["vrf"].commands["unbind"], ["Loopback1"]),
            "del": (config.config.commands["vrf"].commands["del"], ["Vrf1"]),
        }[operation]

        with mock.patch("utilities_common.cli.run_command") as flush, mock.patch.object(db, "set_entry") as write:
            result = CliRunner().invoke(command, args, obj=obj)
        assert result.exit_code == 2, result.output
        assert "/NTP/global/src_intf/0" in result.output
        assert "/LOOPBACK_INTERFACE/" not in result.output
        flush.assert_not_called()
        write.assert_not_called()

        db.set_entry("NTP", "global", None)
        with mock.patch("utilities_common.cli.run_command"):
            result = CliRunner().invoke(command, args, obj=obj)
        assert result.exit_code == 0, result.output
        assert not db.get_keys("LOOPBACK_INTERFACE")

    def test_keep_referenced_loopback_on_ip_removal_and_bind(self, empty_config_db):
        db = empty_config_db.cfgdb
        obj = {"config_db": db, "namespace": ""}
        db.set_entry("VRF", "Vrf1", {"NULL": "NULL"})
        db.set_entry("LOOPBACK_INTERFACE", "Loopback1", {"NULL": "NULL"})
        db.set_entry("NTP", "global", {"src_intf": ["Loopback1"]})
        for prefix in ("10.0.0.1/32", "2001:db8::1/128"):
            db.set_entry("LOOPBACK_INTERFACE", ("Loopback1", prefix), {"NULL": "NULL"})
        interface = config.config.commands["interface"].commands
        runner = CliRunner()
        with mock.patch("utilities_common.cli.run_command"):
            result = runner.invoke(interface["ip"].commands["remove"], ["Loopback1", "10.0.0.1/32"], obj=obj)
        assert result.exit_code == 0, result.output
        assert ("Loopback1", "2001:db8::1/128") in db.get_keys("LOOPBACK_INTERFACE")

        with mock.patch.object(config, "SonicV2Connector") as state:
            state.return_value.exists.return_value = False
            result = runner.invoke(interface["vrf"].commands["bind"], ["Loopback1", "Vrf1"], obj=obj)
        assert result.exit_code == 0, result.output
        assert db.get_table("LOOPBACK_INTERFACE") == {"Loopback1": {"vrf_name": "Vrf1"}}

    def test_bind_stops_before_address_removal_on_lookup_error(self, empty_config_db):
        db = empty_config_db.cfgdb
        db.set_entry("VRF", "Vrf1", {"NULL": "NULL"})
        db.set_entry("LOOPBACK_INTERFACE", "Loopback1", {"NULL": "NULL"})
        db.set_entry("LOOPBACK_INTERFACE", ("Loopback1", "10.0.0.1/32"), {"NULL": "NULL"})
        db.set_entry("NTP", "global", {"src_intf": ["Loopback99"]})
        command = config.config.commands["interface"].commands["vrf"].commands["bind"]
        with mock.patch.object(db, "set_entry") as write:
            result = CliRunner().invoke(command, ["Loopback1", "Vrf1"], obj={"config_db": db, "namespace": ""})
        assert result.exit_code == 2, result.output
        assert "failed to check YANG references" in result.output
        write.assert_not_called()

    def test_remove_last_vlan_ip_with_dhcp_servers(self, empty_config_db):
        db = empty_config_db
        db.cfgdb.set_entry("VLAN", "Vlan1000", {"vlanid": "1000", "dhcp_servers": [
            "192.0.0.1", "192.0.0.2", "192.0.0.3", "192.0.0.4"]})
        db.cfgdb.set_entry("VLAN_INTERFACE", "Vlan1000", {"NULL": "NULL"})
        for prefix in ("192.168.0.1/21", "fc02:1000::1/64"):
            db.cfgdb.set_entry("VLAN_INTERFACE", ("Vlan1000", prefix), {"NULL": "NULL"})
        db.cfgdb.set_entry("DHCP_RELAY", "Vlan1000", {"dhcpv6_servers": ["fc02:2000::1"]})
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}
        remove = config.config.commands["interface"].commands["ip"].commands["remove"]

        # Legacy DHCP servers in the VLAN entry need an IP of their address family
        vlan = db.cfgdb.get_entry('VLAN', 'Vlan1000')
        vlan['dhcpv6_servers'] = ['fc02:2000::1']
        db.cfgdb.set_entry('VLAN', 'Vlan1000', vlan)
        for ip, version, servers in (("192.168.0.1/21", 4, "192.0.0.1 192.0.0.2 192.0.0.3 192.0.0.4"),
                                     ("fc02:1000::1/64", 6, "fc02:2000::1")):
            with mock.patch('utilities_common.cli.run_command') as mock_run_command:
                result = runner.invoke(remove, ["Vlan1000", ip], obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code != 0
            assert "Cannot leave interface Vlan1000 without an IPv{} address, legacy DHCP servers are still " \
                   "configured, remove them first: config vlan dhcp_relay del 1000 {} --relay-type legacy".format(
                       version, servers) in result.output
            assert mock_run_command.call_count == 0
            assert ('Vlan1000', ip) in db.cfgdb.get_table('VLAN_INTERFACE')

        # SONiC DHCPv6 relay servers (DHCP_RELAY) do not need an IPv6 address
        vlan.pop('dhcpv6_servers')
        db.cfgdb.set_entry('VLAN', 'Vlan1000', vlan)
        assert db.cfgdb.get_entry('DHCP_RELAY', 'Vlan1000')
        with mock.patch('utilities_common.cli.run_command'):
            result = runner.invoke(remove, ["Vlan1000", "fc02:1000::1/64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Vlan1000', 'fc02:1000::1/64') not in db.cfgdb.get_table('VLAN_INTERFACE')

        # Another IPv4 address keeps the legacy DHCPv4 servers valid
        db.cfgdb.set_entry('VLAN_INTERFACE', ('Vlan1000', '10.0.0.1/24'), {"NULL": "NULL"})
        with mock.patch('utilities_common.cli.run_command'):
            result = runner.invoke(remove, ["Vlan1000", "192.168.0.1/21"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Vlan1000', '192.168.0.1/21') not in db.cfgdb.get_table('VLAN_INTERFACE')

        # SONiC DHCPv4 relay servers (DHCPV4_RELAY) do not need an IPv4 address
        vlan.pop('dhcp_servers')
        db.cfgdb.set_entry('VLAN', 'Vlan1000', vlan)
        db.cfgdb.set_entry('DHCPV4_RELAY', 'Vlan1000', {'dhcpv4_servers': ['192.0.2.1']})
        with mock.patch('utilities_common.cli.run_command'):
            result = runner.invoke(remove, ["Vlan1000", "10.0.0.1/24"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Vlan1000', '10.0.0.1/24') not in db.cfgdb.get_table('VLAN_INTERFACE')

    @pytest.mark.parametrize("operation,field,server,prefix", [
        ("bind", "dhcp_servers", "192.0.2.10", None),
        ("bind", "dhcpv6_servers", "2001:db8::10", None),
        ("bind", "dhcp_servers", "192.0.2.10", "2001:db8::1/64"),
        ("unbind", "dhcpv6_servers", "2001:db8::10", None),
        ("del", "dhcp_servers", "192.0.2.10", None),
    ])
    def test_vrf_change_checks_missing_dhcp_address_family(self, empty_config_db, operation, field, server, prefix):
        db = empty_config_db.cfgdb
        db.set_entry("VRF", "Vrf1", {"NULL": "NULL"})
        db.set_entry("VLAN", "Vlan100", {"vlanid": "100", field: [server]})
        if operation != "bind":
            db.set_entry("VLAN_INTERFACE", "Vlan100", {"vrf_name": "Vrf1"})
        if prefix:
            db.set_entry("VLAN_INTERFACE", "Vlan100", {"NULL": "NULL"})
            db.set_entry("VLAN_INTERFACE", ("Vlan100", prefix), {"NULL": "NULL"})

        vrf = config.config.commands["interface"].commands["vrf"]
        command, args = {
            "bind": (vrf.commands["bind"], ["Vlan100", "Vrf1"]),
            "unbind": (vrf.commands["unbind"], ["Vlan100"]),
            "del": (config.config.commands["vrf"].commands["del"], ["Vrf1"]),
        }[operation]
        with mock.patch.object(db, "set_entry") as write, mock.patch.object(config, "SonicV2Connector") as state:
            state.return_value.exists.return_value = False
            result = CliRunner().invoke(command, args, obj={"config_db": db, "namespace": ""})
        assert result.exit_code == 2, result.output
        assert f"config vlan dhcp_relay del 100 {server} --relay-type legacy" in result.output
        write.assert_not_called()

    def test_vrf_bind_unbind_del_vlan_with_dhcp_servers(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb, 'namespace': db.db.namespace}
        error = "Cannot leave interface Vlan1000 without an IPv4 address"

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"],
                               ["Vlan1000", "Vrf1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert error in result.output
        assert 'vrf_name' not in db.cfgdb.get_entry('VLAN_INTERFACE', 'Vlan1000')

        db.cfgdb.mod_entry('VLAN_INTERFACE', 'Vlan1000', {'vrf_name': 'Vrf1'})
        for command, args in ((config.config.commands["interface"].commands["vrf"].commands["unbind"], ["Vlan1000"]),
                              (config.config.commands["vrf"].commands["del"], ["Vrf1"])):
            result = runner.invoke(command, args, obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code != 0
            assert error in result.output
            assert db.cfgdb.get_entry('VLAN_INTERFACE', 'Vlan1000').get('vrf_name') == 'Vrf1'
            assert ('Vlan1000', '192.168.0.1/21') in db.cfgdb.get_table('VLAN_INTERFACE')

    def test_vrf_del_reports_all_dhcp_relay_problems(self, empty_config_db):
        runner = CliRunner()
        db = empty_config_db
        obj = {'config_db': db.cfgdb, 'namespace': db.db.namespace}

        db.cfgdb.set_entry('VRF', 'Vrf1', {'NULL': 'NULL'})
        db.cfgdb.set_entry('VLAN', 'Vlan1000', {
            'vlanid': '1000', 'dhcp_servers': ['192.0.0.1', '192.0.0.2', '192.0.0.3', '192.0.0.4'],
            'dhcpv6_servers': ['fc02:2000::1']
        })
        db.cfgdb.set_entry('VLAN_INTERFACE', 'Vlan1000', {'vrf_name': 'Vrf1'})
        for prefix in ('192.168.0.1/21', 'fc02:1000::1/64'):
            db.cfgdb.set_entry('VLAN_INTERFACE', ('Vlan1000', prefix), {'NULL': 'NULL'})
        db.cfgdb.set_entry('VLAN', 'Vlan2000', {'vlanid': '2000'})
        db.cfgdb.set_entry('DHCPV4_RELAY', 'Vlan2000', {
            'dhcpv4_servers': ['192.0.2.1'],
            'source_interface': 'Vlan1000',
            'server_vrf': 'Vrf1',
            'link_selection': 'enable',
            'vrf_selection': 'enable',
            'server_id_override': 'enable'
        })

        result = runner.invoke(config.config.commands["vrf"].commands["del"], ["Vrf1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert ("Error: Cannot leave interface Vlan1000 without an IPv4 address, legacy DHCP servers are still "
                "configured, remove them first: config vlan dhcp_relay del 1000 192.0.0.1 192.0.0.2 192.0.0.3 "
                "192.0.0.4 --relay-type legacy\n"
                "Cannot leave interface Vlan1000 without an IPv6 address, legacy DHCP servers are still "
                "configured, remove them first: config vlan dhcp_relay del 1000 fc02:2000::1 --relay-type legacy\n"
                "Cannot remove Vrf1. Remove these references first:\n"
                "/DHCPV4_RELAY/Vlan2000/server_vrf\n") in result.output
        assert 'Vrf1' in db.cfgdb.get_table('VRF')
        assert ('Vlan1000', '192.168.0.1/21') in db.cfgdb.get_table('VLAN_INTERFACE')

    def test_remove_loopback_used_as_dhcpv4_relay_source_interface(self, empty_config_db):
        db = empty_config_db
        db.cfgdb.set_entry("VRF", "Vrf1", {"NULL": "NULL"})
        db.cfgdb.set_entry("VLAN", "Vlan1000", {"vlanid": "1000"})
        runner = CliRunner()
        obj = {'config_db': db.cfgdb, 'namespace': db.db.namespace}
        error = "Remove these references first:\n/DHCPV4_RELAY/Vlan1000/source_interface\n"
        db.cfgdb.set_entry('LOOPBACK_INTERFACE', 'Loopback1', {})
        db.cfgdb.set_entry('LOOPBACK_INTERFACE', ('Loopback1', '10.10.10.10/32'), {})
        db.cfgdb.set_entry('DHCPV4_RELAY', 'Vlan1000', {'dhcpv4_servers': ['192.0.2.1'],
                                                        'source_interface': 'Loopback1'})

        # Removing the last IP of a Loopback that is not bound to a VRF deletes the Loopback
        with mock.patch('utilities_common.cli.run_command') as mock_run_command:
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Loopback1", "10.10.10.10/32"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert error in result.output
        assert mock_run_command.call_count == 0
        assert ('Loopback1', '10.10.10.10/32') in db.cfgdb.get_table('LOOPBACK_INTERFACE')

        # Unbinding the VRF and deleting the VRF delete a bound Loopback
        db.cfgdb.mod_entry('LOOPBACK_INTERFACE', 'Loopback1', {'vrf_name': 'Vrf1'})
        for command, args in ((config.config.commands["interface"].commands["vrf"].commands["unbind"], ["Loopback1"]),
                              (config.config.commands["vrf"].commands["del"], ["Vrf1"])):
            result = runner.invoke(command, args, obj=obj)
            print(result.exit_code, result.output)
            assert result.exit_code != 0
            assert error in result.output
            assert db.cfgdb.get_entry('LOOPBACK_INTERFACE', 'Loopback1').get('vrf_name') == 'Vrf1'

        # Removing the last IP of a Loopback bound to a VRF keeps the Loopback
        with mock.patch('utilities_common.cli.run_command'):
            result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                                   ["Loopback1", "10.10.10.10/32"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Loopback1', '10.10.10.10/32') not in db.cfgdb.get_table('LOOPBACK_INTERFACE')
        assert db.cfgdb.get_entry('LOOPBACK_INTERFACE', 'Loopback1').get('vrf_name') == 'Vrf1'

        # Binding a Loopback to another VRF deletes its entry and adds it back, so the Loopback stays
        db.cfgdb.set_entry('VRF', 'Vrf2', {})
        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"],
                               ["Loopback1", "Vrf2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_entry('LOOPBACK_INTERFACE', 'Loopback1').get('vrf_name') == 'Vrf2'

    def test_vnet_del_vlan_with_dhcp_servers(self, empty_config_db):
        runner = CliRunner()
        db = empty_config_db
        db.cfgdb.set_entry("VLAN", "Vlan1000", {"vlanid": "1000", "dhcp_servers": ["192.0.2.1"]})
        db.cfgdb.set_entry("VLAN_INTERFACE", "Vlan1000", {"NULL": "NULL"})
        db.cfgdb.set_entry("VLAN_INTERFACE", ("Vlan1000", "192.168.0.1/21"), {"NULL": "NULL"})
        db.cfgdb.set_entry("VXLAN_TUNNEL", "tunnel1", {"src_ip": "10.1.0.1"})
        result = runner.invoke(config.config.commands["vnet"].commands["add"], ["Vnet_1000", "222", "tunnel1"], obj=db)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["vnet"].commands["add-route"],
                               ["Vnet_1000", "9.9.9.9/32", "10.10.10.1"], obj=db)
        assert result.exit_code == 0
        db.cfgdb.mod_entry('VLAN_INTERFACE', 'Vlan1000', {'vnet_name': 'Vnet_1000'})

        route_key = ("Vnet_1000", "9.9.9.9/32")
        db.cfgdb.set_entry("BGP_PEER_RANGE", ("Vnet_1000", "PEERS"), {"ip_range": ["192.0.2.0/24"]})
        result = runner.invoke(config.config.commands["vnet"].commands["del"], ["Vnet_1000"], obj=db)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert "Cannot leave interface Vlan1000 without an IPv4 address" in result.output
        assert "/BGP_PEER_RANGE/Vnet_1000|PEERS" in result.output
        assert "/VNET_ROUTE_TUNNEL/" not in result.output
        assert "Vnet_1000" in db.cfgdb.get_table('VNET')
        assert db.cfgdb.get_entry('VLAN_INTERFACE', 'Vlan1000').get('vnet_name') == 'Vnet_1000'
        assert ('Vlan1000', '192.168.0.1/21') in db.cfgdb.get_table('VLAN_INTERFACE')
        assert route_key in db.cfgdb.get_table('VNET_ROUTE_TUNNEL')

        # Succeeds once both the YANG reference and the legacy DHCPv4 servers are removed.
        db.cfgdb.set_entry("BGP_PEER_RANGE", ("Vnet_1000", "PEERS"), None)
        vlan = db.cfgdb.get_entry('VLAN', 'Vlan1000')
        vlan.pop('dhcp_servers')
        db.cfgdb.set_entry('VLAN', 'Vlan1000', vlan)
        result = runner.invoke(config.config.commands["vnet"].commands["del"], ["Vnet_1000"], obj=db)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert "Vnet_1000" not in db.cfgdb.get_table('VNET')
        assert ('Vlan1000', '192.168.0.1/21') not in db.cfgdb.get_table('VLAN_INTERFACE')
        assert route_key not in db.cfgdb.get_table('VNET_ROUTE_TUNNEL')

    def test_intf_vrf_bind_unbind(self, empty_config_db):
        runner = CliRunner()
        db = empty_config_db
        db.cfgdb.set_entry("VRF", "Vrf1", {"NULL": "NULL"})
        db.cfgdb.set_entry("PORT", "Ethernet64", {"lanes": "64,65,66,67", "speed": "100000"})
        obj = {'config_db':db.cfgdb, 'namespace':db.db.namespace}

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"], ["Ethernet64", "Vrf1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["unbind"], ["Ethernet64"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

    def test_intf_vnet_bind_unbind(self, empty_config_db):
        runner = CliRunner()
        db = empty_config_db
        db.cfgdb.set_entry("PORT", "Ethernet64", {"lanes": "64,65,66,67", "speed": "100000"})
        obj = {'config_db': db.cfgdb, 'namespace': db.db.namespace}

        db.cfgdb.set_entry("VXLAN_TUNNEL", "tunnel1", {"src_ip": "10.1.0.1"})

        # Create vnet
        result = runner.invoke(config.config.commands["vnet"].commands["add"], ["Vnet_1000", "222", "tunnel1"], obj=db)
        print(db.cfgdb.get_table('VNET'))
        assert ('Vnet_1000') in db.cfgdb.get_table('VNET')
        assert result.exit_code == 0

        bind_command = config.config.commands["interface"].commands["vrf"].commands["bind"]
        interfaces = ["Ethernet64", "Vnet_1000"]
        result = runner.invoke(bind_command, interfaces, obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

        unbind_command = config.config.commands["interface"].commands["vrf"].commands["unbind"]
        interfaces = ["Ethernet64"]
        result = runner.invoke(unbind_command, interfaces, obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

    def test_intf_unknown_vrf_bind(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb, 'namespace':db.db.namespace}

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"], ["Ethernet64", "Vrf2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert result.output == INVALID_VRF_MSG

        bind_command = config.config.commands["interface"].commands["vrf"].commands["bind"]
        interfaces = ["Ethernet64", "Vnet_2000"]
        result = runner.invoke(bind_command, interfaces, obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert result.output == INVALID_VNET_MSG

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"], ["Ethernet64", "mgmt"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code != 0
        assert result.output == INVALID_MGMT_VRF_MSG
        
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["mgmt"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"], ["Ethernet64", "mgmt"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0

    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry", mock.Mock(side_effect=ValueError))
    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.main.ConfigDBConnector.get_entry", mock.Mock(return_value={"mgmtVrfEnabled": "false"}))
    def test_add_vrf_invalid_configdb_yang_validation(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb, 'namespace':db.db.namespace}
        
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["mgmt"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid ConfigDB. Error" in result.output
        assert result.exit_code != 0

        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf01"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid ConfigDB. Error" in result.output
        assert result.exit_code != 0
    
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry", mock.Mock(side_effect=JsonPatchConflict))
    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.main.is_vrf_exists", mock.Mock(return_value=True))
    @patch("config.main.ConfigDBConnector.get_entry", mock.Mock(return_value={"mgmtVrfEnabled": "true"}))
    def test_del_vrf_invalid_configdb_yang_validation(self, no_yang_references):
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb, 'namespace':db.db.namespace}

        result = runner.invoke(config.config.commands["vrf"].commands["del"], ["mgmt"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid ConfigDB. Error" in result.output
        assert result.exit_code != 0 

        result = runner.invoke(config.config.commands["vrf"].commands["del"], ["Vrf01"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid ConfigDB. Error" in result.output
        assert result.exit_code != 0
    
    @classmethod
    def teardown_class(cls):
        bgp_util.run_bgp_command = cls._old_run_bgp_command
        print("TEARDOWN")
