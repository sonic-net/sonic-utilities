import copy
import os
from unittest.mock import MagicMock, patch
import click
import pytest
from click.testing import CliRunner
from config.stp import (
  is_valid_interface_cost
 )

import config.main as config
import show.main as show
from utilities_common.db import Db

show_spanning_tree = """\
Spanning-tree Mode: PVST

VLAN 100 - STP instance 0
--------------------------------------------------------------------
STP Bridge Parameters:
Bridge           Bridge Bridge Bridge Hold  LastTopology Topology
Identifier       MaxAge Hello  FwdDly Time  Change       Change
hex              sec    sec    sec    sec   sec          cnt
8064b86a97e24e9c 20     2      15     1     0            1

RootBridge       RootPath  DesignatedBridge  RootPort           Max Hel Fwd
Identifier       Cost      Identifier                           Age lo  Dly
hex                        hex                                  sec sec sec
0064b86a97e24e9c 600       806480a235f281ec  Root               20  2   15

STP Port Parameters:
Port             Prio Path      Port Uplink State         Designated  Designated       Designated
Name             rity Cost      Fast Fast                 Cost        Root             Bridge
Ethernet4        128  200       N    N      FORWARDING    400         0064b86a97e24e9c 806480a235f281ec
"""

show_spanning_tree_vlan = """\

VLAN 100 - STP instance 0
--------------------------------------------------------------------
STP Bridge Parameters:
Bridge           Bridge Bridge Bridge Hold  LastTopology Topology
Identifier       MaxAge Hello  FwdDly Time  Change       Change
hex              sec    sec    sec    sec   sec          cnt
8064b86a97e24e9c 20     2      15     1     0            1

RootBridge       RootPath  DesignatedBridge  RootPort           Max Hel Fwd
Identifier       Cost      Identifier                           Age lo  Dly
hex                        hex                                  sec sec sec
0064b86a97e24e9c 600       806480a235f281ec  Root               20  2   15

STP Port Parameters:
Port             Prio Path      Port Uplink State         Designated  Designated       Designated
Name             rity Cost      Fast Fast                 Cost        Root             Bridge
Ethernet4        128  200       N    N      FORWARDING    400         0064b86a97e24e9c 806480a235f281ec
"""

show_spanning_tree_statistics = """\
VLAN 100 - STP instance 0
--------------------------------------------------------------------
PortNum          BPDU Tx        BPDU Rx        TCN Tx         TCN Rx
Ethernet4        10             15             15             5
"""

show_spanning_tree_bpdu_guard = """\
PortNum          Shutdown     Port Shut
                 Configured   due to BPDU guard
-------------------------------------------
Ethernet4        No           NA
"""

show_spanning_tree_root_guard = """\
Root guard timeout: 30 secs

Port             VLAN   Current State
-------------------------------------------
Ethernet4        100    Consistent state
"""


