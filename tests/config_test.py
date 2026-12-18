import copy
import datetime
import errno
import pytest
import filecmp
import importlib
import os
import runpy
import signal
import subprocess
import traceback
import json
import jsonpatch
import sys
import unittest
import ipaddress
import types

from contextlib import contextmanager, nullcontext
from datetime import timezone
from functools import partial
from pathlib import Path
from unittest import mock
from jsonpatch import JsonPatchConflict

import click
from click.testing import CliRunner

from sonic_py_common import device_info, multi_asic
from utilities_common import flock
from utilities_common.constants import CONFIG_DB_SCHEMA_VERSION
from utilities_common.db import Db
from utilities_common.general import load_module_from_source
from mock import call, patch, mock_open, MagicMock

from generic_config_updater.generic_updater import ConfigFormat

import config.main as config
from config import golden as native
import config.validated_config_db_connector as validated_config_db_connector
from config.main import config_file_yang_validation

# Add Test, module and script path.
test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")
sys.path.insert(0, test_path)
sys.path.insert(0, modules_path)
sys.path.insert(0, scripts_path)
os.environ["PATH"] += os.pathsep + scripts_path

# Config Reload input Path
mock_db_path = os.path.join(test_path, "config_reload_input")

mock_bmp_db_path = os.path.join(test_path, "bmp_input")


# Load minigraph input Path
load_minigraph_input_path = os.path.join(test_path, "load_minigraph_input")
load_minigraph_platform_path = os.path.join(load_minigraph_input_path, "platform")
load_minigraph_platform_false_path = os.path.join(load_minigraph_input_path, "platform_false")

load_minigraph_command_output="""\
Acquired lock on {0}
Disabling container, routeCheck and memory monitoring ...
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -H -m --write-to-db
Running command: config qos reload --no-dynamic-buffer --no-delay
Running command: pfcwd start_default
Restarting SONiC target ...
Enabling container, routeCheck and memory monitoring ...
Reloading Monit configuration ...
Please note setting loaded from minigraph will be lost after system reboot. To preserve setting, run `config save`.
Released lock on {0}
"""

load_minigraph_lock_failure_output = """\
Failed to acquire lock on {0}
"""

load_minigraph_command_bypass_lock_output = """\
Bypass lock on {}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -H -m --write-to-db
Running command: config qos reload --no-dynamic-buffer --no-delay
Running command: pfcwd start_default
Restarting SONiC target ...
Reloading Monit configuration ...
Please note setting loaded from minigraph will be lost after system reboot. To preserve setting, run `config save`.
"""

load_minigraph_platform_plugin_command_output="""\
Acquired lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -H -m --write-to-db
Running command: config qos reload --no-dynamic-buffer --no-delay
Running command: pfcwd start_default
Running Platform plugin ............!
Restarting SONiC target ...
Reloading Monit configuration ...
Please note setting loaded from minigraph will be lost after system reboot. To preserve setting, run `config save`.
Released lock on {0}
"""

load_mgmt_config_command_ipv4_only_output="""\
Running command: /usr/local/bin/sonic-cfggen -M device_desc.xml --write-to-db
parse dummy device_desc.xml
change hostname to dummy
Running command: ifconfig eth0 10.0.0.100 netmask 255.255.255.0
Running command: ip route add default via 10.0.0.1 dev eth0 table default
Running command: ip rule add from 10.0.0.100 table default
Running command: cat /var/run/dhclient.eth0.pid
Running command: kill 101
Running command: rm -f /var/run/dhclient.eth0.pid
Please note loaded setting will be lost after system reboot. To preserve setting, run `config save`.
"""

load_mgmt_config_command_ipv6_only_output="""\
Running command: /usr/local/bin/sonic-cfggen -M device_desc.xml --write-to-db
parse dummy device_desc.xml
change hostname to dummy
Running command: ifconfig eth0 add fc00:1::32/64
Running command: ip -6 route add default via fc00:1::1 dev eth0 table default
Running command: ip -6 rule add from fc00:1::32 table default
Running command: cat /var/run/dhclient.eth0.pid
Running command: kill 101
Running command: rm -f /var/run/dhclient.eth0.pid
Please note loaded setting will be lost after system reboot. To preserve setting, run `config save`.
"""

load_mgmt_config_command_ipv4_ipv6_output="""\
Running command: /usr/local/bin/sonic-cfggen -M device_desc.xml --write-to-db
parse dummy device_desc.xml
change hostname to dummy
Running command: ifconfig eth0 10.0.0.100 netmask 255.255.255.0
Running command: ip route add default via 10.0.0.1 dev eth0 table default
Running command: ip rule add from 10.0.0.100 table default
Running command: ifconfig eth0 add fc00:1::32/64
Running command: ip -6 route add default via fc00:1::1 dev eth0 table default
Running command: ip -6 rule add from fc00:1::32 table default
Running command: cat /var/run/dhclient.eth0.pid
Running command: kill 101
Running command: rm -f /var/run/dhclient.eth0.pid
Please note loaded setting will be lost after system reboot. To preserve setting, run `config save`.
"""

load_mgmt_config_command_ipv4_ipv6_cat_failed_output="""\
Running command: /usr/local/bin/sonic-cfggen -M device_desc.xml --write-to-db
parse dummy device_desc.xml
change hostname to dummy
Running command: ifconfig eth0 10.0.0.100 netmask 255.255.255.0
Running command: ip route add default via 10.0.0.1 dev eth0 table default
Running command: ip rule add from 10.0.0.100 table default
Running command: ifconfig eth0 add fc00:1::32/64
Running command: ip -6 route add default via fc00:1::1 dev eth0 table default
Running command: ip -6 rule add from fc00:1::32 table default
Running command: cat /var/run/dhclient.eth0.pid
Exit: 2. Command: cat /var/run/dhclient.eth0.pid failed.
"""

load_mgmt_config_command_ipv4_ipv6_kill_failed_output="""\
Running command: /usr/local/bin/sonic-cfggen -M device_desc.xml --write-to-db
parse dummy device_desc.xml
change hostname to dummy
Running command: ifconfig eth0 10.0.0.100 netmask 255.255.255.0
Running command: ip route add default via 10.0.0.1 dev eth0 table default
Running command: ip rule add from 10.0.0.100 table default
Running command: ifconfig eth0 add fc00:1::32/64
Running command: ip -6 route add default via fc00:1::1 dev eth0 table default
Running command: ip -6 rule add from fc00:1::32 table default
Running command: cat /var/run/dhclient.eth0.pid
Running command: kill 104
Exit: 4. Command: kill 104 failed.
"""

RELOAD_CONFIG_DB_OUTPUT = """\
Acquired lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -j /tmp/config.json --write-to-db
Restarting SONiC target ...
Reloading Monit configuration ...
Released lock on {0}
"""

RELOAD_CONFIG_DB_LOCK_FAILURE_OUTPUT = """\
Failed to acquire lock on {0}
"""

RELOAD_CONFIG_DB_BYPASS_LOCK_OUTPUT = """\
Bypass lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -j /tmp/config.json --write-to-db
Restarting SONiC target ...
Reloading Monit configuration ...
"""

RELOAD_YANG_CFG_OUTPUT = """\
Acquired lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -Y /tmp/config.json --write-to-db
Restarting SONiC target ...
Reloading Monit configuration ...
Released lock on {0}
"""

RELOAD_MASIC_CONFIG_DB_OUTPUT = """\
Acquired lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -j /tmp/config.json --write-to-db
Running command: /usr/local/bin/sonic-cfggen -j /tmp/config0.json -n asic0 --write-to-db
Running command: /usr/local/bin/sonic-cfggen -j /tmp/config1.json -n asic1 --write-to-db
Restarting SONiC target ...
Reloading Monit configuration ...
Released lock on {0}
"""

reload_config_with_sys_info_command_output="""\
Acquired lock on {0}
Running command: /usr/local/bin/sonic-cfggen -H -k Seastone-DX010-25-50 --write-to-db"""

reload_config_with_disabled_service_output="""\
Acquired lock on {0}
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -j /tmp/config.json --write-to-db
Restarting SONiC target ...
Reloading Monit configuration ...
Released lock on {0}
"""

reload_config_masic_onefile_output = """\
Acquired lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Restarting SONiC target ...
Reloading Monit configuration ...
Released lock on {0}
"""

reload_config_masic_onefile_gen_sysinfo_output = """\
Acquired lock on {0}
Running command: sudo systemctl stop featured.timer
Stopping SONiC target ...
Running command: /usr/local/bin/sonic-cfggen -H -k Mellanox-SN3800-D112C8 --write-to-db
Running command: /usr/local/bin/sonic-cfggen -H -k multi_asic -n asic0 --write-to-db
Running command: /usr/local/bin/sonic-cfggen -H -k multi_asic -n asic1 --write-to-db
Restarting SONiC target ...
Reloading Monit configuration ...
Released lock on {0}
"""

save_config_output = """\
Running command: /usr/local/bin/sonic-cfggen -d --print-data > /etc/sonic/config_db.json
"""

save_config_filename_output = """\
Running command: /usr/local/bin/sonic-cfggen -d --print-data > /tmp/config_db.json
"""

save_config_masic_output = """\
Running command: /usr/local/bin/sonic-cfggen -d --print-data > /etc/sonic/config_db.json
Running command: /usr/local/bin/sonic-cfggen -n asic0 -d --print-data > /etc/sonic/config_db0.json
Running command: /usr/local/bin/sonic-cfggen -n asic1 -d --print-data > /etc/sonic/config_db1.json
"""

save_config_filename_masic_output = """\
Running command: /usr/local/bin/sonic-cfggen -d --print-data > config_db.json
Running command: /usr/local/bin/sonic-cfggen -n asic0 -d --print-data > config_db0.json
Running command: /usr/local/bin/sonic-cfggen -n asic1 -d --print-data > config_db1.json
"""

save_config_onefile_masic_output = """\
Integrate each ASIC's config into a single JSON file /tmp/all_config_db.json.
"""

config_temp = {
        "scope": {
            "ACL_TABLE": {
                "MY_ACL_TABLE": {
                    "policy_desc": "My ACL",
                    "ports": ["Ethernet1", "Ethernet2"],
                    "stage": "ingress",
                    "type": "L3"
                }
            },
            "PORT": {
                "Ethernet1": {
                    "alias": "fortyGigE0/0",
                    "description": "fortyGigE0/0",
                    "index": "0",
                    "lanes": "29,30,31,32",
                    "mtu": "9100",
                    "pfc_asym": "off",
                    "speed": "40000"
                },
                "Ethernet2": {
                    "alias": "fortyGigE0/100",
                    "description": "fortyGigE0/100",
                    "index": "25",
                    "lanes": "125,126,127,128",
                    "mtu": "9100",
                    "pfc_asym": "off",
                    "speed": "40000"
                }
            }
        }
    }

def mock_run_command_side_effect(*args, **kwargs):
    command = args[0]
    if isinstance(command, str):
        command = command
    elif isinstance(command, list):
        command = ' '.join(command)

    if kwargs.get('display_cmd'):
        click.echo(click.style("Running command: ", fg='cyan') + click.style(command, fg='green'))

    if kwargs.get('return_cmd'):
        if command == "systemctl list-dependencies --plain sonic-delayed.target | sed '1d'":
            return 'snmp.timer', 0
        elif command == "systemctl list-dependencies --plain sonic.target":
            return 'sonic.target\nswss\nfeatured.timer', 0
        elif command == "systemctl list-dependencies --plain sonic.target --reverse --type=service":
            return 'sonic.target\npmon', 0
        elif command == "systemctl is-enabled snmp.timer":
            return 'enabled', 0
        elif command == 'cat /var/run/dhclient.eth0.pid':
            return '101', 0
        elif command == 'sudo systemctl show --no-pager interfaces-config -p ExecMainExitTimestamp --value':
            return f'{datetime.datetime.now()}', 0
        elif command == 'sudo systemctl show --no-pager networking -p ExecMainExitTimestamp --value':
            return f'{datetime.datetime.now()}', 0
        elif command.startswith('sudo monit status'):
            return '  monitoring status            Monitored\n', 0
        else:
            return '', 0

def mock_run_command_cat_failed_side_effect(*args, **kwargs):
    command = args[0]
    if isinstance(command, str):
        command = command
    elif isinstance(command, list):
        command = ' '.join(command)

    if kwargs.get('display_cmd'):
        click.echo(click.style("Running command: ", fg='cyan') + click.style(command, fg='green'))

    if kwargs.get('return_cmd'):
        if command == "systemctl list-dependencies --plain sonic-delayed.target | sed '1d'":
            return 'snmp.timer', 0
        elif command == "systemctl list-dependencies --plain sonic.target":
            return 'sonic.target\nswss', 0
        elif command == "systemctl list-dependencies --plain sonic.target --reverse --type=service":
            return 'sonic.target\npmon', 0
        elif command == "systemctl is-enabled snmp.timer":
            return 'enabled', 0
        elif command == 'cat /var/run/dhclient.eth0.pid':
            return '102', 2
        else:
            return '', 0

def mock_run_command_kill_failed_side_effect(*args, **kwargs):
    command = args[0]
    if isinstance(command, str):
        command = command
    elif isinstance(command, list):
        command = ' '.join(command)

    if kwargs.get('display_cmd'):
        click.echo(click.style("Running command: ", fg='cyan') + click.style(command, fg='green'))

    if kwargs.get('return_cmd'):
        if command == "systemctl list-dependencies --plain sonic-delayed.target | sed '1d'":
            return 'snmp.timer', 0
        elif command == "systemctl list-dependencies --plain sonic.target":
            return 'sonic.target\nswss', 0
        elif command == "systemctl list-dependencies --plain sonic.target --reverse --type=service":
            return 'sonic.target\npmon', 0
        elif command == "systemctl is-enabled snmp.timer":
            return 'enabled', 0
        elif command == 'cat /var/run/dhclient.eth0.pid':
            return '104', 0
        elif command == 'kill 104':
            return 'Failed to kill 104', 4
        else:
            return '', 0

def mock_run_command_side_effect_disabled_timer(*args, **kwargs):
    command = args[0]
    if isinstance(command, str):
        command = command
    elif isinstance(command, list):
        command = ' '.join(command)

    if kwargs.get('display_cmd'):
        click.echo(click.style("Running command: ", fg='cyan') + click.style(command, fg='green'))

    if kwargs.get('return_cmd'):
        if command == "systemctl list-dependencies --plain sonic-delayed.target | sed '1d'":
            return 'snmp.timer', 0
        elif command == "systemctl list-dependencies --plain sonic.target":
            return 'sonic.target\nswss', 0
        elif command == "systemctl list-dependencies --plain sonic.target --reverse --type=service":
            return 'sonic.target\npmon', 0
        elif command == "systemctl is-enabled snmp.timer":
            return 'masked', 0
        elif command == "systemctl show swss.service --property ActiveState --value":
            return 'active', 0
        elif command == "systemctl show swss.service --property ActiveEnterTimestampMonotonic --value":
            return '0', 0
        else:
            return '', 0

# Load sonic-cfggen from source since /usr/local/bin/sonic-cfggen does not have .py extension.
sonic_cfggen = load_module_from_source('sonic_cfggen', '/usr/local/bin/sonic-cfggen')

class TestHelper(object):
    def setup_method(self):
        print("SETUP")

    @patch('config.main.subprocess.Popen')
    def test_get_device_type(self, mock_subprocess):
        mock_subprocess.return_value.communicate.return_value = ("BackendToRRouter ", None)
        device_type = config._get_device_type()
        mock_subprocess.assert_called_with(['/usr/local/bin/sonic-cfggen', '-m', '-v', 'DEVICE_METADATA.localhost.type'], text=True, stdout=-1)
        assert device_type == "BackendToRRouter"

        mock_subprocess.return_value.communicate.return_value = (None, "error")
        device_type = config._get_device_type()
        mock_subprocess.assert_called_with(['/usr/local/bin/sonic-cfggen', '-m', '-v', 'DEVICE_METADATA.localhost.type'], text=True, stdout=-1)
        assert device_type == "Unknown"

    def teardown_method(self):
        print("TEARDOWN")

class TestConfig(object):
    def setup_method(self):
        print("SETUP")

    def test_config_registers_cisco_platform_plugin(self):
        @click.command()
        def cisco_test_noop():
            pass

        cisco_command = click.Command("cisco")
        sonic_platform_module = types.ModuleType("sonic_platform")
        sonic_platform_cli_module = types.ModuleType("sonic_platform.cli")
        sonic_platform_cisco_module = types.ModuleType("sonic_platform.cli.cisco")
        sonic_platform_cisco_module.cisco = cisco_command
        original_platform_commands = config.platform.commands.copy()

        try:
            config.config.add_command(cisco_test_noop, "cisco-test-noop")
            with mock.patch.dict(sys.modules, {
                    "sonic_platform": sonic_platform_module,
                    "sonic_platform.cli": sonic_platform_cli_module,
                    "sonic_platform.cli.cisco": sonic_platform_cisco_module
                    }), \
                    mock.patch(
                        'sonic_py_common.device_info.get_sonic_version_info',
                        return_value={'asic_type': 'cisco'}
                    ), \
                    mock.patch('config.main.load_db_config') as mock_load_db_config, \
                    mock.patch('config.main.os.geteuid', return_value=0), \
                    mock.patch('config.main.Db') as mock_db:
                runner = CliRunner()
                result = runner.invoke(config.config, ["cisco-test-noop"])

            assert result.exit_code == 0
            assert config.platform.commands["cisco"] is cisco_command
            mock_load_db_config.assert_called_once()
            mock_db.assert_called_once()
        finally:
            config.config.commands.pop("cisco-test-noop", None)
            config.platform.commands.clear()
            config.platform.commands.update(original_platform_commands)

    @patch('config.main.subprocess.check_call')
    def test_platform_fw_install(self, mock_check_call):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['platform'].commands['firmware'].commands['install'], ['chassis', 'component', 'BIOS', 'fw', '/firmware_path'])
        assert result.exit_code == 0
        mock_check_call.assert_called_with(["fwutil", "install", 'chassis', 'component', 'BIOS', 'fw', '/firmware_path'])

    @patch('config.main.subprocess.check_call')
    def test_plattform_fw_update(self, mock_check_call):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['platform'].commands['firmware'].commands['update'], ['update', 'module', 'Module1', 'component', 'BIOS', 'fw'])
        assert result.exit_code == 0
        mock_check_call.assert_called_with(["fwutil", "update", 'update', 'module', 'Module1', 'component', 'BIOS', 'fw'])


class TestConfigSave(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    @pytest.mark.parametrize("golden_native", [False, True])
    def test_config_save(self, get_cmd_module, setup_single_broadcom_asic, monkeypatch, tmp_path, golden_native):
        (config, show) = get_cmd_module
        marker = tmp_path / "golden_config_native_enabled"
        if golden_native:
            marker.touch()
        monkeypatch.setattr(config, "GOLDEN_NATIVE_MARKER", str(marker))

        def read_json_file_side_effect(filename):
            return {}

        mock_file = MagicMock()
        mock_file.fileno.return_value = 1
        mock_file.__enter__.return_value = mock_file
        mock_file.__exit__.return_value = None
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)),\
            mock.patch('config.main.read_json_file',
                       mock.MagicMock(side_effect=read_json_file_side_effect)),\
            mock.patch('config.main.open',
                       mock.MagicMock(return_value=mock_file)):
            runner = CliRunner()

            result = runner.invoke(config.config.commands["save"], ["-y"])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert "\n".join([li.rstrip() for li in result.output.split('\n')]) == save_config_output

    def test_config_save_filename(self, get_cmd_module, setup_single_broadcom_asic):
        def read_json_file_side_effect(filename):
            return {}

        mock_file = MagicMock()
        mock_file.fileno.return_value = 1
        mock_file.__enter__.return_value = mock_file
        mock_file.__exit__.return_value = None
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)),\
            mock.patch('config.main.read_json_file',
                       mock.MagicMock(side_effect=read_json_file_side_effect)),\
            mock.patch('config.main.open',
                       mock.MagicMock(return_value=mock_file)):

            (config, show) = get_cmd_module

            runner = CliRunner()

            output_file = os.path.join(os.sep, "tmp", "config_db.json")
            result = runner.invoke(config.config.commands["save"], ["-y", output_file])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert (
                "\n".join([li.rstrip() for li in result.output.split('\n')])
                == save_config_filename_output)

    def test_config_save_calls_flush_and_fsync(
            self, get_cmd_module, setup_single_broadcom_asic):
        """Verify config save calls flush() and fsync() for persistence."""
        def read_json_file_side_effect(filename):
            return {}

        mock_file = MagicMock()
        mock_file.fileno.return_value = 1
        mock_file.__enter__.return_value = mock_file
        mock_file.__exit__.return_value = None
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(
                            side_effect=mock_run_command_side_effect)), \
                mock.patch('config.main.read_json_file',
                           mock.MagicMock(
                               side_effect=read_json_file_side_effect)), \
                mock.patch('config.main.open',
                           mock.MagicMock(return_value=mock_file)), \
                mock.patch('config.main.os.fsync') as mock_fsync:
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["save"], ["-y"])

            assert result.exit_code == 0
            mock_file.flush.assert_called()
            mock_fsync.assert_called()

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"


class TestConfigSaveMasic(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        # change to multi asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

    def test_config_save_masic(self):
        def read_json_file_side_effect(filename):
            return {}

        mock_file = MagicMock()
        mock_file.fileno.return_value = 1
        mock_file.__enter__.return_value = mock_file
        mock_file.__exit__.return_value = None
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(
                            side_effect=mock_run_command_side_effect)), \
                mock.patch('config.main.read_json_file',
                           mock.MagicMock(
                               side_effect=read_json_file_side_effect)), \
                mock.patch('config.main.open',
                           mock.MagicMock(return_value=mock_file)):

            runner = CliRunner()

            result = runner.invoke(config.config.commands["save"], ["-y"])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert "\n".join([li.rstrip() for li in result.output.split(
                '\n')]) == save_config_masic_output

    def test_config_save_filename_masic(self):
        def read_json_file_side_effect(filename):
            return {}

        mock_file = MagicMock()
        mock_file.fileno.return_value = 1
        mock_file.__enter__.return_value = mock_file
        mock_file.__exit__.return_value = None
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(
                            side_effect=mock_run_command_side_effect)), \
                mock.patch('config.main.read_json_file',
                           mock.MagicMock(
                               side_effect=read_json_file_side_effect)), \
                mock.patch('config.main.open',
                           mock.MagicMock(return_value=mock_file)):

            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["save"],
                ["-y", "config_db.json,config_db0.json,config_db1.json"]
            )

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert "\n".join([li.rstrip() for li in result.output.split('\n')]) == save_config_filename_masic_output

    def test_config_save_filename_wrong_cnt_masic(self):
        def read_json_file_side_effect(filename):
            return {}

        with mock.patch('config.main.read_json_file', mock.MagicMock(side_effect=read_json_file_side_effect)):

            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["save"],
                ["-y", "config_db.json,config_db0.json"]
            )

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert "Input 3 config file(s) separated by comma for multiple files" in result.output

    def test_config_save_onefile_masic(self):
        def get_config_side_effect():
            return {}

        with mock.patch('swsscommon.swsscommon.ConfigDBConnector.get_config',
                        mock.MagicMock(side_effect=get_config_side_effect)):
            runner = CliRunner()

            output_file = os.path.join(os.sep, "tmp", "all_config_db.json")
            print("Saving output in {}".format(output_file))
            try:
                os.remove(output_file)
            except OSError:
                pass
            result = runner.invoke(
                config.config.commands["save"],
                ["-y", output_file]
            )

            print(result.exit_code)
            print(result.output)
            assert result.exit_code == 0
            assert (
                "\n".join([li.rstrip() for li in result.output.split('\n')])
                == save_config_onefile_masic_output)

            cwd = os.path.dirname(os.path.realpath(__file__))
            expected_result = os.path.join(
                cwd, "config_save_output", "all_config_db.json"
            )
            assert filecmp.cmp(output_file, expected_result, shallow=False)

    def test_config_save_onefile_masic_calls_flush_and_fsync(self):
        """Verify multiasic save to single file calls flush() and fsync()."""
        def get_config_side_effect():
            return {}

        mock_file = MagicMock()
        mock_file.fileno.return_value = 1
        mock_file.__enter__.return_value = mock_file
        mock_file.__exit__.return_value = None
        with mock.patch('swsscommon.swsscommon.ConfigDBConnector.get_config',
                        mock.MagicMock(
                            side_effect=get_config_side_effect)), \
                mock.patch('config.main.open',
                           mock.MagicMock(return_value=mock_file)), \
                mock.patch('config.main.os.fsync') as mock_fsync:
            runner = CliRunner()
            output_file = os.path.join(
                os.sep, "tmp", "all_config_db_masic_fsync_test.json")
            result = runner.invoke(
                config.config.commands["save"],
                ["-y", output_file]
            )

            assert result.exit_code == 0
            mock_file.flush.assert_called()
            mock_fsync.assert_called()

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()


class TestConfigReload(object):
    dummy_cfg_file = os.path.join(os.sep, "tmp", "config.json")

    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")

        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)

        import config.main
        importlib.reload(config.main)
        open(cls.dummy_cfg_file, 'w').close()

    def test_config_reload(self, get_cmd_module, setup_single_broadcom_asic):
        (config, show) = get_cmd_module

        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)), \
                mock.patch.object(config, "config_file_yang_validation") as mock_validate_config:

            jsonfile_config = os.path.join(mock_db_path, "config_db.json")
            jsonfile_init_cfg = os.path.join(mock_db_path, "init_cfg.json")

            # create object
            config.INIT_CFG_FILE = jsonfile_init_cfg
            config.DEFAULT_CONFIG_DB_FILE =  jsonfile_config

            db = Db()
            runner = CliRunner()
            obj = {'config_db': db.cfgdb}

            # simulate 'config reload' to provoke load_sys_info option
            result = runner.invoke(config.config.commands["reload"], ["-l", "-n", "-y"], obj=obj)

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0

            assert "\n".join([line.rstrip() for line in result.output.split('\n')][:2]) == \
                reload_config_with_sys_info_command_output.format(config.SYSTEM_RELOAD_LOCK)
            mock_validate_config.assert_called_once_with(jsonfile_config)

    def test_config_reload_default_config_validation_failure(self, get_cmd_module, setup_single_broadcom_asic):
        (config, show) = get_cmd_module

        jsonfile_config = os.path.join(mock_db_path, "config_db.json")
        config.DEFAULT_CONFIG_DB_FILE = jsonfile_config

        with mock.patch("utilities_common.cli.run_command") as mock_run_command, \
                mock.patch.object(
                    config, "config_file_yang_validation", side_effect=click.Abort) as mock_validate_config:
            runner = CliRunner()
            result = runner.invoke(config.config.commands["reload"], ["-y", "-n"])

            assert result.exit_code != 0
            mock_validate_config.assert_called_once_with(jsonfile_config)
            mock_run_command.assert_not_called()

    def test_config_reload_force_skips_validation(self, get_cmd_module, setup_single_broadcom_asic):
        (config, show) = get_cmd_module

        config.DEFAULT_CONFIG_DB_FILE = os.path.join(
            mock_db_path, 'missing_config_db.json'
        )

        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)), \
                mock.patch.object(config, "config_file_yang_validation") as mock_validate_config:
            runner = CliRunner()
            result = runner.invoke(
                config.config.commands["reload"], ["-y", "-f", "-n"]
            )

            assert result.exit_code == 0
            mock_validate_config.assert_not_called()

    def test_config_reload_blocked_during_warm_boot(self, get_cmd_module, setup_single_broadcom_asic):
        """config reload must abort when a warm-boot is in progress (Redmine #5154490)."""
        (config, show) = get_cmd_module
        jsonfile_config = os.path.join(mock_db_path, "config_db.json")

        mock_swsscommon = mock.MagicMock()
        mock_swsscommon.RestartWaiter.isWarmBootInProgress.return_value = True
        mock_swsscommon.RestartWaiter.isFastBootInProgress.return_value = False

        with mock.patch.object(config, "DEFAULT_CONFIG_DB_FILE", jsonfile_config), \
                mock.patch('config.main.swsscommon', mock_swsscommon), \
                mock.patch('config.main._is_system_starting', return_value=False), \
                mock.patch('config.main._swss_ready', return_value=True), \
                mock.patch.object(config, 'config_file_yang_validation'):
            result = CliRunner().invoke(config.config.commands["reload"], ["-y"])
            assert result.exit_code != 0
            assert "warm-boot" in result.output
            assert "still in progress" in result.output

    def test_config_reload_blocked_during_fast_boot(self, get_cmd_module, setup_single_broadcom_asic):
        """config reload must abort when a fast-reboot is in progress.
        fast-reboot sets both FAST_RESTART_ENABLE_TABLE and WARM_RESTART_ENABLE_TABLE;
        isFastBootInProgress is checked first so the label is correct."""
        (config, show) = get_cmd_module
        jsonfile_config = os.path.join(mock_db_path, "config_db.json")

        mock_swsscommon = mock.MagicMock()
        mock_swsscommon.RestartWaiter.isWarmBootInProgress.return_value = True
        mock_swsscommon.RestartWaiter.isFastBootInProgress.return_value = True

        with mock.patch.object(config, "DEFAULT_CONFIG_DB_FILE", jsonfile_config), \
                mock.patch('config.main.swsscommon', mock_swsscommon), \
                mock.patch('config.main._is_system_starting', return_value=False), \
                mock.patch('config.main._swss_ready', return_value=True), \
                mock.patch.object(config, 'config_file_yang_validation'):
            result = CliRunner().invoke(config.config.commands["reload"], ["-y"])
            assert result.exit_code != 0
            assert "fast-reboot" in result.output
            assert "still in progress" in result.output

    def test_config_reload_not_blocked_when_no_boot_in_progress(self, get_cmd_module, setup_single_broadcom_asic):
        """Guard runs but does not block when no boot is in progress; both checks are invoked."""
        (config, show) = get_cmd_module
        jsonfile_config = os.path.join(mock_db_path, "config_db.json")

        mock_swsscommon = mock.MagicMock()
        mock_swsscommon.RestartWaiter.isWarmBootInProgress.return_value = False
        mock_swsscommon.RestartWaiter.isFastBootInProgress.return_value = False

        with mock.patch.object(config, "DEFAULT_CONFIG_DB_FILE", jsonfile_config), \
                mock.patch('config.main.swsscommon', mock_swsscommon), \
                mock.patch.object(config, 'config_file_yang_validation'), \
                mock.patch('config.main._is_system_starting', return_value=False), \
                mock.patch('config.main._swss_ready', return_value=True), \
                mock.patch('config.main._stop_services'), \
                mock.patch('config.main._restart_services'), \
                mock.patch('config.main._reset_failed_services'), \
                mock.patch("utilities_common.cli.run_command",
                           mock.MagicMock(side_effect=mock_run_command_side_effect)):
            result = CliRunner().invoke(config.config.commands["reload"], ["-y"])
            assert result.exit_code == 0
            assert "still in progress" not in result.output
            mock_swsscommon.RestartWaiter.isFastBootInProgress.assert_called_once()
            mock_swsscommon.RestartWaiter.isWarmBootInProgress.assert_called_once()

    def test_config_reload_no_service_restart_skips_guard(self, get_cmd_module, setup_single_broadcom_asic):
        """With -n (no_service_restart), guard is skipped — no syncd teardown, no risk."""
        (config, show) = get_cmd_module
        jsonfile_config = os.path.join(mock_db_path, "config_db.json")

        mock_swsscommon = mock.MagicMock()
        mock_swsscommon.RestartWaiter.isWarmBootInProgress.return_value = True

        with mock.patch.object(config, "DEFAULT_CONFIG_DB_FILE", jsonfile_config), \
                mock.patch('config.main.swsscommon', mock_swsscommon), \
                mock.patch.object(config, 'config_file_yang_validation'), \
                mock.patch("utilities_common.cli.run_command",
                           mock.MagicMock(side_effect=mock_run_command_side_effect)):
            result = CliRunner().invoke(config.config.commands["reload"], ["-y", "-n"])
            assert result.exit_code == 0
            assert "still in progress" not in result.output
            mock_swsscommon.RestartWaiter.isFastBootInProgress.assert_not_called()
            mock_swsscommon.RestartWaiter.isWarmBootInProgress.assert_not_called()

    def test_config_reload_default_config_missing_file(
        self, get_cmd_module, setup_single_broadcom_asic
    ):
        (config, show) = get_cmd_module

        config.DEFAULT_CONFIG_DB_FILE = os.path.join(
            mock_db_path, 'missing_config_db.json'
        )

        with mock.patch(
            "utilities_common.cli.run_command"
        ) as mock_run_command:
            runner = CliRunner()
            result = runner.invoke(
                config.config.commands["reload"], ["-y", "-n"]
            )

            assert result.exit_code != 0
            assert (
                "The config file {} doesn't exist".format(
                    config.DEFAULT_CONFIG_DB_FILE
                ) in result.output
            )
            assert "Traceback" not in result.output
            mock_run_command.assert_not_called()

    def test_config_reload_default_config_invalid_json(
        self, get_cmd_module, setup_single_broadcom_asic
    ):
        (config, show) = get_cmd_module

        jsonfile_config = os.path.join(mock_db_path, "config_db.json")
        config.DEFAULT_CONFIG_DB_FILE = jsonfile_config

        with mock.patch(
            "utilities_common.cli.run_command"
        ) as mock_run_command:
            with mock.patch('config.main.os.access', return_value=True):
                with mock.patch.object(
                    config,
                    "config_file_yang_validation",
                    side_effect=Exception("bad json"),
                ):
                    runner = CliRunner()
                    result = runner.invoke(
                        config.config.commands["reload"], ["-y", "-n"]
                    )

                    assert result.exit_code != 0
                    assert (
                        "Failed to read config file {}: bad json".format(
                            jsonfile_config
                        ) in result.output
                    )
                    assert "Traceback" not in result.output
                    mock_run_command.assert_not_called()

    def test_config_reload_default_config_invalid_root(
        self, get_cmd_module, setup_single_broadcom_asic
    ):
        (config, show) = get_cmd_module

        jsonfile_config = os.path.join(mock_db_path, "config_db.json")
        config.DEFAULT_CONFIG_DB_FILE = jsonfile_config

        with mock.patch(
            "utilities_common.cli.run_command"
        ) as mock_run_command:
            with mock.patch('config.main.os.access', return_value=True):
                with mock.patch.object(
                    config,
                    "config_file_yang_validation",
                    return_value=False,
                ) as mock_validate_config:
                    runner = CliRunner()
                    result = runner.invoke(
                        config.config.commands["reload"], ["-y", "-n"]
                    )

                    assert result.exit_code != 0
                    assert (
                        "Invalid config file:'{}'!".format(
                            jsonfile_config
                        ) in result.output
                    )
                    mock_validate_config.assert_called_once_with(
                        jsonfile_config
                    )
                    mock_run_command.assert_not_called()

    def test_config_reload_stdin(self, get_cmd_module, setup_single_broadcom_asic):
        def mock_json_load(f):
            device_metadata = {
                "DEVICE_METADATA": {
                    "localhost": {
                        "docker_routing_config_mode": "split",
                        "hostname": "sonic",
                        "hwsku": "Seastone-DX010-25-50",
                        "mac": "00:e0:ec:89:6e:48",
                        "platform": "x86_64-cel_seastone-r0",
                        "type": "ToRRouter"
                    }
                }
            }
            return device_metadata
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command,\
                mock.patch("json.load", mock.MagicMock(side_effect=mock_json_load)):
            (config, show) = get_cmd_module

            dev_stdin = "/dev/stdin"
            jsonfile_init_cfg = os.path.join(mock_db_path, "init_cfg.json")

            # create object
            config.INIT_CFG_FILE = jsonfile_init_cfg

            db = Db()
            runner = CliRunner()
            obj = {'config_db': db.cfgdb}

            # simulate 'config reload' to provoke load_sys_info option
            result = runner.invoke(config.config.commands["reload"], [dev_stdin, "-l", "-n", "-y"], obj=obj)

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0

            assert "\n".join([line.rstrip() for line in result.output.split('\n')][:2]) == \
                reload_config_with_sys_info_command_output.format(config.SYSTEM_RELOAD_LOCK)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"

        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()


