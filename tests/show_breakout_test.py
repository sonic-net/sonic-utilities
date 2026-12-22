import json
import os
import sys
from unittest import mock
from click.testing import CliRunner
from unittest import TestCase
from swsscommon.swsscommon import ConfigDBConnector

test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
sys.path.insert(0, test_path)
sys.path.insert(0, modules_path)

from .mock_tables import dbconnector

import show.main as show

# Expected output for 'show breakout current-mode'
current_mode_all_output = ''+ \
"""+-------------+-------------------------+
| Interface   | Current Breakout Mode   |
+=============+=========================+
| Ethernet0   | 4x25G[10G]              |
+-------------+-------------------------+
| Ethernet4   | 2x50G                   |
+-------------+-------------------------+
| Ethernet8   | 1x100G[40G]             |
+-------------+-------------------------+
"""

# Expected output for 'show breakout current-mode Ethernet0'
current_mode_intf_output = ''+ \
"""+-------------+-------------------------+
| Interface   | Current Breakout Mode   |
+=============+=========================+
| Ethernet0   | 4x25G[10G]              |
+-------------+-------------------------+
"""

# Negetive Test
# Expected output for 'show breakout current-mode Ethernet60'
current_mode_intf_output_Ethernet60 = ''+ \
"""+-------------+-------------------------+
| Interface   | Current Breakout Mode   |
+=============+=========================+
| Ethernet60  | Not Available           |
+-------------+-------------------------+
"""

class TestBreakout(TestCase):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ["UTILITIES_UNIT_TESTING"] = "1"

    def setUp(self):
        self.runner = CliRunner()
        self.config_db = ConfigDBConnector()
        self.config_db.connect()
        self.obj = {'db': self.config_db}

    # Test 'show interfaces  breakout current-mode'
    def test_all_intf_current_mode(self):
        result = self.runner.invoke(show.cli.commands["interfaces"].commands["breakout"].commands["current-mode"], [], obj=self.obj)
        print(sys.stderr, result.output)
        assert result.output == current_mode_all_output

    # Test 'show interfaces  breakout current-mode Ethernet0'
    def test_single_intf_current_mode(self):
        result = self.runner.invoke(show.cli.commands["interfaces"].commands["breakout"].commands["current-mode"], ["Ethernet0"], obj=self.obj)
        print(sys.stderr, result.output)
        assert result.output == current_mode_intf_output

    # Negetive Test 'show interfaces  breakout current-mode Ethernet60'
    def test_single_intf_current_mode(self):
        result = self.runner.invoke(show.cli.commands["interfaces"].commands["breakout"].commands["current-mode"], ["Ethernet60"], obj=self.obj)
        print(sys.stderr, result.output)
        assert result.output == current_mode_intf_output_Ethernet60

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


# platform.json and hwsku.json for 'show interfaces breakout'
BREAKOUT_PLATFORM_JSON = {
    "interfaces": {
        "Ethernet0": {
            "index": "1,1,1,1",
            "lanes": "65,66,67,68",
            "breakout_modes": {
                "1x100G[40G]": ["Eth1"],
                "2x50G": ["Eth1/1", "Eth1/3"],
                "4x25G[10G]": ["Eth1/1", "Eth1/2", "Eth1/3", "Eth1/4"]
            }
        }
    }
}

BREAKOUT_HWSKU_JSON = {
    "interfaces": {
        "Ethernet0": {
            "default_brkout_mode": "1x100G[40G]"
        }
    }
}

NO_PLATFORM_JSON_MSG = "Breakout mode information is not available without platform.json and hwsku.json files"


class TestBreakoutPortConfigFile(object):
    """'show interfaces breakout' with each kind of port config file the platform can have"""

    @classmethod
    def setup_class(cls):
        os.environ["UTILITIES_UNIT_TESTING"] = "1"

    def run_breakout(self, hwsku_dir, port_config_file):
        config_db = ConfigDBConnector()
        config_db.connect()
        with mock.patch("sonic_py_common.device_info.get_path_to_hwsku_dir", return_value=str(hwsku_dir)), \
             mock.patch("sonic_py_common.device_info.get_path_to_port_config_file", return_value=port_config_file):
            return CliRunner().invoke(show.cli.commands["interfaces"].commands["breakout"], [],
                                      obj={'db': config_db})

    def test_breakout_platform_json(self, tmp_path):
        platform_file = tmp_path / "platform.json"
        platform_file.write_text(json.dumps(BREAKOUT_PLATFORM_JSON))
        hwsku_dir = tmp_path / "hwsku"
        hwsku_dir.mkdir()
        (hwsku_dir / "hwsku.json").write_text(json.dumps(BREAKOUT_HWSKU_JSON))

        result = self.run_breakout(hwsku_dir, str(platform_file))
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        output = json.loads(result.output)
        assert output["Ethernet0"]["default_brkout_mode"] == "1x100G[40G]"
        assert output["Ethernet0"]["Current Breakout Mode"] == "4x25G[10G]"
        assert output["Ethernet0"]["child ports"] == "Ethernet0"
        assert output["Ethernet0"]["child port speeds"] == "40G"

    def test_breakout_port_config_ini(self, tmp_path):
        # Platform without platform.json: device_info falls back to port_config.ini
        hwsku_dir = tmp_path / "hwsku"
        hwsku_dir.mkdir()
        port_config_ini = hwsku_dir / "port_config.ini"
        port_config_ini.write_text("# name lanes alias index\nEthernet0 65,66,67,68 etp1 1\n")

        result = self.run_breakout(hwsku_dir, str(port_config_ini))
        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert NO_PLATFORM_JSON_MSG in result.output
        assert "Invalid JSON file format" not in result.output

    def test_breakout_no_port_config_file(self, tmp_path):
        # No port config file found: device_info returns None. This happens on the host of
        # multi-ASIC platforms (port_config.ini is under <hwsku>/<asic>/) and when the host
        # has /usr/share/sonic/platform without the <hwsku> directory.
        result = self.run_breakout(tmp_path / "missing-hwsku", None)
        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert NO_PLATFORM_JSON_MSG in result.output
        assert "TypeError" not in result.output