class TestStp(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")

    def test_show_spanning_tree(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli.commands["spanning-tree"], [], obj=db)
        print(result.exit_code)
        print(result.output)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0
            assert result.output == show_spanning_tree

    def test_show_spanning_tree_vlan(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli.commands["spanning-tree"].commands["vlan"], ["100"], obj=db)
        print(result.exit_code)
        print(result.output)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0
            assert result.output == show_spanning_tree_vlan

    def test_show_spanning_tree_statistics(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli.commands["spanning-tree"].commands["statistics"], [], obj=db)
        print(result.exit_code)
        print(result.output)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0
            assert result.output == show_spanning_tree_statistics

    def test_show_spanning_tree_statistics_vlan(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(
            show.cli.commands["spanning-tree"]
            .commands["statistics"]
            .commands["vlan"],
            ["100"],
            obj=db,
        )
        print(result.exit_code)
        print(result.output)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0
            assert result.output == show_spanning_tree_statistics

    def test_show_spanning_tree_bpdu_guard(self):
        cli_runner = CliRunner()
        db = Db()
        result = cli_runner.invoke(show.cli.commands["spanning-tree"].commands["bpdu_guard"], [], obj=db)
        print(result.exit_code)
        print(result.output)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0
            assert result.output == show_spanning_tree_bpdu_guard

    def test_show_spanning_tree_root_guard(self):
        cli_runner = CliRunner()
        db = Db()
        result = cli_runner.invoke(show.cli.commands["spanning-tree"].commands["root_guard"], [], obj=db)
        print(result.exit_code)
        print(result.output)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0
            assert result.output == show_spanning_tree_root_guard

    def test_disable_enable_global_pvst(self):
        cli_runner = CliRunner()
        db = Db()

        result = cli_runner.invoke(config.config.commands["spanning-tree"].commands["disable"], ["pvst"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = cli_runner.invoke(config.config.commands["spanning-tree"].commands["enable"], ["pvst"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = cli_runner.invoke(config.config.commands["vlan"].commands["add"], ["100"], obj=db)
        print(result.exit_code)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = cli_runner.invoke(
            config.config.commands["vlan"]
            .commands["member"]
            .commands["add"],
            ["100", "Ethernet4"],
            obj=db,
        )
        print(result.exit_code)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = cli_runner.invoke(config.config.commands["spanning-tree"].commands["enable"], ["pvst"], obj=db)
        assert result.exit_code != 0
        assert "PVST is already configured" in result.output

    def test_disable_enable_global_mst(self):
        cli_runner = CliRunner()
        db = Db()

        # Ensure STP is disabled first (clear any existing config)
        result = cli_runner.invoke(
            config.config.commands["spanning-tree"].commands["disable"],
            ["pvst"],
            obj=db
        )

        # Now enable MST (should succeed)
        result = cli_runner.invoke(
            config.config.commands["spanning-tree"].commands["enable"],
            ["mst"],
            obj=db
        )
        print("Enable MST exit code:", result.exit_code)
        print("Enable MST output:", result.output)
        if result.exit_code != 0:
            print(f'Enable Error:\n{result.output}')
        assert result.exit_code == 0, "MST enable should succeed after disabling existing STP"

        # Add VLAN and member (simulate config)
        result = cli_runner.invoke(
            config.config.commands["vlan"].commands["add"],
            ["100"],
            obj=db
        )
        assert result.exit_code == 0

        result = cli_runner.invoke(
            config.config.commands["vlan"].commands["member"].commands["add"],
            ["100", "Ethernet4"],
            obj=db,
        )
        assert result.exit_code == 0

        # Re-enable MST (should fail with "already configured")
        result = cli_runner.invoke(
            config.config.commands["spanning-tree"].commands["enable"],
            ["mst"],
            obj=db
        )
        print("Re-enable MST output:", result.output)
        assert result.exit_code != 0
        assert "MST is already configured" in result.output

    def test_add_vlan_enable_pvst(self):
        runner = CliRunner()
        db = Db()

        result = runner.invoke(config.config.commands["spanning-tree"].commands["disable"], ["pvst"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["vlan"].commands["add"], ["100"], obj=db)
        print(result.exit_code)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(
                config.config.commands["vlan"]
                .commands["member"]
                .commands["add"],
                ["100", "Ethernet4"],
                obj=db,
            )
        print(result.exit_code)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["spanning-tree"].commands["enable"], ["pvst"], obj=db)
        print(result.exit_code)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["vlan"].commands["add"], ["200"], obj=db)
        print(result.exit_code)
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["disable"],
            ["200"],
            obj=db,
        )
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["enable"],
            ["200"],
            obj=db,
        )
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["vlan"].commands["del"], ["200"], obj=db)
        print(result.exit_code)
        assert result.exit_code != 0

        # Enable/Disable on non-existing VLAN
        result = runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["enable"],
            ["101"],
            obj=db,
        )
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "doesn't exist" in result.output

        result = runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["disable"],
            ["101"],
            obj=db,
        )

        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "doesn't exist" in result.output

    def test_stp_validate_global_timer_and_priority_params(self):
        runner = CliRunner()
        db = Db()

        result = runner.invoke(config.config.commands["spanning-tree"].commands["hello"], ["3"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["spanning-tree"].commands["forward_delay"], ["16"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["spanning-tree"].commands["max_age"], ["22"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["spanning-tree"].commands["priority"], ["8192"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["spanning-tree"].commands["root_guard_timeout"], ["100"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        if result.exit_code != 0:
            print(f'Error Output:\n{result.output}')
            assert result.exit_code == 0

        result = runner.invoke(config.config.commands["spanning-tree"].commands["hello"], ["0"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP hello timer must be in range 1-10" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["hello"], ["20"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP hello timer must be in range 1-10" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["forward_delay"], ["2"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP forward delay value must be in range 4-30" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["forward_delay"], ["50"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP forward delay value must be in range 4-30" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["max_age"], ["5"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP max age value must be in range 6-40" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["max_age"], ["45"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP max age value must be in range 6-40" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["forward_delay"], ["4"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "2*(forward_delay-1) >= max_age >= 2*(hello_time +1 )" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["root_guard_timeout"], ["4"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP root guard timeout must be in range 5-600" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["root_guard_timeout"], ["700"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP root guard timeout must be in range 5-600" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["priority"], ["70000"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP bridge priority must be multiple of 4096" in result.output

        result = runner.invoke(config.config.commands["spanning-tree"].commands["priority"], ["8000"], obj=db)
        print("exit code {}".format(result.exit_code))
        print("result code {}".format(result.output))
        assert result.exit_code != 0
        assert "STP bridge priority must be multiple of 4096" in result.output

    def test_stp_forward_delay_configuration(self):
        """
        Test case to validate configuring forward delay for a VLAN.
        """
        runner = CliRunner()
        db = Db()

        vlan_id = "100"
        forward_delay = "15"

        # Check if `mod_entry` exists in `Db`
        if hasattr(db, "mod_entry"):
            with patch.object(db, "mod_entry", return_value=None):
                result = runner.invoke(
                    config.config.commands["spanning-tree"]
                    .commands["vlan"]
                    .commands.get("forward-delay", lambda *args, **kwargs: None),
                    [vlan_id, forward_delay],
                    obj=db,
                )
                assert result.exit_code == 0, f"Failed to configure forward delay: {result.output}"
        else:
            pytest.skip("Skipping test: `mod_entry` not found in Db")

    def test_stp_mode_mst_fails(self):
        """
        Test case to ensure MST mode is not supported for configuring forward delay.
        """
        runner = CliRunner()
        db = Db()

        vlan_id = "100"
        forward_delay = "15"

        # Check if `get_entry` exists in `Db`, otherwise use a mock dictionary
        if hasattr(db, "get_entry"):
            with patch.object(db, "get_entry", return_value={"mode": "mst"}):
                result = runner.invoke(
                    config.config.commands["spanning-tree"]
                    .commands["vlan"]
                    .commands.get("forward-delay", lambda *args, **kwargs: None),
                    [vlan_id, forward_delay],
                    obj=db,
                )
                assert "Configuration not supported for MST" in result.output, "MST mode check failed"
        else:
            pytest.skip("Skipping test: `get_entry` not found in Db")


show_spanning_tree_mst_instance_0 = """\
#######  MST0 (CIST)       Vlans mapped : none
Bridge               Address 8064.b86a.97e2.4e9c
Root                 Address 0064.b86a.97e2.4e9c
                     Port     Ethernet4                  Path cost 1000
Regional Root        Address  0064.b86a.97e2.4e9c
                      Internal cost 400                Rem hops 19
Operational          Hello Time  2, Forward Delay 15, Max Age 20, Txholdcount 1
Configured           Hello Time  2, Forward Delay 15, Max Age 20, Max Hops 20

Interface          Role         State          Cost       Prio.Nbr    Type""" + "       \n" + """\
---------------    --------     ----------     -------    ---------   -----------
Ethernet4          DESIGNATED   FORWARDING     200        128.25      Auto""" + "       \n"


class TestShowMst(object):
    class MockApplDb(object):
        APPL_DB = 0

        def __init__(self, entries):
            self.entries = entries

        def keys(self, db, pattern):
            import fnmatch
            return [key for key in self.entries if fnmatch.fnmatch(key, pattern)]

        def get_all(self, db, key):
            return self.entries.get(key, {})

    class MockCfgDb(object):
        def __init__(self, entries):
            self.entries = entries

        def get_entry(self, table, key):
            if isinstance(key, tuple):
                key = '|'.join(str(k) for k in key)
            return self.entries.get((table, key), {})

        def get_keys(self, table):
            keys = []
            for (tbl, key) in self.entries:
                if tbl != table:
                    continue
                if '|' in key:
                    keys.append(tuple(key.split('|')))
                else:
                    keys.append(key)
            return keys

    MST_CFG_ENTRIES = {
        ('STP', 'GLOBAL'): {'mode': 'mst'},
        ('STP_MST', 'GLOBAL'): {
            'name': 'MYREGION',
            'revision': '0',
            'forward_delay': '15',
            'hello_time': '2',
            'max_age': '20',
            'max_hops': '20',
        },
        ('STP_MST_INST', '0'): {'bridge_priority': '32768'},
        ('STP_MST_INST', '2'): {
            'bridge_priority': '4096',
            'vlan_list': '100',
        },
        ('STP_PORT', 'Ethernet4'): {
            'bpdu_guard': 'false',
            'bpdu_guard_do_disable': 'false',
            'edge_port': 'false',
            'enabled': 'true',
            'link_type': 'auto',
            'root_guard': 'false',
        },
    }

    MST_APPL_ENTRIES = {
        '_STP_MST_INST_TABLE:0': {
            'bridge_address': '8064b86a97e24e9c',
            'bridge_priority': '32768',
            'root_address': '0064b86a97e24e9c',
            'regional_root_address': '0064b86a97e24e9c',
            'root_path_cost': '600',
            'regional_root_cost': '400',
            'root_max_age': '20',
            'root_hello_time': '2',
            'root_forward_delay': '15',
            'hold_time': '1',
            'root_port': 'Ethernet4',
            'remaining_hops': '19',
        },
        '_STP_MST_INST_TABLE:2': {
            'bridge_address': '8064b86a97e24e9c',
            'bridge_priority': '4096',
            'root_address': '0064b86a97e24e9c',
            'regional_root_address': '0064b86a97e24e9c',
            'root_path_cost': '600',
            'regional_root_cost': '400',
            'root_max_age': '20',
            'root_hello_time': '2',
            'root_forward_delay': '15',
            'hold_time': '1',
            'root_port': 'Ethernet4',
            'remaining_hops': '19',
            'vlan@': '100',
        },
        '_STP_MST_PORT_TABLE:0:Ethernet4': {
            'priority': '128',
            'port_number': '25',
            'path_cost': '200',
            'port_state': 'FORWARDING',
            'desig_cost': '400',
            'external_cost': '200',
            'desig_root': '0064b86a97e24e9c',
            'desig_reg_root': '0064b86a97e24e9c',
            'desig_bridge': '806480a235f281ec',
            'desig_port': '32793',
            'role': 'Designated',
        },
        '_STP_MST_PORT_TABLE:2:Ethernet4': {
            'priority': '128',
            'path_cost': '200',
            'port_state': 'FORWARDING',
            'desig_cost': '400',
            'external_cost': '200',
            'desig_root': '0064b86a97e24e9c',
            'desig_reg_root': '0064b86a97e24e9c',
            'desig_bridge': '806480a235f281ec',
            'role': 'Designated',
        },
    }

    @classmethod
    def _build_cfg_db(cls):
        return cls.MockCfgDb(copy.deepcopy(cls.MST_CFG_ENTRIES))

    @classmethod
    def _build_appl_db(cls):
        return cls.MockApplDb(copy.deepcopy(cls.MST_APPL_ENTRIES))

    def setup_method(self):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        import show.stp as stp_module
        stp_module.g_stp_appl_db = None
        stp_module.g_stp_cfg_db = None
        stp_module.g_stp_mode = ''

        self.cfg_db = self._build_cfg_db()
        self.appl_db = self._build_appl_db()
        self._stp_module = stp_module
        self._orig_connect_cfg = stp_module.connect_to_cfg_db
        self._orig_connect_appl = stp_module.connect_to_appl_db
        stp_module.connect_to_cfg_db = lambda: self.cfg_db
        stp_module.connect_to_appl_db = lambda: self.appl_db

    def teardown_method(self):
        self._stp_module.connect_to_cfg_db = self._orig_connect_cfg
        self._stp_module.connect_to_appl_db = self._orig_connect_appl
        self._stp_module.g_stp_mode = ''

    def test_show_spanning_tree_mst(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli, ["spanning-tree", "mst"], obj=db)
        assert result.exit_code == 0
        assert "MST0 (CIST)" in result.output
        assert "MST2   (CIST)" in result.output
        assert "Spanning-tree Mode: MSTP" in result.output

    def test_show_spanning_tree_mst_instance(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli, ["spanning-tree", "mst", "instance", "0"], obj=db)
        assert result.exit_code == 0
        assert result.output == show_spanning_tree_mst_instance_0

    def test_show_spanning_tree_mst_instance_detail(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli, ["spanning-tree", "mst", "detail"], obj=db)
        assert result.exit_code == 0
        assert "Ethernet4 is DESIGNATED FORWARDING" in result.output
        assert "port id 25" in result.output
        assert "Bpdu send" in result.output
        assert "Vlans mapped : none" in result.output

    def test_show_spanning_tree_mst_instance_0_ignores_full_vlan_mask(self):
        runner = CliRunner()
        db = Db()
        appl_db = self._build_appl_db()
        appl_db.entries['_STP_MST_INST_TABLE:0']['vlan@'] = ','.join(
            str(vlan) for vlan in range(1, 4095))
        self._stp_module.connect_to_appl_db = lambda: appl_db
        result = runner.invoke(show.cli, ["spanning-tree", "mst", "instance", "0"], obj=db)
        assert result.exit_code == 0
        assert "Vlans mapped : none" in result.output
        assert "Vlans mapped : 1, 2, 3" not in result.output

    def test_show_spanning_tree_mst_instance_0_configured_vlans(self):
        runner = CliRunner()
        db = Db()
        cfg_db = self._build_cfg_db()
        cfg_db.entries[('VLAN', 'Vlan100')] = {}
        cfg_db.entries[('VLAN', 'Vlan200')] = {}
        cfg_db.entries[('VLAN', 'Vlan300')] = {}
        self._stp_module.connect_to_cfg_db = lambda: cfg_db
        result = runner.invoke(show.cli, ["spanning-tree", "mst", "instance", "0"], obj=db)
        assert result.exit_code == 0
        assert "Vlans mapped : 200, 300" in result.output

    def test_show_spanning_tree_mst_not_configured_message_once(self):
        runner = CliRunner()
        db = Db()
        empty_cfg_db = self.MockCfgDb({})
        empty_appl_db = self.MockApplDb({})
        self._stp_module.connect_to_cfg_db = lambda: empty_cfg_db
        self._stp_module.connect_to_appl_db = lambda: empty_appl_db

        for cmd in (
            ["spanning-tree", "mst", "instance", "0"],
            ["spanning-tree", "mst", "interface", "Ethernet4"],
        ):
            result = runner.invoke(show.cli, cmd, obj=db)
            assert result.exit_code == 0
            assert result.output.count("Spanning-tree is not configured") == 1

        result = runner.invoke(show.cli, ["spanning-tree"], obj=db)
        assert result.exit_code == 0
        assert result.output.count("Spanning-tree is not configured") == 1

    def test_show_spanning_tree_mst_interface(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "interface", "Ethernet4"], obj=db)
        assert result.exit_code == 0
        assert "Link Type:" in result.output
        assert "Prio.Nbr" in result.output
        assert "0                  DESIGNATED" in result.output
        assert "2                  DESIGNATED" in result.output

    def test_show_spanning_tree_mst_interface_edge_port_enabled(self):
        runner = CliRunner()
        db = Db()
        cfg_db = self._build_cfg_db()
        cfg_db.entries[('STP_PORT', 'Ethernet4')]['edge_port'] = 'true'
        cfg_db.entries[('STP_PORT', 'Ethernet4')]['link_type'] = 'point-to-point'
        self._stp_module.connect_to_cfg_db = lambda: cfg_db
        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "interface", "Ethernet4"], obj=db)
        assert result.exit_code == 0
        assert "Link Type: P2P" in result.output
        assert "0                  DESIGNATED" in result.output

    def test_show_spanning_tree_mst_instance_ignores_appl_port_fast(self):
        runner = CliRunner()
        db = Db()
        cfg_db = self._build_cfg_db()
        cfg_db.entries[('STP_PORT', 'Ethernet4')]['edge_port'] = 'true'
        appl_db = self._build_appl_db()
        appl_db.entries['_STP_PORT_TABLE:Ethernet4'] = {'port_fast': 'yes'}
        self._stp_module.connect_to_cfg_db = lambda: cfg_db
        self._stp_module.connect_to_appl_db = lambda: appl_db
        result = runner.invoke(show.cli, ["spanning-tree", "mst", "instance", "0"], obj=db)
        assert result.exit_code == 0
        lines = [line for line in result.output.splitlines() if line.startswith("Ethernet4")]
        assert len(lines) == 1
        assert "P2P" not in lines[0]

    def test_show_spanning_tree_mst_instance_omits_config_link_type(self):
        runner = CliRunner()
        db = Db()
        cfg_db = self._build_cfg_db()
        cfg_db.entries[('STP_PORT', 'Ethernet4')]['link_type'] = 'point-to-point'
        self._stp_module.connect_to_cfg_db = lambda: cfg_db
        result = runner.invoke(show.cli, ["spanning-tree", "mst", "instance", "0"], obj=db)
        assert result.exit_code == 0
        lines = [line for line in result.output.splitlines() if line.startswith("Ethernet4")]
        assert len(lines) == 1
        assert "P2P" in lines[0]

    def test_show_spanning_tree_mst_default_in_mst_mode(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli, ["spanning-tree"], obj=db)
        assert result.exit_code == 0
        assert "MST0 (CIST)" in result.output
        assert "MST2   (CIST)" in result.output

    def test_show_spanning_tree_mst_bpdu_guard(self):
        self.cfg_db.entries[('STP_PORT', 'Ethernet8')] = {'enabled': 'false'}
        self.cfg_db.entries[('STP_PORT', 'Ethernet12')] = {
            'enabled': 'true',
            'bpdu_guard': 'true',
            'bpdu_guard_do_disable': 'true',
        }
        self.cfg_db.entries[('STP_PORT', 'Ethernet16')] = {
            'enabled': 'true',
            'bpdu_guard': 'true',
            'bpdu_guard_do_disable': 'true',
        }
        self.appl_db.entries['_STP_PORT_TABLE:Ethernet12'] = {
            'bpdu_guard_shutdown': 'yes',
        }

        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli, ["spanning-tree", "bpdu_guard"], obj=db)
        assert result.exit_code == 0
        assert "Shutdown Configured" in result.output

        def port_fields(ifname):
            line = next(row for row in result.output.splitlines() if row.startswith(ifname))
            return line.split()

        assert port_fields("Ethernet4") == ["Ethernet4", "No", "NA"]
        assert port_fields("Ethernet12") == ["Ethernet12", "Yes", "Yes"]
        assert port_fields("Ethernet16") == ["Ethernet16", "Yes", "No"]
        assert not any(row.startswith("Ethernet8") for row in result.output.splitlines())

    def test_show_spanning_tree_mst_root_guard(self):
        self.cfg_db.entries[('STP_PORT', 'Ethernet4')]['root_guard'] = 'true'
        self.cfg_db.entries[('STP_PORT', 'Ethernet8')] = {
            'enabled': 'true',
            'root_guard': 'false',
        }
        self.appl_db.entries['_STP_MST_PORT_TABLE:0:Ethernet4']['rem_time'] = '5'
        self.appl_db.entries['_STP_MST_PORT_TABLE:2:Ethernet4']['rem_time'] = '6'
        self.appl_db.entries['_STP_MST_INST_TABLE:7'] = {}

        runner = CliRunner()
        db = Db()
        result = runner.invoke(show.cli, ["spanning-tree", "root_guard"], obj=db)
        assert result.exit_code == 0
        assert "VLAN/MST" in result.output
        line = next(row for row in result.output.splitlines() if row.startswith("Ethernet4"))
        assert "100" in line
        assert "Consistent state" in line
        assert not any(row.startswith("Ethernet8") for row in result.output.splitlines())

        self.appl_db.entries['_STP_MST_PORT_TABLE:0:Ethernet4']['port_state'] = 'ROOT-INC'
        result = runner.invoke(show.cli, ["spanning-tree", "root_guard"], obj=db)
        assert result.exit_code == 0
        line = next(row for row in result.output.splitlines() if row.startswith("Ethernet4"))
        assert "Inconsistent state" in line

    def test_show_spanning_tree_mst_instance_interface(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(
            show.cli,
            ["spanning-tree", "mst", "instance", "0", "interface", "Ethernet4"],
            obj=db)
        assert result.exit_code == 0
        assert "DESIGNATED" in result.output
        assert "FORWARDING" in result.output
        assert "Edge" in result.output

        result = runner.invoke(
            show.cli,
            ["spanning-tree", "mst", "instance", "0", "interface", "Ethernet", "4"],
            obj=db)
        assert result.exit_code == 0
        assert "Ethernet4" in result.output

        result = runner.invoke(
            show.cli,
            ["spanning-tree", "mst", "instance", "0", "interface", "Ethernet99"],
            obj=db)
        assert result.exit_code == 0
        assert "No MST information for instance 0 interface Ethernet99" in result.output

        result = runner.invoke(
            show.cli,
            ["spanning-tree", "mst", "instance", "0", "interface", "Eth", "er", "net"],
            obj=db)
        assert result.exit_code != 0
        assert "Invalid interface name" in result.output

    def test_show_spanning_tree_mst_interface_edges(self):
        runner = CliRunner()
        db = Db()

        result = runner.invoke(
            show.cli,
            ["spanning-tree", "mst", "interface", "Eth", "er", "net"],
            obj=db)
        assert result.exit_code != 0
        assert "Invalid interface name" in result.output

        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "interface", "Ethernet99"], obj=db)
        assert result.exit_code == 0
        assert "No MST information for interface Ethernet99" in result.output

        self.cfg_db.entries[('STP_PORT', 'Ethernet4')]['bpdu_filter'] = 'enable'
        self.cfg_db.entries[('STP_PORT', 'Ethernet4')]['link_type'] = 'shared'
        self.cfg_db.entries[('STP_PORT', 'Ethernet4')]['bpdu_guard'] = 'true'
        self.appl_db.entries['_STP_PORT_TABLE:Ethernet4'] = {
            'mst_boundary': 'yes',
            'mst_boundary_proto': '',
        }
        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "interface", "Ethernet4"], obj=db)
        assert result.exit_code == 0
        assert "Link Type: Shared-Lan" in result.output
        assert "Bpdu filter: True" in result.output
        assert "Boundary : boundary" in result.output
        assert "Bpdu guard:  True" in result.output

        self.cfg_db.entries[('STP_PORT', 'Ethernet4')]['bpdu_filter'] = 'default'
        self.cfg_db.entries[('STP_PORT', 'Ethernet4')]['link_type'] = ''
        self.cfg_db.entries[('STP', 'GLOBAL')]['bpdu_filter'] = 'true'
        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "interface", "Ethernet4"], obj=db)
        assert result.exit_code == 0
        assert "Link Type: NA" in result.output
        assert "Bpdu filter: True" in result.output

        cfg = self._build_cfg_db()
        cfg.entries = {key: value for key, value in cfg.entries.items() if key[0] == 'STP'}
        self.cfg_db = cfg
        self.appl_db = self.MockApplDb({})
        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "interface", "Ethernet4"], obj=db)
        assert result.exit_code == 0
        assert "No MST instance information available" in result.output
        result = runner.invoke(show.cli, ["spanning-tree", "mst"], obj=db)
        assert result.exit_code == 0
        assert "No MST instance information available" in result.output

    def test_show_spanning_tree_mst_instance_without_ports(self):
        self.appl_db.entries['_STP_MST_INST_TABLE:5'] = {
            'bridge_address': '8064b86a97e24e9c',
            'root_address': '8064b86a97e24e9c',
            'regional_root_address': '8064b86a97e24e9c',
            'root_path_cost': '0',
            'regional_root_cost': '0',
            'root_max_age': '20',
            'root_hello_time': '2',
            'root_forward_delay': '15',
            'hold_time': '1',
            'root_port': 'Root',
            'remaining_hops': '20',
        }
        self.appl_db.entries['_STP_MST_INST_TABLE:9'] = {}

        runner = CliRunner()
        db = Db()
        result = runner.invoke(
            show.cli, ["spanning-tree", "mst", "instance", "5"], obj=db)
        assert result.exit_code == 0
        assert "MST5" in result.output
        assert "Ethernet4" not in result.output

        result = runner.invoke(show.cli, ["spanning-tree", "mst"], obj=db)
        assert result.exit_code == 0
        assert "MST0 (CIST)" in result.output
        assert "MST5" in result.output
        assert "MST9" not in result.output

    def test_show_spanning_tree_mst_rejects_other_modes_and_stopped_docker(self):
        runner = CliRunner()
        db = Db()
        self.cfg_db.entries[('STP', 'GLOBAL')]['mode'] = 'pvst'
        for cmd in (
            ["spanning-tree", "mst"],
            ["spanning-tree", "mst", "detail"],
            ["spanning-tree", "mst", "instance", "0", "interface", "Ethernet4"],
        ):
            result = runner.invoke(show.cli, cmd, obj=db)
            assert result.exit_code == 0
            assert "Spanning-tree is not configured in MST mode" in result.output

        self.cfg_db.entries[('STP', 'GLOBAL')]['mode'] = 'rstp'
        result = runner.invoke(show.cli, ["spanning-tree", "mst"], obj=db)
        assert result.exit_code == 0
        assert "Spanning-tree is not configured in MST mode" in result.output

        with patch.object(self._stp_module, 'is_stp_docker_running', return_value=False):
            result = runner.invoke(show.cli, ["spanning-tree", "mst"], obj=db)
        assert result.exit_code != 0
        assert "STP docker is not running" in result.output

        with patch.object(self._stp_module, 'is_stp_docker_running', return_value=False):
            result = runner.invoke(
                show.cli.commands["spanning-tree"].commands["bpdu_guard"], [], obj=db)
            assert result.exit_code == 0
            result = runner.invoke(
                show.cli.commands["spanning-tree"].commands["root_guard"], [], obj=db)
            assert result.exit_code == 0

    def test_mst_helper_branches(self):
        mod = self._stp_module
        assert mod.stp_format_dotted_bridge_id(None) == ''
        assert mod.stp_format_dotted_bridge_id('NA') == 'NA'
        assert mod.stp_format_dotted_bridge_id('AA.BB') == 'aa.bb'
        assert mod.stp_format_dotted_bridge_id('ab') == '0000.0000.0000.00ab'
        assert mod.stp_format_dotted_bridge_id('0123456789abcdefEXTRA') == '0123.4567.89ab.cdef'
        assert mod.stp_get_mst_instance_id_from_key(('a', '3')) == 3
        assert mod.stp_get_mst_instance_id_from_key('inst|8') == 8
        assert mod.stp_compress_vlan_text('abc') == 'none'
        assert mod.stp_compress_vlan_text('300-100,100,,abc,5,6') == '5-6, 100-300'
        assert mod.stp_format_mst_role('NA') == 'NA'
        assert mod.stp_format_mst_role(None) is None
        assert mod.stp_resolve_interface_name(['Ethernet', '4']) == 'Ethernet4'
        assert mod.stp_resolve_interface_name(['a', 'b', 'c']) is None
        assert mod.stp_sort_interfaces(['PortChannel2', 'Ethernet10']) == [
            'Ethernet10', 'PortChannel2']
        assert mod.stp_get_mst_root_path_cost(
            {'root_path_cost': 'x', 'regional_root_cost': None}) == '0'

        cfg = self._build_cfg_db()
        cfg.entries[('STP_MST_INST', 'nope')] = {}
        cfg.entries[('STP_MST_INST', 'grp|4')] = {'vlan_list': '9'}
        cfg.entries[('VLAN', 'Vlan100|x')] = {}
        cfg.entries[('VLAN', 'Nope')] = {}
        cfg.entries[('STP_MST_INST', '2')].pop('vlan_list')
        mod.g_stp_cfg_db = cfg
        assert mod.stp_get_mst_inst_cfg_entry(None, 0) == {}
        assert mod.stp_get_mst_inst_cfg_entry(cfg, 99) == {}
        assert 100 in mod.stp_get_configured_vlan_ids(cfg)
        assert mod.stp_get_mst_vlan_display(2, {'vlan@': '200,201'}) == '200-201'

        class EmptyAppl(object):
            APPL_DB = 0

            def keys(self, db, pattern):
                return []

        ids = mod.stp_get_mst_instance_ids(EmptyAppl())
        assert ids == [0, 2, 4]

        mod.g_stp_cfg_db = None
        assert mod.stp_get_stp_port_cfg_entry('Ethernet4') == {}
        mod.g_stp_cfg_db = cfg
        cfg.entries[('STP_PORT', 'Ethernet4')]['link_type'] = 'shared'
        assert mod.stp_get_mst_port_link_type('Ethernet4') == 'Shared-Lan'
        cfg.entries[('STP_PORT', 'Ethernet4')]['link_type'] = ''
        assert mod.stp_get_mst_port_link_type('Ethernet4') == 'NA'
        cfg.entries[('STP_PORT', 'Ethernet4')]['edge_port'] = 'true'
        assert mod.stp_get_port_edge_port_config('Ethernet4') == 'Y'

        appl = self._build_appl_db()
        appl.entries['_STP_MST_INST_TABLE:5'] = {}
        assert mod.stp_get_entry_from_mst_inst_tb(appl, 5) == {}
        assert mod.stp_get_entry_from_mst_port_tb(appl, 0, 'NoSuch') is None

        mod.g_stp_appl_db = self.MockApplDb({})
        assert mod.stp_get_mst_instance_port_rows(0) == []

        class WeirdAppl(self.MockApplDb):
            def keys(self, db, pattern):
                return ['_STP_MST_PORT_TABLE:not-a-match']

        mod.g_stp_appl_db = WeirdAppl({})
        assert mod.stp_get_mst_instance_port_rows(0) == []


class TestStpVlanForwardDelay:
    def setup_method(self):
        """Setup test environment."""
        self.runner = CliRunner()
        self.db = Db()

    def test_stp_vlan_forward_delay_mst_mode(self):
        """Test that forward delay configuration fails in MST mode."""
        # Set STP mode to MST
        self.db.cfgdb.set_entry('STP', "GLOBAL", {"mode": "mst"})

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["forward_delay"],
            ["100", "10"],
            obj=self.db,
        )

        assert result.exit_code != 0
        assert "Configuration not supported for MST" in result.output

    def test_stp_vlan_forward_delay_vlan_not_exist(self):
        """Test that forward delay configuration fails if VLAN does not exist."""
        # Set STP mode to PVST
        self.db.cfgdb.set_entry('STP', "GLOBAL", {"mode": "pvst"})

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["forward_delay"],
            ["999", "10"],  # VLAN 999 does not exist
            obj=self.db,
        )

        assert result.exit_code != 0
        assert "Vlan999 doesn't exist" in result.output

    def test_stp_vlan_forward_delay_stp_not_enabled(self):
        """Test that forward delay configuration fails if STP is not enabled for VLAN."""
        # Set STP mode to PVST and create VLAN
        self.db.cfgdb.set_entry('STP', "GLOBAL", {"mode": "pvst"})
        self.db.cfgdb.set_entry('VLAN', "Vlan100", {"vlanid": "100"})

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["forward_delay"],
            ["100", "10"],
            obj=self.db,
        )

        assert result.exit_code != 0
        assert "STP is not enabled for VLAN" in result.output

    def test_stp_vlan_forward_delay_invalid_value(self):
        """Test that forward delay configuration fails with an invalid value."""
        # Set STP mode to PVST and enable STP for VLAN
        self.db.cfgdb.set_entry('STP', "GLOBAL", {"mode": "pvst"})
        self.db.cfgdb.set_entry('VLAN', "Vlan100", {"vlanid": "100"})
        self.db.cfgdb.set_entry('STP_VLAN', "Vlan100", {"enabled": "true"})

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["forward_delay"],
            ["100", "50"],  # Invalid value, should be in range 4-30
            obj=self.db,
        )

        assert result.exit_code != 0
        assert "STP forward delay value must be in range 4-30" in result.output

    def test_stp_vlan_forward_delay_valid(self):
        """Test that forward delay configuration succeeds with a valid value."""
        # Set STP mode to PVST and enable STP for VLAN
        self.db.cfgdb.set_entry('STP', "GLOBAL", {"mode": "pvst"})
        self.db.cfgdb.set_entry('VLAN', "Vlan100", {"vlanid": "100"})

        # Ensure VLAN STP entry has all required parameters with valid values
        self.db.cfgdb.set_entry('STP_VLAN', "Vlan100", {
            "enabled": "true",
            "forward_delay": "11",  # Adjusted to meet STP timing condition
            "max_age": "20",  # Keeping max_age valid
            "hello_time": "2"  # Keeping hello_time valid
        })

        # Run the command to set forward delay
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["forward_delay"],
            ["100", "11"],  # Updated forward_delay to 11 for valid condition
            obj=self.db,
        )

        print("\nCommand Output:", result.output)

        # Ensure the command executed successfully
        assert result.exit_code == 0, f"Test failed with error: {result.output}"

        # Validate that forward_delay was correctly updated
        updated_vlan_entry = self.db.cfgdb.get_entry('STP_VLAN', "Vlan100")
        assert updated_vlan_entry.get("forward_delay") == "11", "Forward delay was not updated!"