class TestGoldenNativeReload(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        importlib.reload(config)

    @classmethod
    def teardown_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        from .mock_tables import dbconnector, mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()

    @pytest.fixture
    def reload_env(self, tmp_path, monkeypatch):
        monkeypatch.delenv("SONIC_CONFIG_SETUP_INIT", raising=False)
        monkeypatch.setattr(config, "_native_boot_pending", lambda: False)
        monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: False)
        monkeypatch.setattr(config.multi_asic, "get_num_asics", lambda: 1)
        env = types.SimpleNamespace(
            events=[], commands=[], snapshots=[], loaded=[],
            fail_stage=None, initialized=True, ready=True, valid=True,
            on_stop=lambda: None, on_flush=lambda: None,
            init_data={"FEATURE": {"bgp": {"state": "enabled"}}},
            saved_data={"VERSIONS": {"DATABASE": {"VERSION": "version_3_0_1"}},
                        "DEVICE_METADATA": {"localhost": {"hwsku": "Force10-S6000"}},
                        "PORT": {"Ethernet0": {"admin_status": "up"}}},
        )
        env.explicit_data = copy.deepcopy(env.saved_data)
        env.explicit_data["PORT"]["Ethernet0"]["admin_status"] = "down"
        env.target = {"platform": "x86_64-kvm_x86_64-r0", "mac": "02:00:00:00:00:01"}
        monkeypatch.setattr(config.device_info, "get_platform", mock.Mock(return_value=env.target["platform"]))
        monkeypatch.setattr(config.device_info, "get_system_mac", mock.Mock(return_value=env.target["mac"]))
        env.yang_data = {"sonic-port:sonic-port": {"PORT": {"PORT_LIST": []}}}
        for name, data in (("init", env.init_data), ("saved", env.saved_data),
                           ("explicit", env.explicit_data), ("yang", env.yang_data)):
            path = tmp_path / (name + ".json")
            path.write_text(json.dumps(data))
            setattr(env, name, path)
        env.marker = tmp_path / "golden_config_native_enabled"
        env.marker.touch()
        env.migrator = tmp_path / "db_migrator.py"
        env.migrator.write_text("#!/usr/bin/env python3\n")
        env.migrator.chmod(0o700)
        unused_gold = tmp_path / "golden_config_db.json"
        unused_gold.write_text("not valid JSON")
        for name, value in (
                ("GOLDEN_NATIVE_MARKER", env.marker), ("DB_MIGRATOR_PATH", env.migrator),
                ("DEFAULT_CONFIG_DB_FILE", env.saved), ("DEFAULT_CONFIG_YANG_FILE", env.yang),
                ("DEFAULT_GOLDEN_CONFIG_DB_FILE", unused_gold)):
            monkeypatch.setattr(config, name, str(value))
        command = config.config.commands["reload"]
        monkeypatch.setattr(command, "callback", partial(command.callback, init_config_file=str(env.init)))

        real_open = open

        def selected_open(filename, *args, **kwargs):
            if filename == "/dev/stdin":
                return nullcontext(click.get_text_stream("stdin"))
            return real_open(filename, *args, **kwargs)

        monkeypatch.setattr(config, "open", selected_open, raising=False)

        def validate(filename):
            env.snapshots.append(filename)
            with real_open(filename) as selected:
                json.load(selected)
            return env.valid

        env.validate = mock.Mock(side_effect=validate)
        monkeypatch.setattr(config, "config_file_yang_validation", env.validate)
        env.convert = mock.Mock(return_value=types.SimpleNamespace(stdout=json.dumps(env.explicit_data)))
        monkeypatch.setattr(config.subprocess, "run", env.convert)
        env.hwsku = mock.Mock()
        env.hwsku.communicate.return_value = ("Force10-S6000", None)
        monkeypatch.setattr(config.subprocess, "Popen", mock.Mock(return_value=env.hwsku))
        env.infer_sysinfo = mock.Mock(wraps=config.load_sysinfo_if_missing)
        monkeypatch.setattr(config, "load_sysinfo_if_missing", env.infer_sysinfo)
        monkeypatch.setattr(config, "_is_system_starting", lambda: False)
        monkeypatch.setattr(config, "_swss_ready", lambda: True)
        swss = mock.Mock()
        swss.RestartWaiter.isFastBootInProgress.return_value = False
        swss.RestartWaiter.isWarmBootInProgress.return_value = False
        monkeypatch.setattr(config, "swsscommon", swss)

        def set_initialized(key, value):
            assert (key, value) == ("CONFIG_DB_INITIALIZED", 1)
            env.events.append("initialized")
            env.ready = env.initialized
            return env.initialized

        env.client = mock.Mock()
        env.client.set.side_effect = set_initialized

        def connect(wait_for_init=True):
            assert not wait_for_init or env.ready, "waited for CONFIG_DB_INITIALIZED during recovery"

        def flush():
            env.events.append("flush")
            env.ready = False
            env.on_flush()

        def stop():
            env.events.append("stop")
            env.on_stop()

        env.client.flushdb.side_effect = flush
        env.connector = mock.Mock(CONFIG_DB="CONFIG_DB", INIT_INDICATOR="CONFIG_DB_INITIALIZED")
        env.connector.connect.side_effect = connect
        env.connector.get_redis_client.return_value = env.client
        monkeypatch.setattr(config, "ConfigDBConnector", lambda: env.connector)
        monkeypatch.setattr(config, "_stop_services", stop)
        for name in ("delete_transceiver_tables", "delete_bgp_peer_table",
                     "update_sonic_environment", "_reset_failed_services", "_restart_services"):
            monkeypatch.setattr(config, name, lambda name=name: env.events.append(name))

        def run_command(command, **kwargs):
            env.commands.append(command)
            if command[:3] == [config.DB_MIGRATOR_PATH, "-o", "validate_version"]:
                with mock.patch.object(sys, "argv", command):
                    runpy.run_path(os.path.join(scripts_path, "db_migrator.py"), run_name="__main__")
                return
            if command[0] == config.DB_MIGRATOR_PATH:
                env.events.append("migrate")
                assert all(os.path.isfile(path) for path in env.snapshots)
                stage = "migrate"
            elif "-H" in command:
                env.events.append("sysinfo")
                stage = "sysinfo"
            else:
                assert command[0] == config.SONIC_CFGGEN_PATH
                assert "--write-to-db" in command
                env.events.append("cfggen")
                for index, argument in enumerate(command[:-1]):
                    if argument == "-j":
                        path = command[index + 1]
                        with real_open(path) as source:
                            env.loaded.append(json.load(source))
                        env.snapshots.append(path)
                stage = "cfggen"
            if env.fail_stage == stage:
                raise click.ClickException("injected {} failure".format(stage))

        env.raw_runner = config.clicommon.run_command
        monkeypatch.setattr(config.clicommon, "run_command", run_command)

        def invoke(args=(), stdin=None, command="reload"):
            return CliRunner().invoke(
                config.config.commands[command], ["-y", "-b"] + list(args), obj=mock.Mock(spec=Db), input=stdin
            )

        env.invoke = invoke
        return env

    @pytest.mark.parametrize("source", ["saved", "explicit", "stdin", "yang-default", "yang-explicit"])
    def test_preserves_selected_config_and_migrates_loaded_state(self, reload_env, source):
        env = reload_env
        args, stdin = [], None
        expected = env.saved_data
        if source == "explicit":
            args = [str(env.explicit)]
            expected = env.explicit_data
        elif source == "stdin":
            args, stdin = ["/dev/stdin"], json.dumps(env.explicit_data)
            expected = env.explicit_data
        elif source.startswith("yang"):
            args = ["-t", "config_yang"]
            if source == "yang-explicit":
                args.append(str(env.yang))
            expected = env.explicit_data
        result = env.invoke(args, stdin)
        assert result.exit_code == 0, result.output
        expected = copy.deepcopy(expected)
        expected["DEVICE_METADATA"]["localhost"].update(env.target)
        assert env.loaded == [env.init_data, expected]
        assert json.loads(env.saved.read_text()) == env.saved_data
        assert json.loads(env.explicit.read_text()) == env.explicit_data
        migration = next(cmd for cmd in env.commands if cmd[:3] == [str(env.migrator), "-o", "migrate"])
        assert migration[migration.index("--config-source") + 1] == "config-db"
        assert "--config-source-file" not in migration
        assert env.events.index("cfggen") < env.events.index("migrate") < env.events.index("initialized")
        assert env.events.index("initialized") < env.events.index("_restart_services")
        env.infer_sysinfo.assert_not_called()
        assert "sysinfo" not in env.events
        assert all(not os.path.exists(path) for path in env.snapshots)
        if source.startswith("yang"):
            env.convert.assert_called_once()
            conversion = env.convert.call_args.args[0]
            assert conversion[1] == "-Y" and conversion[-1] == "--print-data"
            assert conversion[2] != str(env.yang)
        else:
            env.convert.assert_not_called()

    @pytest.mark.parametrize("args", [[], ["-f"], ["-n"]])
    def test_snapshots_survive_source_replacement(self, reload_env, args):
        env = reload_env

        def replace_sources():
            env.saved.write_text("{}")
            env.init.write_text("{}")

        if "-n" in args:
            env.on_flush = replace_sources
        else:
            env.on_stop = replace_sources
        result = env.invoke(args)
        assert result.exit_code == 0, result.output
        expected = copy.deepcopy(env.saved_data)
        expected["DEVICE_METADATA"]["localhost"].update(env.target)
        assert env.loaded == [env.init_data, expected]
        assert ("stop" in env.events) == ("-n" not in args)
        assert ("_restart_services" in env.events) == ("-n" not in args)
        assert all(not os.path.exists(path) for path in env.snapshots)

    def test_explicit_sysinfo_is_preserved(self, reload_env):
        result = reload_env.invoke(["-n", "-l"])
        assert result.exit_code == 0, result.output
        assert "sysinfo" in reload_env.events
        reload_env.hwsku.communicate.assert_called_once()
        reload_env.infer_sysinfo.assert_not_called()
        config.device_info.get_system_mac.assert_not_called()

    @pytest.mark.parametrize("platform,error", [
        (None, "Unable to determine target system MAC"), ("other-platform", "does not match the target platform"),
    ])
    def test_metadata_failure_precedes_reload_mutation(self, reload_env, platform, error):
        if platform is not None:
            reload_env.saved_data["DEVICE_METADATA"]["localhost"]["platform"] = platform
            reload_env.saved.write_text(json.dumps(reload_env.saved_data))
        config.device_info.get_system_mac.return_value = None
        result = reload_env.invoke()
        assert result.exit_code != 0 and error in result.output
        assert reload_env.events == []
        reload_env.client.flushdb.assert_not_called()

    @pytest.mark.parametrize("kind", ["missing", "nonexecutable", "directory"])
    def test_requires_executable_migrator_before_mutation(self, reload_env, kind):
        env = reload_env
        if kind == "nonexecutable":
            env.migrator.chmod(0o600)
        else:
            env.migrator.unlink()
            if kind == "directory":
                env.migrator.mkdir()
        result = env.invoke(["-f"])
        assert result.exit_code != 0
        assert "migrator" in result.output.lower()
        assert env.events == []

    @pytest.mark.parametrize("contents", [None, "", "{", "{}", "[]", "null"])
    def test_rejects_invalid_selected_config_before_mutation(self, reload_env, contents):
        env = reload_env
        if contents is None:
            env.saved.unlink()
        else:
            env.saved.write_text(contents)
        result = env.invoke(["-f"])
        assert result.exit_code != 0
        assert "Failed to prepare configuration" in result.output
        assert env.events == []

    def test_unreadable_source_is_reported_before_mutation(self, reload_env, monkeypatch):
        env = reload_env
        original_open = config.open

        def unreadable_selected(filename, *args, **kwargs):
            if filename == str(env.saved):
                raise PermissionError("selected configuration is unreadable")
            return original_open(filename, *args, **kwargs)

        monkeypatch.setattr(config, "open", unreadable_selected)
        result = env.invoke(["-f"])
        assert result.exit_code != 0
        assert "selected configuration is unreadable" in result.output
        assert env.events == []

    @pytest.mark.parametrize("init_data", [{}, [], {"FEATURE": []}, {"FEATURE": {"bgp": []}}])
    def test_rejects_malformed_init_before_mutation(self, reload_env, init_data):
        env = reload_env
        env.init.write_text(json.dumps(init_data))
        result = env.invoke(["-f"])
        assert result.exit_code != 0
        assert "init config" in result.output.lower()
        assert env.events == []
        assert all(not os.path.exists(path) for path in env.snapshots)

    @pytest.mark.parametrize("converted", [None, "{", "{}", "[]"])
    def test_rejects_failed_or_invalid_yang_conversion(self, reload_env, converted):
        env = reload_env
        if converted is None:
            env.convert.side_effect = subprocess.CalledProcessError(1, "sonic-cfggen")
        else:
            env.convert.return_value.stdout = converted
        result = env.invoke(["-f", "-t", "config_yang"])
        assert result.exit_code != 0
        assert "Failed to prepare configuration" in result.output
        assert env.events == []

    def test_force_does_not_bypass_yang_validation(self, reload_env):
        env = reload_env
        env.valid = False
        result = env.invoke(["-f"])
        assert result.exit_code != 0
        assert "failed YANG validation" in result.output
        assert env.events == []
        assert all(not os.path.exists(path) for path in env.snapshots)

    @pytest.mark.parametrize("unsupported", ["multi-asic", "multiple-files"])
    def test_rejects_unsupported_scope_before_mutation(self, reload_env, monkeypatch, unsupported):
        env = reload_env
        args = ["-f"]
        if unsupported == "multi-asic":
            monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: True)
        else:
            args.append("{},{}".format(env.saved, env.explicit))
        result = env.invoke(args)
        assert result.exit_code != 0
        assert env.events == []

    @pytest.mark.parametrize("entry", [None, {}, {"VERSION": "version_unknown"}, {"VERSION": "version_999999_01"}])
    def test_bad_saved_version_fails_before_stop_or_flush(self, reload_env, entry):
        env = reload_env
        if entry is None:
            del env.saved_data["VERSIONS"]
        else:
            env.saved_data["VERSIONS"]["DATABASE"] = entry
        env.saved.write_text(json.dumps(env.saved_data))
        result = env.invoke(["-f"])
        assert result.exit_code != 0 and "recognized VERSIONS.DATABASE.VERSION" in result.output
        assert env.events == []
        env.client.flushdb.assert_not_called()

    @pytest.mark.parametrize("stage", ["cfggen", "migrate", "initialized"])
    def test_failure_never_acknowledges_early_or_restarts_services(self, reload_env, stage):
        env = reload_env
        env.fail_stage = stage
        env.initialized = stage != "initialized"
        result = env.invoke()
        assert result.exit_code != 0
        assert "_restart_services" not in env.events
        assert "update_sonic_environment" not in env.events
        if stage == "initialized":
            assert "Failed to mark CONFIG_DB initialized" in result.output
            assert env.events.index("migrate") < env.events.index("initialized")
        else:
            assert "injected {} failure".format(stage) in result.output
            env.client.set.assert_not_called()
        assert all(not os.path.exists(path) for path in env.snapshots)

    @pytest.mark.parametrize("stage", ["cfggen", "migrate"])
    def test_snapshot_cleanup_failure_preserves_reload_error(self, reload_env, stage):
        env = reload_env
        env.fail_stage = stage
        try:
            with mock.patch.object(
                    config.os, "remove", side_effect=PermissionError("injected snapshot cleanup failure")):
                result = env.invoke()
            assert result.exit_code != 0
            assert "injected {} failure".format(stage) in result.output
            assert "Failed to clean up" in result.output
            assert "_restart_services" not in env.events
            env.client.set.assert_not_called()
        finally:
            for filename in set(env.snapshots):
                if os.path.exists(filename):
                    os.remove(filename)

    def test_pending_native_boot_defers_readiness_until_commit(self, reload_env, monkeypatch, tmp_path):
        env = reload_env
        work = tmp_path / "private"
        work.mkdir(mode=0o700)
        selected, init = work / "input.json", work / "init.json"
        init_data = {"FEATURE": {"bgp": {"state": "disabled"}}}
        init.write_text(json.dumps(init_data))
        monkeypatch.setattr(config, "_native_boot_pending", lambda: True)
        monkeypatch.setenv("SONIC_CONFIG_SETUP_INIT", str(init))
        selected.write_text(json.dumps(env.explicit_data))
        rejected = env.invoke(["-n", str(selected)])
        assert rejected.exit_code != 0 and "target VERSIONS.DATABASE.VERSION" in rejected.output
        env.client.flushdb.assert_not_called()
        env.explicit_data["VERSIONS"]["DATABASE"]["VERSION"] = CONFIG_DB_SCHEMA_VERSION
        selected.write_text(json.dumps(env.explicit_data))
        env.fail_stage = "migrate"
        failed = env.invoke(["-n", str(selected)])
        assert failed.exit_code != 0 and "injected migrate failure" in failed.output
        assert not env.ready and "update_sonic_environment" not in env.events
        assert set(env.snapshots) == {str(init), str(selected)}
        assert json.loads(selected.read_text()) == env.explicit_data
        assert json.loads(init.read_text()) == init_data
        env.init.unlink()
        env.explicit.unlink()
        env.snapshots.clear()
        env.loaded.clear()
        env.fail_stage = None
        result = env.invoke(["-n", str(selected)])
        assert result.exit_code == 0, (result.output, result.exception)
        assert env.loaded == [init_data, env.explicit_data]
        assert env.events[-1] == "migrate"
        migration = env.commands[-1]
        assert migration[migration.index("--init-config-file") + 1] == str(init)
        env.client.set.assert_not_called()
        assert set(env.snapshots) == {str(init), str(selected)}
        assert init.is_file() and selected.is_file()

    @pytest.mark.parametrize("pending,boot_context,args", [
        (True, False, ["-n"]), (False, True, ["-n"]), (True, True, ["-f", "-n"]),
    ])
    def test_invalid_boot_context_rejected_before_flush(self, reload_env, monkeypatch, pending, boot_context, args):
        env = reload_env
        monkeypatch.setattr(config, "_native_boot_pending", lambda: pending)
        if boot_context:
            monkeypatch.setenv("SONIC_CONFIG_SETUP_INIT", str(env.init))
        result = env.invoke([*args, str(env.explicit)])
        assert result.exit_code != 0, result.output
        assert env.events == []
        env.client.set.assert_not_called()

    def test_fresh_cli_retries_after_failed_native_migration(self, reload_env, monkeypatch):
        env = reload_env
        monkeypatch.setattr(config.os, "geteuid", lambda: 0)
        monkeypatch.setattr(config.Db, "__init__", lambda self: env.connector.connect())
        monkeypatch.setattr(config.device_info, "get_sonic_version_info", lambda: {"asic_type": "broadcom"})
        args = ["-y", "-b", "-n", str(env.saved)]
        env.fail_stage = "migrate"
        failed = CliRunner().invoke(config.config, ["reload", *args])
        assert failed.exit_code != 0 and "injected migrate failure" in failed.output, failed.output
        assert not env.ready
        env.client.set.assert_not_called()
        assert all(not os.path.exists(path) for path in env.snapshots)

        env.fail_stage = None
        env.snapshots.clear()
        monkeypatch.setenv("SONIC_CLI_IFACE_MODE", "alias")
        monkeypatch.setattr(config.device_info, "get_hostname", mock.Mock(side_effect=AssertionError("DB lookup")))
        monkeypatch.setattr(config.clicommon, "run_command_in_alias_mode",
                            mock.Mock(side_effect=AssertionError("looked up port aliases during recovery")))
        env.hwsku.returncode = 0
        env.on_flush = lambda: env.raw_runner(["systemctl", "is-system-running"], return_cmd=True)
        retry = CliRunner().invoke(config.config, ["relo", *args])
        assert retry.exit_code == 0, (retry.output, retry.exception)
        assert env.ready
        assert env.events.count("flush") == env.events.count("migrate") == 2
        assert env.events[-3:] == ["migrate", "initialized", "update_sonic_environment"]
        assert env.commands[-1][:3] == [str(env.migrator), "-o", "migrate"]
        env.client.set.assert_called_once_with("CONFIG_DB_INITIALIZED", 1)

    def test_load_minigraph_rejects_before_override_validation(self, reload_env):
        env = reload_env
        result = env.invoke(["-o", "-p", str(env.saved.parent / "missing.json")], command="load_minigraph")
        assert result.exit_code != 0
        assert str(env.marker) in result.output
        assert env.events == []
        env.validate.assert_not_called()

    @pytest.mark.parametrize("filename", [None, "golden_config_db.json"])
    def test_marker_off_preserves_optional_migrator_and_implicit_sysinfo(self, reload_env, monkeypatch, filename):
        env = reload_env
        env.marker.unlink()
        env.migrator.unlink()
        monkeypatch.setattr(config.os, "geteuid", lambda: 0)
        monkeypatch.setattr(config.device_info, "get_sonic_version_info", lambda: {"asic_type": "broadcom"})
        monkeypatch.setattr(config.Db, "__init__", lambda self: env.events.append("group-db"))
        args = ["reload", "-y", "-b", "-n"]
        if filename is not None:
            path = env.saved.parent / filename
            path.write_text(json.dumps(env.saved_data))
            args.append(str(path))
        result = CliRunner().invoke(config.config, args)
        assert result.exit_code == 0, result.output
        assert env.events[0] == "group-db"
        env.infer_sysinfo.assert_called_once_with(env.saved_data)
        assert "sysinfo" in env.events
        assert "initialized" in env.events
        env.connector.connect.assert_called_once_with(True)
        assert "migrate" not in env.events
        assert env.loaded == [env.init_data, env.saved_data]


@contextmanager
def admission_error(capsys, diagnostic):
    """Check diagnostics from both Click exceptions and echo/abort validation paths."""
    with pytest.raises((click.ClickException, click.Abort, ValueError, SystemExit)) as caught:
        yield
    captured = capsys.readouterr()
    assert diagnostic in captured.out + captured.err + str(caught.value)


class TestGoldenAdmission(object):
    @staticmethod
    def _write_json(filename, data):
        with open(filename, 'w') as config_file:
            json.dump(data, config_file)

    @staticmethod
    def _valid_init_config():
        return {
            "FEATURE": {
                "bgp": {
                    "state": "enabled"
                }
            }
        }

    @staticmethod
    def _valid_hardware_config():
        return {
            "PORT": {
                "Ethernet0": {
                    "alias": "Ethernet0",
                    "index": "0",
                    "lanes": "1,2,3,4",
                    "speed": "100000"
                }
            }
        }

    @staticmethod
    def _valid_golden_config():
        return {
            "DEVICE_METADATA": {
                "localhost": {
                    "platform": "x86_64-kvm_x86_64-r0",
                    "mac": "00:01:02:03:04:05",
                    "hwsku": "Force10-S6000",
                    "hostname": "sonic",
                    "type": "ToRRouter"
                }
            },
            "FEATURE": {
                "bgp": {
                    "state": "enabled"
                }
            },
            **TestGoldenAdmission._valid_hardware_config()
        }

    @pytest.fixture(autouse=True)
    def _mock_hardware_config(self, get_cmd_module):
        (config, _) = get_cmd_module
        with mock.patch.object(
                config,
                "_read_hardware_config",
                return_value=self._valid_hardware_config()), \
                mock.patch.object(
                    config.socket,
                    "gethostname",
                    return_value="sonic"), \
                mock.patch.object(
                    config.device_info,
                    "get_platform",
                    return_value="x86_64-kvm_x86_64-r0"), \
                mock.patch.object(
                    config.device_info,
                    "get_hwsku",
                    side_effect=AssertionError("Running HWSKU is not hardware identity")), \
                mock.patch.object(
                    config.device_info,
                    "get_system_mac",
                    return_value="00:01:02:03:04:05"):
            yield

    @pytest.fixture
    def snapshot_case(self, get_cmd_module, tmp_path, monkeypatch):
        config, _ = get_cmd_module
        source = tmp_path / "source.json"
        source.write_text('{"FEATURE": {}}')
        case = types.SimpleNamespace(
            source=source, helper=config._snapshot_golden_native_init_config, descriptors=[], snapshots=[]
        )
        real_open = config.os.open
        real_mkstemp = config.tempfile.mkstemp

        def capture_open(*args, **kwargs):
            descriptor = real_open(*args, **kwargs)
            identity = os.fstat(descriptor)
            case.descriptors.append((descriptor, identity.st_dev, identity.st_ino))
            return descriptor

        def capture_snapshot(*args, **kwargs):
            kwargs["dir"] = str(tmp_path)
            descriptor, filename = real_mkstemp(*args, **kwargs)
            case.snapshots.append(filename)
            return descriptor, filename

        monkeypatch.setattr(config.os, "open", capture_open)
        monkeypatch.setattr(config.tempfile, "mkstemp", capture_snapshot)
        yield case
        for descriptor, device, inode in case.descriptors:
            try:
                identity = os.fstat(descriptor)
                if (identity.st_dev, identity.st_ino) == (device, inode):
                    os.close(descriptor)
            except OSError as error:
                if error.errno != errno.EBADF:
                    raise
        for filename in case.snapshots:
            if os.path.exists(filename):
                os.remove(filename)

    def test_snapshot_rejects_fifo_without_blocking(self, snapshot_case):
        case = snapshot_case
        case.source.unlink()
        os.mkfifo(str(case.source))
        timed_out = []

        def fail_if_blocked(signum, frame):
            timed_out.append(True)
            raise TimeoutError("FIFO snapshot blocked")

        previous_handler = signal.signal(signal.SIGALRM, fail_if_blocked)
        previous_timer = signal.setitimer(signal.ITIMER_REAL, 5)
        try:
            with pytest.raises(click.Abort):
                with case.helper(str(case.source)):
                    pytest.fail("A FIFO must not be admitted as a configuration file")
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous_handler)
            signal.setitimer(signal.ITIMER_REAL, *previous_timer)
        assert not timed_out, "FIFO rejection must not wait for a writer"
        assert not case.snapshots

    @pytest.mark.parametrize("stage", ["fchmod", "fsync"])
    @pytest.mark.parametrize("error_type", [KeyboardInterrupt, SystemExit, OSError])
    def test_snapshot_preparation_failure_cleans_resources(
            self, snapshot_case, get_cmd_module, monkeypatch, stage, error_type):
        config, _ = get_cmd_module
        case = snapshot_case
        monkeypatch.setattr(config.os, stage, mock.Mock(side_effect=error_type("injected snapshot failure")))
        expected_error = click.Abort if error_type is OSError else error_type
        with pytest.raises(expected_error):
            with case.helper(str(case.source)):
                pytest.fail("Snapshot preparation must fail")
        for descriptor, _, _ in case.descriptors:
            with pytest.raises(OSError) as error:
                os.fstat(descriptor)
            assert error.value.errno == errno.EBADF
        assert case.snapshots
        assert all(not os.path.exists(filename) for filename in case.snapshots)

    @pytest.mark.parametrize("failure_context", ["normal", "body", "handled"])
    def test_snapshot_cleanup_failure_is_reported_without_masking_original_error(
            self, snapshot_case, get_cmd_module, capsys, failure_context):
        config, _ = get_cmd_module
        expected_error = RuntimeError if failure_context == "body" else click.Abort

        def use_snapshot():
            with snapshot_case.helper(str(snapshot_case.source)):
                if failure_context == "body":
                    raise RuntimeError("consumer failed")

        with mock.patch.object(config.os, "remove", side_effect=PermissionError("injected cleanup failure")):
            with pytest.raises(expected_error):
                if failure_context == "handled":
                    try:
                        raise ValueError("previously handled error")
                    except ValueError:
                        use_snapshot()
                else:
                    use_snapshot()
        assert "Failed to clean up" in capsys.readouterr().err

    @pytest.mark.parametrize("option", ["--golden", "--check-only", "--migrate-only"])
    def test_reload_has_no_public_golden_operation(self, get_cmd_module, option):
        (config, _) = get_cmd_module
        assert config.config.get_command(click.Context(config.config), "load_golden_config") is None
        with mock.patch.object(config, "_reload_config") as apply, \
                mock.patch.object(config, "_validate_golden_native_config") as validate:
            result = CliRunner().invoke(config.config.commands["reload"], [option])
        assert result.exit_code == 2 and f"No such option: {option}" in result.output
        apply.assert_not_called()
        validate.assert_not_called()

    def test_db_migration_preserves_automatic_source_by_default(self, get_cmd_module, monkeypatch, tmp_path):
        (config, _) = get_cmd_module
        monkeypatch.setattr(config, "GOLDEN_NATIVE_MARKER", str(tmp_path / "absent"))

        with mock.patch.object(config.os.path, "isfile", return_value=True), \
                mock.patch.object(config.os, "access", return_value=True), \
                mock.patch.object(config.clicommon, "run_command") as mock_run_command:
            config.migrate_db_to_lastest()

        mock_run_command.assert_called_once_with(
            ["/usr/local/bin/db_migrator.py", "-o", "migrate"],
            display_cmd=True
        )

    @pytest.fixture
    def inputs(self, tmp_path, monkeypatch):
        source, init, work = tmp_path / "source.json", tmp_path / "defaults.json", tmp_path / "private"
        work.mkdir(mode=0o700)
        self._write_json(source, self._valid_golden_config())
        self._write_json(init, self._valid_init_config())
        monkeypatch.setenv("UTILITIES_UNIT_TESTING", "1")
        monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: False)
        monkeypatch.setattr(config, "config_file_yang_validation", lambda path: True)
        monkeypatch.setattr(config, "_require_db_migrator", lambda: None)

        def offline_version_check(command):
            assert command[:4] == [config.DB_MIGRATOR_PATH, "-o", "validate_version", "--config-source-file"]
            with mock.patch.object(sys, "argv", command):
                runpy.run_path(os.path.join(scripts_path, "db_migrator.py"), run_name="__main__")

        monkeypatch.setattr(config.clicommon, "run_command", offline_version_check)
        return source, init, work

    @pytest.mark.parametrize("which,contents,diagnostic", [
        ("init", "{", "Failed to read init config"),
        ("init", "{}", "Init config must contain a nonempty JSON object"),
        ("source", "{", "Failed to read golden config"),
    ])
    def test_rejects_malformed_input(self, inputs, capsys, which, contents, diagnostic):
        source, init, work = inputs
        (init if which == "init" else source).write_text(contents)
        with admission_error(capsys, diagnostic):
            native.prepare(source, init, work)

    def test_rejects_missing_init(self, inputs):
        source, init, work = inputs
        init.unlink()
        with pytest.raises(FileNotFoundError):
            native.prepare(source, init, work)

    def test_yang_invalid_golden_config_fails_closed(self, inputs, monkeypatch, capsys):
        monkeypatch.setattr(config, "config_file_yang_validation", lambda filename: False)
        with admission_error(capsys, "Invalid golden config file"):
            native.prepare(*inputs)

    @pytest.mark.parametrize("field", ["hostname", "type"])
    def test_hostname_and_type_follow_target_init(self, inputs, capsys, field):
        source, init, work = inputs
        gold = json.loads(source.read_text())
        metadata = gold["DEVICE_METADATA"]["localhost"]
        required_value = metadata[field]
        del metadata["hostname"], metadata["type"]
        self._write_json(source, gold)
        native.prepare(source, init, work)
        assert json.loads((work / "input.json").read_text())["DEVICE_METADATA"]["localhost"] == metadata

        self._write_json(init, {"DEVICE_METADATA": {"localhost": {field: required_value}}})
        with admission_error(capsys, f"init config: DEVICE_METADATA.localhost.{field}"):
            native.validate(source, init)

    @pytest.mark.parametrize("path,diagnostic", [
        (("DEVICE_METADATA", "localhost", "hwsku"), "missing required metadata: DEVICE_METADATA.localhost.hwsku"),
        (("FEATURE", "bgp", "state"), "FEATURE.bgp.state"),
        (("PORT",), "HWSKU config: PORT"),
    ])
    def test_required_paths_fail_closed(self, inputs, capsys, path, diagnostic):
        source, init, work = inputs
        data = json.loads(source.read_text())
        parent = data
        for field in path[:-1]:
            parent = parent[field]
        del parent[path[-1]]
        self._write_json(source, data)
        with admission_error(capsys, diagnostic):
            native.prepare(source, init, work)

    def test_prepare_freezes_both_sources_before_admission(self, inputs, monkeypatch):
        source, init, work = inputs
        original, defaults = json.loads(source.read_text()), json.loads(init.read_text())
        original["BGP_DEVICE_GLOBAL"] = {"STATE": {"tsa_enabled": "false", "wcmp_enabled": "true"}}
        self._write_json(source, original)
        defaults["VERSIONS"] = {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}}
        self._write_json(init, defaults)
        previous = source.with_name("previous.json")
        self._write_json(previous, {
            "BGP_DEVICE_GLOBAL": {"STATE": {"tsa_enabled": "true", "wcmp_enabled": "false"}},
            "DEVICE_METADATA": {"localhost": {"hostname": "old"}},
        })
        validated = []
        validate = config._validate_golden_native_config

        def replace_sources(gold_snapshot, *args, **kwargs):
            protected = Path(gold_snapshot)
            assert protected != source
            validated.append(json.loads(protected.read_text()))
            source.write_text("{")
            init.unlink(missing_ok=True)
            return validate(gold_snapshot, *args, **kwargs)

        monkeypatch.setattr(config, "_validate_golden_native_config", replace_sources)
        with mock.patch.object(config, "_reload_config") as reload, \
                mock.patch.object(config, "migrate_db_to_lastest") as migrate:
            native.prepare(source, init, work, previous)
        reload.assert_not_called()
        migrate.assert_not_called()
        expected = copy.deepcopy(original)
        expected["VERSIONS"] = {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}}
        expected["BGP_DEVICE_GLOBAL"]["STATE"]["tsa_enabled"] = "true"
        assert validated[0] == original
        assert validated[-1] == expected
        assert json.loads((work / "input.json").read_text()) == expected
        assert json.loads((work / "init.json").read_text()) == defaults

    def test_overlay_cannot_repair_invalid_input(self, inputs, capsys):
        source, init, work = inputs
        tsa = {"BGP_DEVICE_GLOBAL": {"STATE": {"tsa_enabled": "true"}}}
        self._write_json(init, tsa)
        previous = source.with_name("previous.json")
        self._write_json(previous, tsa)
        with admission_error(capsys, "BGP_DEVICE_GLOBAL"):
            native.prepare(source, init, work, previous)
        assert json.loads(source.read_text()) == self._valid_golden_config()

    @pytest.mark.parametrize("version,valid", [
        (CONFIG_DB_SCHEMA_VERSION, True), ("version_1_0_6", False),
        ("version_unknown", False), ("version_999999_01", False),
        (None, False),
    ])
    def test_prepare_never_stamps_an_existing_version_table(self, inputs, capsys, version, valid):
        source, init, work = inputs
        data = json.loads(source.read_text())
        data["VERSIONS"] = {"DATABASE": {"VERSION": version}} if version is not None else {}
        self._write_json(source, data)
        if valid:
            native.prepare(source, init, work)
            assert json.loads((work / "input.json").read_text()) == data
        else:
            with admission_error(capsys, "target VERSIONS.DATABASE.VERSION"):
                native.prepare(source, init, work)

    @pytest.mark.parametrize("stale", ["TELEMETRY", "FEATURE"])
    def test_fresh_telemetry_requires_target_feature(self, inputs, capsys, stale):
        source, init, work = inputs
        data = json.loads(source.read_text())
        if stale == "TELEMETRY":
            data["TELEMETRY"] = {"gnmi": {"client_auth": "true"}}
        else:
            data["FEATURE"]["telemetry"] = {"state": "enabled"}
        self._write_json(source, data)
        with admission_error(capsys, "telemetry unsupported by the target"):
            native.prepare(source, init, work)
        data["FEATURE"]["telemetry"] = {"state": "enabled"}
        self._write_json(source, data)
        self._write_json(init, {"FEATURE": {"telemetry": {"state": "disabled"}}})
        native.validate(source, init)

    @pytest.mark.parametrize("outcome", ["invalid", "conflict", "success", "missing-mac"])
    def test_warm_reference_uses_post_migration_gaps_and_frozen_init(self, inputs, monkeypatch, outcome):
        from redis.exceptions import WatchError

        source, init, work = inputs
        required = {"FEATURE": {"bgp": {"state": "enabled", "auto_restart": "enabled"}},
                    "INTERFACE": {"Ethernet0|192.0.2.1/31": {}}}
        if outcome in ("success", "missing-mac"):
            required["DEVICE_METADATA"] = {"localhost": {"mac": "02:00:00:00:00:01"}}
        self._write_json(init, required)
        live = copy.deepcopy(required)
        if outcome == "missing-mac":
            del live["DEVICE_METADATA"]["localhost"]["mac"]
        live["FEATURE"]["bgp"]["state"] = ""
        gold = json.loads(source.read_text())
        del gold["DEVICE_METADATA"]["localhost"]["platform"]
        del gold["DEVICE_METADATA"]["localhost"]["mac"]
        local_mac = mock.Mock(return_value="02:00:00:00:00:02")
        monkeypatch.setattr(config.device_info, "get_system_mac", local_mac)
        gold["FEATURE"]["bgp"].update(auto_restart="disabled", extra="unused")
        gold["INTERFACE"] = copy.deepcopy(required["INTERFACE"])
        self._write_json(source, gold)

        def historical_migration(command, **kwargs):
            assert command == [config.DB_MIGRATOR_PATH, "-o", "migrate_restored", "--config-source", "config-db",
                               "--init-config-file", str(work / "init.json")]
            assert kwargs["check"]
            del live["FEATURE"]["bgp"]["auto_restart"]
            live["INTERFACE"].clear()
            live["VERSIONS"] = {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}}
            init.write_text("{")

        monkeypatch.setattr(native.subprocess, "run", historical_migration)
        monkeypatch.setattr(native, "_live_config", lambda: copy.deepcopy(live))
        native.restore(init, work)
        assert (work / "reference-needed").exists()
        assert not (work / "input.json").exists()
        client = mock.MagicMock()
        tx = client.return_value.__enter__.return_value.pipeline.return_value.__enter__.return_value
        monkeypatch.setattr(native, "Redis", client)
        db_config = mock.Mock()
        db_config.getSeparator.return_value = "|"
        monkeypatch.setattr(native, "SonicDBConfig", db_config)

        def execute():
            assert set(tx.watch.call_args.args) == {
                f"{table}|{key}" for table, rows in required.items() for key in rows
            }
            if outcome == "conflict":
                live["FEATURE"]["bgp"]["auto_restart"] = "operator"
                raise WatchError()
            for hset_call in tx.hset.call_args_list:
                table, key = hset_call.args[0].split("|", 1)
                fields = dict(hset_call.kwargs["mapping"])
                fields.pop("NULL", None)
                live[table].setdefault(key, {}).update(fields)
        tx.execute.side_effect = execute
        if outcome == "invalid":
            del gold["FEATURE"]["bgp"]["auto_restart"]
            self._write_json(source, gold)
            with pytest.raises(click.Abort):
                native.reference(source, work)
            client.assert_not_called()
        elif outcome == "conflict":
            with pytest.raises(WatchError):
                native.reference(source, work)
            assert live["FEATURE"]["bgp"]["auto_restart"] == "operator"
            assert not live["INTERFACE"]
        else:
            native.reference(source, work)
            assert live["FEATURE"] == {"bgp": {"state": "", "auto_restart": "disabled"}}
            assert live["INTERFACE"] == required["INTERFACE"]
            assert mock.call("FEATURE|bgp", mapping={"auto_restart": "disabled"}) in tx.hset.call_args_list
            expected_mac = local_mac.return_value if outcome == "missing-mac" else "02:00:00:00:00:01"
            assert live["DEVICE_METADATA"]["localhost"]["mac"] == expected_mac
        assert local_mac.call_count == int(outcome == "missing-mac")

    def test_complete_restored_db_requests_no_reference(self, inputs, monkeypatch):
        source, init, work = inputs
        source.unlink()
        monkeypatch.setattr(native.subprocess, "run", mock.Mock())
        monkeypatch.setattr(native, "_live_config", lambda: {
            "FEATURE": {"bgp": {"state": False}}, "VERSIONS": {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}},
        })
        native.restore(init, work)
        assert not (work / "reference-needed").exists()
        assert not (work / "input.json").exists()

    @pytest.mark.parametrize("which", ["source", "init"])
    def test_prepare_rejects_symlink_inputs_before_admission(self, inputs, which):
        source, init, work = inputs
        path = source if which == "source" else init
        real_file = path.with_suffix(".original")
        path.rename(real_file)
        path.symlink_to(real_file)
        with mock.patch.object(config, "_validate_golden_native_config") as validate, \
                pytest.raises(OSError):
            native.prepare(source, init, work)
        validate.assert_not_called()

    def test_prepare_refuses_shared_workdir_before_copy(self, inputs):
        source, init, work = inputs
        work.chmod(0o755)
        with pytest.raises(ValueError, match="private work directory"):
            native.prepare(source, init, work)
        assert not list(work.iterdir())

    @pytest.mark.parametrize("configured,target_mac,label", [
        (None, None, None), (None, "02:00:00:00:00:02", None),
        ("02:00:00:00:00:01", "02:00:00:00:00:02", "different-platform"),
    ])
    def test_validate_cli_uses_only_target_facts(self, inputs, monkeypatch, capsys, configured, target_mac, label):
        source, init, _ = inputs
        data = json.loads(source.read_text())
        metadata = data["DEVICE_METADATA"]["localhost"]
        platform = metadata.pop("platform")
        del metadata["mac"]
        if label:
            metadata["platform"] = label
        if configured:
            metadata["mac"] = configured
        self._write_json(source, data)
        originals = source.read_bytes(), init.read_bytes()
        argv = ["golden", "validate", str(source), str(init), "--platform", platform]
        if target_mac:
            argv += ["--mac", target_mac]
        monkeypatch.setattr(sys, "argv", argv)
        checked = []

        def check_yang(path):
            assert Path(path) != source
            checked.append(json.loads(Path(path).read_text())["DEVICE_METADATA"]["localhost"])
            return True

        with mock.patch.object(config, "config_file_yang_validation", side_effect=check_yang), \
                mock.patch.object(config.device_info, "get_platform") as local_platform, \
                mock.patch.object(config.device_info, "get_system_mac") as local_mac, \
                mock.patch.object(config, "_reload_config") as reload, \
                mock.patch.object(config, "migrate_db_to_lastest") as migrate:
            status = native._main()
        assert status == 0
        expected = dict(metadata, platform=platform)
        if configured or target_mac:
            expected["mac"] = configured or target_mac
        assert checked == [expected]
        assert ("deferred" in capsys.readouterr().err) == ("mac" not in expected)
        assert (source.read_bytes(), init.read_bytes()) == originals
        local_platform.assert_not_called()
        local_mac.assert_not_called()
        reload.assert_not_called()
        migrate.assert_not_called()

    @pytest.mark.parametrize("configured,label", [
        (None, None), ("02:00:00:00:00:01", None), ("02:00:00:00:00:01", "different-platform"),
    ])
    def test_prepare_and_commit_resolved_metadata(self, inputs, monkeypatch, configured, label):
        source, init, work = inputs
        data = json.loads(source.read_text())
        metadata = data["DEVICE_METADATA"]["localhost"]
        platform = metadata.pop("platform")
        local_mac = metadata.pop("mac")
        if label:
            metadata["platform"] = label
        if configured:
            metadata["mac"] = configured
        self._write_json(source, data)
        original = source.read_bytes()
        with mock.patch.object(config.log, "log_warning") as warning, \
                mock.patch.object(config.device_info, "get_system_mac", return_value=local_mac) as lookup, \
                mock.patch.object(config.device_info, "get_platform", return_value=platform) as detect:
            native.prepare(source, init, work)
        if label:
            warning.assert_called_once_with(
                "Golden configuration names a different platform; using the target platform.")
        else:
            warning.assert_not_called()
        assert config._read_hardware_config.call_args.args[0] == platform
        assert all(call == mock.call(config_db=None) for call in detect.call_args_list) and detect.called
        if configured:
            lookup.assert_not_called()
        else:
            lookup.assert_called_once_with(hostname="sonic")
        selected = work / "input.json"
        live = copy.deepcopy(data)
        live["DEVICE_METADATA"]["localhost"].update(platform=platform, mac=configured or local_mac)
        live["VERSIONS"] = {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}}
        monkeypatch.setattr(native, "_live_config", lambda: copy.deepcopy(live))
        monkeypatch.setattr(config, "update_sonic_environment", mock.Mock())
        startup = work / "startup.json"
        native.commit(selected, startup)
        assert json.loads(startup.read_text()) == live
        assert source.read_bytes() == original

    def test_missing_local_platform_does_not_enter_mac_db_fallback(self, inputs):
        with mock.patch.object(config.device_info, "get_platform", return_value=None), \
                mock.patch.object(config.device_info, "get_system_mac") as get_mac, \
                pytest.raises(click.ClickException, match="Unable to determine target platform"):
            native.prepare(*inputs)
        get_mac.assert_not_called()

    def test_prepare_cli_reports_unavailable_mac_without_hardware_output(self, inputs, monkeypatch, capsys):
        source, init, work = inputs
        data = json.loads(source.read_text())
        del data["DEVICE_METADATA"]["localhost"]["mac"]
        self._write_json(source, data)
        monkeypatch.setattr(sys, "argv", ["golden", "prepare", str(source), str(init), str(work)])
        with mock.patch.object(config.device_info, "get_system_mac", side_effect=OSError("hardware output")):
            assert native._main() == 1
        captured = capsys.readouterr()
        assert not captured.out
        assert captured.err.strip() == "Native configuration prepare failed (Unable to determine target system MAC)"

    @pytest.mark.parametrize("label", ["", None, "../other", "x" * 256])
    def test_prepare_does_not_replace_malformed_platform(self, inputs, label):
        source, init, work = inputs
        data = json.loads(source.read_text())
        data["DEVICE_METADATA"]["localhost"]["platform"] = label
        self._write_json(source, data)
        with pytest.raises(click.ClickException, match="Invalid DEVICE_METADATA.localhost.platform label"):
            native.prepare(source, init, work)

    def test_warm_reference_rejects_mismatched_platform(self, inputs):
        source, init, work = inputs
        data = json.loads(source.read_text())
        data["DEVICE_METADATA"]["localhost"]["platform"] = "x86_64-other-r0"
        self._write_json(source, data)
        (work / "init.json").write_bytes(init.read_bytes())
        with pytest.raises(click.ClickException, match="does not match the target platform"):
            native.reference(source, work)

    def test_supplied_invalid_mac_is_not_replaced_before_yang(self, inputs, monkeypatch, capsys):
        source, init, work = inputs
        data = json.loads(source.read_text())
        data["DEVICE_METADATA"]["localhost"]["mac"] = ""
        self._write_json(source, data)

        def reject(path):
            assert json.loads(Path(path).read_text())["DEVICE_METADATA"]["localhost"]["mac"] == ""
            return False

        monkeypatch.setattr(config, "config_file_yang_validation", reject)
        with mock.patch.object(config.device_info, "get_system_mac") as lookup, \
                admission_error(capsys, "Invalid golden config file"):
            native.prepare(source, init, work)
        lookup.assert_not_called()

    def test_hard_dependency_failure_is_propagated(self, inputs, capsys):
        source, init, _ = inputs
        data = json.loads(source.read_text())
        data["AAA"] = {"authentication": {"login": "tacacs+"}}
        data["TACPLUS"] = {"global": {}}
        self._write_json(source, data)
        with admission_error(capsys, "Authentication with 'tacacs+' is not allowed"):
            native.validate(source, init)

    def test_multi_asic_is_rejected(self, inputs, monkeypatch):
        source, init, _ = inputs
        monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: True)
        with pytest.raises(ValueError, match="single ASIC"):
            native.validate(source, init)


class TestGoldenCommit:
    @pytest.fixture
    def commit_case(self, tmp_path, monkeypatch):
        selected, startup = tmp_path / "input.json", tmp_path / "config_db.json"
        desired = {
            "VERSIONS": {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}},
            "PORT": {"Ethernet0": {"speed": "100000"}},
            "VLAN_MEMBER": {"Vlan100|Ethernet0": {}},
            "ACL_TABLE": {"DATAACL": {"ports": ["Ethernet0", "Ethernet4"]}},
            "VLAN_INTERFACE": {},
        }
        selected.write_text(json.dumps(desired))
        startup.write_text('{"previous": true}')
        live = copy.deepcopy(desired)
        del live["VLAN_INTERFACE"]
        monkeypatch.setattr(config, "update_sonic_environment", mock.Mock())
        return selected, startup, live

    def test_commits_canonical_live_export_without_waiting_for_readiness(self, commit_case, monkeypatch):
        selected, startup, live = commit_case
        desired = json.loads(selected.read_text())
        desired["PORT"]["Ethernet0"]["speed"] = 100000
        selected.write_text(json.dumps(desired))
        raw = copy.deepcopy(live)
        raw["VLAN_MEMBER"] = {("Vlan100", "Ethernet0"): {}}
        connector = mock.Mock()
        connector.return_value.get_config.side_effect = lambda: copy.deepcopy(raw)

        def connect(wait_for_init=True):
            assert not wait_for_init, "CONFIG_DB_INITIALIZED has not been acknowledged"

        connector.return_value.connect.side_effect = connect
        monkeypatch.setattr(config, "ConfigDBPipeConnector", connector)
        native.commit(selected, startup)
        assert json.loads(startup.read_text()) == live
        assert connector.return_value.get_config.call_count >= 2
        assert json.loads(selected.read_text()) == desired

    @pytest.mark.parametrize("drift", ["version", "field", "extra", "empty-row", "list-member", "list-as-string"])
    def test_mismatch_refuses_to_replace_startup(self, commit_case, monkeypatch, drift):
        selected, startup, live = commit_case
        if drift == "version":
            live["VERSIONS"]["DATABASE"]["VERSION"] = "version_1_0_6"
        elif drift == "field":
            live["PORT"]["Ethernet0"]["speed"] = "10000"
        elif drift == "extra":
            live["PORT"]["Ethernet4"] = {}
        elif drift == "empty-row":
            del live["VLAN_MEMBER"]
        elif drift == "list-member":
            live["ACL_TABLE"]["DATAACL"]["ports"].pop()
        else:
            live["ACL_TABLE"]["DATAACL"]["ports"] = "Ethernet0,Ethernet4"
        monkeypatch.setattr(native, "_live_config", lambda: live)
        with pytest.raises(ValueError):
            native.commit(selected, startup)
        assert startup.read_text() == '{"previous": true}'
        config.update_sonic_environment.assert_not_called()

    @pytest.mark.parametrize("failure", ["replace", "disk-readback", "live-readback"])
    def test_commit_fails_on_save_or_readback(self, commit_case, monkeypatch, failure):
        selected, startup, live = commit_case
        snapshots = [live, {} if failure == "live-readback" else live]
        monkeypatch.setattr(native, "_live_config", mock.Mock(side_effect=snapshots))
        replace = os.replace

        def replace_and_check(staged, destination):
            assert Path(destination) == startup
            assert Path(staged).parent == startup.parent and Path(staged) != startup
            assert json.loads(Path(staged).read_text()) == live
            assert startup.read_text() == '{"previous": true}'
            if failure == "replace":
                raise OSError("injected replace failure")
            replace(staged, destination)
            if failure == "disk-readback":
                startup.write_text("{}")

        staged_replace = mock.Mock(side_effect=replace_and_check)
        monkeypatch.setattr(os, "replace", staged_replace)
        with pytest.raises(OSError if failure == "replace" else ValueError):
            native.commit(selected, startup)
        staged_replace.assert_called_once()
        if failure == "replace":
            assert startup.read_text() == '{"previous": true}'
        assert set(startup.parent.iterdir()) == {selected, startup}