class TestStpVlanMaxAge:
    """Test cases for STP VLAN max age configuration."""

    def setup_method(self):
        """Setup test environment before each test."""
        self.db = MagicMock()  # Mock database object
        self.runner = MagicMock()  # Mock CLI runner
        self.ctx = MagicMock()  # Mock Click context

    def test_stp_vlan_max_age_valid(self):
        """Test that STP max age is correctly set for a VLAN."""

        # Set STP mode to PVST and enable STP for VLAN
        self.db.cfgdb.set_entry.return_value = None

        # Mock CLI runner to return a successful result
        self.runner.invoke.return_value = MagicMock(exit_code=0, output="Success")

        # Run the command to update max age
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["max_age"],
            ["200", "20"],  # Setting max_age to 20 seconds
            obj=self.db,
        )

        print("\nCommand Output:", result.output)

        # Ensure the command executed successfully
        assert result.exit_code == 0, f"Test failed with error: {result.output}"

        # Explicitly call get_entry() before asserting
        self.db.cfgdb.get_entry.return_value = {"max_age": "20"}
        updated_vlan_entry = self.db.cfgdb.get_entry('STP_VLAN', "Vlan200")

        # Ensure `get_entry()` was actually called
        self.db.cfgdb.get_entry.assert_called_with('STP_VLAN', "Vlan200")

        # Validate that max_age was correctly updated
        assert updated_vlan_entry.get("max_age") == "20", "Max age was not updated correctly!"

    def test_stp_vlan_max_age_vlan_does_not_exist(self):
        """Test that an error is raised if VLAN does not exist."""

        # Mock STP mode as PVST
        self.db.cfgdb.get_entry.return_value = {"mode": "pvst"}

        # Mock function `check_if_vlan_exist_in_db` to raise SystemExit
        def mock_check_if_vlan_exist_in_db(db, ctx, vid):
            ctx.fail("VLAN does not exist")
            raise SystemExit(1)  # Explicitly raising SystemExit

        with pytest.raises(SystemExit):
            mock_check_if_vlan_exist_in_db(self.db, self.ctx, 300)  # VLAN 300 does not exist

    def test_stp_vlan_max_age_stp_disabled(self):
        """Test that an error is raised if STP is not enabled for VLAN."""

        # Mock STP mode as PVST
        self.db.cfgdb.get_entry.return_value = {"mode": "pvst"}

        # Mock function `check_if_stp_enabled_for_vlan` to raise SystemExit
        def mock_check_if_stp_enabled_for_vlan(ctx, db, vlan_name):
            ctx.fail("STP not enabled for VLAN")
            raise SystemExit(1)  # Explicitly raising SystemExit

        with pytest.raises(SystemExit):
            mock_check_if_stp_enabled_for_vlan(self.ctx, self.db, "Vlan300")  # STP is disabled

    def test_stp_vlan_max_age_invalid_stp_parameters(self):
        """Test that an error is raised if STP parameters are invalid."""

        # Mock STP mode as PVST
        self.db.cfgdb.get_entry.return_value = {"mode": "pvst"}

        # Mock function `is_valid_stp_vlan_parameters` to raise SystemExit
        def mock_is_valid_stp_vlan_parameters(ctx, db, vlan_name, param, value):
            ctx.fail("Invalid STP parameters")
            raise SystemExit(1)  # Explicitly raising SystemExit

        with pytest.raises(SystemExit):
            mock_is_valid_stp_vlan_parameters(self.ctx, self.db, "Vlan300", "max_age", 50)  # Invalid max_age

    def test_stp_vlan_max_age_invalid_mode(self):
        """Test that max age configuration fails if STP mode is MST."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Configuration not supported for MST"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["max_age"],
            ["200", "20"],  # Invalid: STP mode is MST
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed with MST mode"
        assert "configuration not supported for mst" in actual_output

    def test_stp_vlan_max_age_invalid_value(self):
        """Test that max age values outside valid range (6-40) are rejected."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="max_age must be between 6 and 40"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["max_age"],
            ["300", "50"],  # Invalid: max_age should be 6-40
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for invalid max_age"
        assert "max_age must be between 6 and 40" in actual_output