class TestGoldenNativeHardwareAdmission:
    @pytest.fixture
    def hardware_case(self, get_cmd_module, tmp_path, monkeypatch):
        config, _ = get_cmd_module
        golden = TestGoldenAdmission._valid_golden_config()
        metadata = golden["DEVICE_METADATA"]["localhost"]
        platform_dir = tmp_path / metadata["platform"]
        sku_dir = platform_dir / metadata["hwsku"]
        sku_dir.mkdir(parents=True)
        platform_file = platform_dir / "platform.json"
        hwsku_file = sku_dir / "hwsku.json"
        TestGoldenAdmission._write_json(platform_file, {
            "interfaces": {
                "Ethernet0": {
                    "lanes": "0,1,2,3",
                    "index": "0,0,0,0",
                    "breakout_modes": {
                        "4x25G": ["Eth0", "Eth1", "Eth2", "Eth3"],
                        "1x100G": ["Eth0"],
                        "1x100G[40G]": ["Eth0"],
                        "1x100G[40G,25G]": ["Eth0"],
                        "1x50G(2)+2x25G(2)": ["Eth0", "Eth2", "Eth3"]
                    }
                }
            },
            "asic_sensors": {"poll_interval": 10, "poll_admin_status": "enable"}
        })
        TestGoldenAdmission._write_json(hwsku_file, {
            "interfaces": {"Ethernet0": {"default_brkout_mode": "4x25G", "role": "Ext"}}
        })
        golden["BREAKOUT_CFG"] = {"Ethernet0": {"brkout_mode": "1x100G"}}
        golden["PORT"]["Ethernet0"].update(lanes="0,1,2,3", subport="0", role="Ext")
        golden["ASIC_SENSORS"] = {
            "ASIC_SENSORS_POLLER_INTERVAL": {"interval": 10},
            "ASIC_SENSORS_POLLER_STATUS": {"admin_status": "enable"}
        }
        init_file = tmp_path / "init_cfg.json"
        TestGoldenAdmission._write_json(init_file, TestGoldenAdmission._valid_init_config())
        monkeypatch.setattr(config.device_info, "HOST_DEVICE_PATH", str(tmp_path))
        monkeypatch.setattr(config.device_info, "get_platform", mock.Mock(return_value=metadata["platform"]))
        monkeypatch.setattr(config.socket, "gethostname", lambda: "sonic")
        monkeypatch.setattr(config.device_info, "get_system_mac", mock.Mock(return_value=metadata["mac"]))
        monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: False)
        monkeypatch.setattr(config, "config_file_yang_validation", lambda filename: True)
        return init_file, golden, platform_file, hwsku_file

    @staticmethod
    def _validate(hardware_case):
        init_file, golden, platform_file, _ = hardware_case
        golden_file = platform_file.parent / "golden.json"
        TestGoldenAdmission._write_json(golden_file, golden)
        return native.validate(golden_file, init_file)

    @pytest.mark.parametrize("running_hwsku", ["Other-HWSKU", None])
    def test_supported_desired_sku_and_nondefault_breakout(self, hardware_case, running_hwsku):
        _, golden, _, _ = hardware_case
        with mock.patch.object(config.device_info, "get_hwsku", return_value=running_hwsku) as live_sku, \
                mock.patch.object(config.subprocess, "run", side_effect=AssertionError("No generic cfggen fallback")), \
                mock.patch.object(config, "_reload_config") as reload:
            self._validate(hardware_case)
        assert set(golden["PORT"]) == {"Ethernet0"}
        live_sku.assert_not_called()
        reload.assert_not_called()

    def test_requested_mixed_breakout_uses_canonical_children(self, hardware_case):
        _, golden, _, _ = hardware_case
        golden["BREAKOUT_CFG"]["Ethernet0"]["brkout_mode"] = "1x50G(2)+2x25G(2)"
        golden["PORT"] = {
            "Ethernet0": {"alias": "Eth0", "lanes": "0,1", "index": "0", "subport": "1",
                          "speed": "50000", "role": "Ext"},
            "Ethernet2": {"alias": "Eth2", "lanes": "2", "index": "0", "subport": "3",
                          "speed": "25000", "role": "Ext"},
            "Ethernet3": {"alias": "Eth3", "lanes": "3", "index": "0", "subport": "4",
                          "speed": "25000", "role": "Ext"}
        }
        self._validate(hardware_case)

    @pytest.mark.parametrize("mode,speed", [
        ("1x100G[40G]", "40000"),
        ("1x40G[100G]", "100000"),
        ("1x100000[40000]", 40000),
        ("1x100G[25G,40G]", "25000"),
    ])
    def test_alias_and_supported_speed_overrides_are_preserved(self, hardware_case, mode, speed):
        _, golden, _, _ = hardware_case
        golden["BREAKOUT_CFG"]["Ethernet0"]["brkout_mode"] = mode
        golden["PORT"]["Ethernet0"].update(alias="custom-alias", speed=speed)
        self._validate(hardware_case)

    @pytest.mark.parametrize("defect", ["stale-child", "unsupported-speed"])
    def test_invalid_port_layout_fails_admission(self, hardware_case, capsys, defect):
        _, golden, _, _ = hardware_case
        if defect == "stale-child":
            golden["PORT"]["Ethernet1"] = dict(golden["PORT"]["Ethernet0"], lanes="1", subport="2")
            diagnostic = "Ethernet1"
        else:
            golden["PORT"]["Ethernet0"]["speed"] = "800000"
            diagnostic = "Ethernet0.speed"

        with admission_error(capsys, diagnostic):
            self._validate(hardware_case)

    @pytest.mark.parametrize("ini_layout", [False, True])
    def test_unknown_nonoverlapping_port_is_rejected(self, hardware_case, capsys, monkeypatch, ini_layout):
        init, golden, platform_file, hwsku_file = hardware_case
        if ini_layout:
            platform_file.unlink()
            hwsku_file.unlink()
            golden.pop("BREAKOUT_CFG")
            (hwsku_file.parent / "port_config.ini").write_text(
                "# name lanes alias index speed\nEthernet0 0,1,2,3 Eth0 0 100000\n"
            )
        golden["PORT"]["Ethernet4"] = dict(golden["PORT"]["Ethernet0"], lanes="4,5,6,7", index="1")
        golden["DEVICE_METADATA"]["localhost"]["platform"] = "different-platform"
        self._assert_prepare_reports(init, golden, capsys, monkeypatch,
                                     "Golden PORT contains ports outside the selected HWSKU/breakout")

    @staticmethod
    def _assert_prepare_reports(init, golden, capsys, monkeypatch, reason):
        source, work = init.with_name("golden.json"), init.with_name("private")
        TestGoldenAdmission._write_json(source, golden)
        work.mkdir(mode=0o700)
        monkeypatch.setattr(sys, "argv", ["golden", "prepare", str(source), str(init), str(work)])
        with mock.patch.object(config.log, "log_error") as boot_log:
            assert native._main() == 1
        message = f"Native configuration prepare failed ({reason})"
        boot_log.assert_called_once_with(message)
        captured = capsys.readouterr()
        assert not captured.out and captured.err.strip() == message

    @pytest.mark.parametrize("speed", ["25000", "100000.0", True, []])
    def test_unadvertised_or_malformed_breakout_speed_is_rejected(self, hardware_case, capsys, speed):
        _, golden, _, _ = hardware_case
        golden["BREAKOUT_CFG"]["Ethernet0"]["brkout_mode"] = "1x100G[40G]"
        golden["PORT"]["Ethernet0"]["speed"] = speed
        with admission_error(capsys, "Ethernet0.speed"):
            self._validate(hardware_case)

    @pytest.mark.parametrize("speeds,valid", [
        (("25000", "10000", "25000"), True),
        (("10000", "25000", "25000"), False),
        (("50000", "50000", "25000"), False),
    ])
    def test_mixed_breakout_speed_choices_are_segment_specific(self, hardware_case, capsys, speeds, valid):
        _, golden, platform_file, _ = hardware_case
        mode = "1x50G[25G](2)+2x25G[10G](2)"
        platform = json.loads(platform_file.read_text())
        platform["interfaces"]["Ethernet0"]["breakout_modes"][mode] = ["Eth0", "Eth2", "Eth3"]
        TestGoldenAdmission._write_json(platform_file, platform)
        golden["BREAKOUT_CFG"]["Ethernet0"]["brkout_mode"] = mode
        golden["PORT"] = {
            "Ethernet0": {"alias": "Eth0", "lanes": "0,1", "index": "0", "subport": "1",
                          "speed": speeds[0], "role": "Ext"},
            "Ethernet2": {"alias": "Eth2", "lanes": "2", "index": "0", "subport": "3",
                          "speed": speeds[1], "role": "Ext"},
            "Ethernet3": {"alias": "Eth3", "lanes": "3", "index": "0", "subport": "4",
                          "speed": speeds[2], "role": "Ext"},
        }
        with nullcontext() if valid else admission_error(capsys, ".speed"):
            self._validate(hardware_case)

    def test_explicit_supported_sku_directory_link(self, hardware_case):
        _, _, platform_file, hwsku_file = hardware_case
        sku_dir = hwsku_file.parent
        shared_sku = platform_file.parent / "shared-sku"
        sku_dir.rename(shared_sku)
        sku_dir.symlink_to(shared_sku, target_is_directory=True)
        self._validate(hardware_case)

    @pytest.mark.parametrize("field,value", [("lanes", [0, 1, 2, 3]), ("index", 0)])
    def test_malformed_platform_port_reports_admission_error(self, hardware_case, capsys, field, value):
        _, _, platform_file, _ = hardware_case
        platform = json.loads(platform_file.read_text())
        platform["interfaces"]["Ethernet0"][field] = value
        TestGoldenAdmission._write_json(platform_file, platform)
        with admission_error(capsys, "Failed to validate HWSKU"):
            self._validate(hardware_case)

    @pytest.mark.parametrize("table,field,value,reason", [
        *[("PORT", field, value, f"Golden PORT.{field} does not match the selected HWSKU/breakout; check the port map")
          for field, value in (("lanes", "4,5,6,7"), ("index", "1"), ("subport", "1"))],
        ("PORT", "speed", "800000",
         "Golden PORT.speed is not supported by the selected breakout; check the requested port speed"),
        ("BREAKOUT_CFG", "brkout_mode", "8x100G",
         "Cannot derive the requested breakout mode from the target port map; check BREAKOUT_CFG"),
    ])
    def test_incompatible_layout_reports_safe_prepare_reason(self, hardware_case, capsys, monkeypatch,
                                                             table, field, value, reason):
        init, golden, _, _ = hardware_case
        golden[table]["Ethernet0"][field] = value
        self._assert_prepare_reports(init, golden, capsys, monkeypatch, reason)

    @pytest.mark.parametrize("table,key,field", [
        ("PORT", "Ethernet0", "role"),
        ("PORT", "Ethernet0", "lanes"),
    ])
    def test_target_image_fields_remain_required(self, hardware_case, capsys, table, key, field):
        _, golden, _, _ = hardware_case
        del golden[table][key][field]
        with admission_error(capsys, f"{table}.{key}.{field}"):
            self._validate(hardware_case)

    @pytest.mark.parametrize("table,key,field", [
        ("PORT", "Ethernet0", "alias"),
        ("ASIC_SENSORS", "ASIC_SENSORS_POLLER_INTERVAL", "interval"),
    ])
    def test_fresh_alias_and_sensor_presence_follow_target_init(self, hardware_case, capsys, table, key, field):
        init, golden, platform_file, _ = hardware_case
        value = golden[table][key].pop(field)
        if table == "ASIC_SENSORS":
            del golden[table]
        admitted = self._validate(hardware_case)
        assert field not in admitted.get(table, {}).get(key, {})

        with admission_error(capsys, f"HWSKU config: {table}"):
            native._admit_snapshot(platform_file.parent / "golden.json", init, fresh=False, fill_mac=False)

        TestGoldenAdmission._write_json(init, {table: {key: {field: value}}})
        with admission_error(capsys, f"init config: {table}"):
            self._validate(hardware_case)

    @pytest.mark.parametrize("breakout,diagnostic", [
        ({}, "missing: Ethernet0"),
        ({"Ethernet0": {}}, "brkout_mode"),
        ({"Ethernet0": {"brkout_mode": "8x100G"}}, "Cannot derive the requested breakout mode"),
        ({"Ethernet0": {"brkout_mode": "1x100Ggarbage"}}, "Invalid golden BREAKOUT_CFG brkout_mode"),
        ({"Ethernet0": {"brkout_mode": "1x100G[40G]garbage"}}, "Invalid golden BREAKOUT_CFG brkout_mode"),
        ({"Ethernet0": {"brkout_mode": "1x50G(2)+2x25G(2)garbage"}}, "Invalid golden BREAKOUT_CFG brkout_mode"),
        ({"Ethernet0": {"brkout_mode": "1x100G"}, "Ethernet4": {"brkout_mode": "1x100G"}},
         "unknown: Ethernet4")
    ])
    def test_invalid_breakout_fails_before_reload(self, hardware_case, capsys, breakout, diagnostic):
        _, golden, _, _ = hardware_case
        golden["BREAKOUT_CFG"] = breakout
        with admission_error(capsys, diagnostic):
            self._validate(hardware_case)

    @pytest.mark.parametrize("hwsku", ["Unavailable-SKU", "../Force10-S6000", "other/sku", "other\\sku", " sku "])
    def test_unsupported_or_unsafe_sku_fails_before_reload(self, hardware_case, capsys, hwsku):
        _, golden, _, _ = hardware_case
        golden["DEVICE_METADATA"]["localhost"]["hwsku"] = hwsku
        with admission_error(capsys, "HWSKU" if hwsku == "Unavailable-SKU" else "hwsku path component"):
            self._validate(hardware_case)

    @pytest.mark.parametrize("source,contents", [
        ("platform", "{"),
        ("platform", '{"interfaces": {}}'),
        ("hwsku", '{"interfaces": []}'),
        ("hwsku", '{}'),
        ("platform", '{"asic_sensors": {}}')
    ])
    def test_invalid_authoritative_json_does_not_fall_back_to_ini(self, hardware_case, source, contents):
        _, golden, platform_file, hwsku_file = hardware_case
        (hwsku_file.parent / "port_config.ini").write_text(
            "# name lanes alias index speed\nEthernet0 0,1,2,3 Eth0 0 100000\n"
        )
        golden.pop("BREAKOUT_CFG")
        (platform_file if source == "platform" else hwsku_file).write_text(contents)
        with pytest.raises((click.ClickException, click.Abort)):
            self._validate(hardware_case)

    def test_broken_platform_link_does_not_fall_back_to_ini(self, hardware_case, capsys):
        _, _, platform_file, hwsku_file = hardware_case
        platform_file.unlink()
        platform_file.symlink_to(platform_file.parent / "absent.json")
        (hwsku_file.parent / "port_config.ini").write_text("Ethernet0 0,1,2,3 Eth0 0\n")
        with admission_error(capsys, "platform config"):
            self._validate(hardware_case)

    @pytest.mark.parametrize("request_breakout", [False, True])
    def test_explicit_ini_support_with_sensor_only_platform(self, hardware_case, capsys, request_breakout):
        _, golden, platform_file, hwsku_file = hardware_case
        TestGoldenAdmission._write_json(platform_file, {
            "asic_sensors": {"poll_interval": 10, "poll_admin_status": "enable"}
        })
        hwsku_file.unlink()
        (hwsku_file.parent / "port_config.ini").write_text(
            "# name lanes alias index speed\nEthernet0 0,1,2,3 Eth0 0 100000\n"
        )
        if not request_breakout:
            golden.pop("BREAKOUT_CFG")
            self._validate(hardware_case)
        else:
            with admission_error(capsys, "requires platform.json and hwsku.json"):
                self._validate(hardware_case)

    @pytest.mark.parametrize("contents", [None, ""])
    def test_missing_or_empty_explicit_ini_fails_before_reload(self, hardware_case, capsys, contents):
        _, golden, platform_file, hwsku_file = hardware_case
        platform_file.unlink()
        hwsku_file.unlink()
        golden.pop("BREAKOUT_CFG")
        if contents is not None:
            (hwsku_file.parent / "port_config.ini").write_text(contents)
        with admission_error(capsys, "Failed to validate HWSKU"):
            self._validate(hardware_case)


class TestBMPConfig(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        yield
        print("TEARDOWN")
        os.environ["UTILITIES_UNIT_TESTING"] = "0"

    @pytest.mark.parametrize("table_name", [
        "bgp-neighbor-table",
        "bgp-rib-in-table",
        "bgp-rib-out-table"
    ])
    @pytest.mark.parametrize("enabled", ["true", "false"])
    @pytest.mark.parametrize("filename", ["bmp_invalid.json", "bmp.json"])
    def test_enable_disable_table(
            self,
            get_cmd_module,
            setup_single_broadcom_asic,
            table_name,
            enabled,
            filename):
        (config, show) = get_cmd_module
        jsonfile_config = os.path.join(mock_bmp_db_path, filename)
        config.DEFAULT_CONFIG_DB_FILE = jsonfile_config
        runner = CliRunner()
        db = Db()

        # Enable table
        result = runner.invoke(config.config.commands["bmp"].commands["enable"],
                               [table_name], obj=db)
        assert result.exit_code == 0

        # Disable table
        result = runner.invoke(config.config.commands["bmp"].commands["disable"],
                               [table_name], obj=db)
        assert result.exit_code == 0

        # Enable table again
        result = runner.invoke(config.config.commands["bmp"].commands["enable"],
                               [table_name], obj=db)
        assert result.exit_code == 0


class TestConfigReloadMasic(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        # change to multi asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

    def _create_dummy_config(self, path, content):
        """Helper method to create a dummy config file with JSON content."""
        with open(path, 'w') as f:
            f.write(json.dumps(content))

    def test_config_reload_onefile_masic(self):
        def read_json_file_side_effect(filename):
            return {
                "localhost": {
                    "DEVICE_METADATA": {
                        "localhost": {
                            "default_bgp_status": "down",
                            "default_pfcwd_status": "enable",
                            "deployment_id": "1",
                            "docker_routing_config_mode": "separated",
                            "hostname": "sonic-switch",
                            "hwsku": "Mellanox-SN3800-D112C8",
                            "mac": "1d:34:db:16:a6:00",
                            "platform": "x86_64-mlnx_msn3800-r0",
                            "peer_switch": "sonic-switch",
                            "type": "ToRRouter",
                            "suppress-fib-pending": "enabled"
                        }
                    }
                },
                "asic0": {
                    "DEVICE_METADATA": {
                        "localhost": {
                            "asic_id": "01.00.0",
                            "asic_name": "asic0",
                            "bgp_asn": "65100",
                            "cloudtype": "None",
                            "default_bgp_status": "down",
                            "default_pfcwd_status": "enable",
                            "deployment_id": "1",
                            "docker_routing_config_mode": "separated",
                            "hostname": "sonic",
                            "hwsku": "multi_asic",
                            "mac": "02:42:f0:7f:01:05",
                            "platform": "multi_asic",
                            "region": "None",
                            "sub_role": "FrontEnd",
                            "type": "LeafRouter"
                        }
                    }
                },
                "asic1": {
                    "DEVICE_METADATA": {
                        "localhost": {
                            "asic_id": "08:00.0",
                            "asic_name": "asic1",
                            "bgp_asn": "65100",
                            "cloudtype": "None",
                            "default_bgp_status": "down",
                            "default_pfcwd_status": "enable",
                            "deployment_id": "1",
                            "docker_routing_config_mode": "separated",
                            "hostname": "sonic",
                            "hwsku": "multi_asic",
                            "mac": "02:42:f0:7f:01:06",
                            "platform": "multi_asic",
                            "region": "None",
                            "sub_role": "BackEnd",
                            "type": "LeafRouter"
                        }
                    }
                }
            }

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)),\
            mock.patch('config.main.read_json_file',
                       mock.MagicMock(side_effect=read_json_file_side_effect)):

            runner = CliRunner()

            result = runner.invoke(config.config.commands["reload"], ["-y", "-f", "all_config_db.json"])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert "\n".join([li.rstrip() for li in result.output.split('\n')]) == \
                reload_config_masic_onefile_output.format(config.SYSTEM_RELOAD_LOCK)

    def test_config_reload_onefile_gen_sysinfo_masic(self):
        def read_json_file_side_effect(filename):
            return {
                "localhost": {
                    "DEVICE_METADATA": {
                        "localhost": {
                            "default_bgp_status": "down",
                            "default_pfcwd_status": "enable",
                            "deployment_id": "1",
                            "docker_routing_config_mode": "separated",
                            "hostname": "sonic-switch",
                            "hwsku": "Mellanox-SN3800-D112C8",
                            "peer_switch": "sonic-switch",
                            "type": "ToRRouter",
                            "suppress-fib-pending": "enabled"
                        }
                    }
                },
                "asic0": {
                    "DEVICE_METADATA": {
                        "localhost": {
                            "asic_id": "01.00.0",
                            "asic_name": "asic0",
                            "bgp_asn": "65100",
                            "cloudtype": "None",
                            "default_bgp_status": "down",
                            "default_pfcwd_status": "enable",
                            "deployment_id": "1",
                            "docker_routing_config_mode": "separated",
                            "hostname": "sonic",
                            "hwsku": "multi_asic",
                            "region": "None",
                            "sub_role": "FrontEnd",
                            "type": "LeafRouter"
                        }
                    }
                },
                "asic1": {
                    "DEVICE_METADATA": {
                        "localhost": {
                            "asic_id": "08:00.0",
                            "asic_name": "asic1",
                            "bgp_asn": "65100",
                            "cloudtype": "None",
                            "default_bgp_status": "down",
                            "default_pfcwd_status": "enable",
                            "deployment_id": "1",
                            "docker_routing_config_mode": "separated",
                            "hostname": "sonic",
                            "hwsku": "multi_asic",
                            "region": "None",
                            "sub_role": "BackEnd",
                            "type": "LeafRouter"
                        }
                    }
                }
            }

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)),\
            mock.patch('config.main.read_json_file',
                       mock.MagicMock(side_effect=read_json_file_side_effect)):

            runner = CliRunner()

            result = runner.invoke(config.config.commands["reload"], ["-y", "-f", "all_config_db.json"])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert "\n".join(
                [li.rstrip() for li in result.output.split('\n')]
            ) == reload_config_masic_onefile_gen_sysinfo_output.format(config.SYSTEM_RELOAD_LOCK)

    def test_config_reload_onefile_bad_format_masic(self):
        def read_json_file_side_effect(filename):
            return {
                "localhost": {},
                "asic0": {}
            }

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)),\
            mock.patch('config.main.read_json_file',
                       mock.MagicMock(side_effect=read_json_file_side_effect)):

            runner = CliRunner()

            result = runner.invoke(config.config.commands["reload"], ["-y", "-f", "all_config_db.json"])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code != 0
            assert "Input file all_config_db.json must contain all asics config" in result.output

    def test_config_reload_multiple_files(self):
        dummy_cfg_file = os.path.join(os.sep, "tmp", "config.json")
        dummy_cfg_file_asic0 = os.path.join(os.sep, "tmp", "config0.json")
        dummy_cfg_file_asic1 = os.path.join(os.sep, "tmp", "config1.json")
        device_metadata = {
            "DEVICE_METADATA": {
                "localhost": {
                    "platform": "some_platform",
                    "mac": "02:42:f0:7f:01:05"
                }
            }
        }
        self._create_dummy_config(dummy_cfg_file, device_metadata)
        self._create_dummy_config(dummy_cfg_file_asic0, device_metadata)
        self._create_dummy_config(dummy_cfg_file_asic1, device_metadata)

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)):
            runner = CliRunner()
            # 3 config files: 1 for host and 2 for asic
            cfg_files = f"{dummy_cfg_file},{dummy_cfg_file_asic0},{dummy_cfg_file_asic1}"

            result = runner.invoke(
                config.config.commands["reload"],
                [cfg_files, '-y', '-f'])

            assert result.exit_code == 0
            assert "\n".join([li.rstrip() for li in result.output.split('\n')]) == \
                RELOAD_MASIC_CONFIG_DB_OUTPUT.format(config.SYSTEM_RELOAD_LOCK)

    def test_config_reload_multiple_files_with_spaces(self):
        dummy_cfg_file = os.path.join(os.sep, "tmp", "config.json")
        dummy_cfg_file_asic0 = os.path.join(os.sep, "tmp", "config0.json")
        dummy_cfg_file_asic1 = os.path.join(os.sep, "tmp", "config1.json")
        device_metadata = {
            "DEVICE_METADATA": {
                "localhost": {
                    "platform": "some_platform",
                    "mac": "02:42:f0:7f:01:05"
                }
            }
        }
        self._create_dummy_config(dummy_cfg_file, device_metadata)
        self._create_dummy_config(dummy_cfg_file_asic0, device_metadata)
        self._create_dummy_config(dummy_cfg_file_asic1, device_metadata)

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)):
            runner = CliRunner()
            # add unnecessary spaces and comma at the end
            cfg_files = f"   {dummy_cfg_file} ,{dummy_cfg_file_asic0},  {dummy_cfg_file_asic1},"

            result = runner.invoke(
                config.config.commands["reload"],
                [cfg_files, '-y', '-f'])

            assert result.exit_code == 0
            assert "\n".join([li.rstrip() for li in result.output.split('\n')]) == \
                RELOAD_MASIC_CONFIG_DB_OUTPUT.format(config.SYSTEM_RELOAD_LOCK)

    def test_config_reload_default_files_validate_all_namespaces(self):
        dummy_cfg_file = os.path.join(
            os.sep, "tmp", "reload_validate_config_db.json"
        )
        dummy_cfg_file_asic0 = os.path.join(
            os.sep, "tmp", "reload_validate_config_db0.json"
        )
        dummy_cfg_file_asic1 = os.path.join(
            os.sep, "tmp", "reload_validate_config_db1.json"
        )
        device_metadata = {
            "DEVICE_METADATA": {
                "localhost": {
                    "platform": "some_platform",
                    "mac": "02:42:f0:7f:01:05"
                }
            }
        }
        self._create_dummy_config(dummy_cfg_file, device_metadata)
        self._create_dummy_config(dummy_cfg_file_asic0, device_metadata)
        self._create_dummy_config(dummy_cfg_file_asic1, device_metadata)

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(
                            side_effect=mock_run_command_side_effect
                        )), \
                mock.patch.object(
                    config, 'DEFAULT_CONFIG_DB_FILE', dummy_cfg_file
                ), \
                mock.patch(
                    'config.main.config_file_yang_validation',
                    return_value=True
                ) as mock_validate_config:
            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["reload"], ['-y', '-n']
            )

            assert result.exit_code == 0
            assert mock_validate_config.call_count == 3
            assert mock_validate_config.call_args_list == [
                mock.call(dummy_cfg_file),
                mock.call(dummy_cfg_file_asic0),
                mock.call(dummy_cfg_file_asic1),
            ]

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()


class TestLoadMinigraph(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    def test_help_marks_command_as_deprecated(self, get_cmd_module):
        (config, _) = get_cmd_module
        result = CliRunner().invoke(
            config.config.commands["load_minigraph"],
            ["--help"]
        )

        assert result.exit_code == 0
        assert "Deprecated compatibility path" in result.output

    def read_json_file_side_effect(self, filename):
        return {
            'DEVICE_METADATA': {
                'localhost': {
                    'platform': 'x86_64-mlnx_msn2700-r0',
                    'mac': '00:02:03:04:05:07'
                }
            }
        }

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    @mock.patch('config.main.subprocess.check_call')
    def test_load_minigraph(self, mock_check_call, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch("utilities_common.cli.run_command",
                        side_effect=mock_run_command_side_effect) as mock_run_command, \
                mock.patch("config.main.log.log_warning") as warning:
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["-y"])
            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code == 0
            assert "\n".join([line.rstrip() for line in result.output.split('\n')]) == \
                (load_minigraph_command_output.format(config.SYSTEM_RELOAD_LOCK))
            warning.assert_any_call(
                "'load_minigraph' is deprecated; use native provisioning for complete golden configuration"
            )
            # Verify "systemctl reset-failed" is called for services under sonic.target
            mock_run_command.assert_any_call(['systemctl', 'reset-failed', 'swss'])
            mock_run_command.assert_any_call(['systemctl', 'reset-failed', 'pmon'])
            assert mock_run_command.call_count == 23

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs',
                mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_lock_failure(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, _) = get_cmd_module

            fd = open(config.SYSTEM_RELOAD_LOCK, 'r')
            assert flock.acquire_flock(fd, 0)

            try:
                runner = CliRunner()
                result = runner.invoke(config.config.commands["load_minigraph"], ["-y"])
                print(result.exit_code)
                print(result.output)
                traceback.print_tb(result.exc_info[2])
                assert result.exit_code != 0
                assert result.output == \
                    (load_minigraph_lock_failure_output.format(config.SYSTEM_RELOAD_LOCK))
                assert mock_run_command.call_count == 0
            finally:
                flock.release_flock(fd)

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs',
                mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_bypass_lock(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, _) = get_cmd_module

            fd = open(config.SYSTEM_RELOAD_LOCK, 'r')
            assert flock.acquire_flock(fd, 0)

            try:
                runner = CliRunner()
                result = runner.invoke(config.config.commands["load_minigraph"], ["-y", "-b"])
                print(result.exit_code)
                print(result.output)
                traceback.print_tb(result.exc_info[2])
                assert result.exit_code == 0
                assert result.output == \
                    load_minigraph_command_bypass_lock_output.format(config.SYSTEM_RELOAD_LOCK)
                mock_run_command.assert_any_call(['systemctl', 'reset-failed', 'swss'])
                mock_run_command.assert_any_call(['systemctl', 'reset-failed', 'pmon'])
                assert mock_run_command.call_count == 17
            finally:
                flock.release_flock(fd)

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=(load_minigraph_platform_path, None)))
    def test_load_minigraph_platform_plugin(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["-y"])
            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code == 0
            assert "\n".join([line.rstrip() for line in result.output.split('\n')]) == \
                (load_minigraph_platform_plugin_command_output.format(config.SYSTEM_RELOAD_LOCK))
            # Verify "systemctl reset-failed" is called for services under sonic.target
            mock_run_command.assert_any_call(['systemctl', 'reset-failed', 'swss'])
            mock_run_command.assert_any_call(['systemctl', 'reset-failed', 'pmon'])
            assert mock_run_command.call_count == 17

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=(load_minigraph_platform_false_path, None)))
    def test_load_minigraph_platform_plugin_fail(self, get_cmd_module, setup_single_broadcom_asic):
        print(load_minigraph_platform_false_path)
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["-y"])
            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code != 0
            assert "Platform plugin failed" in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_port_config_bad_format(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch(
            "utilities_common.cli.run_command",
            mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module

            # Not in an array
            port_config = {"PORT": {"Ethernet0": {"admin_status": "up"}}}
            self.check_port_config(None, config, port_config, "Failed to load port_config.json, Error: Bad format: port_config is not an array")

            # No PORT table
            port_config = [{}]
            self.check_port_config(None, config, port_config, "Failed to load port_config.json, Error: Bad format: PORT table not exists")

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_port_config_inconsistent_port(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch(
            "utilities_common.cli.run_command",
            mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module

            db = Db()
            db.cfgdb.set_entry("PORT", "Ethernet1", {"admin_status": "up"})
            port_config = [{"PORT": {"Eth1": {"admin_status": "up"}}}]
            self.check_port_config(db, config, port_config, "Failed to load port_config.json, Error: Port Eth1 is not defined in current device")

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_port_config(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch(
            "utilities_common.cli.run_command",
            mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module
            db = Db()

            # From up to down
            db.cfgdb.set_entry("PORT", "Ethernet0", {"admin_status": "up"})
            port_config = [{"PORT": {"Ethernet0": {"admin_status": "down"}}}]
            self.check_port_config(db, config, port_config, "config interface shutdown Ethernet0")

            # From down to up
            db.cfgdb.set_entry("PORT", "Ethernet0", {"admin_status": "down"})
            port_config = [{"PORT": {"Ethernet0": {"admin_status": "up"}}}]
            self.check_port_config(db, config, port_config, "config interface startup Ethernet0")

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def check_port_config(self, db, config, port_config, expected_output):
        def read_json_file_side_effect(filename):
            return port_config
        with mock.patch('config.main.read_json_file', mock.MagicMock(side_effect=read_json_file_side_effect)):
            def is_file_side_effect(filename):
                return True if 'port_config' in filename else False
            with mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)):
                runner = CliRunner()
                result = runner.invoke(config.config.commands["load_minigraph"], ["-y"], obj=db)
                print(result.exit_code)
                print(result.output)
                assert result.exit_code == 0
                assert expected_output in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_non_exist_golden_config_path(self, get_cmd_module):
        def is_file_side_effect(filename):
            return True if 'golden_config' in filename else False
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command, \
                mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)):
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["--override_config", "--golden_config_path", "non_exist.json", "-y"])
            assert result.exit_code != 0
            assert "Cannot find 'non_exist.json'" in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_specified_golden_config_path(self, get_cmd_module):
        def is_file_side_effect(filename):
            return True if 'golden_config' in filename else False

        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command, \
                mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)), \
                mock.patch('config.main.read_json_file', mock.MagicMock(side_effect=self.read_json_file_side_effect)):
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["--override_config", "--golden_config_path",  "golden_config.json", "-y"])
            assert result.exit_code == 0
            assert "config override-config-table golden_config.json" in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_default_golden_config_path(self, get_cmd_module):
        def is_file_side_effect(filename):
            return True if 'golden_config' in filename else False

        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command, \
                mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)), \
                mock.patch('config.main.read_json_file', mock.MagicMock(side_effect=self.read_json_file_side_effect)):
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["--override_config", "-y"])
            assert result.exit_code == 0
            assert "config override-config-table /etc/sonic/golden_config_db.json" in result.output

    @mock.patch(
            'sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs',
            mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_invalid_golden_config(self, get_cmd_module):
        def is_file_side_effect(filename):
            return True if 'golden_config' in filename else False

        with mock.patch("utilities_common.cli.run_command",
                        mock.MagicMock(side_effect=mock_run_command_side_effect)), \
                mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)), \
                mock.patch('config.main.read_json_file', mock.MagicMock(return_value=[])):
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["--override_config", "-y"])
            assert result.exit_code != 0
            assert "Invalid golden config file:" in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs',
                mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_hard_dependency_check(self, get_cmd_module):
        def is_file_side_effect(filename):
            return True if 'golden_config' in filename else False

        def read_json_file_side_effect(filename):
            return {
                "AAA": {
                    "authentication": {
                        "login": "tacacs+"
                    }
                },
                "TACPLUS": {
                    "global": {
                    }
                }
            }

        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)), \
                mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)), \
                mock.patch('config.main.read_json_file', mock.MagicMock(side_effect=read_json_file_side_effect)):
            (config, _) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["--override_config", "-y"])
            assert result.exit_code != 0
            assert "Authentication with 'tacacs+' is not allowed when passkey not exists." in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs',
                mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_no_yang_failure(self, get_cmd_module):
        def is_file_side_effect(filename):
            return True if 'golden_config' in filename else False

        def read_json_file_side_effect(filename):
            return {
                "NEW_FEATURE": {
                    "global": {
                        "state": "enable"
                    }
                }
            }

        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)), \
                mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)), \
                mock.patch('config.main.read_json_file', mock.MagicMock(side_effect=read_json_file_side_effect)):
            (config, _) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["--override_config", "-y"])
            assert result.exit_code != 0
            assert "Config tables are missing yang models: dict_keys(['NEW_FEATURE'])" in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_traffic_shift_away(self, get_cmd_module):
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()
            result = runner.invoke(config.config.commands["load_minigraph"], ["-ty"])
            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code == 0
            assert "TSA" in result.output

    @mock.patch('sonic_py_common.device_info.get_paths_to_platform_and_hwsku_dirs', mock.MagicMock(return_value=("dummy_path", None)))
    def test_load_minigraph_with_traffic_shift_away_with_golden_config(self, get_cmd_module):
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            def is_file_side_effect(filename):
                return True if 'golden_config' in filename else False

            with mock.patch('os.path.isfile', mock.MagicMock(side_effect=is_file_side_effect)), \
                    mock.patch('config.main.read_json_file', mock.MagicMock(
                        side_effect=self.read_json_file_side_effect)):
                (config, show) = get_cmd_module
                db = Db()
                golden_config = {}
                runner = CliRunner()
                result = runner.invoke(config.config.commands["load_minigraph"], ["-ty", "--override_config"])
                print(result.exit_code)
                print(result.output)
                traceback.print_tb(result.exc_info[2])
                assert result.exit_code == 0
                assert "TSA" in result.output
                assert "[WARNING] Golden configuration may override Traffic-shift-away state" in result.output

    def test_config_file_yang_validation(self):
        # Test with empty config
        with mock.patch('config.main.read_json_file', return_value="") as mock_read_json_file:
            with mock.patch('config.main.sonic_yang.SonicYang.loadYangModel') as mock_load_yang_model:
                assert not config_file_yang_validation('dummy_file.json')
                mock_read_json_file.assert_called_once_with('dummy_file.json')
                mock_load_yang_model.assert_not_called()

        # Test with non-dict config
        with mock.patch('config.main.read_json_file', return_value=[]) as mock_read_json_file:
            with mock.patch('config.main.sonic_yang.SonicYang.loadYangModel') as mock_load_yang_model:
                assert not config_file_yang_validation('dummy_file.json')
                mock_read_json_file.assert_called_once_with('dummy_file.json')
                mock_load_yang_model.assert_not_called()

        # Test with valid config
        valid_config = {
                'DEVICE_METADATA': {
                    'localhost': {
                        'platform': 'x86_64-mlnx_msn2700-r0',
                        'mac': '00:02:03:04:05:07'
                    }
                }
            }

        with mock.patch('config.main.read_json_file', return_value=valid_config) as mock_read_json_file, \
                mock.patch('config.main.multi_asic.is_multi_asic', return_value=False), \
                mock.patch('config.main.sonic_yang.SonicYang.loadYangModel') as mock_load_yang_model, \
                mock.patch('config.main.sonic_yang.SonicYang.loadData') as mock_load_data, \
                mock.patch('config.main.sonic_yang.SonicYang.validate_data_tree') as mock_validate_data_tree:
            assert config_file_yang_validation('dummy_file.json')
            mock_read_json_file.assert_called_once_with('dummy_file.json')
            mock_load_yang_model.assert_called_once()
            mock_load_data.assert_called_once_with(configdbJson=valid_config)
            mock_validate_data_tree.assert_called_once()

    @classmethod
    def teardown_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        print("TEARDOWN")