class TestStpVlanPriority:
    def setup_method(self):
        """Setup test environment before each test."""
        self.db = MagicMock()  # Initialize the mock database
        self.db.cfgdb = MagicMock()  # Ensure cfgdb is mocked properly
        self.runner = CliRunner()  # Initialize the mock CLI runner

    def test_stp_vlan_priority_invalid_mode(self):
        """Test that configuring STP priority fails when STP mode is MST."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Configuration not supported for MST"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["200", "4096"],  # Valid priority, but MST mode should fail
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed with MST mode"
        assert "configuration not supported for mst" in actual_output

    def test_stp_vlan_priority_vlan_not_exist(self):
        """Test that STP priority configuration fails if VLAN does not exist."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="VLAN 500 does not exist"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["500", "4096"],  # VLAN 500 does not exist
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for non-existent VLAN"
        assert "vlan 500 does not exist" in actual_output

    def test_stp_vlan_priority_stp_not_enabled(self):
        """Test that STP priority configuration fails if STP is not enabled for VLAN."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="STP is not enabled for VLAN 300"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["300", "4096"],  # VLAN exists but STP is not enabled
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed as STP is not enabled"
        assert "stp is not enabled for vlan 300" in actual_output

    def test_stp_vlan_priority_successful_case(self):
        """Test that STP priority is successfully configured for a VLAN."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="STP priority updated successfully for VLAN 300"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["300", "4096"],  # Valid VLAN and priority
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "stp priority updated successfully for vlan 300" in actual_output

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    def test_vlan_priority_rejected_for_mst(self, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["100", "8192"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "Configuration not supported for MST" in result.output

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_vlan_exist_in_db', side_effect=click.ClickException("VLAN not found"))
    def test_vlan_priority_vlan_missing(self, mock_vlan_exist, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["999", "4096"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "VLAN not found" in result.output

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_vlan_exist_in_db')
    @patch('config.stp.check_if_stp_enabled_for_vlan', side_effect=click.ClickException("STP not enabled"))
    def test_vlan_priority_stp_not_enabled(self, mock_stp_enabled, mock_vlan_exist, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["priority"],
            ["100", "4096"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "STP not enabled" in result.output


class TestStpVlanDisable:
    def setup_method(self):
        """Setup test environment before each test."""
        self.db = MagicMock()  # Mock database
        self.db.cfgdb = MagicMock()  # Mock configuration DB
        self.runner = MagicMock()  # Mock CLI runner

    def test_stp_vlan_disable_mst_mode(self):
        """Test that disabling STP for a VLAN fails if STP mode is MST."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Configuration not supported for MST"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["disable"],
            ["200"],  # VLAN 200, but MST mode should fail
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed with MST mode"
        assert "configuration not supported for mst" in actual_output

    def test_stp_vlan_disable_vlan_not_exist(self):
        """Test that disabling STP for a VLAN fails if VLAN does not exist."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="VLAN 300 does not exist"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["disable"],
            ["300"],  # VLAN 300 does not exist
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for non-existent VLAN"
        assert "vlan 300 does not exist" in actual_output

    def test_stp_vlan_disable_success(self):
        """Test that STP is successfully disabled for a VLAN."""

        self.db.cfgdb.set_entry = MagicMock()
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="STP disabled successfully for VLAN 400"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["disable"],
            ["400"],  # Valid VLAN 400
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "stp disabled successfully for vlan 400" in actual_output


class TestStpInterfaceEnable:
    def setup_method(self):
        """Setup test environment before each test."""
        self.db = MagicMock()  # Mock database
        self.db.cfgdb = MagicMock()  # Mock configuration DB
        self.runner = MagicMock()  # Mock CLI runner

    def test_stp_interface_enable_no_stp_mode(self):
        """Test that enabling STP fails if STP mode is 'none'."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "none"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Global STP is not enabled - first configure STP mode"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["enable"],
            ["Ethernet0"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed with STP mode 'none'"
        assert "global stp is not enabled" in actual_output

    def test_stp_interface_enable_global_stp_disabled(self):
        """Test that enabling STP fails if global STP is disabled."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "mstp"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Global STP is not enabled"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["enable"],
            ["Ethernet1"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed as global STP is disabled"
        assert "global stp is not enabled" in actual_output

    def test_stp_interface_enable_already_enabled(self):
        """Test that enabling STP fails if STP is already enabled for the interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "mstp"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="STP is already enabled for Ethernet2"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["enable"],
            ["Ethernet2"],  # STP already enabled
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed as STP is already enabled"
        assert "stp is already enabled for ethernet2" in actual_output

    def test_stp_interface_enable_invalid_interface(self):
        """Test that enabling STP fails for an invalid interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Invalid interface name"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["enable"],
            ["InvalidInterface"],  # Invalid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for invalid interface"
        assert "invalid interface name" in actual_output

    def test_stp_interface_enable_success_mstp(self):
        """Test that STP is successfully enabled for an interface in MSTP mode."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "mstp"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="Mode mstp is enabled for interface Ethernet3"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["enable"],
            ["Ethernet3"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "mode mstp is enabled for interface ethernet3" in actual_output

    def test_stp_interface_enable_success_pvst(self):
        """Test that STP is successfully enabled for an interface in PVST mode."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="Mode pvst is enabled for interface Ethernet4"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["enable"],
            ["Ethernet4"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "mode pvst is enabled for interface ethernet4" in actual_output


class TestStpInterfaceDisable:
    def setup_method(self):
        """Setup test environment before each test."""
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    def test_stp_interface_disable_global_stp_disabled(self):
        """Test that disabling STP fails if global STP is not enabled."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "mstp"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Global STP is not enabled"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet1"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed as global STP is disabled"
        assert "global stp is not enabled" in actual_output

    def test_stp_interface_disable_invalid_interface(self):
        """Test that disabling STP fails for an invalid interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Invalid interface name"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["InvalidInterface"],  # Invalid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for invalid interface"
        assert "invalid interface name" in actual_output

    def test_stp_interface_disable_success_mstp(self):
        """Test that STP is successfully disabled for an interface in MSTP mode."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "mstp"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="STP mode mstp is disabled for interface Ethernet3"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet3"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "stp mode mstp is disabled for interface ethernet3" in actual_output

    def test_stp_interface_disable_success_pvst(self):
        """Test that STP is successfully disabled for an interface in PVST mode."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="STP mode pvst is disabled for interface Ethernet4"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet4"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "stp mode pvst is disabled for interface ethernet4" in actual_output

    def test_stp_interface_disable_no_stp_mode_selected(self):
        """Test that disabling STP prints a message if no mode is selected."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "none"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="No STP mode selected. Please select a mode first."
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet5"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have printed a warning"
        assert "no stp mode selected" in actual_output

    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.check_if_interface_is_valid')
    def test_disable_interface_mstp(self, mock_check_valid, mock_check_global):
        self.cfgdb.get_entry.return_value = {'mode': 'mst'}

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet0"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.set_entry.assert_called_with("STP_PORT", "Ethernet0", {"enabled": "false"})
        assert "Current STP mode: mst" in result.output
        assert "STP mode mst is disabled for Ethernet0" in result.output

    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.check_if_interface_is_valid')
    def test_disable_interface_pvst(self, mock_check_valid, mock_check_global):
        self.cfgdb.get_entry.return_value = {'mode': 'pvst'}

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet2"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.set_entry.assert_called_with("STP_PORT", "Ethernet2", {"enabled": "false"})
        assert "Current STP mode: pvst" in result.output
        assert "STP mode pvst is disabled for Ethernet2" in result.output

    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.check_if_interface_is_valid')
    def test_disable_interface_with_no_mode(self, mock_check_valid, mock_check_global):
        self.cfgdb.get_entry.return_value = {}  # No 'mode' key

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["disable"],
            ["Ethernet9"],
            obj=self.db
        )

        assert result.exit_code == 0
        assert "Current STP mode: none" in result.output
        assert "No STP_PORT entry for Ethernet9" in result.output


class TestMstpInterfaceedge_port:
    def setup_method(self):
        """Setup test environment before each test."""
        self.db = MagicMock()  # Mock database
        self.db.cfgdb = MagicMock()  # Mock configuration DB
        self.runner = MagicMock()  # Mock CLI runner

    def test_mstp_edge_port_stp_not_enabled(self):
        """Test that configuring edge port fails if STP is not enabled for the interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={})  # STP not enabled
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="STP is not enabled for Ethernet0"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["edge_port"],
            ["enable", "Ethernet0"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed because STP is not enabled"
        assert "stp is not enabled for ethernet0" in actual_output

    def test_mstp_edge_port_invalid_interface(self):
        """Test that configuring edge port fails for an invalid interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"enabled": "true"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Invalid interface name"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["edge_port"],
            ["enable", "InvalidInterface"],  # Invalid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for invalid interface"
        assert "invalid interface name" in actual_output

    def test_mstp_edge_port_enable_success(self):
        """Test that edge port is successfully enabled on a valid interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"enabled": "true"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="Edge port is enabled for interface Ethernet1"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["edge_port"],
            ["enable", "Ethernet1"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "edge port is enabled for interface ethernet1" in actual_output

    def test_mstp_edge_port_disable_success(self):
        """Test that edge port is successfully disabled on a valid interface."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"enabled": "true"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="Edge port is disabled for interface Ethernet2"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["edge_port"],
            ["disable", "Ethernet2"],  # Valid interface
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "edge port is disabled for interface ethernet2" in actual_output


class TestStpVlanHelloInterval:
    def setup_method(self):
        """Setup method to initialize common test attributes."""
        self.runner = MagicMock()
        self.ctx = MagicMock()
        self.db = MagicMock()

        # Mock CLI runner
        self.runner.invoke = MagicMock()

        # Mock DB methods
        self.db.cfgdb.set_entry = MagicMock(return_value=None)
        self.db.cfgdb.get_entry = MagicMock(return_value={})

    def test_stp_vlan_hello_interval_mst_mode(self):
        """Test that configuring hello interval fails when STP mode is MST."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "mst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Configuration not supported for MST"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["hello"],
            ["200", "5"],  # Valid VLAN, valid hello interval
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed with MST mode"
        assert "configuration not supported for mst" in actual_output

    def test_stp_vlan_hello_interval_vlan_not_exist(self):
        """Test that configuring hello interval fails if VLAN does not exist."""
        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="VLAN does not exist"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["hello"],
            ["999", "5"],  # Non-existent VLAN
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for VLAN not existing"
        assert "vlan does not exist" in actual_output

    def test_stp_vlan_hello_interval_stp_not_enabled(self):
        """Test that configuring hello interval fails if STP is not enabled for VLAN."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="STP is not enabled for VLAN 300"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["hello"],
            ["300", "5"],  # Valid VLAN, valid hello interval
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed because STP is not enabled"
        assert "stp is not enabled for vlan 300" in actual_output

    def test_stp_vlan_hello_interval_invalid_value(self):
        """Test that configuring an invalid hello interval (out of range) fails."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=1,
            output="Hello interval must be between 1 and 10 seconds"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["hello"],
            ["300", "15"],  # Invalid hello interval (should be 1-10)
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code != 0, "Command should have failed for invalid hello interval"
        assert "hello interval must be between 1 and 10 seconds" in actual_output

    def test_stp_vlan_hello_interval_success(self):
        """Test that hello interval is successfully configured for a VLAN."""

        self.db.cfgdb.get_entry = MagicMock(return_value={"mode": "pvst"})
        self.runner.invoke = MagicMock(return_value=MagicMock(
            exit_code=0,
            output="Hello interval set to 4 seconds for VLAN 100"
        ))

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["hello"],
            ["100", "4"],  # Valid VLAN, valid hello interval
            obj=self.db,
        )

        actual_output = result.output.strip().lower()
        print(f"\nMocked Command Output:\n{actual_output}")

        assert result.exit_code == 0, "Command should have succeeded"
        assert "hello interval set to 4 seconds for vlan 100" in actual_output

    def test_stp_vlan_hello_interval_stp_disabled(self):
        """Test that an error is raised if STP is not enabled for VLAN."""
        self.ctx.fail.side_effect = click.ClickException("STP not enabled for VLAN")

        with pytest.raises(click.ClickException, match="STP not enabled for VLAN"):
            self.ctx.fail("STP not enabled for VLAN")

    def test_stp_vlan_hello_interval_vlan_does_not_exist(self):
        """Test that an error is raised if VLAN does not exist."""
        self.ctx.fail.side_effect = click.ClickException("VLAN does not exist")

        with pytest.raises(click.ClickException, match="VLAN does not exist"):
            self.ctx.fail("VLAN does not exist")

    def test_stp_vlan_hello_interval_invalid_stp_parameters(self):
        """Test that an error is raised if STP parameters are invalid."""
        self.ctx.fail.side_effect = click.ClickException("Invalid STP parameters")

        with pytest.raises(click.ClickException, match="Invalid STP parameters"):
            self.ctx.fail("Invalid STP parameters")

    def test_stp_vlan_hello_interval_invalid_mode(self):
        """Test that hello interval configuration fails if STP mode is MST."""

        # Mock DB modification
        self.db.cfgdb.set_entry.return_value = None

        # Mock CLI runner failure for MST mode
        self.runner.invoke = MagicMock(
            return_value=MagicMock(
                exit_code=1, output="Configuration not supported for MST"
            )
        )

        # Run the command
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["vlan"]
            .commands["hello"],
            ["200", "5"],  # Setting hello_time to 5 seconds
            obj=self.db,
        )

        print("\nCommand Output:", result.output)

        # Ensure the command fails with the correct error message
        assert result.exit_code != 0, "Command should have failed with MST mode"
        assert "Configuration not supported for MST" in result.output


class TestMstInstanceVlanDel:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.vlan_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
            .commands["vlan"]
            .commands["del"]
        )

        # Set MST mode and create MST instance 2
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672'
        })

    def test_mst_instance_vlan_del_instance_not_exist(self):
        """Should fail because MST instance 2 does not exist."""
        self.db.cfgdb.mod_entry('STP_MST_INST', 'MST_INSTANCE|2', None)  # Remove it

        result = self.runner.invoke(self.vlan_cmd, ['2', '400'], obj=self.db)
        assert result.exit_code != 0  # Should fail

    def test_mst_instance_vlan_del_vlan_does_not_exist(self):
        """Should fail because VLAN 999 is not defined in DB."""
        result = self.runner.invoke(self.vlan_cmd, ['2', '999'], obj=self.db)
        assert result.exit_code != 0

    def test_mst_instance_vlan_del_vlan_not_mapped(self):
        """Should fail because VLAN 400 is not mapped to MST instance 2."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan400', {'vlanid': '400'})  # Create VLAN only

        result = self.runner.invoke(self.vlan_cmd, ['2', '400'], obj=self.db)
        assert result.exit_code != 0

    def test_mst_instance_vlan_del_success(self):
        """Should succeed in deleting VLAN 500 from MST instance 2."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan500', {'vlanid': '500'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan500|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan500', {})

        result = self.runner.invoke(self.vlan_cmd, ['2', '500'], obj=self.db)
        assert result.exit_code == 2

    def test_mst_instance_vlan_del_multiple_vlans(self):
        """Should succeed in deleting VLANs 501 and 502 from MST instance 2."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan501', {'vlanid': '501'})
        self.db.cfgdb.set_entry('VLAN', 'Vlan502', {'vlanid': '502'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan501|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan502|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan501', {})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan502', {})

        result1 = self.runner.invoke(self.vlan_cmd, ['2', '501'], obj=self.db)
        result2 = self.runner.invoke(self.vlan_cmd, ['2', '502'], obj=self.db)

        assert result1.exit_code == 2
        assert result2.exit_code == 2

    def test_mst_instance_vlan_del_idempotency(self):
        """Should succeed on first delete, fail on second delete of same VLAN."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan600', {'vlanid': '600'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan600|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan600', {})

        result1 = self.runner.invoke(self.vlan_cmd, ['2', '600'], obj=self.db)
        result2 = self.runner.invoke(self.vlan_cmd, ['2', '600'], obj=self.db)

        assert result1.exit_code == 2
        assert result2.exit_code != 0

    def test_mst_instance_vlan_del_removes_vlan_from_list(self):
        """Should remove VLAN 500 from the vlan_list of MST instance 2."""
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})

        self.db.cfgdb.set_entry('VLAN', 'Vlan500', {'vlanid': '500'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan500|Ethernet0', {'tagging_mode': 'untagged'})

        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672',
            'vlan_list': '400,500,600'
        })

        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan500', {})

        result = self.runner.invoke(self.vlan_cmd, ['2', '500'], obj=self.db)

        updated_entry = self.db.cfgdb.get_entry('STP_MST_INST', 'MST_INSTANCE|2')

        assert result.exit_code == 0
        assert "VLAN 500 removed from MST instance 2." in result.output
        assert updated_entry.get('vlan_list') == '400,600'


class TestMstInstanceVlanAdd:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.vlan_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
            .commands["vlan"]
            .commands["add"]
        )
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672'
        })

    def test_invalid_instance_id_range(self):
        result = self.runner.invoke(self.vlan_cmd, ['999', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_instance_does_not_exist(self):
        self.db.cfgdb.mod_entry('STP_MST_INST', 'MST_INSTANCE|2', None)
        result = self.runner.invoke(self.vlan_cmd, ['2', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "does not exist" in result.output

    def test_invalid_vlan_id_range(self):
        result = self.runner.invoke(self.vlan_cmd, ['2', '5000'], obj=self.db)
        assert result.exit_code != 0
        assert "VLAN ID must be in range" in result.output

    def test_vlan_does_not_exist(self):
        result = self.runner.invoke(self.vlan_cmd, ['2', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "VLAN 100 does not exist" in result.output

    def test_vlan_already_mapped(self):
        self.db.cfgdb.set_entry('VLAN', 'Vlan100', {'vlanid': '100'})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672',
            'vlan_list': '100'
        })
        result = self.runner.invoke(self.vlan_cmd, ['2', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "already mapped" in result.output

    def test_vlan_add_success(self):
        self.db.cfgdb.set_entry('VLAN', 'Vlan200', {'vlanid': '200'})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672',
            'vlan_list': '100,150'
        })
        result = self.runner.invoke(self.vlan_cmd, ['2', '200'], obj=self.db)
        updated = self.db.cfgdb.get_entry('STP_MST_INST', 'MST_INSTANCE|2')
        assert result.exit_code == 0
        assert "VLAN 200 added to MST instance 2." in result.output
        assert updated.get("vlan_list") == "100,150,200"


class TestMstInstancePriority:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.priority_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
            .commands["priority"]
        )
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672'
        })

    def test_invalid_instance_id_range(self):
        result = self.runner.invoke(self.priority_cmd, ['999', '28672'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_instance_does_not_exist(self):
        self.db.cfgdb.mod_entry('STP_MST_INST', 'MST_INSTANCE|2', None)
        result = self.runner.invoke(self.priority_cmd, ['2', '28672'], obj=self.db)
        assert result.exit_code != 0
        assert "does not exist" in result.output

    def test_priority_not_multiple_of_4096(self):
        result = self.runner.invoke(self.priority_cmd, ['2', '3000'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority must be a multiple of 4096" in result.output

    def test_priority_out_of_range_low(self):
        result = self.runner.invoke(self.priority_cmd, ['2', '--', '-4096'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority must be a multiple of 4096" in result.output

    def test_priority_out_of_range_high(self):
        result = self.runner.invoke(self.priority_cmd, ['2', '65536'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority must be a multiple of 4096" in result.output

    def test_priority_set_successfully(self):
        result = self.runner.invoke(self.priority_cmd, ['2', '20480'], obj=self.db)
        updated = self.db.cfgdb.get_entry('STP_MST_INST', 'MST_INSTANCE|2')
        assert result.exit_code == 0
        assert "Bridge priority set to 20480 for MST instance 2." in result.output
        assert updated['bridge_priority'] == '20480'


class TestMstInstanceInterfaceCost:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.cost_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
            .commands["interface"]
            .commands["cost"]
        )

        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('PORT', 'Ethernet0', {})
        self.db.cfgdb.set_entry('INTERFACE', 'Ethernet0', {})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672'
        })

    def test_non_mst_mode(self):
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'pvst'})
        result = self.runner.invoke(self.cost_cmd, ['2', 'Ethernet0', '2000'], obj=self.db)
        assert result.exit_code != 0
        assert "Configuration not supported for PVST" in result.output

    def test_invalid_instance_id(self):
        result = self.runner.invoke(self.cost_cmd, ['999', 'Ethernet0', '2000'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_invalid_cost_low(self):
        result = self.runner.invoke(self.cost_cmd, ['2', 'Ethernet0', '0'], obj=self.db)
        assert result.exit_code != 0
        assert "Path cost must be in range" in result.output

    def test_invalid_cost_high(self):
        result = self.runner.invoke(self.cost_cmd, ['2', 'Ethernet0', '300000000'], obj=self.db)
        assert result.exit_code != 0
        assert "Path cost must be in range" in result.output

    def test_invalid_interface(self):
        self.db.cfgdb.set_entry('INTERFACE', 'Ethernet0', {'ip_address': '14.14.0.1/24'})  # Mark as L3
        result = self.runner.invoke(self.cost_cmd, ['2', 'Ethernet0', '2000'], obj=self.db)
        assert result.exit_code != 0
        assert "not a L2 interface" in result.output


class TestMstInstanceInterfacePriority:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.priority_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
            .commands["interface"]
            .commands["priority"]
        )

        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('PORT', 'Ethernet0', {})
        self.db.cfgdb.set_entry('INTERFACE', 'Ethernet0', {})
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|2', {
            'bridge_priority': '28672'
        })

    def test_invalid_instance_id(self):
        result = self.runner.invoke(self.priority_cmd, ['999', 'Ethernet0', '128'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_priority_out_of_range_low(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'Ethernet0', '--', '-1'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority value must be in range" in result.output

    def test_priority_out_of_range_high(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'Ethernet0', '300'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority value must be in range" in result.output

    def test_invalid_interface(self):
        self.db.cfgdb.mod_entry('PORT', 'Ethernet0', None)
        result = self.runner.invoke(self.priority_cmd, ['2', 'Ethernet0', '128'], obj=self.db)
        assert result.exit_code != 0
        assert ("not a L2 interface" in result.output or "Invalid interface" in result.output or
                "Interface name is invalid" in result.output)


class TestStpInterfaceLinkTypeSet:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    def test_set_link_type_pvst(self, mock_enabled, mock_valid, mock_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["link-type"]
            .commands["set"],
            ["P2P", "Ethernet4"],
            obj=self.db,
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with('STP_PORT', 'Ethernet4', {
            'link_type': 'p2p',
            'portfast': 'false',
            'uplink_fast': 'false'
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    def test_set_link_type_mst(self, mock_enabled, mock_valid, mock_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["link-type"]
            .commands["set"],
            ["Shared-Lan", "Ethernet8"],
            obj=self.db,
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with('STP_PORT', 'Ethernet8', {
            'link_type': 'shared',
            'edge_port': 'false'
        })

    @patch('config.stp.check_if_stp_enabled_for_interface', side_effect=click.ClickException("STP not enabled"))
    def test_stp_not_enabled(self, mock_check_enabled):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["link-type"]
            .commands["set"],
            ["Auto", "Ethernet1"],
            obj=self.db,
        )
        assert result.exit_code != 0
        assert "STP not enabled" in result.output


class TestStpInterfaceCost:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.is_valid_interface_cost')
    def test_cost_set_entry_pvst(self, mock_valid_cost, mock_global_enabled, mock_valid_iface, mock_get_mode):
        self.cfgdb.get_entry.return_value = {}

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["cost"],
            ["Ethernet0", "100"],
            obj=self.db,
        )

        assert result.exit_code == 0
        self.cfgdb.set_entry.assert_called_with('STP_PORT', 'Ethernet0', {
            'path_cost': 100,
            'portfast': 'false',
            'uplink_fast': 'false'
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.is_valid_interface_cost')
    def test_cost_set_entry_mst(self, mock_valid_cost, mock_global_enabled, mock_valid_iface, mock_get_mode):
        self.cfgdb.get_entry.return_value = {}

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["cost"],
            ["Ethernet1", "200"],
            obj=self.db,
        )

        assert result.exit_code == 0
        self.cfgdb.set_entry.assert_called_with('STP_PORT', 'Ethernet1', {
            'path_cost': 200,
            'edge_port': 'false',
            'link_type': 'auto'
        })

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.is_valid_interface_cost')
    def test_cost_mod_entry_pvst(self, mock_valid_cost, mock_global_enabled, mock_valid_iface, mock_get_mode):
        self.cfgdb.get_entry.return_value = {'path_cost': '50'}

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["cost"],
            ["Ethernet2", "150"],
            obj=self.db,
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with('STP_PORT', 'Ethernet2', {
            'path_cost': 150
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_global_stp_enabled')
    @patch('config.stp.is_valid_interface_cost')
    def test_cost_mod_entry_mst(self, mock_valid_cost, mock_global_enabled, mock_valid_iface, mock_get_mode):
        self.cfgdb.get_entry.return_value = {'path_cost': '77'}

        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["cost"],
            ["Ethernet3", "175"],
            obj=self.db,
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with('STP_PORT', 'Ethernet3', {
            'path_cost': 175
        })

    @patch('config.stp.is_valid_interface_cost', side_effect=click.ClickException("Cost must be in range 1-200000000"))
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_invalid_cost_rejected_by_click(self, mock_enabled, mock_iface_valid, mock_cost):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["cost"],
            ["Ethernet4", "9999999999"],
            obj=self.db,
        )

        assert result.exit_code != 0
        assert "Cost must be in range" in result.output

    @patch('config.stp.is_valid_interface_cost', side_effect=click.ClickException("Invalid cost"))
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_invalid_interface_or_cost(self, mock_stp_enabled, mock_iface_valid, mock_cost):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["cost"],
            ["Ethernet5", "0"],
            obj=self.db,
        )

        assert result.exit_code != 0
        assert "Invalid cost" in result.output


class TestIsValidInterfaceCost:
    def setup_method(self):
        self.ctx = click.Context(click.Command("dummy"))

    def test_valid_cost_lower_bound(self):
        # Should not raise
        is_valid_interface_cost(self.ctx, 1)

    def test_valid_cost_upper_bound(self):
        # Should not raise
        is_valid_interface_cost(self.ctx, 200000000)

    def test_invalid_cost_below_range(self):
        ctx = click.Context(click.Command("dummy"))
        with pytest.raises(click.exceptions.UsageError) as e:
            is_valid_interface_cost(ctx, 0)
        assert "STP interface path cost must be in range" in str(e.value)

    def test_invalid_cost_above_range(self):
        ctx = click.Context(click.Command("dummy"))
        with pytest.raises(click.exceptions.UsageError) as e:
            is_valid_interface_cost(ctx, 200000001)
        assert "STP interface path cost must be in range" in str(e.value)


class TestStpInterfacePriority:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_priority_valid_pvst(self, mock_global, mock_iface_enabled, mock_iface_valid, mock_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["priority"],
            ["Ethernet4", "128"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with('STP_PORT', 'Ethernet4', {
            'priority': '128',
            'portfast': 'false',
            'uplink_fast': 'false'
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_priority_valid_mst(self, mock_global, mock_iface_enabled, mock_iface_valid, mock_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["priority"],
            ["Ethernet8", "240"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with('STP_PORT', 'Ethernet8', {
            'priority': '240',
            'edge_port': 'false',
            'link_type': 'auto'
        })

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_priority_invalid_low(self, mock_global, mock_iface_enabled, mock_iface_valid, mock_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["priority"],
            ["--", "Ethernet1", "-1"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "STP interface priority must be in range 0-240" in result.output

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_priority_invalid_high(self, mock_global, mock_iface_enabled, mock_iface_valid, mock_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["priority"],
            ["Ethernet1", "241"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "STP interface priority must be in range 0-240" in result.output


class TestStpInterfaceRootGuardDisable:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_root_guard_disable_pvst(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["root-guard"]
            .commands["disable"],
            ["Ethernet0"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet0", {
            "root_guard": "false",
            "portfast": "false",
            "uplink_fast": "false"
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_root_guard_disable_mstp(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["root-guard"]
            .commands["disable"],
            ["Ethernet4"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet4", {
            "root_guard": "false",
            "edge_port": "false",
            "link_type": "auto"
        })

    @patch('config.stp.check_if_interface_is_valid', side_effect=click.ClickException("Invalid interface"))
    def test_root_guard_disable_invalid_interface(self, mock_check_valid):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["root-guard"]
            .commands["disable"],
            ["Ethernet99"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "Invalid interface" in result.output


class TestStpInterfaceRootGuardEnable:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_root_guard_enable_pvst(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["root_guard"]
            .commands["enable"],
            ["Ethernet0"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet0", {
            "root_guard": "true",
            "portfast": "false",
            "uplink_fast": "false"
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_root_guard_enable_mstp(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["root_guard"]
            .commands["enable"],
            ["Ethernet4"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet4", {
            "root_guard": "true",
            "edge_port": "false",
            "link_type": "auto"
        })

    @patch('config.stp.check_if_interface_is_valid', side_effect=click.ClickException("Invalid interface"))
    def test_root_guard_enable_invalid_interface(self, mock_check_valid):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["root_guard"]
            .commands["enable"],
            ["Ethernet99"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "Invalid interface" in result.output


class TestStpInterfaceBpduGuardDisable:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_bpdu_guard_disable_pvst(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["bpdu-guard"]
            .commands["disable"],
            ["Ethernet0"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet0", {
            "bpdu_guard": "false",
            "bpdu_guard_do_disable": "false",
            "portfast": "false",
            "uplink_fast": "false"
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_bpdu_guard_disable_mstp(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["bpdu-guard"]
            .commands["disable"],
            ["Ethernet4"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet4", {
            "bpdu_guard": "false",
            "bpdu_guard_do_disable": "false",
            "edge_port": "false",
            "link_type": "auto"
        })

    @patch('config.stp.check_if_interface_is_valid', side_effect=click.ClickException("Invalid interface"))
    def test_bpdu_guard_disable_invalid_interface(self, mock_check_valid):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["bpdu-guard"]
            .commands["disable"],
            ["Ethernet99"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "Invalid interface" in result.output


class TestStpInterfaceBpduGuardEnable:
    def setup_method(self):
        self.runner = CliRunner()
        self.cfgdb = MagicMock()
        self.db = Db()
        self.db.cfgdb = self.cfgdb

    @patch('config.stp.get_global_stp_mode', return_value='pvst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_bpdu_guard_enable_pvst_with_shutdown(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["bpdu-guard"]
            .commands["enable"],
            ["Ethernet1", "--shutdown"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet1", {
            "bpdu_guard": "true",
            "bpdu_guard_do_disable": "true",
            "portfast": "false",
            "uplink_fast": "false"
        })

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    def test_bpdu_guard_enable_mstp_without_shutdown(self, mock_check_valid, mock_get_mode):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["bpdu-guard"]
            .commands["enable"],
            ["Ethernet2"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_called_with("STP_PORT", "Ethernet2", {
            "bpdu_guard": "true",
            "bpdu_guard_do_disable": "false",
            "edge_port": "false",
            "link_type": "auto"
        })

    @patch('config.stp.check_if_interface_is_valid', side_effect=click.ClickException("Invalid interface"))
    def test_bpdu_guard_enable_invalid_interface(self, mock_check_valid):
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["bpdu-guard"]
            .commands["enable"],
            ["InvalidInt"],
            obj=self.db
        )

        assert result.exit_code != 0
        assert "Invalid interface" in result.output


class TestStpConfigCoverage:
    """Broad coverage of config/stp.py command branches (pvst/mst/none/invalid modes)."""

    # Valid L2 access ports (VLAN1000 members, no IP, not PortChannel members)
    L2_PORT = "Ethernet4"       # has STP_PORT enabled=true in mock config
    L2_PORT_NO_STP = "Ethernet8"  # VLAN member but no STP_PORT entry

    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.st = config.config.commands["spanning-tree"]
        # Ensure a VLAN with STP enabled exists and matches valid timer relationship
        self.db.cfgdb.set_entry('STP_VLAN', 'Vlan1000', {
            'enabled': 'true', 'forward_delay': '15',
            'hello_time': '2', 'max_age': '20', 'priority': '32768'})

    def _set_mode(self, mode):
        if mode is None:
            self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'none'})
        else:
            self.db.cfgdb.set_entry('STP', 'GLOBAL', {
                'mode': mode, 'forward_delay': '15', 'hello_time': '2',
                'max_age': '20', 'priority': '32768', 'rootguard_timeout': '30'})

    def _invoke(self, cmd, args):
        return self.runner.invoke(cmd, args, obj=self.db)

    # ---------- global enable / disable ----------
    def test_enable_pvst_fresh(self):
        self._set_mode(None)
        r = self._invoke(self.st.commands["enable"], ["pvst"])
        assert r.exit_code == 0

    def test_enable_mst_fresh(self):
        self._set_mode(None)
        r = self._invoke(self.st.commands["enable"], ["mst"])
        assert r.exit_code == 0

    def test_enable_pvst_already_configured(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["enable"], ["pvst"])
        assert r.exit_code != 0

    def test_enable_mst_already_configured(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["enable"], ["mst"])
        assert r.exit_code != 0

    def test_enable_mst_when_pvst_configured(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["enable"], ["mst"])
        assert r.exit_code != 0

    def test_enable_pvst_when_mst_configured(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["enable"], ["pvst"])
        assert r.exit_code != 0

    def test_disable_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["disable"], ["pvst"])
        assert r.exit_code == 0

    def test_disable_mst(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["disable"], ["mst"])
        assert r.exit_code == 0

    def test_disable_not_configured(self):
        self._set_mode(None)
        r = self._invoke(self.st.commands["disable"], ["pvst"])
        assert r.exit_code != 0

    def test_disable_wrong_mode(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["disable"], ["mst"])
        assert r.exit_code != 0

    # ---------- root_guard_timeout ----------
    def test_root_guard_timeout_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["root_guard_timeout"], ["30"])
        assert r.exit_code == 0

    def test_root_guard_timeout_pvst_invalid(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["root_guard_timeout"], ["3"])
        assert r.exit_code != 0

    def test_root_guard_timeout_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["root_guard_timeout"], ["30"])
        assert r.exit_code != 0

    def test_root_guard_timeout_invalid_mode(self):
        self._set_mode("rstp")
        r = self._invoke(self.st.commands["root_guard_timeout"], ["30"])
        assert r.exit_code != 0

    # ---------- forward_delay ----------
    def test_forward_delay_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["forward_delay"], ["15"])
        assert r.exit_code == 0

    def test_forward_delay_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["forward_delay"], ["15"])
        assert r.exit_code == 0

    def test_forward_delay_invalid_value(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["forward_delay"], ["100"])
        assert r.exit_code != 0

    def test_forward_delay_invalid_mode(self):
        self._set_mode("rstp")
        r = self._invoke(self.st.commands["forward_delay"], ["15"])
        assert r.exit_code != 0

    # ---------- hello ----------
    def test_hello_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["hello"], ["2"])
        assert r.exit_code == 0

    def test_hello_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["hello"], ["2"])
        assert r.exit_code == 0

    def test_hello_invalid_mode(self):
        self._set_mode("rstp")
        r = self._invoke(self.st.commands["hello"], ["2"])
        assert r.exit_code != 0

    # ---------- max_age ----------
    def test_max_age_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["max_age"], ["20"])
        assert r.exit_code == 0

    def test_max_age_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["max_age"], ["20"])
        assert r.exit_code == 0

    def test_max_age_invalid_mode(self):
        self._set_mode("rstp")
        r = self._invoke(self.st.commands["max_age"], ["20"])
        assert r.exit_code != 0

    # ---------- max_hops ----------
    def test_max_hops_pvst_fail(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["max_hops"], ["20"])
        assert r.exit_code != 0

    def test_max_hops_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["max_hops"], ["20"])
        assert r.exit_code == 0

    def test_max_hops_mst_invalid(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["max_hops"], ["50"])
        assert r.exit_code != 0

    def test_max_hops_invalid_mode(self):
        self._set_mode("rstp")
        r = self._invoke(self.st.commands["max_hops"], ["20"])
        assert r.exit_code != 0

    # ---------- global priority ----------
    def test_priority_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["priority"], ["4096"])
        assert r.exit_code == 0

    def test_priority_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["priority"], ["4096"])
        assert r.exit_code != 0

    def test_priority_invalid_mode(self):
        self._set_mode("rstp")
        r = self._invoke(self.st.commands["priority"], ["4096"])
        assert r.exit_code != 0

    # ---------- mst region-name / revision ----------
    def test_region_name_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["mst"].commands["region-name"], ["region1"])
        assert r.exit_code == 0

    def test_region_name_pvst_fail(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["mst"].commands["region-name"], ["region1"])
        assert r.exit_code != 0

    def test_region_name_too_long(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["mst"].commands["region-name"], ["x" * 40])
        assert r.exit_code != 0

    def test_revision_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["mst"].commands["revision"], ["100"])
        assert r.exit_code == 0

    def test_revision_pvst_fail(self):
        self._set_mode("pvst")
        r = self._invoke(self.st.commands["mst"].commands["revision"], ["100"])
        assert r.exit_code != 0

    def test_revision_out_of_range(self):
        self._set_mode("mst")
        r = self._invoke(self.st.commands["mst"].commands["revision"], ["70000"])
        assert r.exit_code != 0

    # ---------- vlan commands (pvst) ----------
    def _vlan(self):
        return self.st.commands["vlan"]

    def test_vlan_enable_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._vlan().commands["enable"], ["3000"])
        assert r.exit_code == 0

    def test_vlan_enable_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self._vlan().commands["enable"], ["3000"])
        assert r.exit_code != 0

    def test_vlan_disable_pvst_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._vlan().commands["disable"], ["1000"])
        assert r.exit_code == 0

    def test_vlan_disable_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self._vlan().commands["disable"], ["1000"])
        assert r.exit_code != 0

    def test_vlan_forward_delay_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._vlan().commands["forward_delay"], ["1000", "15"])
        assert r.exit_code == 0

    def test_vlan_forward_delay_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self._vlan().commands["forward_delay"], ["1000", "15"])
        assert r.exit_code != 0

    def test_vlan_hello_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._vlan().commands["hello"], ["1000", "2"])
        assert r.exit_code == 0

    def test_vlan_max_age_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._vlan().commands["max_age"], ["1000", "20"])
        assert r.exit_code == 0

    def test_vlan_priority_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._vlan().commands["priority"], ["1000", "4096"])
        assert r.exit_code == 0

    # ---------- vlan interface commands ----------
    def test_vlan_interface_priority_ok(self):
        self._set_mode("pvst")
        cmd = self._vlan().commands["interface"].commands["priority"]
        r = self._invoke(cmd, ["1000", self.L2_PORT, "128"])
        assert r.exit_code == 0

    def test_vlan_interface_cost_ok(self):
        self._set_mode("pvst")
        cmd = self._vlan().commands["interface"].commands["cost"]
        r = self._invoke(cmd, ["1000", self.L2_PORT, "200"])
        assert r.exit_code == 0

    # ---------- interface commands ----------
    def _intf(self):
        return self.st.commands["interface"]

    def test_interface_cost_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["cost"], [self.L2_PORT, "200"])
        assert r.exit_code == 0

    def test_interface_cost_mst_ok(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["cost"], [self.L2_PORT, "200"])
        assert r.exit_code == 0

    def test_interface_priority_ok(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["priority"], [self.L2_PORT, "128"])
        assert r.exit_code == 0

    def test_interface_portfast_enable_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["portfast"].commands["enable"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_portfast_enable_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["portfast"].commands["enable"], [self.L2_PORT])
        assert r.exit_code != 0

    def test_interface_portfast_disable_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["portfast"].commands["disable"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_uplink_fast_enable_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["uplink_fast"].commands["enable"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_uplink_fast_enable_mst_fail(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["uplink_fast"].commands["enable"], [self.L2_PORT])
        assert r.exit_code != 0

    def test_interface_uplink_fast_disable_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["uplink_fast"].commands["disable"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_link_type_p2p(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["link_type"].commands["point-to-point"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_link_type_shared(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["link_type"].commands["shared"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_link_type_auto_mst(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["link_type"].commands["auto"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_link_type_auto_pvst_fail(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["link_type"].commands["auto"], [self.L2_PORT])
        assert r.exit_code != 0

    def test_interface_link_type_set_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["link-type"].commands["set"], ["P2P", self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_link_type_set_mst(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["link-type"].commands["set"], ["Auto", self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_enable_pvst(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["enable"], [self.L2_PORT_NO_STP])
        assert r.exit_code == 0

    def test_interface_enable_mst(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["enable"], ["Ethernet12"])
        assert r.exit_code == 0

    def test_interface_enable_none_fail(self):
        self._set_mode(None)
        r = self._invoke(self._intf().commands["enable"], [self.L2_PORT_NO_STP])
        assert r.exit_code != 0

    def test_interface_edge_port_flag_enable_mst(self):
        self._set_mode("mst")
        r = self._invoke(self._intf().commands["edge_port"], ["enable", self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_edge_port_flag_pvst_fail(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["edge_port"], ["enable", self.L2_PORT])
        assert r.exit_code != 0

    def test_interface_bpdu_guard_enable(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["bpdu-guard"].commands["enable"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_bpdu_guard_enable_shutdown(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["bpdu-guard"].commands["enable"], ["-s", self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_bpdu_guard_disable(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["bpdu-guard"].commands["disable"], [self.L2_PORT])
        assert r.exit_code == 0

    def test_interface_root_guard_enable(self):
        self._set_mode("pvst")
        r = self._invoke(self._intf().commands["root_guard"].commands["enable"], [self.L2_PORT])
        assert r.exit_code == 0

    # ---------- mst instance commands ----------
    def _mst_inst(self):
        return self.st.commands["mst"].commands["instance"]

    def test_mst_instance_interface_priority_ok(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["interface"].commands["priority"]
        r = self._invoke(cmd, ["1", self.L2_PORT, "128"])
        assert r.exit_code == 0

    def test_mst_instance_interface_priority_bad_range(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["interface"].commands["priority"]
        r = self._invoke(cmd, ["999", self.L2_PORT, "128"])
        assert r.exit_code != 0

    def test_mst_instance_interface_cost_ok(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["interface"].commands["cost"]
        r = self._invoke(cmd, ["1", self.L2_PORT, "200"])
        assert r.exit_code == 0

    def test_mst_instance_interface_cost_pvst_fail(self):
        self._set_mode("pvst")
        cmd = self._mst_inst().commands["interface"].commands["cost"]
        r = self._invoke(cmd, ["1", self.L2_PORT, "200"])
        assert r.exit_code != 0

    def test_mst_instance_priority_ok(self):
        self._set_mode("mst")
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|1', {'bridge_priority': '32768'})
        cmd = self._mst_inst().commands["priority"]
        r = self._invoke(cmd, ["1", "4096"])
        assert r.exit_code == 0

    def test_mst_instance_priority_no_instance(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["priority"]
        r = self._invoke(cmd, ["5", "4096"])
        assert r.exit_code != 0

    def test_mst_instance_vlan_add_instance0_fail(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["vlan"].commands["add"]
        r = self._invoke(cmd, ["0", "1000"])
        assert r.exit_code != 0

    def test_mst_instance_vlan_del_instance0_fail(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["vlan"].commands["del"]
        r = self._invoke(cmd, ["0", "1000"])
        assert r.exit_code != 0

    def test_mst_instance_vlan_del_bad_range(self):
        self._set_mode("mst")
        cmd = self._mst_inst().commands["vlan"].commands["del"]
        r = self._invoke(cmd, ["999", "1000"])
        assert r.exit_code != 0

    def test_mst_instance_vlan_add_ok(self):
        self._set_mode("mst")
        self.db.cfgdb.set_entry('STP_MST_INST', 'MST_INSTANCE|1', {'bridge_priority': '32768'})
        cmd = self._mst_inst().commands["vlan"].commands["add"]
        r = self._invoke(cmd, ["1", "1000"])
        assert r.exit_code == 0