class TestReloadConfig(object):
    dummy_cfg_file = os.path.join(os.sep, "tmp", "config.json")

    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    def add_sysinfo_to_cfg_file(self):
        with open(self.dummy_cfg_file, 'w') as f:
            device_metadata = {
                "DEVICE_METADATA": {
                    "localhost": {
                        "platform": "some_platform",
                        "mac": "02:42:f0:7f:01:05"
                    }
                }
            }
            f.write(json.dumps(device_metadata))

    def test_reload_config_invalid_input(self, get_cmd_module, setup_single_broadcom_asic):
        open(self.dummy_cfg_file, 'w').close()
        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["reload"],
                [self.dummy_cfg_file, '-y', '-f'])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code != 0

    def test_reload_config_no_sysinfo(self, get_cmd_module, setup_single_broadcom_asic):
        with open(self.dummy_cfg_file, 'w') as f:
            device_metadata = {
                "DEVICE_METADATA": {
                    "localhost": {
                        "hwsku": "some_hwsku"
                    }
                }
            }
            f.write(json.dumps(device_metadata))

        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["reload"],
                [self.dummy_cfg_file, '-y', '-f'])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code == 0

    def test_reload_config(self, get_cmd_module, setup_single_broadcom_asic):
        self.add_sysinfo_to_cfg_file()
        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["reload"],
                [self.dummy_cfg_file, '-y', '-f'])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code == 0
            assert "\n".join([l.rstrip() for l in result.output.split('\n')]) \
                == RELOAD_CONFIG_DB_OUTPUT.format(config.SYSTEM_RELOAD_LOCK)

    def test_reload_config_lock_failure(self, get_cmd_module, setup_single_broadcom_asic):
        self.add_sysinfo_to_cfg_file()
        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ):
            (config, show) = get_cmd_module
            runner = CliRunner()

            fd = open(config.SYSTEM_RELOAD_LOCK, 'r')
            assert flock.acquire_flock(fd, 0)

            try:
                result = runner.invoke(
                    config.config.commands["reload"],
                    [self.dummy_cfg_file, '-y', '-f'])

                print(result.exit_code)
                print(result.output)
                traceback.print_tb(result.exc_info[2])
                assert result.exit_code != 0
                assert "\n".join([line.rstrip() for line in result.output.split('\n')]) \
                    == RELOAD_CONFIG_DB_LOCK_FAILURE_OUTPUT.format(config.SYSTEM_RELOAD_LOCK)
            finally:
                flock.release_flock(fd)

    def test_reload_config_bypass_lock(self, get_cmd_module, setup_single_broadcom_asic):
        self.add_sysinfo_to_cfg_file()
        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ):
            (config, show) = get_cmd_module
            runner = CliRunner()

            fd = open(config.SYSTEM_RELOAD_LOCK, 'r')
            assert flock.acquire_flock(fd, 0)

            try:
                result = runner.invoke(
                    config.config.commands["reload"],
                    [self.dummy_cfg_file, '-y', '-f', '-b'])

                print(result.exit_code)
                print(result.output)
                traceback.print_tb(result.exc_info[2])
                assert result.exit_code == 0
                assert "\n".join([line.rstrip() for line in result.output.split('\n')]) \
                    == RELOAD_CONFIG_DB_BYPASS_LOCK_OUTPUT.format(config.SYSTEM_RELOAD_LOCK)
            finally:
                flock.release_flock(fd)

    def test_config_reload_disabled_service(self, get_cmd_module, setup_single_broadcom_asic):
        self.add_sysinfo_to_cfg_file()
        with mock.patch(
               "utilities_common.cli.run_command",
               mock.MagicMock(side_effect=mock_run_command_side_effect_disabled_timer)
        ) as mock_run_command:
            (config, show) = get_cmd_module

            runner = CliRunner()
            result = runner.invoke(config.config.commands["reload"], [self.dummy_cfg_file, "-y"])

            print(result.exit_code)
            print(result.output)
            print(reload_config_with_disabled_service_output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0

            assert "\n".join([line.rstrip() for line in result.output.split('\n')]) == \
                reload_config_with_disabled_service_output.format(config.SYSTEM_RELOAD_LOCK)

    def test_reload_yang_config(self, get_cmd_module,
                                        setup_single_broadcom_asic):
        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ) as mock_run_command:
            (config, show) = get_cmd_module
            runner = CliRunner()

            result = runner.invoke(config.config.commands["reload"],
                                    [self.dummy_cfg_file, '-y', '-f', '-t', 'config_yang'])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code == 0
            assert "\n".join([l.rstrip() for l in result.output.split('\n')]) \
                == RELOAD_YANG_CFG_OUTPUT.format(config.SYSTEM_RELOAD_LOCK)

    def test_reload_config_fails_yang_validation(self, get_cmd_module, setup_single_broadcom_asic):
        with open(self.dummy_cfg_file, 'w') as f:
            device_metadata = {
                "DEVICE_METADATA": {
                    "localhost": {
                        "invalid_hwsku": "some_hwsku"
                    }
                }
            }
            f.write(json.dumps(device_metadata))

        with mock.patch(
                "utilities_common.cli.run_command",
                mock.MagicMock(side_effect=mock_run_command_side_effect)
        ):
            (config, _) = get_cmd_module
            runner = CliRunner()

            result = runner.invoke(
                config.config.commands["reload"],
                [self.dummy_cfg_file, '-y', '-f'])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])
            assert result.exit_code != 0
            assert "fails YANG validation! Error" in result.output

    @classmethod
    def teardown_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.remove(cls.dummy_cfg_file)
        print("TEARDOWN")


class TestConfigCbf(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        import config.main
        importlib.reload(config.main)

    def test_cbf_reload_single(
            self, get_cmd_module, setup_cbf_mock_apis,
            setup_single_broadcom_asic
        ):
        (config, show) = get_cmd_module
        runner = CliRunner()
        output_file = os.path.join(os.sep, "tmp", "cbf_config_output.json")
        print("Saving output in {}".format(output_file))
        try:
            os.remove(output_file)
        except OSError:
            pass
        result = runner.invoke(
           config.config.commands["cbf"],
             ["reload", "--dry_run", output_file]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

        cwd = os.path.dirname(os.path.realpath(__file__))
        expected_result = os.path.join(
            cwd, "cbf_config_input", "config_cbf.json"
        )
        assert filecmp.cmp(output_file, expected_result, shallow=False)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"


class TestConfigCbfMasic(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        # change to multi asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

    def test_cbf_reload_masic(
            self, get_cmd_module, setup_cbf_mock_apis,
            setup_multi_broadcom_masic
    ):
        (config, show) = get_cmd_module
        runner = CliRunner()
        output_file = os.path.join(os.sep, "tmp", "cbf_config_output.json")
        print("Saving output in {}<0,1,2..>".format(output_file))
        num_asic = device_info.get_num_npus()
        print(num_asic)
        for asic in range(num_asic):
            try:
                file = "{}{}".format(output_file, asic)
                os.remove(file)
            except OSError:
                pass
        result = runner.invoke(
            config.config.commands["cbf"],
            ["reload", "--dry_run", output_file]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

        cwd = os.path.dirname(os.path.realpath(__file__))

        for asic in range(num_asic):
            expected_result = os.path.join(
                cwd, "cbf_config_input", str(asic), "config_cbf.json"
            )
            file = "{}{}".format(output_file, asic)
            assert filecmp.cmp(file, expected_result, shallow=False)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()


class TestConfigQos(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        import config.main
        importlib.reload(config.main)

    def _keys(args, kwargs):
        if not TestConfigQos._keys_counter:
            return []
        TestConfigQos._keys_counter-=1
        return ["BUFFER_POOL_TABLE:egress_lossy_pool"]

    def test_qos_wait_until_clear_empty(self):
        from config.main import _wait_until_clear

        with mock.patch('swsscommon.swsscommon.SonicV2Connector.keys',  side_effect=TestConfigQos._keys):
            TestConfigQos._keys_counter = 1
            empty = _wait_until_clear(["BUFFER_POOL_TABLE:*"], 0.5,2)
        assert empty

    def test_qos_wait_until_clear_not_empty(self):
        from config.main import _wait_until_clear

        with mock.patch('swsscommon.swsscommon.SonicV2Connector.keys', side_effect=TestConfigQos._keys):
            TestConfigQos._keys_counter = 10
            empty = _wait_until_clear(["BUFFER_POOL_TABLE:*"], 0.5,2)
        assert not empty

    @patch('click.echo')
    @patch('swsscommon.swsscommon.SonicV2Connector.keys')
    def test_qos_wait_until_clear_no_timeout(self, mock_keys, mock_echo):
        from config.main import _wait_until_clear
        assert _wait_until_clear(["BUFFER_POOL_TABLE:*"], 0.5, 0)
        mock_keys.assert_not_called()
        mock_echo.assert_not_called()

    @mock.patch('config.main._wait_until_clear')
    def test_qos_clear_no_wait(self, _wait_until_clear):
        from config.main import _clear_qos
        _clear_qos(True, False)
        _wait_until_clear.assert_called_with(['BUFFER_*_TABLE:*', 'BUFFER_*_SET'], interval=0.5, timeout=0, verbose=False)

    @mock.patch('config.main._wait_until_clear')
    def test_clear_qos_without_delay(self, mock_wait_until_clear):
        from config.main import _clear_qos

        status = _clear_qos(False, False)
        mock_wait_until_clear.assert_not_called()
        assert status is True

    @mock.patch('config.main._wait_until_clear')
    def test_clear_qos_with_delay_returns_true(self, mock_wait_until_clear):
        from config.main import _clear_qos
        mock_wait_until_clear.return_value = True

        status = _clear_qos(True, False)
        mock_wait_until_clear.assert_called_once()
        assert status is True

    @mock.patch('config.main._wait_until_clear')
    def test_clear_qos_with_delay_returns_false(self, mock_wait_until_clear):
        from config.main import _clear_qos
        mock_wait_until_clear.return_value = False

        status = _clear_qos(True, False)
        mock_wait_until_clear.assert_called_once()
        assert status is False

    @patch('config.main._wait_until_clear')
    def test_qos_reload_not_empty_should_exit(self, mock_wait_until_clear):
        mock_wait_until_clear.return_value = False
        runner = CliRunner()
        output_file = os.path.join(os.sep, "tmp", "qos_config_output.json")
        print("Saving output in {}".format(output_file))
        result = runner.invoke(
            config.config.commands["qos"], ["reload"]
        )
        print(result.exit_code)
        print(result.output)
        # Expect sys.exit(1) when _wait_until_clear returns False
        assert result.exit_code == 1

    def test_qos_reload_single(
            self, get_cmd_module, setup_qos_mock_apis,
            setup_single_broadcom_asic
        ):
        (config, show) = get_cmd_module
        runner = CliRunner()
        output_file = os.path.join(os.sep, "tmp", "qos_config_output.json")
        print("Saving output in {}".format(output_file))
        try:
            os.remove(output_file)
        except OSError:
            pass
        json_data = '{"DEVICE_METADATA": {"localhost": {}}}'
        result = runner.invoke(
            config.config.commands["qos"],
            ["reload", "--dry_run", output_file, "--json-data", json_data]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

        cwd = os.path.dirname(os.path.realpath(__file__))
        expected_result = os.path.join(
            cwd, "qos_config_input", "config_qos.json"
        )
        assert filecmp.cmp(output_file, expected_result, shallow=False)

    def test_qos_update_single(
            self, get_cmd_module, setup_qos_mock_apis
        ):
        (config, show) = get_cmd_module
        json_data = '{"DEVICE_METADATA": {"localhost": {}}, "PORT": {"Ethernet0": {}}}'
        runner = CliRunner()
        output_file = os.path.join(os.sep, "tmp", "qos_config_update.json")
        cmd_vector = ["reload", "--ports", "Ethernet0", "--json-data", json_data, "--dry_run", output_file]
        result = runner.invoke(config.config.commands["qos"], cmd_vector)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        cwd = os.path.dirname(os.path.realpath(__file__))
        expected_result = os.path.join(
            cwd, "qos_config_input", "update_qos.json"
        )
        assert filecmp.cmp(output_file, expected_result, shallow=False)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"


class TestConfigQosMasic(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        # change to multi asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

    def test_qos_reload_masic(
            self, get_cmd_module, setup_qos_mock_apis,
            setup_multi_broadcom_masic
        ):
        (config, show) = get_cmd_module
        runner = CliRunner()
        output_file = os.path.join(os.sep, "tmp", "qos_config_output.json")
        print("Saving output in {}<0,1,2..>".format(output_file))
        num_asic = device_info.get_num_npus()
        for asic in range(num_asic):
            try:
                file = "{}{}".format(output_file, asic)
                os.remove(file)
            except OSError:
                pass
        json_data = '{"DEVICE_METADATA": {"localhost": {}}}'
        result = runner.invoke(
            config.config.commands["qos"],
            ["reload", "--dry_run", output_file, "--json-data", json_data]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

        cwd = os.path.dirname(os.path.realpath(__file__))

        for asic in range(num_asic):
            expected_result = os.path.join(
                cwd, "qos_config_input", str(asic), "config_qos.json"
            )
            file = "{}{}".format(output_file, asic)
            assert filecmp.cmp(file, expected_result, shallow=False)

    def test_qos_update_masic(
            self, get_cmd_module, setup_qos_mock_apis,
            setup_multi_broadcom_masic
        ):
        (config, show) = get_cmd_module
        runner = CliRunner()

        output_file = os.path.join(os.sep, "tmp", "qos_update_output")
        print("Saving output in {}<0,1,2..>".format(output_file))
        num_asic = device_info.get_num_npus()
        for asic in range(num_asic):
            try:
                file = "{}{}".format(output_file, asic)
                os.remove(file)
            except OSError:
                pass
        json_data = '{"DEVICE_METADATA": {"localhost": {}}, "PORT": {"Ethernet0": {}}}'
        result = runner.invoke(
            config.config.commands["qos"],
            ["reload", "--ports", "Ethernet0,Ethernet4", "--json-data", json_data, "--dry_run", output_file]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

        cwd = os.path.dirname(os.path.realpath(__file__))

        for asic in range(num_asic):
            expected_result = os.path.join(
                cwd, "qos_config_input", str(asic), "update_qos.json"
            )

            assert filecmp.cmp(output_file + "asic{}".format(asic), expected_result, shallow=False)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()

class TestGenericUpdateCommands(unittest.TestCase):
    def setUp(self):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        self.runner = CliRunner()
        self.any_patch_as_json = [{"op": "remove", "path": "/PORT"}]
        self.any_patch = jsonpatch.JsonPatch(self.any_patch_as_json)
        self.any_patch_as_text = json.dumps(self.any_patch_as_json)
        self.any_path = '/usr/admin/patch.json-patch'
        self.any_target_config = {"PORT": {}}
        self.any_target_config_as_text = json.dumps(self.any_target_config)
        self.any_checkpoint_name = "any_checkpoint_name"
        self.any_checkpoints_list = ["checkpoint1", "checkpoint2", "checkpoint3"]
        self.any_checkpoints_list_with_time = [
            {"name": "checkpoint1", "time": datetime.datetime.now(timezone.utc).isoformat()},
            {"name": "checkpoint2", "time": datetime.datetime.now(timezone.utc).isoformat()},
            {"name": "checkpoint3", "time": datetime.datetime.now(timezone.utc).isoformat()}
        ]
        self.any_checkpoints_list_as_text = json.dumps(self.any_checkpoints_list, indent=4)
        self.any_checkpoints_list_with_time_as_text = json.dumps(self.any_checkpoints_list_with_time, indent=4)

    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__no_params__get_required_params_error_msg(self):
        # Arrange
        unexpected_exit_code = 0
        expected_output = "Error: Missing argument 'PATCH_FILE_PATH'"

        # Act
        result = self.runner.invoke(config.config.commands["apply-patch"])

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__help__gets_help_msg(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Options:" # this indicates the options are listed

        # Act
        result = self.runner.invoke(config.config.commands["apply-patch"], ['--help'])

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__only_required_params__default_values_used_for_optional_params(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Patch applied successfully"
        expected_call_with_default_values = mock.call(
            mock.ANY,
            ConfigFormat.CONFIGDB,
            False,
            False,
            False,
            (),
            trace_io=None,
        )
        mock_generic_updater = mock.Mock()
        with mock.patch('generic_config_updater.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_patch_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["apply-patch"], [self.any_path], catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.apply_patch.assert_called_once()
        mock_generic_updater.apply_patch.assert_has_calls([expected_call_with_default_values])

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__all_optional_params_non_default__non_default_values_used(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Patch applied successfully"
        expected_ignore_path_tuple = ('/ANY_TABLE', '/ANY_OTHER_TABLE/ANY_FIELD', '')
        expected_call_with_non_default_values = \
            mock.call(mock.ANY, ConfigFormat.SONICYANG, True, True, True, expected_ignore_path_tuple, trace_io=None)
        mock_generic_updater = mock.Mock()
        with mock.patch('generic_config_updater.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_patch_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.any_path,
                                             "--format", ConfigFormat.SONICYANG.name,
                                             "--dry-run",
                                             "--ignore-non-yang-tables",
                                             "--ignore-path", "/ANY_TABLE",
                                             "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                             "--ignore-path", "",
                                             "--verbose"],
                                            catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.apply_patch.assert_called_once()
        mock_generic_updater.apply_patch.assert_has_calls([expected_call_with_non_default_values])

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__exception_thrown__error_displayed_error_code_returned(self):
        # Arrange
        unexpected_exit_code = 0
        any_error_message = "any_error_message"
        mock_generic_updater = mock.Mock()
        mock_generic_updater.apply_patch.side_effect = Exception(any_error_message)
        with mock.patch('generic_config_updater.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_patch_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.any_path],
                                            catch_exceptions=False)

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertIn(any_error_message, result.output)

    def test_apply_patch__optional_parameters_passed_correctly(self):
        self.validate_apply_patch_optional_parameter(
            ["--format", ConfigFormat.SONICYANG.name],
            mock.call(mock.ANY, ConfigFormat.SONICYANG, False, False, False, (), trace_io=None))
        self.validate_apply_patch_optional_parameter(
            ["--verbose"],
            mock.call(mock.ANY, ConfigFormat.CONFIGDB, True, False, False, (), trace_io=None))
        self.validate_apply_patch_optional_parameter(
            ["--dry-run"],
            mock.call(mock.ANY, ConfigFormat.CONFIGDB, False, True, False, (), trace_io=None))
        self.validate_apply_patch_optional_parameter(
            ["--ignore-non-yang-tables"],
            mock.call(mock.ANY, ConfigFormat.CONFIGDB, False, False, True, (), trace_io=None))
        self.validate_apply_patch_optional_parameter(
            ["--ignore-path", "/ANY_TABLE"],
            mock.call(mock.ANY, ConfigFormat.CONFIGDB, False, False, False, ("/ANY_TABLE",), trace_io=None))

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__path_trace_option__trace_file_opened_and_passed(self):
        # Arrange
        import tempfile
        expected_exit_code = 0
        expected_output = "Patch applied successfully"
        mock_generic_updater = mock.Mock()
        mock_file_handle = mock.MagicMock()

        # Create a temporary file for the trace output
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as trace_file:
            trace_file_path = trace_file.name

        try:
            with mock.patch('generic_config_updater.main.GenericUpdater', return_value=mock_generic_updater):
                with mock.patch('builtins.open', mock.mock_open(read_data=self.any_patch_as_text)) as mock_open_func:
                    # Configure mock to return different handles for patch file and trace file
                    def open_side_effect(filename, mode='r'):
                        if filename == trace_file_path:
                            return mock_file_handle
                        else:
                            return mock.mock_open(read_data=self.any_patch_as_text).return_value
                    mock_open_func.side_effect = open_side_effect

                    # Act
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.any_path, "--path-trace", trace_file_path],
                                                catch_exceptions=False)

            # Assert
            self.assertEqual(expected_exit_code, result.exit_code)
            self.assertIn(expected_output, result.output)
            mock_generic_updater.apply_patch.assert_called_once()
            # Verify that trace_io parameter is not None when --path-trace is used
            call_args = mock_generic_updater.apply_patch.call_args
            self.assertIsNotNone(call_args[1]['trace_io'])
            # Verify the file handle was closed
            mock_file_handle.close.assert_called_once()
        finally:
            # Clean up the temporary file
            import os
            if os.path.exists(trace_file_path):
                os.unlink(trace_file_path)

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def validate_apply_patch_optional_parameter(self, param_args, expected_call):
        # Arrange
        expected_exit_code = 0
        expected_output = "Patch applied successfully"
        mock_generic_updater = mock.Mock()
        with mock.patch('generic_config_updater.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_patch_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.any_path] + param_args,
                                            catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.apply_patch.assert_called_once()
        mock_generic_updater.apply_patch.assert_has_calls([expected_call])

    def test_filter_duplicate_patch_operations_basic(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        # Patch tries to add duplicate port to ACL_TABLE leaf-list
        patch_ops = [
            {"op": "add", "path": "/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet1"},
            {"op": "add", "path": "/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet2"},
            {"op": "add", "path": "/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet3"}
        ]
        config = {
            "ACL_TABLE": {
                "MY_ACL_TABLE": {
                    "ports": ["Ethernet1", "Ethernet2"]
                }
            }
        }
        filtered_patch_ops = filter_duplicate_patch_operations(patch_ops, json.dumps(config))
        # Only the non-duplicate add ops should remain
        self.assertEqual(len(filtered_patch_ops), 1, "Only Ethernet3 add op should remain")
        self.assertEqual(filtered_patch_ops[0]['value'], "Ethernet3", "Only Ethernet3 add op should remain")

    def test_filter_duplicate_patch_operations_no_duplicates(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        # Patch does not contain any duplicate ops
        patch_ops = [
            {"op": "add", "path": "/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet3"},
            {"op": "remove", "path": "/ACL_TABLE/MY_ACL_TABLE/ports/0"},
            {"op": "replace", "path": "/ACL_TABLE/MY_ACL_TABLE/description", "value": "New description"}
        ]
        config = {
            "ACL_TABLE": {
                "MY_ACL_TABLE": {
                    "ports": ["Ethernet1", "Ethernet2"],
                    "description": "Old description"
                }
            }
        }
        filtered_patch_ops = filter_duplicate_patch_operations(patch_ops, json.dumps(config))
        # All ops should remain as there are no duplicates
        self.assertEqual(len(filtered_patch_ops), len(patch_ops), "All patch should remain as no duplicates")
        self.assertEqual(filtered_patch_ops, patch_ops, "Filtered ops should match original ops")

    def test_filter_duplicate_patch_operations_non_list_field(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        # Patch tries to add duplicate entries to a non-list field
        patch_ops = [
            {"op": "add", "path": "/PORT/Ethernet0/description", "value": "Desc1"},
            {"op": "add", "path": "/PORT/Ethernet0/description", "value": "Desc2"}
        ]
        config = {
            "PORT": {
                "Ethernet0": {
                    "description": "Existing description"
                }
            }
        }
        filtered_patch_ops = filter_duplicate_patch_operations(patch_ops, json.dumps(config))
        # Both ops should remain as description is not a list field
        self.assertEqual(len(filtered_patch_ops), len(patch_ops), "Both add ops should remain for non-list field")
        self.assertEqual(filtered_patch_ops, patch_ops, "Filtered ops should match original ops")

    def test_filter_duplicate_patch_operations_empty_config(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        patch_ops = [
            {"op": "add", "path": "/PORT/Ethernet0/allowed_vlans/-", "value": "100"},
            {"op": "add", "path": "/PORT/Ethernet0/allowed_vlans/-", "value": "200"}
        ]
        config = {
            "PORT": {
                "Ethernet0": {
                    "allowed_vlans": []
                }
            }
        }
        filtered_patch_ops = filter_duplicate_patch_operations(patch_ops, json.dumps(config))
        # All ops should remain as config is empty and has no existing entries
        self.assertEqual(len(filtered_patch_ops), len(patch_ops), "All add ops should remain for empty list")
        self.assertEqual(filtered_patch_ops, patch_ops, "Filtered ops should match original ops")

    def test_append_emptytables_if_required_basic_config(self):
        from generic_config_updater.main import append_emptytables_if_required

        patch_ops = [
            {"op": "add", "path": "/ACL_TABLE2/ports", "value": ["Ethernet1", "Ethernet2"]}
        ]
        config = {
            "ACL_TABLE": {
                "ports": ["Ethernet3"]
            }
        }
        updated_patch_ops = append_emptytables_if_required(patch_ops, json.dumps(config))
        assert len(updated_patch_ops) == 2, "Patch should have 2 operations after appending empty tables"
        assert updated_patch_ops[0]['path'] == "/ACL_TABLE2", "First op should create ACL_TABLE2"
        assert updated_patch_ops[0]['op'] == "add", "First op should be an add operation"
        assert updated_patch_ops[1] == patch_ops[0], "Second op should be the original add operation"

    def test_append_emptytables_if_required_no_action_needed(self):
        from generic_config_updater.main import append_emptytables_if_required
        patch_ops = [
            {"op": "add", "path": "/ACL_TABLE/ports", "value": ["Ethernet1", "Ethernet2"]}
        ]
        config = {
            "ACL_TABLE": {
                "ports": ["Ethernet3"]
            }
        }
        updated_patch_ops = append_emptytables_if_required(patch_ops, json.dumps(config))
        assert len(updated_patch_ops) == 1, "Patch should remain unchanged with 1 operation"
        assert updated_patch_ops[0] == patch_ops[0], "Patch operation should remain unchanged"

    def test_append_emptytables_if_required_multiple_tables(self):
        from generic_config_updater.main import append_emptytables_if_required

        patch_ops = [
            {"op": "add", "path": "/TABLE1/field", "value": "value1"},
            {"op": "add", "path": "/TABLE2/field", "value": "value2"}
        ]
        config = {}
        updated_patch_ops = append_emptytables_if_required(patch_ops, json.dumps(config))
        assert len(updated_patch_ops) == 4, "Patch should have 4 operations after appending empty tables"
        assert updated_patch_ops[0]['path'] == "/TABLE1", "First op should create TABLE1"
        assert updated_patch_ops[1] == patch_ops[0], "Second op should be the original TABLE1 add operation"
        assert updated_patch_ops[2]['path'] == "/TABLE2", "Third op should create TABLE2"
        assert updated_patch_ops[3] == patch_ops[1], "Fourth op should be the original TABLE2 add operation"

    # ------------------------------------------------------------------
    # print_dry_run_message
    # ------------------------------------------------------------------

    def test_print_dry_run_message_dry_run_true_prints_banner(self):
        """print_dry_run_message with dry_run=True should echo a banner."""
        from config.main import print_dry_run_message
        result = self.runner.invoke(
            click.command()(lambda: print_dry_run_message(True))
        )
        self.assertIn("DRY RUN", result.output)

    def test_print_dry_run_message_dry_run_false_no_output(self):
        """print_dry_run_message with dry_run=False should produce no output."""
        from config.main import print_dry_run_message
        result = self.runner.invoke(
            click.command()(lambda: print_dry_run_message(False))
        )
        self.assertEqual(result.output.strip(), "")

    def test_replace__no_params__get_required_params_error_msg(self):
        # Arrange
        unexpected_exit_code = 0
        expected_output = "Error: Missing argument 'TARGET_FILE_PATH'"

        # Act
        result = self.runner.invoke(config.config.commands["replace"])

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_replace__help__gets_help_msg(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Options:" # this indicates the options are listed

        # Act
        result = self.runner.invoke(config.config.commands["replace"], ['--help'])

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_replace__only_required_params__default_values_used_for_optional_params(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Config replaced successfully"
        expected_call_with_default_values = mock.call(
            mock.ANY,
            ConfigFormat.CONFIGDB,
            False,
            False,
            False,
            (),
            trace_io=None
        )
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_target_config_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["replace"], [self.any_path], catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.replace.assert_called_once()
        mock_generic_updater.replace.assert_has_calls([expected_call_with_default_values])

    def test_replace__all_optional_params_non_default__non_default_values_used(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Config replaced successfully"
        expected_ignore_path_tuple = ('/ANY_TABLE', '/ANY_OTHER_TABLE/ANY_FIELD', '')
        expected_call_with_non_default_values = \
            mock.call(
                self.any_target_config,
                ConfigFormat.SONICYANG,
                True,
                True,
                True,
                expected_ignore_path_tuple,
                trace_io=None
            )
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_target_config_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["replace"],
                                            [self.any_path,
                                             "--format", ConfigFormat.SONICYANG.name,
                                             "--dry-run",
                                             "--ignore-non-yang-tables",
                                             "--ignore-path", "/ANY_TABLE",
                                             "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                             "--ignore-path", "",
                                             "--verbose"],
                                            catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.replace.assert_called_once()
        mock_generic_updater.replace.assert_has_calls([expected_call_with_non_default_values])

    def test_replace__exception_thrown__error_displayed_error_code_returned(self):
        # Arrange
        unexpected_exit_code = 0
        any_error_message = "any_error_message"
        mock_generic_updater = mock.Mock()
        mock_generic_updater.replace.side_effect = Exception(any_error_message)
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_target_config_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["replace"],
                                            [self.any_path],
                                            catch_exceptions=False)

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertTrue(any_error_message in result.output)

    def test_replace__optional_parameters_passed_correctly(self):
        self.validate_replace_optional_parameter(
            ["--format", ConfigFormat.SONICYANG.name],
            mock.call(self.any_target_config, ConfigFormat.SONICYANG, False, False, False, (), trace_io=None))
        self.validate_replace_optional_parameter(
            ["--verbose"],
            mock.call(self.any_target_config, ConfigFormat.CONFIGDB, True, False, False, (), trace_io=None))
        self.validate_replace_optional_parameter(
            ["--dry-run"],
            mock.call(self.any_target_config, ConfigFormat.CONFIGDB, False, True, False, (), trace_io=None))
        self.validate_replace_optional_parameter(
            ["--ignore-non-yang-tables"],
            mock.call(self.any_target_config, ConfigFormat.CONFIGDB, False, False, True, (), trace_io=None))
        self.validate_replace_optional_parameter(
            ["--ignore-path", "/ANY_TABLE"],
            mock.call(
                self.any_target_config,
                ConfigFormat.CONFIGDB,
                False,
                False,
                False,
                ("/ANY_TABLE",),
                trace_io=None,
            )
        )

    def test_replace__path_trace_option__trace_file_opened_and_passed(self):
        # Arrange
        import tempfile
        expected_exit_code = 0
        expected_output = "Config replaced successfully"
        mock_generic_updater = mock.Mock()
        mock_file_handle = mock.MagicMock()

        # Create a temporary file for the trace output
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as trace_file:
            trace_file_path = trace_file.name

        try:
            with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
                with (
                    mock.patch('builtins.open', mock.mock_open(read_data=self.any_target_config_as_text)) as
                    mock_open_func
                ):
                    # Configure mock to return different handles for config file and trace file
                    def open_side_effect(filename, mode='r'):
                        if filename == trace_file_path:
                            return mock_file_handle
                        else:
                            return mock.mock_open(read_data=self.any_target_config_as_text).return_value
                    mock_open_func.side_effect = open_side_effect

                    # Act
                    result = self.runner.invoke(config.config.commands["replace"],
                                                [self.any_path, "--path-trace", trace_file_path],
                                                catch_exceptions=False)

            # Assert
            self.assertEqual(expected_exit_code, result.exit_code)
            self.assertIn(expected_output, result.output)
            mock_generic_updater.replace.assert_called_once()
            # Verify that trace_io parameter is not None when --path-trace is used
            call_args = mock_generic_updater.replace.call_args
            self.assertIsNotNone(call_args[1]['trace_io'])
            # Verify the file handle was closed
            mock_file_handle.close.assert_called_once()
        finally:
            # Clean up the temporary file
            import os
            if os.path.exists(trace_file_path):
                os.unlink(trace_file_path)

    def validate_replace_optional_parameter(self, param_args, expected_call):
        # Arrange
        expected_exit_code = 0
        expected_output = "Config replaced successfully"
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            with mock.patch('builtins.open', mock.mock_open(read_data=self.any_target_config_as_text)):

                # Act
                result = self.runner.invoke(config.config.commands["replace"],
                                            [self.any_path] + param_args,
                                            catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.replace.assert_called_once()
        mock_generic_updater.replace.assert_has_calls([expected_call])

    def test_rollback__no_params__get_required_params_error_msg(self):
        # Arrange
        unexpected_exit_code = 0
        expected_output = "Error: Missing argument 'CHECKPOINT_NAME'"

        # Act
        result = self.runner.invoke(config.config.commands["rollback"])

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_rollback__help__gets_help_msg(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Options:" # this indicates the options are listed

        # Act
        result = self.runner.invoke(config.config.commands["rollback"], ['--help'])

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_rollback__only_required_params__default_values_used_for_optional_params(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Config rolled back successfully"
        expected_call_with_default_values = mock.call(self.any_checkpoint_name, False, False, False, ())
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(
                config.config.commands["rollback"], [self.any_checkpoint_name], catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.rollback.assert_called_once()
        mock_generic_updater.rollback.assert_has_calls([expected_call_with_default_values])

    def test_rollback__all_optional_params_non_default__non_default_values_used(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Config rolled back successfully"
        expected_ignore_path_tuple = ('/ANY_TABLE', '/ANY_OTHER_TABLE/ANY_FIELD', '')
        expected_call_with_non_default_values = \
            mock.call(self.any_checkpoint_name, True, True, True, expected_ignore_path_tuple)
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["rollback"],
                                        [self.any_checkpoint_name,
                                            "--dry-run",
                                            "--ignore-non-yang-tables",
                                            "--ignore-path", "/ANY_TABLE",
                                            "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                            "--ignore-path", "",
                                            "--verbose"],
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.rollback.assert_called_once()
        mock_generic_updater.rollback.assert_has_calls([expected_call_with_non_default_values])

    def test_rollback__exception_thrown__error_displayed_error_code_returned(self):
        # Arrange
        unexpected_exit_code = 0
        any_error_message = "any_error_message"
        mock_generic_updater = mock.Mock()
        mock_generic_updater.rollback.side_effect = Exception(any_error_message)
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["rollback"],
                                        [self.any_checkpoint_name],
                                        catch_exceptions=False)

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertTrue(any_error_message in result.output)

    def test_rollback__optional_parameters_passed_correctly(self):
        self.validate_rollback_optional_parameter(
            ["--verbose"],
            mock.call(self.any_checkpoint_name, True, False, False, ()))
        self.validate_rollback_optional_parameter(
            ["--dry-run"],
            mock.call(self.any_checkpoint_name, False, True, False, ()))
        self.validate_rollback_optional_parameter(
            ["--ignore-non-yang-tables"],
            mock.call(self.any_checkpoint_name, False, False, True, ()))
        self.validate_rollback_optional_parameter(
            ["--ignore-path", "/ACL_TABLE"],
            mock.call(self.any_checkpoint_name, False, False, False, ("/ACL_TABLE",)))

    def validate_rollback_optional_parameter(self, param_args, expected_call):
        # Arrange
        expected_exit_code = 0
        expected_output = "Config rolled back successfully"
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(config.config.commands["rollback"],
                                        [self.any_checkpoint_name] + param_args,
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.rollback.assert_called_once()
        mock_generic_updater.rollback.assert_has_calls([expected_call])

    def test_checkpoint__no_params__get_required_params_error_msg(self):
        # Arrange
        unexpected_exit_code = 0
        expected_output = "Error: Missing argument 'CHECKPOINT_NAME'"

        # Act
        result = self.runner.invoke(config.config.commands["checkpoint"])

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_checkpoint__help__gets_help_msg(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Options:" # this indicates the options are listed

        # Act
        result = self.runner.invoke(config.config.commands["checkpoint"], ['--help'])

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_checkpoint__only_required_params__default_values_used_for_optional_params(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Checkpoint created successfully"
        expected_call_with_default_values = mock.call(self.any_checkpoint_name, False)
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(config.config.commands["checkpoint"], [self.any_checkpoint_name], catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.checkpoint.assert_called_once()
        mock_generic_updater.checkpoint.assert_has_calls([expected_call_with_default_values])

    def test_checkpoint__all_optional_params_non_default__non_default_values_used(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Checkpoint created successfully"
        expected_call_with_non_default_values = mock.call(self.any_checkpoint_name, True)
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["checkpoint"],
                                        [self.any_checkpoint_name,
                                            "--verbose"],
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.checkpoint.assert_called_once()
        mock_generic_updater.checkpoint.assert_has_calls([expected_call_with_non_default_values])

    def test_checkpoint__exception_thrown__error_displayed_error_code_returned(self):
        # Arrange
        unexpected_exit_code = 0
        any_error_message = "any_error_message"
        mock_generic_updater = mock.Mock()
        mock_generic_updater.checkpoint.side_effect = Exception(any_error_message)
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["checkpoint"],
                                        [self.any_checkpoint_name],
                                        catch_exceptions=False)

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertTrue(any_error_message in result.output)

    def test_checkpoint__optional_parameters_passed_correctly(self):
        self.validate_checkpoint_optional_parameter(
            ["--verbose"],
            mock.call(self.any_checkpoint_name, True))

    def validate_checkpoint_optional_parameter(self, param_args, expected_call):
        # Arrange
        expected_exit_code = 0
        expected_output = "Checkpoint created successfully"
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(config.config.commands["checkpoint"],
                                        [self.any_checkpoint_name] + param_args,
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.checkpoint.assert_called_once()
        mock_generic_updater.checkpoint.assert_has_calls([expected_call])

    def test_delete_checkpoint__no_params__get_required_params_error_msg(self):
        # Arrange
        unexpected_exit_code = 0
        expected_output = "Error: Missing argument 'CHECKPOINT_NAME'"

        # Act
        result = self.runner.invoke(config.config.commands["delete-checkpoint"])

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_delete_checkpoint__help__gets_help_msg(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Options:" # this indicates the options are listed

        # Act
        result = self.runner.invoke(config.config.commands["delete-checkpoint"], ['--help'])

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_delete_checkpoint__only_required_params__default_values_used_for_optional_params(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Checkpoint deleted successfully"
        expected_call_with_default_values = mock.call(self.any_checkpoint_name, False)
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(config.config.commands["delete-checkpoint"], [self.any_checkpoint_name], catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.delete_checkpoint.assert_called_once()
        mock_generic_updater.delete_checkpoint.assert_has_calls([expected_call_with_default_values])

    def test_delete_checkpoint__all_optional_params_non_default__non_default_values_used(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Checkpoint deleted successfully"
        expected_call_with_non_default_values = mock.call(self.any_checkpoint_name, True)
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["delete-checkpoint"],
                                        [self.any_checkpoint_name,
                                            "--verbose"],
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.delete_checkpoint.assert_called_once()
        mock_generic_updater.delete_checkpoint.assert_has_calls([expected_call_with_non_default_values])

    def test_delete_checkpoint__exception_thrown__error_displayed_error_code_returned(self):
        # Arrange
        unexpected_exit_code = 0
        any_error_message = "any_error_message"
        mock_generic_updater = mock.Mock()
        mock_generic_updater.delete_checkpoint.side_effect = Exception(any_error_message)
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["delete-checkpoint"],
                                        [self.any_checkpoint_name],
                                        catch_exceptions=False)

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertTrue(any_error_message in result.output)

    def test_delete_checkpoint__optional_parameters_passed_correctly(self):
        self.validate_delete_checkpoint_optional_parameter(
            ["--verbose"],
            mock.call(self.any_checkpoint_name, True))

    def validate_delete_checkpoint_optional_parameter(self, param_args, expected_call):
        # Arrange
        expected_exit_code = 0
        expected_output = "Checkpoint deleted successfully"
        mock_generic_updater = mock.Mock()
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(config.config.commands["delete-checkpoint"],
                                        [self.any_checkpoint_name] + param_args,
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.delete_checkpoint.assert_called_once()
        mock_generic_updater.delete_checkpoint.assert_has_calls([expected_call])

    def test_list_checkpoints__help__gets_help_msg(self):
        # Arrange
        expected_exit_code = 0
        expected_output = "Options:" # this indicates the options are listed

        # Act
        result = self.runner.invoke(config.config.commands["list-checkpoints"], ['--help'])

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)

    def test_list_checkpoints__all_optional_params_non_default__non_default_values_used(self):
        # Arrange
        expected_exit_code = 0
        expected_output = self.any_checkpoints_list_with_time_as_text
        expected_call_with_non_default_values = mock.call(True, True)
        mock_generic_updater = mock.Mock()
        mock_generic_updater.list_checkpoints.return_value = self.any_checkpoints_list_with_time
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["list-checkpoints"],
                                        ["--time", "--verbose"],
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.list_checkpoints.assert_called_once()
        mock_generic_updater.list_checkpoints.assert_has_calls([expected_call_with_non_default_values])

    def test_list_checkpoints__time_param_true__time_included_in_output(self):
        # Arrange
        expected_exit_code = 0
        expected_output = self.any_checkpoints_list_with_time_as_text
        expected_call_with_time_param = mock.call(True, False)
        mock_generic_updater = mock.Mock()
        mock_generic_updater.list_checkpoints.return_value = self.any_checkpoints_list_with_time
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["list-checkpoints"],
                                        ["--time"],
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.list_checkpoints.assert_called_once()
        mock_generic_updater.list_checkpoints.assert_has_calls([expected_call_with_time_param])

    def test_list_checkpoints__exception_thrown__error_displayed_error_code_returned(self):
        # Arrange
        unexpected_exit_code = 0
        any_error_message = "any_error_message"
        mock_generic_updater = mock.Mock()
        mock_generic_updater.list_checkpoints.side_effect = Exception(any_error_message)
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):

            # Act
            result = self.runner.invoke(config.config.commands["list-checkpoints"],
                                        catch_exceptions=False)

        # Assert
        self.assertNotEqual(unexpected_exit_code, result.exit_code)
        self.assertTrue(any_error_message in result.output)

    def test_list_checkpoints__optional_parameters_passed_correctly(self):
        self.validate_list_checkpoints_optional_parameter(
            ["--verbose"],
            mock.call(False, True))

    def validate_list_checkpoints_optional_parameter(self, param_args, expected_call):
        # Arrange
        expected_exit_code = 0
        expected_output = self.any_checkpoints_list_as_text
        mock_generic_updater = mock.Mock()
        mock_generic_updater.list_checkpoints.return_value = self.any_checkpoints_list
        with mock.patch('config.main.GenericUpdater', return_value=mock_generic_updater):
            # Act
            result = self.runner.invoke(config.config.commands["list-checkpoints"],
                                        param_args,
                                        catch_exceptions=False)

        # Assert
        self.assertEqual(expected_exit_code, result.exit_code)
        self.assertIn(expected_output, result.output)
        mock_generic_updater.list_checkpoints.assert_called_once()
        mock_generic_updater.list_checkpoints.assert_has_calls([expected_call])


class TestConfigLoadMgmtConfig(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")

        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)

        import config.main
        importlib.reload(config.main)

    def test_config_load_mgmt_config_ipv4_only(self, get_cmd_module, setup_single_broadcom_asic):
        device_desc_result = {
            'DEVICE_METADATA': {
                'localhost': {
                    'hostname': 'dummy'
                }
            },
            'MGMT_INTERFACE': {
                ('eth0', '10.0.0.100/24') : {
                    'gwaddr': ipaddress.ip_address(u'10.0.0.1')
                }
            }
        }
        self.check_output(get_cmd_module, device_desc_result, load_mgmt_config_command_ipv4_only_output, 7)

    def test_config_load_mgmt_config_ipv6_only(self, get_cmd_module, setup_single_broadcom_asic):
        device_desc_result = {
            'DEVICE_METADATA': {
                'localhost': {
                    'hostname': 'dummy'
                }
            },
            'MGMT_INTERFACE': {
                ('eth0', 'FC00:1::32/64') : {
                    'gwaddr': ipaddress.ip_address(u'fc00:1::1')
                }
            }
        }
        self.check_output(get_cmd_module, device_desc_result, load_mgmt_config_command_ipv6_only_output, 7)

    def test_config_load_mgmt_config_ipv4_ipv6(self, get_cmd_module, setup_single_broadcom_asic):
        device_desc_result = {
            'DEVICE_METADATA': {
                'localhost': {
                    'hostname': 'dummy'
                }
            },
            'MGMT_INTERFACE': {
                ('eth0', '10.0.0.100/24') : {
                    'gwaddr': ipaddress.ip_address(u'10.0.0.1')
                },
                ('eth0', 'FC00:1::32/64') : {
                    'gwaddr': ipaddress.ip_address(u'fc00:1::1')
                }
            }
        }
        self.check_output(get_cmd_module, device_desc_result, load_mgmt_config_command_ipv4_ipv6_output, 10)

    def check_output(self, get_cmd_module, parse_device_desc_xml_result, expected_output, expected_command_call_count):
        def parse_device_desc_xml_side_effect(filename):
            print("parse dummy device_desc.xml")
            return parse_device_desc_xml_result
        def change_hostname_side_effect(hostname):
            print("change hostname to {}".format(hostname))
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            with mock.patch('os.path.isfile', mock.MagicMock(return_value=True)):
                with mock.patch('config.main.parse_device_desc_xml', mock.MagicMock(side_effect=parse_device_desc_xml_side_effect)):
                    with mock.patch('config.main._change_hostname', mock.MagicMock(side_effect=change_hostname_side_effect)):
                        (config, show) = get_cmd_module
                        runner = CliRunner()
                        with runner.isolated_filesystem():
                            with open('device_desc.xml', 'w') as f:
                                f.write('dummy')
                                result = runner.invoke(config.config.commands["load_mgmt_config"], ["-y", "device_desc.xml"])
                                print(result.exit_code)
                                print(result.output)
                                traceback.print_tb(result.exc_info[2])
                                assert result.exit_code == 0
                                assert "\n".join([l.rstrip() for l in result.output.split('\n')]) == expected_output
                                assert mock_run_command.call_count == expected_command_call_count


    def test_config_load_mgmt_config_ipv4_ipv6_cat_failed(self, get_cmd_module, setup_single_broadcom_asic):
        device_desc_result = {
            'DEVICE_METADATA': {
                'localhost': {
                    'hostname': 'dummy'
                }
            },
            'MGMT_INTERFACE': {
                ('eth0', '10.0.0.100/24') : {
                    'gwaddr': ipaddress.ip_address(u'10.0.0.1')
                },
                ('eth0', 'FC00:1::32/64') : {
                    'gwaddr': ipaddress.ip_address(u'fc00:1::1')
                }
            }
        }
        self.check_output_cat_failed(get_cmd_module, device_desc_result, load_mgmt_config_command_ipv4_ipv6_cat_failed_output, 8)

    def check_output_cat_failed(self, get_cmd_module, parse_device_desc_xml_result, expected_output, expected_command_call_count):
        def parse_device_desc_xml_side_effect(filename):
            print("parse dummy device_desc.xml")
            return parse_device_desc_xml_result
        def change_hostname_side_effect(hostname):
            print("change hostname to {}".format(hostname))
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_cat_failed_side_effect)) as mock_run_command:
            with mock.patch('os.path.isfile', mock.MagicMock(return_value=True)):
                with mock.patch('config.main.parse_device_desc_xml', mock.MagicMock(side_effect=parse_device_desc_xml_side_effect)):
                    with mock.patch('config.main._change_hostname', mock.MagicMock(side_effect=change_hostname_side_effect)):
                        (config, show) = get_cmd_module
                        runner = CliRunner()
                        with runner.isolated_filesystem():
                            with open('device_desc.xml', 'w') as f:
                                f.write('dummy')
                                result = runner.invoke(config.config.commands["load_mgmt_config"], ["-y", "device_desc.xml"])
                                print(result.exit_code)
                                print(result.output)
                                traceback.print_tb(result.exc_info[2])
                                assert result.exit_code == 1
                                assert "\n".join([l.rstrip() for l in result.output.split('\n')]) == expected_output
                                assert mock_run_command.call_count == expected_command_call_count

    def test_config_load_mgmt_config_ipv4_ipv6_kill_failed(self, get_cmd_module, setup_single_broadcom_asic):
        device_desc_result = {
            'DEVICE_METADATA': {
                'localhost': {
                    'hostname': 'dummy'
                }
            },
            'MGMT_INTERFACE': {
                ('eth0', '10.0.0.100/24') : {
                    'gwaddr': ipaddress.ip_address(u'10.0.0.1')
                },
                ('eth0', 'FC00:1::32/64') : {
                    'gwaddr': ipaddress.ip_address(u'fc00:1::1')
                }
            }
        }
        self.check_output_kill_failed(get_cmd_module, device_desc_result, load_mgmt_config_command_ipv4_ipv6_kill_failed_output, 9)

    def check_output_kill_failed(self, get_cmd_module, parse_device_desc_xml_result, expected_output, expected_command_call_count):
        def parse_device_desc_xml_side_effect(filename):
            print("parse dummy device_desc.xml")
            return parse_device_desc_xml_result
        def change_hostname_side_effect(hostname):
            print("change hostname to {}".format(hostname))
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_kill_failed_side_effect)) as mock_run_command:
            with mock.patch('os.path.isfile', mock.MagicMock(return_value=True)):
                with mock.patch('config.main.parse_device_desc_xml', mock.MagicMock(side_effect=parse_device_desc_xml_side_effect)):
                    with mock.patch('config.main._change_hostname', mock.MagicMock(side_effect=change_hostname_side_effect)):
                        (config, show) = get_cmd_module
                        runner = CliRunner()
                        with runner.isolated_filesystem():
                            with open('device_desc.xml', 'w') as f:
                                f.write('dummy')
                                result = runner.invoke(config.config.commands["load_mgmt_config"], ["-y", "device_desc.xml"])
                                print(result.exit_code)
                                print(result.output)
                                traceback.print_tb(result.exc_info[2])
                                assert result.exit_code == 1
                                assert "\n".join([l.rstrip() for l in result.output.split('\n')]) == expected_output
                                assert mock_run_command.call_count == expected_command_call_count

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"

        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()

class TestConfigRate(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")

        import config.main
        importlib.reload(config.main)

    def test_config_rate(self, get_cmd_module, setup_single_broadcom_asic):
        with mock.patch("utilities_common.cli.run_command", mock.MagicMock(side_effect=mock_run_command_side_effect)) as mock_run_command:
            (config, show) = get_cmd_module

            runner = CliRunner()
            result = runner.invoke(config.config.commands["rate"], ["smoothing-interval", "500"])

            print(result.exit_code)
            print(result.output)
            traceback.print_tb(result.exc_info[2])

            assert result.exit_code == 0
            assert result.output == ""

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"


class TestConfigHostname(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    @mock.patch('config.main.ValidatedConfigDBConnector')
    def test_hostname_add(self, db_conn_patch, get_cmd_module):
        db_conn_patch().mod_entry = mock.Mock()
        (config, show) = get_cmd_module

        runner = CliRunner()
        result = runner.invoke(config.config.commands["hostname"],
                               ["new_hostname"])

        # Verify success
        assert result.exit_code == 0

        # Check was called
        args_list = db_conn_patch().mod_entry.call_args_list
        assert len(args_list) > 0

        args, _ = args_list[0]
        assert len(args) > 0

        # Check new hostname was part of args
        assert {'hostname': 'new_hostname'} in args

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    def test_invalid_hostname_add_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["hostname"],
                               ["invalid_hostname"], obj=obj)
        assert result.exit_code != 0
        assert "Failed to write new hostname" in result.output

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class TestConfigWarmRestart(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    def test_warm_restart_neighsyncd_timer_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["neighsyncd_timer"], ["2000"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid ConfigDB. Error" in result.output

    def test_warm_restart_neighsyncd_timer(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["neighsyncd_timer"], ["0"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "neighsyncd warm restart timer must be in range 1-9999" in result.output

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    def test_warm_restart_bgp_timer_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["bgp_timer"], ["2000"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid ConfigDB. Error" in result.output

    def test_warm_restart_bgp_timer(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["bgp_timer"], ["0"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "bgp warm restart timer must be in range 1-3600" in result.output

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    def test_warm_restart_teamsyncd_timer_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["teamsyncd_timer"], ["2000"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid ConfigDB. Error" in result.output

    def test_warm_restart_teamsyncd_timer(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["teamsyncd_timer"], ["0"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "teamsyncd warm restart timer must be in range 1-3600" in result.output

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    def test_warm_restart_bgp_eoiu_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'config_db': {'': db.cfgdb}, 'asic_namespaces': ['']}

        result = runner.invoke(config.config.commands["warm_restart"].commands["bgp_eoiu"], ["true"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid ConfigDB. Error" in result.output

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class TestConfigCableLength(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    @patch("config.main.is_dynamic_buffer_enabled", mock.Mock(return_value=True))
    @patch("config.main.ConfigDBConnector.get_entry", mock.Mock(return_value=False))
    def test_add_cablelength_with_nonexistent_name_valid_length(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["cable-length"], ["Ethernet0","40m"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Port Ethernet0 doesn't exist" in result.output

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry", mock.Mock(side_effect=ValueError))
    @patch("config.main.ConfigDBConnector.get_entry", mock.Mock(return_value="Port Info"))
    @patch("config.main.is_dynamic_buffer_enabled", mock.Mock(return_value=True))
    @patch("config.main.ConfigDBConnector.get_keys", mock.Mock(return_value=["sample_key"]))
    def test_add_cablelength_invalid_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["cable-length"], ["Ethernet0","40"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid ConfigDB. Error" in result.output

    @patch("config.main.ConfigDBConnector.get_entry", mock.Mock(return_value="Port Info"))
    @patch("config.main.is_dynamic_buffer_enabled", mock.Mock(return_value=True))
    def test_add_cablelength_with_invalid_name_invalid_length(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'config_db':db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].commands["cable-length"], ["Ethernet0","40x"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid cable length" in result.output

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class TestConfigLoopback(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry", mock.Mock(side_effect=ValueError))
    def test_add_loopback_with_invalid_name_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["add"], ["Loopbax1"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Error: Loopbax1 is invalid, name should have prefix 'Loopback' and suffix '<0-999>'" in result.output

    def test_add_loopback_with_invalid_name_adhoc_validation(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["add"], ["Loopbax1"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Error: Loopbax1 is invalid, name should have prefix 'Loopback' and suffix '<0-999>'" in result.output

        result = runner.invoke(config.config.commands["loopback"].commands["add"], ["Loopback0000"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Error: Loopback0000 is invalid, name should have prefix 'Loopback' and suffix '<0-999>' and " \
            "should not exceed 15 characters" in result.output

    def test_del_nonexistent_loopback_adhoc_validation(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["del"], ["Loopback12"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Loopback12 does not exist" in result.output

    def test_del_nonexistent_loopback_adhoc_validation(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["del"], ["Loopbax1"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Loopbax1 is invalid, name should have prefix 'Loopback' and suffix '<0-999>'" in result.output

    def test_del_loopback_with_dhcpv4_relay_entry(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["add"], ["Loopback1"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_entry("LOOPBACK_INTERFACE", "Loopback1") == {}

        # Enable has_sonic_dhcpv4_relay flag
        db.cfgdb.set_entry("DEVICE_METADATA", "localhost", {"has_sonic_dhcpv4_relay": "True"})

        db.cfgdb.set_entry("DHCPV4_RELAY", "Vlan100", {
            "dhcpv4_servers": ["192.0.2.100"],
            "source_interface": "Loopback1"
        })

        result = runner.invoke(config.config.commands["loopback"].commands["del"], ["Loopback1"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Error: Interface 'Loopback1' is in use by Vlan100" in result.output

        db.cfgdb.set_entry("DHCPV4_RELAY", "Vlan200", None)

    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry", mock.Mock(return_value=True))
    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    def test_add_loopback_yang_validation(self):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["add"], ["Loopback12"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

    def test_add_loopback_adhoc_validation(self):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db':db.cfgdb}

        result = runner.invoke(config.config.commands["loopback"].commands["add"], ["Loopback12"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class TestConfigNtp(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        import config.main
        importlib.reload(config.main)

    @pytest.fixture(autouse=True)
    def mock_hostcfgd_status(self):
        with patch('config.main.subprocess.call', return_value=0) as mock_status:
            yield mock_status

    @pytest.fixture(autouse=True)
    def mock_boot_state(self):
        with patch('config.main.swsscommon') as mock_swsscommon:
            mock_swsscommon.RestartWaiter.isAdvancedBootInProgress.return_value = False
            yield mock_swsscommon

    @pytest.mark.parametrize("boot_in_progress", [False, True], ids=["boot-complete", "warm-fast-boot"])
    @pytest.mark.parametrize("hostcfgd_status", [0, 3], ids=["active", "inactive"])
    @pytest.mark.parametrize("address", ["10.10.10.4", "2001:db8::4"])
    @patch('utilities_common.cli.run_command')
    def test_add_ntp_server(self, mock_run_command, address, hostcfgd_status, boot_in_progress,
                            mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = True
        mock_hostcfgd_status.return_value = hostcfgd_status
        mock_boot_state.RestartWaiter.isAdvancedBootInProgress.return_value = boot_in_progress
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", address], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        expected_output = "NTP server {} added to configuration\n".format(address)
        assert db.cfgdb.get_table("NTP_SERVER")[address] == {}
        mock_hostcfgd_status.assert_called_once_with(['systemctl', 'is-active', '--quiet', 'hostcfgd'])
        if hostcfgd_status == 0:
            mock_boot_state.DBConnector.assert_called_once_with('STATE_DB', 0)
            mock_boot_state.RestartWaiter.isAdvancedBootInProgress.assert_called_once_with(
                mock_boot_state.DBConnector.return_value)
        else:
            mock_boot_state.DBConnector.assert_not_called()
        if hostcfgd_status == 0 and not boot_in_progress:
            mock_run_command.assert_not_called()
        else:
            expected_output += "Restarting chrony service...\n"
            mock_run_command.assert_called_once_with(['systemctl', 'restart', 'chrony'], display_cmd=False)
        assert result.output == expected_output

    @patch('utilities_common.cli.run_command')
    def test_add_ntp_server_version_3(self, mock_run_command):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", "--version", "3", "10.10.10.4"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_entry("NTP_SERVER", "10.10.10.4") == {"version": "3"}
        mock_run_command.assert_not_called()

    @patch('utilities_common.cli.run_command')
    def test_add_ntp_server_with_iburst(self, mock_run_command):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", "--iburst", "10.10.10.4"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_entry("NTP_SERVER", "10.10.10.4") == {"iburst": "on"}
        mock_run_command.assert_not_called()

    @patch('utilities_common.cli.run_command')
    def test_add_ntp_server_with_server_association(self, mock_run_command):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", "--association-type", "server", "10.10.10.4"],
                               obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_table("NTP_SERVER")["10.10.10.4"] == {}
        mock_run_command.assert_not_called()

    @patch('utilities_common.cli.run_command')
    def test_add_ntp_server_with_pool_association(self, mock_run_command):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", "--association-type", "pool", "pool.ntp.org"],
                               obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert db.cfgdb.get_entry("NTP_SERVER", "pool.ntp.org") == {"association_type": "pool"}
        mock_run_command.assert_not_called()

    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry",
           mock.Mock(side_effect=ValueError))
    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    def test_add_ntp_server_failed_yang_validation(self, mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", "10.10.10.x"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid ConfigDB. Error" in result.output
        mock_hostcfgd_status.assert_not_called()
        mock_boot_state.DBConnector.assert_not_called()

    def test_add_ntp_server_invalid_ip(self, mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["add", "10.10.10.x"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid IP address" in result.output
        mock_hostcfgd_status.assert_not_called()
        mock_boot_state.DBConnector.assert_not_called()

    @patch('utilities_common.cli.run_command')
    def test_add_ntp_server_twice(self, mock_run_command, mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        db.cfgdb.set_entry("NTP_SERVER", "10.10.10.4", {})

        result = runner.invoke(config.config.commands["ntp"], ["add", "10.10.10.4"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert "is already configured" in result.output
        mock_run_command.assert_not_called()
        mock_hostcfgd_status.assert_not_called()
        mock_boot_state.DBConnector.assert_not_called()

    @pytest.mark.parametrize("boot_in_progress", [False, True], ids=["boot-complete", "warm-fast-boot"])
    @pytest.mark.parametrize("hostcfgd_status", [0, 3], ids=["active", "inactive"])
    @pytest.mark.parametrize("address", ["10.10.10.4", "2001:db8::4"])
    @patch('utilities_common.cli.run_command')
    def test_del_ntp_server(self, mock_run_command, address, hostcfgd_status, boot_in_progress,
                            mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = True
        mock_hostcfgd_status.return_value = hostcfgd_status
        mock_boot_state.RestartWaiter.isAdvancedBootInProgress.return_value = boot_in_progress
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        db.cfgdb.set_entry("NTP_SERVER", address, {})

        result = runner.invoke(config.config.commands["ntp"], ["del", address], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        expected_output = "NTP server {} removed from configuration\n".format(address)
        assert address not in db.cfgdb.get_table("NTP_SERVER")
        mock_hostcfgd_status.assert_called_once_with(['systemctl', 'is-active', '--quiet', 'hostcfgd'])
        if hostcfgd_status == 0:
            mock_boot_state.DBConnector.assert_called_once_with('STATE_DB', 0)
            mock_boot_state.RestartWaiter.isAdvancedBootInProgress.assert_called_once_with(
                mock_boot_state.DBConnector.return_value)
        else:
            mock_boot_state.DBConnector.assert_not_called()
        if hostcfgd_status == 0 and not boot_in_progress:
            mock_run_command.assert_not_called()
        else:
            expected_output += "Restarting chrony service...\n"
            mock_run_command.assert_called_once_with(['systemctl', 'restart', 'chrony'], display_cmd=False)
        assert result.output == expected_output

    @patch('utilities_common.cli.run_command')
    def test_del_pool_ntp_server(self, mock_run_command):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        db.cfgdb.set_entry("NTP_SERVER", "pool.ntp.org", {})

        result = runner.invoke(config.config.commands["ntp"], ["del", "pool.ntp.org"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert "pool.ntp.org" not in db.cfgdb.get_table("NTP_SERVER")
        mock_run_command.assert_not_called()

    @patch('utilities_common.cli.run_command')
    def test_del_ntp_server_not_configured(self, mock_run_command, mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = True
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["del", "10.10.10.4"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "not configured" in result.output
        mock_run_command.assert_not_called()
        mock_hostcfgd_status.assert_not_called()
        mock_boot_state.DBConnector.assert_not_called()

    @patch("config.main.ConfigDBConnector.get_table", mock.Mock(return_value="10.10.10.10"))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry", mock.Mock(side_effect=JsonPatchConflict))
    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    def test_del_ntp_server_invalid_ip_yang_validation(self, mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = False
        runner = CliRunner()
        db = Db()
        obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["ntp"], ["del", "10.10.10.10"], obj=obj)
        print(result.exit_code)
        print(result.output)
        assert "Invalid ConfigDB. Error" in result.output
        mock_hostcfgd_status.assert_not_called()
        mock_boot_state.DBConnector.assert_not_called()

    @pytest.mark.parametrize("hostcfgd_status", [0, 3], ids=["active-warm-fast-boot", "inactive"])
    @pytest.mark.parametrize("operation", ["add", "del"])
    @patch('utilities_common.cli.run_command', side_effect=SystemExit(1))
    def test_ntp_server_restart_failure(self, mock_run_command, operation, hostcfgd_status,
                                        mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = True
        mock_hostcfgd_status.return_value = hostcfgd_status
        mock_boot_state.RestartWaiter.isAdvancedBootInProgress.return_value = True
        runner = CliRunner()
        db = Db()
        if operation == "del":
            db.cfgdb.set_entry("NTP_SERVER", "10.10.10.4", {})

        result = runner.invoke(config.config.commands["ntp"], [operation, "10.10.10.4"], obj={'db': db.cfgdb})

        assert result.exit_code != 0
        assert "Restart service chrony failed with error 1" in result.output
        mock_run_command.assert_called_once_with(['systemctl', 'restart', 'chrony'], display_cmd=False)

    @pytest.mark.parametrize("operation", ["add", "del"])
    @pytest.mark.parametrize("probe", ["connect", "read"])
    @patch('config.main.log.log_warning')
    @patch('utilities_common.cli.run_command')
    def test_ntp_server_boot_state_unavailable(self, mock_run_command, mock_log_warning,
                                               probe, operation, mock_boot_state):
        config.ADHOC_VALIDATION = True
        if probe == "connect":
            mock_boot_state.DBConnector.side_effect = RuntimeError("STATE_DB unavailable")
        else:
            mock_boot_state.RestartWaiter.isAdvancedBootInProgress.side_effect = RuntimeError("STATE_DB unavailable")
        db = Db()
        if operation == "del":
            db.cfgdb.set_entry("NTP_SERVER", "10.10.10.4", {})

        result = CliRunner().invoke(config.config.commands["ntp"], [operation, "10.10.10.4"], obj={'db': db.cfgdb})

        assert result.exit_code == 0
        assert "Restarting chrony service..." in result.output
        assert ("10.10.10.4" in db.cfgdb.get_table("NTP_SERVER")) == (operation == "add")
        mock_run_command.assert_called_once_with(['systemctl', 'restart', 'chrony'], display_cmd=False)
        mock_log_warning.assert_called_once_with(
            "Unable to check warm/fast boot state: STATE_DB unavailable; restarting chrony synchronously.",
            also_print_to_console=True)

    @pytest.mark.parametrize("boot_in_progress", [False, True], ids=["boot-complete", "warm-fast-boot"])
    @pytest.mark.parametrize("operation", ["add", "del"])
    @pytest.mark.parametrize("hostcfgd_status", [0, 3], ids=["active", "inactive"])
    @patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled", mock.Mock(return_value=True))
    @patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry")
    @patch('utilities_common.cli.run_command')
    def test_ntp_server_yang_validation(self, mock_run_command, mock_set_entry, operation,
                                        hostcfgd_status, boot_in_progress, mock_hostcfgd_status, mock_boot_state):
        config.ADHOC_VALIDATION = False
        mock_hostcfgd_status.return_value = hostcfgd_status
        mock_boot_state.RestartWaiter.isAdvancedBootInProgress.return_value = boot_in_progress
        runner = CliRunner()
        db = Db()
        if operation == "del":
            db.cfgdb.set_entry("NTP_SERVER", "10.10.10.4", {})

        result = runner.invoke(config.config.commands["ntp"], [operation, "10.10.10.4"], obj={'db': db.cfgdb})

        assert result.exit_code == 0
        mock_set_entry.assert_called_once_with("NTP_SERVER", "10.10.10.4", {} if operation == "add" else None)
        mock_hostcfgd_status.assert_not_called()
        mock_boot_state.DBConnector.assert_not_called()
        mock_boot_state.RestartWaiter.isAdvancedBootInProgress.assert_not_called()
        mock_run_command.assert_not_called()

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class TestConfigPfcwd(object):
    def setup_method(self):
        print("SETUP")

    @patch('utilities_common.cli.run_command')
    def test_start(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['pfcwd'].commands['start'], ['-a', 'forward', '-r', 150, 'Ethernet0', '200', '--verbose'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['pfcwd', 'start', '--action', 'forward', 'Ethernet0', '200', '--restoration-time', '150'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_stop(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['pfcwd'].commands['stop'], ['--verbose'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['pfcwd', 'stop'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_interval(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['pfcwd'].commands['interval'], ['300', '--verbose'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['pfcwd', 'interval', '300'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_counter_poll(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['pfcwd'].commands['counter_poll'], ['enable', '--verbose'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['pfcwd', 'counter_poll', 'enable'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_big_red_switch(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['pfcwd'].commands['big_red_switch'], ['enable', '--verbose'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['pfcwd', 'big_red_switch', 'enable'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_start_default(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['pfcwd'].commands['start_default'], ['--verbose'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['pfcwd', 'start_default'], display_cmd=True)

    def teardown_method(self):
        print("TEARDOWN")


class TestConfigAclUpdate(object):
    def setup_method(self):
        print("SETUP")

    @patch('utilities_common.cli.run_command')
    def test_full(self, mock_run_command):
        file_name = '/etc/sonic/full_snmp.json'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['acl'].commands['update'].commands['full'], [file_name])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['acl-loader', 'update', 'full', file_name])

    @patch('utilities_common.cli.run_command')
    def test_incremental(self, mock_run_command):
        file_name = '/etc/sonic/full_snmp.json'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['acl'].commands['update'].commands['incremental'], [file_name])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['acl-loader', 'update', 'incremental', file_name])

    def teardown_method(self):
        print("TEARDOWN")


class TestConfigDropcounters(object):
    def setup_method(self):
        print("SETUP")

    @patch('utilities_common.cli.run_command')
    def test_install(self, mock_run_command):
        counter_name = 'DEBUG_2'
        counter_type = 'PORT_INGRESS_DROPS'
        reasons = '[EXCEEDS_L2_MTU,DECAP_ERROR]'
        alias = 'BAD_DROPS'
        group = 'BAD'
        desc = 'more port ingress drops'

        # Parameters for configurable drop monitor
        dct = '10'  # Drop count threshold
        ict = '2'  # Incident count threshold
        window = '300'

        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['install'],
                               [counter_name, counter_type, reasons, '-d', desc, '-g', group,
                               '-a', alias, '-w', window, '-dct', dct, '-ict', ict])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'install',
                                                  '-n', str(counter_name),
                                                  '-t', str(counter_type),
                                                  '-r', str(reasons), '-a', str(alias),
                                                  '-g', str(group), '-d', str(desc),
                                                  '-w', str(window), '-dct', str(dct),
                                                  '-ict', str(ict)],
                                                 display_cmd=False)

    @patch('utilities_common.cli.run_command')
    def test_delete(self, mock_run_command):
        counter_name = 'DEBUG_2'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['delete'], [counter_name, '-v'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'uninstall', '-n', str(counter_name)], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_add_reasons(self, mock_run_command):
        counter_name = 'DEBUG_2'
        reasons = '[EXCEEDS_L2_MTU,DECAP_ERROR]'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['add-reasons'],
                               [counter_name, reasons, '-v'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'add', '-n', str(counter_name),
                                                  '-r', str(reasons)], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_remove_reasons(self, mock_run_command):
        counter_name = 'DEBUG_2'
        reasons = '[EXCEEDS_L2_MTU,DECAP_ERROR]'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['remove-reasons'], [counter_name, reasons, '-v'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'remove', '-n', str(counter_name), '-r', str(reasons)], display_cmd=True)

    def teardown_method(self):
        print("TEARDOWN")


class TestConfigDropcountersMasic(object):
    def setup_method(self):
        print("SETUP")
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        # change to multi asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

    @patch('utilities_common.cli.run_command')
    def test_install_multi_asic(self, mock_run_command):
        counter_name = 'DEBUG_2'
        counter_type = 'PORT_INGRESS_DROPS'
        reasons = '[EXCEEDS_L2_MTU,DECAP_ERROR]'
        alias = 'BAD_DROPS'
        group = 'BAD'
        desc = 'more port ingress drops'
        namespace = 'asic0'

        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['install'],
                               [counter_name, counter_type, reasons, '-d', desc, '-g', group, '-a',
                               alias, '-n', namespace])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'install', '-n', str(counter_name),
                                                  '-t', str(counter_type), '-r', str(reasons), '-a', str(alias),
                                                  '-g', str(group), '-d', str(desc),
                                                  '-ns', str(namespace)], display_cmd=False)

    @patch('utilities_common.cli.run_command')
    def test_enable_monitor_multi_asic(self, mock_run_command):
        counter_name = 'DEBUG_2'
        window = '300'
        dct = '10'  # Drop count threshold
        ict = '5'  # Incident count threshold
        namespace = 'asic0'

        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['enable-monitor'],
                               ['-c', counter_name, '-w', window, '-dct', dct, '-ict', ict,
                               '-n', namespace])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'enable_drop_monitor', '-n', str(counter_name),
                                                  '-w', str(window), '-dct', str(dct), '-ict', str(ict),
                                                  '-ns', str(namespace)], display_cmd=False)

    @patch('utilities_common.cli.run_command')
    def test_disable_monitor_multi_asic(self, mock_run_command):
        counter_name = 'DEBUG_2'
        namespace = 'asic0'

        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['disable-monitor'],
                               ['-c', counter_name, '-n', namespace])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'disable_drop_monitor', '-n', str(counter_name),
                                                  '-ns', str(namespace)], display_cmd=False)

    @patch('utilities_common.cli.run_command')
    def test_delete_multi_asic(self, mock_run_command):
        counter_name = 'DEBUG_2'
        namespace = 'asic0'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['delete'],
                               [counter_name, '-v', '-n', namespace])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'uninstall', '-n',
                                                 str(counter_name), '-ns', namespace], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_add_reasons_multi_asic(self, mock_run_command):
        counter_name = 'DEBUG_2'
        reasons = '[EXCEEDS_L2_MTU,DECAP_ERROR]'
        namespace = 'asic0'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['add-reasons'],
                               [counter_name, reasons, '-v', '-n', namespace])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'add', '-n',
                                                 str(counter_name), '-r', str(reasons), '-ns', namespace],
                                                 display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_remove_reasons_multi_asic(self, mock_run_command):
        counter_name = 'DEBUG_2'
        reasons = '[EXCEEDS_L2_MTU,DECAP_ERROR]'
        namespace = 'asic0'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['dropcounters'].commands['remove-reasons'],
                               [counter_name, reasons, '-v', '-n', namespace])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['dropconfig', '-c', 'remove', '-n', str(counter_name),
                                                 '-r', str(reasons), '-ns', namespace], display_cmd=True)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_namespace_config()

class TestConfigWatermarkTelemetry(object):
    def setup_method(self):
        print("SETUP")

    @patch('utilities_common.cli.run_command')
    def test_interval(self, mock_run_command):
        interval = '18'
        runner = CliRunner()
        result = runner.invoke(config.config.commands['watermark'].commands['telemetry'].commands['interval'], [interval])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['watermarkcfg', '--config-interval', str(interval)])

    def teardown_method(self):
        print("TEARDOWN")


class TestConfigZtp(object):
    def setup_method(self):
        print("SETUP")

    @patch('utilities_common.cli.run_command')
    def test_run(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['ztp'].commands['run'], ['-y'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['ztp', 'run', '-y'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_disable(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['ztp'].commands['disable'], ['-y'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['ztp', 'disable', '-y'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_enable(self, mock_run_command):
        runner = CliRunner()
        result = runner.invoke(config.config.commands['ztp'].commands['enable'])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        mock_run_command.assert_called_once_with(['ztp', 'enable'], display_cmd=True)

    def teardown_method(self):
        print("TEARDOWN")


@patch('utilities_common.cli.run_command')
@patch('os.uname', MagicMock(return_value=['Linux', 'current-hostname', '5.11.0-34-generic', '#36~20.04.1-Ubuntu SMP Thu Aug 5 14:22:16 UTC 2021', 'x86_64']))
def test_change_hostname(mock_run_command):
    new_hostname = 'new_hostname'
    with patch('builtins.open', mock_open()) as mock_file:
        config._change_hostname(new_hostname)

    assert mock_file.call_args_list == [
        call('/etc/hostname', 'w'),
        call('/etc/hosts', 'a')
    ]
    assert mock_file().write.call_args_list == [
        call('new_hostname\n'),
        call('127.0.0.1 new_hostname\n')
    ]
    assert mock_run_command.call_args_list == [
        call(['hostname', '-F', '/etc/hostname'], display_cmd=True),
        call(['sed', '-i', r"/\scurrent-hostname$/d", '/etc/hosts'], display_cmd=True)
    ]


class TestConfigInterface(object):
    def setup_method(self):
        print("SETUP")

    @patch('utilities_common.cli.run_command')
    def test_speed(self, mock_run_command):
        interface_name = 'Ethernet0'
        interface_speed = '100'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['speed'], [interface_name, interface_speed, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-s', str(interface_speed), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['speed'], [interface_name, interface_speed, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-s', str(interface_speed), '-n', 'ns', '-vv'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_link_training(self, mock_run_command):
        interface_name = 'Ethernet0'
        mode = 'on'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['link-training'], [interface_name, mode, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-lt', str(mode), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['link-training'], [interface_name, mode, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-lt', str(mode), '-n', 'ns', '-vv'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_advertised_speeds(self, mock_run_command):
        interface_name = 'Ethernet0'
        speed_list = '50,100'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['advertised-speeds'], [interface_name, speed_list, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-S', str(speed_list), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['advertised-speeds'], [interface_name, speed_list, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-S', str(speed_list), '-n', 'ns', '-vv'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_advertised_types(self, mock_run_command):
        interface_name = 'Ethernet0'
        interface_type = 'CR,CR4'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['advertised-types'], [interface_name, interface_type, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-T', str(interface_type), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['advertised-types'], [interface_name, interface_type, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-T', str(interface_type), '-n', 'ns', '-vv'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_mtu(self, mock_run_command):
        interface_name = 'Ethernet0'
        interface_mtu = '1000'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['mtu'], [interface_name, interface_mtu, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-m', str(interface_mtu), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['mtu'], [interface_name, interface_mtu, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-m', str(interface_mtu), '-n', 'ns', '-vv'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_tpid(self, mock_run_command):
        interface_name = 'Ethernet0'
        interface_tpid = '0x9200'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['tpid'], [interface_name, interface_tpid, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-tp', str(interface_tpid), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['tpid'], [interface_name, interface_tpid, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-tp', str(interface_tpid), '-n', 'ns', '-vv'], display_cmd=True)

    @patch('utilities_common.cli.run_command')
    def test_fec(self, mock_run_command):
        interface_name = 'Ethernet0'
        interface_fec = 'rs'
        db = Db()
        runner = CliRunner()

        obj = {'config_db': db.cfgdb, 'namespace': ''}
        result = runner.invoke(config.config.commands['interface'].commands['fec'], [interface_name, interface_fec, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-f', str(interface_fec), '-vv'], display_cmd=True)

        obj = {'config_db': db.cfgdb, 'namespace': 'ns'}
        result = runner.invoke(config.config.commands['interface'].commands['fec'], [interface_name, interface_fec, '--verbose'], obj=obj)
        assert result.exit_code == 0
        mock_run_command.assert_called_with(['portconfig', '-p', str(interface_name), '-f', str(interface_fec), '-n', 'ns', '-vv'], display_cmd=True)

    def test_startup_shutdown_loopback(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands['interface'].commands['ip'].commands['add'],
                               ['Loopback0', '10.0.1.0/32'], obj=obj)
        assert result.exit_code == 0
        assert 'Loopback0' in db.cfgdb.get_table('LOOPBACK_INTERFACE')

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'], ['Loopback0'], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('LOOPBACK_INTERFACE')['Loopback0']['admin_status'] == 'down'

        result = runner.invoke(config.config.commands['interface'].commands['startup'], ['Loopback0'], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_table('LOOPBACK_INTERFACE')['Loopback0']['admin_status'] == 'up'

    def test_expand_single_intf_filter_is_range(self):
        from utilities_common.intf_filter import expand_single_intf_filter
        intfs, is_range = expand_single_intf_filter('Ethernet0-4')
        assert intfs == ['Ethernet0', 'Ethernet1', 'Ethernet2', 'Ethernet3', 'Ethernet4']
        assert is_range is True
        intfs, is_range = expand_single_intf_filter('PortChannel1-4')
        assert intfs == ['PortChannel1', 'PortChannel2', 'PortChannel3', 'PortChannel4']
        assert is_range is True
        intfs, is_range = expand_single_intf_filter('Ethernet-BP0-3')
        assert intfs == ['Ethernet-BP0', 'Ethernet-BP1', 'Ethernet-BP2', 'Ethernet-BP3']
        assert is_range is True
        intfs, is_range = expand_single_intf_filter('Ethernet0')
        assert intfs == ['Ethernet0']
        assert is_range is False
        intfs, is_range = expand_single_intf_filter('Ethernet-BP0')
        assert intfs == ['Ethernet-BP0']
        assert is_range is False
        intfs, is_range = expand_single_intf_filter('Ethernet-Rec0')
        assert intfs == []
        assert is_range is False
        intfs, is_range = expand_single_intf_filter('Ethernet-IB0')
        assert intfs == []
        assert is_range is False

    def test_startup_shutdown_sparse_port_range(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb, 'namespace': ''}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               ['Ethernet0-4'], obj=obj)
        assert result.exit_code == 0

        port_table = db.cfgdb.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'down'
        assert port_table['Ethernet4']['admin_status'] == 'down'
        assert 'Ethernet1' not in port_table

        result = runner.invoke(config.config.commands['interface'].commands['startup'],
                               ['Ethernet0-4'], obj=obj)
        assert result.exit_code == 0

        port_table = db.cfgdb.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'up'
        assert port_table['Ethernet4']['admin_status'] == 'up'

    def test_startup_shutdown_mixed_interface_filter(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb, 'namespace': ''}
        interface_filter = 'Ethernet8,Ethernet16-20,Ethernet32'
        expected_interfaces = ['Ethernet8', 'Ethernet16', 'Ethernet20', 'Ethernet32']

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               [interface_filter], obj=obj)
        assert result.exit_code == 0

        port_table = db.cfgdb.get_table('PORT')
        for interface_name in expected_interfaces:
            assert port_table[interface_name]['admin_status'] == 'down'
        assert 'Ethernet17' not in port_table
        assert 'Ethernet18' not in port_table
        assert 'Ethernet19' not in port_table

        result = runner.invoke(config.config.commands['interface'].commands['startup'],
                               [interface_filter], obj=obj)
        assert result.exit_code == 0

        port_table = db.cfgdb.get_table('PORT')
        for interface_name in expected_interfaces:
            assert port_table[interface_name]['admin_status'] == 'up'

    def test_single_asic_explicit_invalid_interface_fails(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb, 'namespace': ''}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               ['Ethernet0,Ethernet999'], obj=obj)
        assert result.exit_code != 0
        assert "Ethernet999" in result.output

    def test_sparse_port_range_with_no_valid_interfaces_fails(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb, 'namespace': ''}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               ['Ethernet1-3'], obj=obj)
        assert result.exit_code != 0
        assert "Ethernet1, Ethernet2, Ethernet3" in result.output

    @pytest.mark.parametrize("interface_name", [
        "Ethernet320-Ethernet376",  # range bounds not numeric
        "Ethernet0-",               # missing end of range
        "Ethernet0-foo",            # non-numeric end of range
        "Eth0-3",                   # range with unsupported prefix
        "Ethernet8-4",              # start of range greater than the end
    ])
    def test_startup_malformed_range(self, interface_name):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands['interface'].commands['startup'],
                               [interface_name], obj=obj)
        assert result.exit_code != 0
        assert "Invalid interface range" in result.output

    @pytest.mark.parametrize("interface_name", [
        "Ethernet320-Ethernet376",  # range bounds not numeric
        "Ethernet0-",               # missing end of range
        "Ethernet0-foo",            # non-numeric end of range
        "Eth0-3",                   # range with unsupported prefix
        "Ethernet8-4",              # start of range greater than the end
    ])
    def test_shutdown_malformed_range(self, interface_name):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               [interface_name], obj=obj)
        assert result.exit_code != 0
        assert "Invalid interface range" in result.output

    def teardown_method(self):
        print("TEARDOWN")


class TestConfigInterfaceMasic(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        cls.original_topology = os.environ.get("UTILITIES_UNIT_TESTING_TOPOLOGY")
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

    def test_startup_shutdown_single_port(self, get_cmd_module, setup_multi_broadcom_masic):
        (config, _) = get_cmd_module
        config_db = config.ConfigDBConnector(use_unix_socket_path=True, namespace='asic0')
        config_db.connect()
        runner = CliRunner()
        obj = {'config_db': config_db, 'namespace': 'asic0'}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               ['Ethernet0'], obj=obj)
        assert result.exit_code == 0

        port_table = config_db.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'down'

        result = runner.invoke(config.config.commands['interface'].commands['startup'],
                               ['Ethernet0'], obj=obj)
        assert result.exit_code == 0

        port_table = config_db.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'up'

    def test_startup_shutdown_comma_separated_ports(self, get_cmd_module, setup_multi_broadcom_masic):
        (config, _) = get_cmd_module
        config_db = config.ConfigDBConnector(use_unix_socket_path=True, namespace='asic0')
        config_db.connect()
        runner = CliRunner()
        obj = {'config_db': config_db, 'namespace': 'asic0'}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               ['Ethernet0,Ethernet4'], obj=obj)
        assert result.exit_code == 0

        port_table = config_db.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'down'
        assert port_table['Ethernet4']['admin_status'] == 'down'

        result = runner.invoke(config.config.commands['interface'].commands['startup'],
                               ['Ethernet0,Ethernet4'], obj=obj)
        assert result.exit_code == 0

        port_table = config_db.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'up'
        assert port_table['Ethernet4']['admin_status'] == 'up'

    def test_startup_shutdown_sparse_port_range(self, get_cmd_module, setup_multi_broadcom_masic):
        (config, _) = get_cmd_module
        config_db = config.ConfigDBConnector(use_unix_socket_path=True, namespace='asic0')
        config_db.connect()
        runner = CliRunner()
        obj = {'config_db': config_db, 'namespace': 'asic0'}

        result = runner.invoke(config.config.commands['interface'].commands['shutdown'],
                               ['Ethernet0-4'], obj=obj)
        assert result.exit_code == 0

        port_table = config_db.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'down'
        assert port_table['Ethernet4']['admin_status'] == 'down'
        assert 'Ethernet1' not in port_table

        result = runner.invoke(config.config.commands['interface'].commands['startup'],
                               ['Ethernet0-4'], obj=obj)
        assert result.exit_code == 0

        port_table = config_db.get_table('PORT')
        assert port_table['Ethernet0']['admin_status'] == 'up'
        assert port_table['Ethernet4']['admin_status'] == 'up'

    @pytest.mark.parametrize("command_name,initial_status", [
        ("shutdown", "up"),
        ("startup", "down"),
    ])
    def test_startup_shutdown_mixed_filter_with_interface_in_other_namespace_fails(
            self, get_cmd_module, setup_multi_broadcom_masic, command_name, initial_status
    ):
        (config, _) = get_cmd_module
        config_db = config.ConfigDBConnector(use_unix_socket_path=True, namespace='asic0')
        config_db.connect()
        runner = CliRunner()
        obj = {'config_db': config_db, 'namespace': 'asic0'}

        # The explicit Ethernet0/Ethernet4 members and the generated
        # Ethernet16/Ethernet20 members belong to asic0. Ethernet64 is also
        # generated by the range filter but belongs to asic1
        local_interfaces = ['Ethernet0', 'Ethernet4', 'Ethernet16', 'Ethernet20']
        for interface_name in local_interfaces:
            config_db.mod_entry('PORT', interface_name, {'admin_status': initial_status})
        try:
            result = runner.invoke(config.config.commands['interface'].commands[command_name],
                                   ['Ethernet0,Ethernet16-64,Ethernet4'], obj=obj)
            assert result.exit_code != 0
            assert ("Interface(s) not in provided namespace 'asic0'. "
                    "Interface(s) Ethernet64 exist(s) on namespace 'asic1'") in result.output

            port_table = config_db.get_table('PORT')
            for interface_name in local_interfaces:
                assert port_table[interface_name]['admin_status'] == initial_status
        finally:
            for interface_name in local_interfaces:
                config_db.mod_entry('PORT', interface_name, {'admin_status': 'up'})

    @pytest.mark.parametrize("command_name,initial_status", [
        ("shutdown", "up"),
        ("startup", "down"),
    ])
    def test_startup_shutdown_explicit_invalid_interface_fails(
            self, get_cmd_module, setup_multi_broadcom_masic, command_name, initial_status
    ):
        (config, _) = get_cmd_module
        config_db = config.ConfigDBConnector(use_unix_socket_path=True, namespace='asic0')
        config_db.connect()
        runner = CliRunner()
        obj = {'config_db': config_db, 'namespace': 'asic0'}

        config_db.mod_entry('PORT', 'Ethernet0', {'admin_status': initial_status})
        try:
            result = runner.invoke(config.config.commands['interface'].commands[command_name],
                                   ['Ethernet0,Ethernet272'], obj=obj)
            assert result.exit_code != 0
            assert ("Provided interface(s) : 'Ethernet272' are invalid "
                    "in namespace 'asic0'") in result.output

            port_table = config_db.get_table('PORT')
            assert port_table['Ethernet0']['admin_status'] == initial_status
        finally:
            config_db.mod_entry('PORT', 'Ethernet0', {'admin_status': 'up'})

    @classmethod
    def teardown_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        if cls.original_topology is None:
            os.environ.pop("UTILITIES_UNIT_TESTING_TOPOLOGY", None)
        else:
            os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = cls.original_topology
        print("TEARDOWN")


class TestConfigClock(object):
    timezone_test_val = ['Europe/Kyiv', 'Asia/Israel', 'UTC']

    @classmethod
    def setup_class(cls):
        print('SETUP')
        import config.main
        importlib.reload(config.main)

    @patch('utilities_common.cli.run_command')
    def test_get_tzs(self, mock_run_command):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        runner.invoke(config.config.commands['clock'].commands['timezone'], ['Atlantis'], obj=obj)
        mock_run_command.assert_called_with(['timedatectl', 'list-timezones'], display_cmd=False, ignore_error=False, return_cmd=True)

    @patch('config.main.get_tzs', mock.Mock(return_value=timezone_test_val))
    def test_timezone_good(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['clock'].commands['timezone'],
            ['UTC'], obj=obj)

        assert result.exit_code == 0

    @patch('config.main.get_tzs', mock.Mock(return_value=timezone_test_val))
    def test_timezone_bad(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['clock'].commands['timezone'],
            ['Atlantis'], obj=obj)

        assert result.exit_code != 0
        assert 'Timezone Atlantis does not conform format' in result.output

    @patch('utilities_common.cli.run_command',
           mock.MagicMock(side_effect=mock_run_command_side_effect))
    def test_date_good(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['clock'].commands['date'],
            ['2020-10-10', '10:20:30'], obj=obj)

        assert result.exit_code == 0

    @patch('utilities_common.cli.run_command',
           mock.MagicMock(side_effect=mock_run_command_side_effect))
    def test_date_bad(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['clock'].commands['date'],
            ['20-10-10', '60:70:80'], obj=obj)

        assert result.exit_code != 0
        assert 'Date 20-10-10 does not conform format' in result.output
        assert 'Time 60:70:80 does not conform format' in result.output

    @classmethod
    def teardown_class(cls):
        print('TEARDOWN')


class TestApplyPatchMultiAsic(unittest.TestCase):
    def setUp(self):
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        import config.main
        importlib.reload(config.main)
        # change to multi asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        dbconnector.load_namespace_config()

        self.runner = CliRunner()
        self.patch_file_path = 'path/to/patch.json'
        self.replace_file_path = 'path/to/replace.json'
        self.patch_content = [
            {
                "op": "add",
                "path": "/localhost/ACL_TABLE/NEW_ACL_TABLE",
                "value": {
                    "policy_desc": "New ACL Table",
                    "ports": ["Ethernet1", "Ethernet2"],
                    "stage": "ingress",
                    "type": "L3"
                }
            },
            {
                "op": "add",
                "path": "/asic0/ACL_TABLE/NEW_ACL_TABLE",
                "value": {
                    "policy_desc": "New ACL Table",
                    "ports": ["Ethernet3", "Ethernet4"],
                    "stage": "ingress",
                    "type": "L3"
                }
            },
            {
                "op": "replace",
                "path": "/asic1/PORT/Ethernet1/mtu",
                "value": "9200"
            }
        ]

        test_config = copy.deepcopy(config_temp)
        data = test_config.pop("scope")
        self.all_config = {}
        self.all_config["localhost"] = data
        self.all_config["asic0"] = data
        self.all_config["asic0"]["bgpraw"] = ""
        self.all_config["asic1"] = data
        self.all_config["asic1"]["bgpraw"] = ""

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch_multiasic(self):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                # Invocation of the command with the CliRunner
                result = self.runner.invoke(config.config.commands["apply-patch"], [self.patch_file_path], catch_exceptions=True)

                print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                # Assertions and verifications
                self.assertEqual(result.exit_code, 0, "Command should succeed")
                self.assertIn("Patch applied successfully.", result.output)

                # Verify mocked_open was called as expected
                mocked_open.assert_called_with(self.patch_file_path, 'r')

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch_dryrun_multiasic(self):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                # Mock ConfigDBConnector to ensure it's not called during dry-run
                with patch('config.main.ConfigDBConnector') as mock_config_db_connector:

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path,
                                                 "--format", ConfigFormat.SONICYANG.name,
                                                 "--dry-run",
                                                 "--ignore-non-yang-tables",
                                                 "--ignore-path", "/ANY_TABLE",
                                                 "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                                 "--ignore-path", "",
                                                 "--verbose"],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Verify mocked_open was called as expected
                    mocked_open.assert_called_with(self.patch_file_path, 'r')

                    # Ensure ConfigDBConnector was never instantiated or called
                    mock_config_db_connector.assert_not_called()

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    @patch('generic_config_updater.main.concurrent.futures.wait', autospec=True)
    def test_apply_patch_dryrun_parallel_multiasic(self, MockThreadPoolWait):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                # Mock ConfigDBConnector to ensure it's not called during dry-run
                with patch('config.main.ConfigDBConnector') as mock_config_db_connector:

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path,
                                                 "--format", ConfigFormat.SONICYANG.name,
                                                 "--dry-run",
                                                 "--parallel",
                                                 "--ignore-non-yang-tables",
                                                 "--ignore-path", "/ANY_TABLE",
                                                 "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                                 "--ignore-path", "",
                                                 "--verbose"],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Assertions to check if ThreadPoolExecutor was used correctly
                    MockThreadPoolWait.assert_called_once()

                    # Verify mocked_open was called as expected
                    mocked_open.assert_called_with(self.patch_file_path, 'r')

                    # Ensure ConfigDBConnector was never instantiated or called
                    mock_config_db_connector.assert_not_called()

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    @patch('generic_config_updater.main.concurrent.futures.wait', autospec=True)
    def test_apply_patch_check_running_in_parallel_multiasic(self, MockThreadPoolWait):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                # Mock ConfigDBConnector to ensure it's not called during dry-run
                with patch('config.main.ConfigDBConnector') as mock_config_db_connector:

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path,
                                                 "--format", ConfigFormat.SONICYANG.name,
                                                 "--parallel",
                                                 "--ignore-non-yang-tables",
                                                 "--ignore-path", "/ANY_TABLE",
                                                 "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                                 "--ignore-path", "",
                                                 "--verbose"],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Assertions to check if ThreadPoolExecutor was used correctly
                    MockThreadPoolWait.assert_called_once()

                    # Verify mocked_open was called as expected
                    mocked_open.assert_called_with(self.patch_file_path, 'r')

                    # Ensure ConfigDBConnector was never instantiated or called
                    mock_config_db_connector.assert_not_called()

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    @patch('generic_config_updater.main._apply_patch_wrapper')
    def test_apply_patch_check_apply_call_parallel_multiasic(self, mock_apply_patch):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                # Mock ConfigDBConnector to ensure it's not called during dry-run
                with patch('config.main.ConfigDBConnector') as mock_config_db_connector:

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path,
                                                 "--format", ConfigFormat.SONICYANG.name,
                                                 "--parallel",
                                                 "--ignore-non-yang-tables",
                                                 "--ignore-path", "/ANY_TABLE",
                                                 "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                                 "--ignore-path", "",
                                                 "--verbose"],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Assertions to check if ThreadPoolExecutor was used correctly
                    self.assertEqual(mock_apply_patch.call_count,
                                     multi_asic.get_num_asics() + 1,
                                     "apply_patch_wrapper function should be called number of ASICs plus host times")

                    # Verify mocked_open was called as expected
                    mocked_open.assert_called_with(self.patch_file_path, 'r')

                    # Ensure ConfigDBConnector was never instantiated or called
                    mock_config_db_connector.assert_not_called()

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    @patch('generic_config_updater.main.concurrent.futures.wait', autospec=True)
    def test_apply_patch_check_running_in_not_parallel_multiasic(self, MockThreadPoolWait):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                # Mock ConfigDBConnector to ensure it's not called during dry-run
                with patch('config.main.ConfigDBConnector') as mock_config_db_connector:

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path,
                                                 "--format", ConfigFormat.SONICYANG.name,
                                                 "--ignore-non-yang-tables",
                                                 "--ignore-path", "/ANY_TABLE",
                                                 "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                                 "--ignore-path", "",
                                                 "--verbose"],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Assertions to check if ThreadPoolExecutor was used correctly
                    MockThreadPoolWait.assert_not_called()

                    # Verify mocked_open was called as expected
                    mocked_open.assert_called_with(self.patch_file_path, 'r')

                    # Ensure ConfigDBConnector was never instantiated or called
                    mock_config_db_connector.assert_not_called()

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch_parallel_with_error_multiasic(self):
        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                # Mock ConfigDBConnector to ensure it's not called during dry-run
                with patch('config.main.ConfigDBConnector') as mock_config_db_connector:

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path,
                                                "--format", ConfigFormat.SONICYANG.name,
                                                 "--dry-run",
                                                 "--parallel",
                                                 "--ignore-non-yang-tables",
                                                 "--ignore-path", "/ANY_TABLE",
                                                 "--ignore-path", "/ANY_OTHER_TABLE/ANY_FIELD",
                                                 "--ignore-path", "",
                                                 "--verbose"],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Verify mocked_open was called as expected
                    mocked_open.assert_called_with(self.patch_file_path, 'r')

                    # Ensure ConfigDBConnector was never instantiated or called
                    mock_config_db_connector.assert_not_called()

    def test_filter_duplicate_patch_operations_basic_multiasic(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        import jsonpatch
        # Multi-ASIC config: each ASIC has its own ACL_TABLE
        config = {
            "localhost": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet1", "Ethernet2"]
                    }
                }
            },
            "asic0": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet3", "Ethernet4"]
                    }
                }
            },
            "asic1": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet5", "Ethernet6"]
                    }
                }
            }
        }
        # Patch tries to add duplicate ports to each ASIC's ACL_TABLE leaf-list
        patch_ops = [
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet1"},
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet2"},
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet3"},
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet4"},
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet5"},
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet6"}
        ]
        patch = jsonpatch.JsonPatch(patch_ops)
        filtered_patch = filter_duplicate_patch_operations(patch, config)
        filtered_ops = list(filtered_patch)
        self.assertEqual(len(filtered_ops), 0, "All adds are duplicates, should be filtered out in multi-asic config")

    def test_filter_duplicate_patch_operations_no_duplicates_multiasic(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        import jsonpatch
        # Multi-ASIC config: each ASIC has its own ACL_TABLE
        config = {
            "localhost": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet1", "Ethernet2"]
                    }
                }
            },
            "asic0": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet3", "Ethernet4"]
                    }
                }
            },
            "asic1": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet5", "Ethernet6"]
                    }
                }
            }
        }
        # Patch tries to add new ports to each ASIC's ACL_TABLE leaf-list
        patch_ops = [
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet7"},
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet8"},
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet9"},
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet10"},
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet11"},
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet12"}
        ]
        patch = jsonpatch.JsonPatch(patch_ops)
        filtered_patch = filter_duplicate_patch_operations(patch, config)
        filtered_ops = list(filtered_patch)
        self.assertEqual(
            len(filtered_ops),
            len(patch_ops),
            "No adds are duplicates, none should be filtered out in multi-asic config"
        )

    def test_filter_duplicate_patch_operations_mixed_multiasic(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        import jsonpatch
        # Multi-ASIC config: each ASIC has its own ACL_TABLE
        config = {
            "localhost": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet1", "Ethernet2"]
                    }
                }
            },
            "asic0": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet3", "Ethernet4"]
                    }
                }
            },
            "asic1": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": ["Ethernet5", "Ethernet6"]
                    }
                }
            }
        }
        # Patch tries to add some duplicate and some new ports to each ASIC's ACL_TABLE leaf-list
        patch_ops = [
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet1"},  # duplicate
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet8"},  # new
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet3"},      # duplicate
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet10"},    # new
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet5"},      # duplicate
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet12"}     # new
        ]
        patch = jsonpatch.JsonPatch(patch_ops)
        filtered_patch = filter_duplicate_patch_operations(patch, config)
        filtered_ops = list(filtered_patch)
        self.assertEqual(
            len(filtered_ops),
            3,
            "Three adds are duplicates, three are new and should remain in multi-asic config"
        )

    def test_filter_duplicate_patch_operations_empty_config_multiasic(self):
        from generic_config_updater.main import filter_duplicate_patch_operations
        import jsonpatch
        config = {
            "localhost": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": []
                    }
                }
            },
            "asic0": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": []
                    }
                }
            },
            "asic1": {
                "ACL_TABLE": {
                    "MY_ACL_TABLE": {
                        "ports": []
                    }
                }
            }
        }
        # Patch tries to add ports to each ASIC's ACL_TABLE leaf-list
        patch_ops = [
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet1"},
            {"op": "add", "path": "/localhost/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet2"},
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet3"},
            {"op": "add", "path": "/asic0/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet4"},
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet5"},
            {"op": "add", "path": "/asic1/ACL_TABLE/MY_ACL_TABLE/ports/-", "value": "Ethernet6"}
        ]
        patch = jsonpatch.JsonPatch(patch_ops)
        filtered_patch = filter_duplicate_patch_operations(patch, config)
        filtered_ops = list(filtered_patch)
        self.assertEqual(
            len(filtered_ops),
            len(patch_ops),
            "No adds are duplicates in empty list, "
            "none should be filtered out in multi-asic config"
        )

    def test_test_append_emptytables_if_required_basic_config_multiasic(self):
        from generic_config_updater.main import append_emptytables_if_required
        # Multi-ASIC config: each ASIC has its own PORT table
        config = {
            "localhost": {
                "PORT": {
                    "Ethernet0": {
                        "mtu": "9100"
                    }
                }
            },
            "asic0": {
                "PORT": {
                    "Ethernet1": {
                        "mtu": "9100"
                    }
                }
            },
            "asic1": {
                "PORT": {
                    "Ethernet2": {
                        "mtu": "9100"
                    }
                }
            }
        }
        # Patch does not include PORT table for asic1
        patch_ops = [
            {"op": "add", "path": "/localhost/BGP_NEIGHBOR/ARISTA01T1", "value": "10.0.0.1"},
            {"op": "add", "path": "/asic0/BGP_NEIGHBOR/ARISTA02T1", "value": "10.0.0.2"},
            {"op": "add", "path": "/asic1/BGP_NEIGHBOR/ARISTA02T1", "value": "10.0.0.3"}
        ]
        updated_patch = append_emptytables_if_required(patch_ops, config)
        updated_patch_list = list(updated_patch)
        assert len(updated_patch_list) == 6, "BGP_NEIGHBOR table for each namespace should be added to the patch"
        assert updated_patch_list[0] == {"op": "add", "path": "/localhost/BGP_NEIGHBOR", "value": {}}
        assert updated_patch_list[2] == {"op": "add", "path": "/asic0/BGP_NEIGHBOR", "value": {}}
        assert updated_patch_list[4] == {"op": "add", "path": "/asic1/BGP_NEIGHBOR", "value": {}}
        assert updated_patch_list[1] == patch_ops[0]
        assert updated_patch_list[3] == patch_ops[1]
        assert updated_patch_list[5] == patch_ops[2]

    def test_test_append_emptytables_if_required_no_additional_tables_multiasic(self):
        from generic_config_updater.main import append_emptytables_if_required
        # Multi-ASIC config: each ASIC has its own PORT table
        config = {
            "localhost": {
                "PORT": {
                    "Ethernet0": {
                        "mtu": "9100"
                    }
                }
            },
            "asic0": {
                "PORT": {
                    "Ethernet1": {
                        "mtu": "9100"
                    }
                }
            },
            "asic1": {
                "PORT": {
                    "Ethernet2": {
                        "mtu": "9100"
                    }
                }
            }
        }
        # Patch already includes PORT table for each namespace
        patch_ops = [
            {"op": "add", "path": "/localhost/PORT/Ethernet0/mtu", "value": "9200"},
            {"op": "add", "path": "/asic0/PORT/Ethernet1/mtu", "value": "9200"},
            {"op": "add", "path": "/asic1/PORT/Ethernet2/mtu", "value": "9200"}
        ]
        updated_patch = append_emptytables_if_required(patch_ops, config)
        assert len(updated_patch) == len(patch_ops), "No additional tables should be added to the patch"

    @patch('generic_config_updater.main.subprocess.Popen')
    @patch('sonic_yang_cfg_generator.SonicYangCfgDbGenerator.validate_config_db_json', mock.Mock(return_value=True))
    def test_apply_patch_validate_patch_multiasic(self, mock_subprocess_popen):
        mock_instance = MagicMock()
        mock_instance.communicate.return_value = (json.dumps(self.all_config), 0)
        mock_instance.returncode = 0
        mock_subprocess_popen.return_value = mock_instance

        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                # Invocation of the command with the CliRunner
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.patch_file_path],
                                            catch_exceptions=True)

                print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                # Assertions and verifications
                self.assertEqual(result.exit_code, 0, "Command should succeed.")
                self.assertIn("Patch applied successfully.", result.output)

                # Verify mocked_open was called as expected
                mocked_open.assert_called_with(self.patch_file_path, 'r')

    @patch('generic_config_updater.main.subprocess.Popen')
    @patch('sonic_yang_cfg_generator.SonicYangCfgDbGenerator.validate_config_db_json', mock.Mock(return_value=True))
    def test_apply_patch_validate_patch_with_badpath_multiasic(self, mock_subprocess_popen):
        mock_instance = MagicMock()
        mock_instance.communicate.return_value = (json.dumps(self.all_config), 0)
        mock_subprocess_popen.return_value = mock_instance

        bad_patch = copy.deepcopy(self.patch_content)
        bad_patch.append({
                "value": {
                    "policy_desc": "New ACL Table",
                    "ports": ["Ethernet3", "Ethernet4"],
                    "stage": "ingress",
                    "type": "L3"
                }
            })

        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(bad_patch)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                # Invocation of the command with the CliRunner
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.patch_file_path],
                                            catch_exceptions=True)

                print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                # Assertions and verifications
                self.assertNotEqual(result.exit_code, 0, "Command should failed.")
                self.assertIn("Failed to apply patch", result.output)

                # Verify mocked_open was called as expected
                mocked_open.assert_called_with(self.patch_file_path, 'r')

    @patch('generic_config_updater.main.subprocess.Popen')
    @patch('sonic_yang_cfg_generator.SonicYangCfgDbGenerator.validate_config_db_json', mock.Mock(return_value=True))
    def test_apply_patch_parallel_badpath_multiasic(self, mock_subprocess_popen):
        mock_instance = MagicMock()
        mock_instance.communicate.return_value = (json.dumps(self.all_config), 0)
        mock_subprocess_popen.return_value = mock_instance

        bad_patch = copy.deepcopy(self.patch_content)
        bad_patch.append({
                "value": {
                    "policy_desc": "New ACL Table",
                    "ports": ["Ethernet3", "Ethernet4"],
                    "stage": "ingress",
                    "type": "L3"
                }
            })

        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(bad_patch)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                # Invocation of the command with the CliRunner
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.patch_file_path,
                                            "--parallel"],
                                            catch_exceptions=True)

                print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                # Assertions and verifications
                self.assertNotEqual(result.exit_code, 0, "Command should failed.")
                self.assertIn("Failed to apply patch", result.output)

                # Verify mocked_open was called as expected
                mocked_open.assert_called_with(self.patch_file_path, 'r')

    @patch('generic_config_updater.main.subprocess.Popen')
    @patch('sonic_yang_cfg_generator.SonicYangCfgDbGenerator.validate_config_db_json', mock.Mock(return_value=True))
    def test_apply_patch_validate_patch_with_wrong_fetch_config(self, mock_subprocess_popen):
        mock_instance = MagicMock()
        mock_instance.communicate.return_value = (json.dumps(self.all_config), 2)
        mock_subprocess_popen.return_value = mock_instance

        # Mock open to simulate file reading
        with patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.apply_patch = MagicMock()

                print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                # Invocation of the command with the CliRunner
                result = self.runner.invoke(config.config.commands["apply-patch"],
                                            [self.patch_file_path],
                                            catch_exceptions=True)

                print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                # Assertions and verifications
                self.assertNotEqual(result.exit_code, 0, "Command should failed.")
                self.assertIn("Failed to apply patch", result.output)

                # Verify mocked_open was called as expected
                mocked_open.assert_called_with(self.patch_file_path, 'r')

    @patch('generic_config_updater.generic_updater.ConfigReplacer.replace', MagicMock())
    def test_replace_multiasic(self):
        # Mock open to simulate file reading
        mock_replace_content = copy.deepcopy(self.all_config)
        with patch('builtins.open', mock_open(read_data=json.dumps(mock_replace_content)), create=True) as mocked_open:
            # Mock GenericUpdater to avoid actual patch application
            with patch('config.main.GenericUpdater') as mock_generic_updater:
                mock_generic_updater.return_value.replace_all = MagicMock()

                print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                # Invocation of the command with the CliRunner
                result = self.runner.invoke(config.config.commands["replace"],
                                            [self.replace_file_path],
                                            catch_exceptions=True)

                print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                # Assertions and verifications
                self.assertEqual(result.exit_code, 0, "Command should succeed")
                self.assertIn("Config replaced successfully.", result.output)

                # Verify mocked_open was called as expected
                mocked_open.assert_called_with(self.replace_file_path, 'r')

    @patch('generic_config_updater.generic_updater.ConfigReplacer.replace', MagicMock())
    def test_replace_multiasic_missing_scope(self):
        # Mock open to simulate file reading
        mock_replace_content = copy.deepcopy(self.all_config)
        mock_replace_content.pop("asic0")
        with patch('builtins.open', mock_open(read_data=json.dumps(mock_replace_content)), create=True):
            print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
            # Invocation of the command with the CliRunner
            result = self.runner.invoke(config.config.commands["replace"],
                                        [self.replace_file_path],
                                        catch_exceptions=True)

            print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
            # Assertions and verifications
            self.assertNotEqual(result.exit_code, 0, "Command should failed")
            self.assertIn("Failed to replace config", result.output)

    @patch('generic_config_updater.generic_updater.subprocess.Popen')
    @patch('generic_config_updater.generic_updater.Util.ensure_checkpoints_dir_exists', mock.Mock(return_value=True))
    @patch('generic_config_updater.generic_updater.Util.save_json_file', MagicMock())
    def test_checkpoint_multiasic(self, mock_subprocess_popen):
        allconfigs = copy.deepcopy(self.all_config)

        # Create mock instances for each subprocess call
        mock_instance_localhost = MagicMock()
        mock_instance_localhost.communicate.return_value = (json.dumps(allconfigs["localhost"]), 0)
        mock_instance_localhost.returncode = 0

        mock_instance_asic0 = MagicMock()
        mock_instance_asic0.communicate.return_value = (json.dumps(allconfigs["asic0"]), 0)
        mock_instance_asic0.returncode = 0

        mock_instance_asic1 = MagicMock()
        mock_instance_asic1.communicate.return_value = (json.dumps(allconfigs["asic1"]), 0)
        mock_instance_asic1.returncode = 0

        # Setup side effect to return different mock instances based on input arguments
        def side_effect(*args, **kwargs):
            if "asic" not in args[0]:
                return mock_instance_localhost
            elif "asic0" in args[0]:
                return mock_instance_asic0
            elif "asic1" in args[0]:
                return mock_instance_asic1
            else:
                return MagicMock()  # Default case

        mock_subprocess_popen.side_effect = side_effect

        checkpointname = "checkpointname"
        print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
        # Invocation of the command with the CliRunner
        result = self.runner.invoke(config.config.commands["checkpoint"],
                                    [checkpointname],
                                    catch_exceptions=True)

        print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
        # Assertions and verifications
        self.assertEqual(result.exit_code, 0, "Command should succeed")
        self.assertIn("Checkpoint created successfully.", result.output)

    @patch('generic_config_updater.generic_updater.Util.check_checkpoint_exists', mock.Mock(return_value=True))
    @patch('generic_config_updater.generic_updater.ConfigReplacer.replace', MagicMock())
    @patch('generic_config_updater.generic_updater.Util.get_checkpoint_content')
    def test_rollback_multiasic(self, mock_get_checkpoint_content):
        mock_get_checkpoint_content.return_value = copy.deepcopy(self.all_config)
        checkpointname = "checkpointname"
        print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
        # Invocation of the command with the CliRunner
        result = self.runner.invoke(config.config.commands["rollback"],
                                    [checkpointname],
                                    catch_exceptions=True)

        print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
        # Assertions and verifications
        self.assertEqual(result.exit_code, 0, "Command should succeed")
        self.assertIn("Config rolled back successfully.", result.output)

    @patch('os.path.getmtime', mock.Mock(return_value=1700000000.0))
    @patch('generic_config_updater.generic_updater.Util.checkpoints_dir_exist', mock.Mock(return_value=True))
    @patch('generic_config_updater.generic_updater.Util.get_checkpoint_names',
           mock.Mock(return_value=["checkpointname"]))
    def test_list_checkpoint_multiasic(self):
        print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
        # Invocation of the command with the CliRunner
        result = self.runner.invoke(config.config.commands["list-checkpoints"],
                                    catch_exceptions=True)

        print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
        # Assertions and verifications
        self.assertEqual(result.exit_code, 0, "Command should succeed")
        self.assertIn("checkpointname", result.output)

    @patch('generic_config_updater.generic_updater.Util.delete_checkpoint', MagicMock())
    @patch('generic_config_updater.generic_updater.Util.check_checkpoint_exists', mock.Mock(return_value=True))
    def test_delete_checkpoint_multiasic(self):
        checkpointname = "checkpointname"
        # Mock GenericUpdater to avoid actual patch application
        with patch('config.main.GenericUpdater') as mock_generic_updater:
            mock_generic_updater.return_value.delete_checkpoint = MagicMock()

            print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
            # Invocation of the command with the CliRunner
            result = self.runner.invoke(config.config.commands["delete-checkpoint"],
                                        [checkpointname],
                                        catch_exceptions=True)

            print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
            # Assertions and verifications
            self.assertEqual(result.exit_code, 0, "Command should succeed")
            self.assertIn("Checkpoint deleted successfully.", result.output)

    @patch('subprocess.Popen', mock.Mock(return_value=mock.Mock(
        communicate=mock.Mock(return_value=('{"some": "config"}', None)),
        returncode=0
    )))
    @patch('generic_config_updater.main.validate_patch', mock.Mock(return_value=True))
    def test_apply_patch__path_trace_option_multiasic__trace_file_opened_and_passed(self):
        # Arrange
        import tempfile
        mock_file_handle = mock.MagicMock()

        # Create a temporary file for the trace output
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as trace_file:
            trace_file_path = trace_file.name

        try:
            # Mock open to simulate file reading
            with (
                patch('builtins.open', mock_open(read_data=json.dumps(self.patch_content)), create=True) as
                mock_open_func
            ):
                # Configure mock to return different handles for patch file and trace file
                def open_side_effect(filename, mode='r'):
                    if filename == trace_file_path:
                        return mock_file_handle
                    else:
                        return mock.mock_open(read_data=json.dumps(self.patch_content)).return_value
                mock_open_func.side_effect = open_side_effect

                # Mock GenericUpdater to avoid actual patch application
                with patch('generic_config_updater.main.GenericUpdater') as mock_generic_updater:
                    mock_generic_updater.return_value.apply_patch = MagicMock()

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["apply-patch"],
                                                [self.patch_file_path, "--path-trace", trace_file_path],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Patch applied successfully.", result.output)

                    # Verify the file handle was closed
                    mock_file_handle.close.assert_called_once()
        finally:
            # Clean up the temporary file
            import os
            if os.path.exists(trace_file_path):
                os.unlink(trace_file_path)

    @patch('generic_config_updater.generic_updater.ConfigReplacer.replace', MagicMock())
    def test_replace__path_trace_option_multiasic__trace_file_opened_and_passed(self):
        # Arrange
        import tempfile
        mock_file_handle = mock.MagicMock()
        mock_replace_content = copy.deepcopy(self.all_config)

        # Create a temporary file for the trace output
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as trace_file:
            trace_file_path = trace_file.name

        try:
            with (
                patch('builtins.open', mock_open(read_data=json.dumps(mock_replace_content)), create=True) as
                mock_open_func
            ):
                # Configure mock to return different handles for config file and trace file
                def open_side_effect(filename, mode='r'):
                    if filename == trace_file_path:
                        return mock_file_handle
                    else:
                        return mock.mock_open(read_data=json.dumps(mock_replace_content)).return_value
                mock_open_func.side_effect = open_side_effect

                # Mock GenericUpdater to avoid actual replace operation
                with patch('config.main.GenericUpdater') as mock_generic_updater:
                    mock_generic_updater.return_value.replace_all = MagicMock()

                    print("Multi ASIC: {}".format(multi_asic.is_multi_asic()))
                    # Invocation of the command with the CliRunner
                    result = self.runner.invoke(config.config.commands["replace"],
                                                [self.replace_file_path, "--path-trace", trace_file_path],
                                                catch_exceptions=False)

                    print("Exit Code: {}, output: {}".format(result.exit_code, result.output))
                    # Assertions and verifications
                    self.assertEqual(result.exit_code, 0, "Command should succeed")
                    self.assertIn("Config replaced successfully.", result.output)

                    # Verify the file handle was closed
                    mock_file_handle.close.assert_called_once()
        finally:
            # Clean up the temporary file
            import os
            if os.path.exists(trace_file_path):
                os.unlink(trace_file_path)

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        os.environ['UTILITIES_UNIT_TESTING'] = "0"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
        # change back to single asic config
        from .mock_tables import dbconnector
        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        dbconnector.load_database_config()


class TestConfigBanner(object):
    @classmethod
    def setup_class(cls):
        print('SETUP')
        import config.main
        importlib.reload(config.main)

    @patch('utilities_common.cli.run_command',
           mock.MagicMock(side_effect=mock_run_command_side_effect))
    def test_banner_state(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['banner'].commands['state'],
            ['enabled'], obj=obj)

        assert result.exit_code == 0

    @patch('utilities_common.cli.run_command',
           mock.MagicMock(side_effect=mock_run_command_side_effect))
    def test_banner_login(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['banner'].commands['login'],
            ['Login message'], obj=obj)

        assert result.exit_code == 0

    @patch('utilities_common.cli.run_command',
           mock.MagicMock(side_effect=mock_run_command_side_effect))
    def test_banner_logout(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['banner'].commands['logout'],
            ['Logout message'], obj=obj)

        assert result.exit_code == 0

    @patch('utilities_common.cli.run_command',
           mock.MagicMock(side_effect=mock_run_command_side_effect))
    def test_banner_motd(self):
        runner = CliRunner()
        obj = {'db': Db().cfgdb}

        result = runner.invoke(
            config.config.commands['banner'].commands['motd'],
            ['Motd message'], obj=obj)

        assert result.exit_code == 0

    @classmethod
    def teardown_class(cls):
        print('TEARDOWN')


class TestSwssReady(object):
    """Tests for the 'config reload' swss readiness gate on platforms without
    swss (e.g. BMC), plus regression guards for normal switches."""

    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        import config.main
        importlib.reload(config.main)

    @classmethod
    def teardown_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "0"

    def test_swss_ready_when_service_not_found(self):
        # BMC: swss not built in -> not-found -> ready, only LoadState queried.
        with mock.patch('config.main.clicommon.run_command',
                        mock.MagicMock(return_value=("not-found", 0))) as mock_run:
            assert config._per_namespace_swss_ready("swss.service") is True
            assert mock_run.call_count == 1

    def test_swss_ready_when_service_masked(self):
        # Masked service -> ready, same as not-found.
        with mock.patch('config.main.clicommon.run_command',
                        mock.MagicMock(return_value=("masked", 0))) as mock_run:
            assert config._per_namespace_swss_ready("swss.service") is True
            assert mock_run.call_count == 1

    def test_swss_not_ready_when_loaded_but_inactive(self):
        # Switch still booting: loaded but inactive -> not ready.
        side_effect = [("loaded", 0), ("inactive", 0)]
        with mock.patch('config.main.clicommon.run_command',
                        mock.MagicMock(side_effect=side_effect)):
            assert config._per_namespace_swss_ready("swss.service") is False

    def test_swss_not_ready_when_active_but_not_settled(self):
        # Active for < 120s -> not ready.
        side_effect = [("loaded", 0), ("active", 0), ("1000000000", 0)]  # up = 1000s
        with mock.patch('config.main.clicommon.run_command',
                        mock.MagicMock(side_effect=side_effect)), \
                mock.patch('config.main.time.monotonic',
                           mock.MagicMock(return_value=1050.0)):  # 50s < 120s
            assert config._per_namespace_swss_ready("swss.service") is False

    def test_swss_ready_when_active_and_settled(self):
        # Active for > 120s -> ready.
        side_effect = [("loaded", 0), ("active", 0), ("1000000000", 0)]  # up = 1000s
        with mock.patch('config.main.clicommon.run_command',
                        mock.MagicMock(side_effect=side_effect)), \
                mock.patch('config.main.time.monotonic',
                           mock.MagicMock(return_value=2000.0)):  # 1000s > 120s
            assert config._per_namespace_swss_ready("swss.service") is True

    def test_swss_ready_single_asic_not_found(self):
        # _swss_ready() end-to-end, single-ASIC, swss not-found.
        with mock.patch('config.main.multi_asic.get_num_asics',
                        mock.MagicMock(return_value=1)), \
                mock.patch('config.main.clicommon.run_command',
                           mock.MagicMock(return_value=("not-found", 0))):
            assert config._swss_ready() is True


class TestGetMonitServicesByPrefix(object):
    """Tests for _get_monit_services_by_prefix()."""

    @mock.patch('config.main.subprocess.check_output')
    def test_finds_container_memory_services(self, mock_check_output):
        mock_check_output.return_value = (
            "Monit 5.33.0 uptime: 1h 2m\n"
            " routeCheck                       OK                          Program\n"
            " container_checker                OK                          Program\n"
            " container_memory_snmp            OK                          Program\n"
            " container_memory_gnmi            OK                          Program\n"
            " container_memory_bmp             OK                          Program\n"
        )
        result = config._get_monit_services_by_prefix('container_memory_')
        assert result == ['container_memory_snmp', 'container_memory_gnmi', 'container_memory_bmp']

    @mock.patch('config.main.subprocess.check_output')
    def test_no_matching_services(self, mock_check_output):
        mock_check_output.return_value = (
            " routeCheck                       OK                          Program\n"
            " container_checker                OK                          Program\n"
        )
        result = config._get_monit_services_by_prefix('container_memory_')
        assert result == []

    @mock.patch('config.main.subprocess.check_output',
                side_effect=subprocess.CalledProcessError(1, 'monit'))
    def test_monit_not_running(self, mock_check_output):
        result = config._get_monit_services_by_prefix('container_memory_')
        assert result == []


class TestRestartServicesMonitOrdering(object):
    """Regression test for sonic-net/sonic-utilities#4774.

    `monit monitor <service>` is asynchronous. If `monit reload` runs before
    the monitor action for a container_memory_* service has completed, that
    service can be left "Not monitored" permanently. This test verifies that
    every container_memory_* service discovered by
    _get_monit_services_by_prefix() is both monitored and waited on (via
    _wait_for_monit_service_monitored()) strictly before `monit reload`.
    """

    @mock.patch('config.main.reset_mgmt_interface_if_usb_not_running')
    @mock.patch('config.main.get_device_name', return_value=None)
    @mock.patch('config.main._monit_service_exists', return_value=False)
    @mock.patch('config.main.subprocess.check_call')
    @mock.patch('config.main.wait_service_restart_finish')
    @mock.patch('config.main.get_service_finish_timestamp', return_value="0")
    @mock.patch('config.main._get_monit_services_by_prefix',
                return_value=['container_memory_snmp', 'container_memory_gnmi'])
    @mock.patch('config.main._wait_for_monit_service_monitored')
    @mock.patch('config.main.clicommon.run_command')
    def test_memory_services_monitored_and_waited_before_reload(
        self, run_cmd, wait_mock, get_svcs, _gst, _wsrf, _check_call,
        _monit_exists, _get_dev, _reset_usb,
    ):
        # Shared event recorder so ordering across the two independent mocks
        # (clicommon.run_command and _wait_for_monit_service_monitored) can
        # actually be compared on a single timeline.
        events = []

        def run_command_side_effect(cmd, *args, **kwargs):
            if cmd[:3] == ['sudo', 'monit', 'monitor']:
                events.append(('monitor', cmd[3]))
            elif cmd == ['sudo', 'monit', 'reload']:
                events.append(('reload', None))
            return ("", 0)

        def wait_side_effect(service, timeout=10):
            events.append(('wait', service))

        run_cmd.side_effect = run_command_side_effect
        wait_mock.side_effect = wait_side_effect

        config._restart_services()

        memory_services = {'container_memory_snmp', 'container_memory_gnmi'}
        monitored = [svc for kind, svc in events if kind == 'monitor']
        waited = [svc for kind, svc in events if kind == 'wait']

        # sudo monit monitor container_checker / container_memory_snmp / container_memory_gnmi
        assert 'container_checker' in monitored
        assert memory_services <= set(monitored)

        # _wait_for_monit_service_monitored() called for container_checker and
        # both container_memory_* services.
        assert 'container_checker' in waited
        assert memory_services <= set(waited)

        # All memory-service waits must occur strictly before monit reload.
        reload_idx = next(i for i, e in enumerate(events) if e[0] == 'reload')
        memory_wait_idxs = [
            i for i, (kind, svc) in enumerate(events)
            if kind == 'wait' and svc in memory_services
        ]
        assert memory_wait_idxs, "no wait recorded for container_memory_* services"
        assert all(i < reload_idx for i in memory_wait_idxs)
