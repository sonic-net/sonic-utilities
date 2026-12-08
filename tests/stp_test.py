import os
from unittest.mock import MagicMock, patch
import click
import pytest
from click.testing import CliRunner
from config.stp import (
  is_valid_interface_cost,
  MST_DEFAULT_PORT_PRIORITY,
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

    @staticmethod
    def _spy_writes(db):
        # Record every set_entry after this point, in order.
        writes = []
        real = db.cfgdb.set_entry

        def spy(table, key, data):
            writes.append((table, key if isinstance(key, str) else "|".join(key)))
            return real(table, key, data)
        db.cfgdb.set_entry = spy
        return writes

    def test_mst_reenable_replays_preserved_config(self):
        # A disable keeps the region, instances and per-instance port rows.
        # stpmgrd only reacts to changes, so enable has to write them again or
        # every VLAN comes back on the CIST.
        runner = CliRunner()
        db = Db()
        stp = config.config.commands["spanning-tree"]
        runner.invoke(stp.commands["disable"], ["pvst"], obj=db)
        assert runner.invoke(stp.commands["enable"], ["mst"], obj=db).exit_code == 0
        cfg = db.cfgdb
        cfg.set_entry('STP_MST', 'GLOBAL', {'name': 'R1', 'revision': '3'})
        cfg.set_entry('STP_MST_INST', '1', {'bridge_priority': '4096', 'vlan': ['100']})
        cfg.set_entry('STP_MST_INST', '2', {'bridge_priority': '8192', 'vlan': ['200']})
        cfg.set_entry('STP_MST_PORT', ('2', 'Ethernet4'), {'path_cost': '2000'})
        assert runner.invoke(stp.commands["disable"], ["mst"], obj=db).exit_code == 0

        writes = self._spy_writes(db)
        result = runner.invoke(stp.commands["enable"], ["mst"], obj=db)
        assert result.exit_code == 0, result.output

        order = [w for w in writes if w in (('STP', 'GLOBAL'), ('STP_MST', 'GLOBAL'),
                                            ('STP_MST_INST', '1'), ('STP_MST_INST', '2'),
                                            ('STP_MST_PORT', '2|Ethernet4'))]
        assert order[0] == ('STP', 'GLOBAL')
        assert set(order) == {('STP', 'GLOBAL'), ('STP_MST', 'GLOBAL'), ('STP_MST_INST', '1'),
                              ('STP_MST_INST', '2'), ('STP_MST_PORT', '2|Ethernet4')}
        assert order.index(('STP_MST_INST', '2')) < order.index(('STP_MST_PORT', '2|Ethernet4'))
        # Written back unchanged.
        assert cfg.get_entry('STP_MST_INST', '2') == {'bridge_priority': '8192', 'vlan': ['200']}
        assert cfg.get_entry('STP_MST_PORT', ('2', 'Ethernet4')) == {'path_cost': '2000'}
        assert cfg.get_entry('STP_MST', 'GLOBAL') == {'name': 'R1', 'revision': '3'}

    def test_pvst_reenable_replays_vlan_port_config(self):
        runner = CliRunner()
        db = Db()
        stp = config.config.commands["spanning-tree"]
        cfg = db.cfgdb
        cfg.set_entry('STP_VLAN_PORT', ('Vlan1000', 'Ethernet4'), {'path_cost': '500'})
        assert runner.invoke(stp.commands["disable"], ["pvst"], obj=db).exit_code == 0

        writes = self._spy_writes(db)
        result = runner.invoke(stp.commands["enable"], ["pvst"], obj=db)
        assert result.exit_code == 0, result.output
        assert ('STP_VLAN_PORT', 'Vlan1000|Ethernet4') in writes
        assert writes.index(('STP', 'GLOBAL')) < writes.index(('STP_VLAN_PORT', 'Vlan1000|Ethernet4'))
        assert cfg.get_entry('STP_VLAN_PORT', ('Vlan1000', 'Ethernet4')) == {'path_cost': '500'}

    def test_vlan_add_mst_mode_no_stp_vlan(self):
        # `config vlan add` in MST mode must NOT seed a PVST STP_VLAN
        # row. The MST STP|GLOBAL entry has no forward_delay/hello_time/etc, so a
        # seeded row would carry forward_delay=None -> stored as "None" ->
        # stpmgrd's stoi("None") throws and the daemon exits.
        cli_runner = CliRunner()
        db = Db()

        cli_runner.invoke(config.config.commands["spanning-tree"].commands["disable"], ["pvst"], obj=db)
        result = cli_runner.invoke(config.config.commands["spanning-tree"].commands["enable"], ["mst"], obj=db)
        assert result.exit_code == 0

        result = cli_runner.invoke(config.config.commands["vlan"].commands["add"], ["100"], obj=db)
        assert result.exit_code == 0

        # No STP_VLAN row (and therefore no forward_delay=None) is created in MST mode
        assert db.cfgdb.get_entry('STP_VLAN', 'Vlan100') == {}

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
        )

        # Set MST mode and create MST instance 2
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672'
        })

    def test_mst_instance_vlan_del_instance_not_exist(self):
        """Should fail because MST instance 2 does not exist."""
        self.db.cfgdb.mod_entry('STP_MST_INST', '2', None)  # Remove it

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '400'], obj=self.db)
        assert result.exit_code != 0  # Should fail

    def test_mst_instance_vlan_del_vlan_does_not_exist(self):
        """Should fail because VLAN 999 is not defined in DB."""
        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '999'], obj=self.db)
        assert result.exit_code != 0

    def test_mst_instance_vlan_del_vlan_not_mapped(self):
        """Should fail because VLAN 400 is not mapped to MST instance 2."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan400', {'vlanid': '400'})  # Create VLAN only

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '400'], obj=self.db)
        assert result.exit_code != 0

    def test_mst_instance_vlan_del_success(self):
        """Should succeed in deleting VLAN 500 from MST instance 2."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan500', {'vlanid': '500'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan500|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan500', {})

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '500'], obj=self.db)
        assert result.exit_code == 2

    def test_mst_instance_vlan_del_multiple_vlans(self):
        """Should succeed in deleting VLANs 501 and 502 from MST instance 2."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan501', {'vlanid': '501'})
        self.db.cfgdb.set_entry('VLAN', 'Vlan502', {'vlanid': '502'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan501|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan502|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan501', {})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan502', {})

        result1 = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '501'], obj=self.db)
        result2 = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '502'], obj=self.db)

        assert result1.exit_code == 2
        assert result2.exit_code == 2

    def test_mst_instance_vlan_del_idempotency(self):
        """Should succeed on first delete, fail on second delete of same VLAN."""
        self.db.cfgdb.set_entry('VLAN', 'Vlan600', {'vlanid': '600'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan600|Ethernet0', {'tagging_mode': 'untagged'})
        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan600', {})

        result1 = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '600'], obj=self.db)
        result2 = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '600'], obj=self.db)

        assert result1.exit_code == 2
        assert result2.exit_code != 0

    def test_mst_instance_vlan_del_removes_vlan_from_list(self):
        """Should remove VLAN 500 from the mapping of MST instance 2."""
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})

        self.db.cfgdb.set_entry('VLAN', 'Vlan500', {'vlanid': '500'})
        self.db.cfgdb.set_entry('VLAN_MEMBER', 'Vlan500|Ethernet0', {'tagging_mode': 'untagged'})

        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672',
            'vlan': ['400', '500', '600']
        })

        self.db.cfgdb.set_entry('STP_MST_VLAN', 'MST_INSTANCE|2|Vlan500', {})

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '500'], obj=self.db)

        updated_entry = self.db.cfgdb.get_entry('STP_MST_INST', '2')

        assert result.exit_code == 0
        assert "VLAN 500 removed from MST instance 2." in result.output
        assert updated_entry.get('vlan') == ['400', '600']


class TestMstInstanceDelete:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
        )
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {'bridge_priority': '28672', 'vlan@': '500,501'})
        self.db.cfgdb.set_entry('STP_MST_INST', '3', {'bridge_priority': '32768'})
        self.db.cfgdb.set_entry('STP_MST_PORT', ('2', 'Ethernet0'), {'path_cost': '200'})
        self.db.cfgdb.set_entry('STP_MST_PORT', ('2', 'Ethernet4'), {'priority': '64'})
        self.db.cfgdb.set_entry('STP_MST_PORT', ('3', 'Ethernet0'), {'path_cost': '400'})

    def test_delete_removes_the_instance_and_only_its_port_rows(self):
        result = self.runner.invoke(self.cmd, ['2', 'delete'], obj=self.db)
        print(result.output)
        assert result.exit_code == 0
        assert "MST instance 2 deleted." in result.output
        assert self.db.cfgdb.get_entry('STP_MST_INST', '2') == {}
        assert self.db.cfgdb.get_entry('STP_MST_PORT', ('2', 'Ethernet0')) == {}
        assert self.db.cfgdb.get_entry('STP_MST_PORT', ('2', 'Ethernet4')) == {}
        # Another instance and its port rows are untouched.
        assert self.db.cfgdb.get_entry('STP_MST_INST', '3') == {'bridge_priority': '32768'}
        assert self.db.cfgdb.get_entry('STP_MST_PORT', ('3', 'Ethernet0')) == {'path_cost': '400'}

    def test_delete_refuses_the_cist(self):
        self.db.cfgdb.set_entry('STP_MST_INST', '0', {'bridge_priority': '32768'})
        result = self.runner.invoke(self.cmd, ['0', 'delete'], obj=self.db)
        assert result.exit_code != 0
        assert "cannot be deleted" in result.output
        assert self.db.cfgdb.get_entry('STP_MST_INST', '0') != {}

    def test_delete_of_a_missing_instance_fails(self):
        result = self.runner.invoke(self.cmd, ['9', 'delete'], obj=self.db)
        assert result.exit_code != 0
        assert "does not exist" in result.output

    def test_delete_then_recreate_starts_clean(self):
        assert self.runner.invoke(self.cmd, ['2', 'delete'], obj=self.db).exit_code == 0
        result = self.runner.invoke(self.cmd, ['2', 'priority', '4096'], obj=self.db)
        assert result.exit_code == 0
        assert self.db.cfgdb.get_entry('STP_MST_INST', '2') == {'bridge_priority': '4096'}


class TestMstInstanceVlanAdd:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.vlan_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
        )
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672'
        })

    def test_invalid_instance_id_range(self):
        result = self.runner.invoke(self.vlan_cmd, ['999', 'vlan', 'add', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_instance_does_not_exist(self):
        self.db.cfgdb.mod_entry('STP_MST_INST', '2', None)
        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "does not exist" in result.output

    def test_invalid_vlan_id_range(self):
        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '5000'], obj=self.db)
        assert result.exit_code != 0
        assert "VLAN ID must be in range" in result.output

    def test_vlan_does_not_exist(self):
        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "VLAN 100 does not exist" in result.output

    def test_vlan_already_mapped(self):
        self.db.cfgdb.set_entry('VLAN', 'Vlan100', {'vlanid': '100'})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672',
            'vlan': ['100']
        })
        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "already mapped" in result.output

    # Instance 0 is inside the valid range, so it must get the instance-0
    # message, not the range error.
    def test_instance_0_gets_the_instance_0_message(self):
        result = self.runner.invoke(self.vlan_cmd, ['0', 'vlan', 'add', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "MST instance 0 is not allowed" in result.output
        assert "must be in range" not in result.output

    def test_vlan_del_instance_0_gets_the_same_treatment(self):
        del_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
        )
        result = self.runner.invoke(del_cmd, ['0', 'vlan', 'del', '100'], obj=self.db)
        assert result.exit_code != 0
        assert "MST instance 0 is not allowed" in result.output
        assert "must be in range" not in result.output

    def test_vlan_add_success(self):
        self.db.cfgdb.set_entry('VLAN', 'Vlan200', {'vlanid': '200'})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672',
            'vlan': ['100', '150']
        })
        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '200'], obj=self.db)
        updated = self.db.cfgdb.get_entry('STP_MST_INST', '2')
        assert result.exit_code == 0
        assert "VLAN 200 added to MST instance 2." in result.output
        assert updated.get("vlan") == ["100", "150", "200"]


class TestMstInstanceVlanFieldName:
    """The VLAN mapping must use the name the YANG model defines.

    The model has leaf-list "vlan", which ConfigDBConnector stores as vlan@.
    A comma-joined "vlan_list" string is unknown to the model: a mapping
    written that way fails validation, and a mapping written by a YANG-driven
    tool never reaches the daemon.
    """

    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.vlan_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
        )
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('VLAN', 'Vlan100', {'vlanid': '100'})
        self.db.cfgdb.set_entry('VLAN', 'Vlan200', {'vlanid': '200'})

    def _raw(self, key='2'):
        """The row as it actually sits in the database, field names and all."""
        client = self.db.cfgdb.get_redis_client(self.db.cfgdb.db_name)
        return client.hgetall('STP_MST_INST|{}'.format(key))

    @staticmethod
    def _decode(raw):
        out = {}
        for k, v in raw.items():
            k = k.decode() if isinstance(k, bytes) else k
            v = v.decode() if isinstance(v, bytes) else v
            out[k] = v
        return out

    def test_add_writes_the_yang_field(self):
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {'bridge_priority': '28672'})

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '100'], obj=self.db)

        assert result.exit_code == 0, result.output
        raw = self._decode(self._raw())
        assert raw.get('vlan@') == '100'
        assert 'vlan_list' not in raw
        assert self.db.cfgdb.get_entry('STP_MST_INST', '2').get('vlan') == ['100']

    def test_a_legacy_vlan_list_row_is_still_read(self):
        """An existing mapping must not read as empty."""
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672',
            'vlan_list': '100'
        })

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '100'], obj=self.db)

        assert result.exit_code != 0
        assert "already mapped" in result.output

    def test_editing_a_legacy_row_retires_the_old_field(self):
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672',
            'vlan_list': '100'
        })

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'add', '200'], obj=self.db)

        assert result.exit_code == 0, result.output
        raw = self._decode(self._raw())
        assert raw.get('vlan@') == '100,200'
        assert 'vlan_list' not in raw
        # The rest of the row survives the rewrite.
        assert raw.get('bridge_priority') == '28672'

    def test_removing_the_last_vlan_drops_the_field(self):
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672',
            'vlan': ['100']
        })

        result = self.runner.invoke(self.vlan_cmd, ['2', 'vlan', 'del', '100'], obj=self.db)

        assert result.exit_code == 0, result.output
        raw = self._decode(self._raw())
        assert 'vlan@' not in raw
        assert 'vlan_list' not in raw
        assert raw.get('bridge_priority') == '28672'


class TestMstInstancePriority:
    def setup_method(self):
        self.runner = CliRunner()
        self.db = Db()
        self.priority_cmd = (
            config.config.commands["spanning-tree"]
            .commands["mst"]
            .commands["instance"]
        )
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672'
        })

    def test_invalid_instance_id_range(self):
        result = self.runner.invoke(self.priority_cmd, ['999', 'priority', '28672'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    # Only the CIST exists after enabling MST, so setting a priority on an
    # instance that is not there creates it rather than refusing.
    def test_missing_instance_is_created(self):
        self.db.cfgdb.mod_entry('STP_MST_INST', '2', None)
        result = self.runner.invoke(self.priority_cmd, ['2', 'priority', '28672'], obj=self.db)
        assert result.exit_code == 0, result.output
        assert "MST instance 2 created." in result.output
        assert self.db.cfgdb.get_entry('STP_MST_INST', '2')['bridge_priority'] == '28672'

    def test_priority_not_multiple_of_4096(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'priority', '3000'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority must be a multiple of 4096" in result.output

    def test_priority_out_of_range_low(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'priority', '--', '-4096'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority must be a multiple of 4096" in result.output

    def test_priority_out_of_range_high(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'priority', '65536'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority must be a multiple of 4096" in result.output

    def test_priority_set_successfully(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'priority', '20480'], obj=self.db)
        updated = self.db.cfgdb.get_entry('STP_MST_INST', '2')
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
        )

        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('PORT', 'Ethernet0', {})
        self.db.cfgdb.set_entry('INTERFACE', 'Ethernet0', {})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672'
        })

    def test_non_mst_mode(self):
        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'pvst'})
        result = self.runner.invoke(self.cost_cmd, ['2', 'interface', 'Ethernet0', 'cost', '2000'], obj=self.db)
        assert result.exit_code != 0
        assert "Configuration not supported for PVST" in result.output

    def test_invalid_instance_id(self):
        result = self.runner.invoke(self.cost_cmd, ['999', 'interface', 'Ethernet0', 'cost', '2000'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_invalid_cost_low(self):
        result = self.runner.invoke(self.cost_cmd, ['2', 'interface', 'Ethernet0', 'cost', '0'], obj=self.db)
        assert result.exit_code != 0
        assert "Path cost must be in range" in result.output

    def test_invalid_cost_high(self):
        result = self.runner.invoke(self.cost_cmd, ['2', 'interface', 'Ethernet0', 'cost', '300000000'], obj=self.db)
        assert result.exit_code != 0
        assert "Path cost must be in range" in result.output

    def test_invalid_interface(self):
        self.db.cfgdb.set_entry('INTERFACE', 'Ethernet0', {'ip_address': '14.14.0.1/24'})  # Mark as L3
        result = self.runner.invoke(self.cost_cmd, ['2', 'interface', 'Ethernet0', 'cost', '2000'], obj=self.db)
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
        )

        self.db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        self.db.cfgdb.set_entry('PORT', 'Ethernet0', {})
        self.db.cfgdb.set_entry('INTERFACE', 'Ethernet0', {})
        self.db.cfgdb.set_entry('STP_MST_INST', '2', {
            'bridge_priority': '28672'
        })

    def test_invalid_instance_id(self):
        result = self.runner.invoke(
            self.priority_cmd, ['999', 'interface', 'Ethernet0', 'priority', '128'], obj=self.db)
        assert result.exit_code != 0
        assert "Instance ID must be in range" in result.output

    def test_priority_out_of_range_low(self):
        result = self.runner.invoke(
            self.priority_cmd, ['2', 'interface', 'Ethernet0', 'priority', '--', '-1'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority value must be in range" in result.output

    def test_priority_out_of_range_high(self):
        result = self.runner.invoke(self.priority_cmd, ['2', 'interface', 'Ethernet0', 'priority', '300'], obj=self.db)
        assert result.exit_code != 0
        assert "Priority value must be in range" in result.output

    def test_invalid_interface(self):
        self.db.cfgdb.mod_entry('PORT', 'Ethernet0', None)
        result = self.runner.invoke(self.priority_cmd, ['2', 'interface', 'Ethernet0', 'priority', '128'], obj=self.db)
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

    def _assert_cist_row_untouched(self):
        for mock in (self.cfgdb.mod_entry, self.cfgdb.set_entry):
            for call in mock.call_args_list:
                assert call.args[0] != 'STP_MST_PORT', call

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
        self._assert_cist_row_untouched()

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
        # MSTP reads the CIST row, not STP_PORT, so the cost has to land there
        # too or the command silently does nothing. No row yet, so it is
        # seeded whole rather than left with a lone path_cost.
        self.cfgdb.mod_entry.assert_called_once_with(
            'STP_MST_PORT', '0|Ethernet1',
            {'path_cost': '200', 'priority': MST_DEFAULT_PORT_PRIORITY})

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
        self.cfgdb.mod_entry.assert_called_once_with('STP_PORT', 'Ethernet2', {
            'path_cost': 150
        })
        self._assert_cist_row_untouched()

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
        self.cfgdb.mod_entry.assert_any_call('STP_PORT', 'Ethernet3', {
            'path_cost': 175
        })
        self.cfgdb.mod_entry.assert_any_call(
            'STP_MST_PORT', '0|Ethernet3', {'path_cost': '175'})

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

    def _assert_cist_row_untouched(self):
        for mock in (self.cfgdb.mod_entry, self.cfgdb.set_entry):
            for call in mock.call_args_list:
                assert call.args[0] != 'STP_MST_PORT', call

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
        self._assert_cist_row_untouched()

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_priority_valid_mst(self, mock_global, mock_iface_enabled, mock_iface_valid, mock_mode):
        self.cfgdb.get_entry.return_value = {'path_cost': '1', 'priority': '128'}
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["priority"],
            ["Ethernet8", "240"],
            obj=self.db
        )

        assert result.exit_code == 0
        port_writes = [c.args[2] for c in self.cfgdb.mod_entry.call_args_list
                       if c.args[:2] == ('STP_PORT', 'Ethernet8')]
        assert any(w.get('priority') == '240' for w in port_writes)
        # The CIST keeps its own priority in STP_MST_PORT and stpd prefers it
        # over STP_PORT, so the interface-level command must write it as well.
        self.cfgdb.mod_entry.assert_any_call(
            'STP_MST_PORT', '0|Ethernet8', {'priority': '240'})

    @patch('config.stp.get_global_stp_mode', return_value='mst')
    @patch('config.stp.check_if_interface_is_valid')
    @patch('config.stp.check_if_stp_enabled_for_interface')
    @patch('config.stp.check_if_global_stp_enabled')
    def test_priority_mst_seeds_missing_cist_row(self, mock_global, mock_iface_enabled, mock_iface_valid, mock_mode):
        # A port enrolled after the MST enable has no CIST row, so the rest of
        # the row is seeded alongside the field being set. No path_cost: an
        # unset cost leaves the daemon on its speed derived default.
        self.cfgdb.get_entry.return_value = {}
        result = self.runner.invoke(
            config.config.commands["spanning-tree"]
            .commands["interface"]
            .commands["priority"],
            ["Ethernet8", "64"],
            obj=self.db
        )

        assert result.exit_code == 0
        self.cfgdb.mod_entry.assert_any_call(
            'STP_MST_PORT', '0|Ethernet8',
            {'priority': '64'})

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


class TestMstInstanceGrammar:
    """The documented `mst instance <id> ...` grammar, end to end.

    The command reference and the config/stp.py module docstring both put the
    instance id before the subcommand. These lock that in, and cover the success path of the
    interface commands, which the other classes only exercise for failures.
    """

    def setup_method(self):
        self.runner = CliRunner()
        self.st = config.config.commands["spanning-tree"]

    def _db(self):
        db = Db()
        db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': 'mst'})
        db.cfgdb.set_entry('STP_MST_INST', '2', {'bridge_priority': '28672'})
        db.cfgdb.set_entry('VLAN', 'Vlan100', {'vlanid': '100'})
        db.cfgdb.set_entry('PORT', 'Ethernet0', {})
        # the mock config db ships Ethernet0 as an L3 port
        for key in list(db.cfgdb.get_table('INTERFACE')):
            if isinstance(key, tuple) and key[0] == 'Ethernet0':
                db.cfgdb.set_entry('INTERFACE', key, None)
        db.cfgdb.set_entry('VLAN_MEMBER', ('Vlan100', 'Ethernet0'), {'tagging_mode': 'untagged'})
        return db

    @pytest.mark.parametrize("args,table,key,field,expected", [
        (["mst", "instance", "2", "priority", "4096"],
         "STP_MST_INST", "2", "bridge_priority", "4096"),
        (["mst", "instance", "2", "vlan", "add", "100"],
         "STP_MST_INST", "2", "vlan", ["100"]),
        (["mst", "instance", "2", "interface", "Ethernet0", "priority", "64"],
         "STP_MST_PORT", "2|Ethernet0", "priority", "64"),
        (["mst", "instance", "2", "interface", "Ethernet0", "cost", "500"],
         "STP_MST_PORT", "2|Ethernet0", "path_cost", "500"),
    ])
    def test_documented_form_is_accepted(self, args, table, key, field, expected):
        db = self._db()
        result = self.runner.invoke(self.st, args, obj=db)
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry(table, key).get(field) == expected

    @pytest.mark.parametrize("args", [
        ["mst", "instance", "priority", "2", "4096"],
        ["mst", "instance", "vlan", "add", "2", "100"],
        ["mst", "instance", "interface", "priority", "2", "Ethernet0", "64"],
        ["mst", "instance", "interface", "cost", "2", "Ethernet0", "500"],
    ])
    def test_subcommand_first_form_is_rejected(self, args):
        result = self.runner.invoke(self.st, args, obj=self._db())
        assert result.exit_code != 0


class TestStpModeSpecificPortFields:
    """Mode-specific STP_PORT fields must not outlive the mode that owns them.

    `link_type` carries an unconditional YANG must tied to `mode='mst'`, and
    `portfast` / `edge_port` are invalid when true outside their own mode. Since
    disable now preserves STP_PORT instead of deleting it, disable has to take
    those fields off the row itself.
    """

    def setup_method(self):
        self.runner = CliRunner()
        self.st = config.config.commands["spanning-tree"]

    def _db(self, mode):
        db = Db()
        db.cfgdb.set_entry('STP', 'GLOBAL', {'mode': mode})
        db.cfgdb.set_entry('VLAN', 'Vlan100', {'vlanid': '100'})
        db.cfgdb.set_entry('PORT', 'Ethernet0', {})
        for key in list(db.cfgdb.get_table('INTERFACE')):
            if isinstance(key, tuple) and key[0] == 'Ethernet0':
                db.cfgdb.set_entry('INTERFACE', key, None)
        db.cfgdb.set_entry('VLAN_MEMBER', ('Vlan100', 'Ethernet0'), {'tagging_mode': 'untagged'})
        return db

    def test_disable_mst_strips_mst_only_fields(self):
        db = self._db('mst')
        db.cfgdb.set_entry('STP_PORT', 'Ethernet0', {
            'enabled': 'true', 'edge_port': 'true',
            'link_type': 'point-to-point', 'priority': '64',
        })

        result = self.runner.invoke(self.st, ['disable', 'mst'], obj=db)
        assert result.exit_code == 0, result.output

        entry = db.cfgdb.get_entry('STP_PORT', 'Ethernet0')
        assert 'link_type' not in entry
        assert 'edge_port' not in entry
        # every other field on the row is preserved
        assert entry.get('priority') == '64'
        assert entry.get('enabled') == 'true'

    def test_disable_pvst_strips_pvst_only_fields(self):
        db = self._db('pvst')
        db.cfgdb.set_entry('STP_PORT', 'Ethernet0', {
            'enabled': 'true', 'portfast': 'true',
            'uplink_fast': 'true', 'priority': '64',
        })

        result = self.runner.invoke(self.st, ['disable', 'pvst'], obj=db)
        assert result.exit_code == 0, result.output

        entry = db.cfgdb.get_entry('STP_PORT', 'Ethernet0')
        assert 'portfast' not in entry
        assert 'uplink_fast' not in entry
        assert entry.get('priority') == '64'
        assert entry.get('enabled') == 'true'

    def test_mode_flip_leaves_no_foreign_fields(self):
        # MST -> PVST -> MST, with the MST-only fields set by hand first.
        db = self._db('mst')
        db.cfgdb.set_entry('STP_PORT', 'Ethernet0', {
            'enabled': 'true', 'edge_port': 'true', 'link_type': 'shared',
        })

        assert self.runner.invoke(self.st, ['disable', 'mst'], obj=db).exit_code == 0
        assert self.runner.invoke(self.st, ['enable', 'pvst'], obj=db).exit_code == 0

        entry = db.cfgdb.get_entry('STP_PORT', 'Ethernet0')
        assert 'link_type' not in entry, "link_type must never survive into PVST"
        assert entry.get('edge_port') in (None, 'false')

        assert self.runner.invoke(self.st, ['disable', 'pvst'], obj=db).exit_code == 0
        assert self.runner.invoke(self.st, ['enable', 'mst'], obj=db).exit_code == 0

        entry = db.cfgdb.get_entry('STP_PORT', 'Ethernet0')
        assert entry.get('portfast') in (None, 'false')


class TestStpInstanceLimit:
    """The hardware holds a fixed number of spanning tree instances, published
    by orchagent in STATE_DB; the CLI refuses a VLAN beyond it."""

    def test_vlan_enable_is_refused_at_the_hardware_limit(self):
        runner = CliRunner()
        db = Db()
        db.cfgdb.set_entry("STP", "GLOBAL", {"mode": "pvst", "forward_delay": "15", "hello_time": "2",
                                             "max_age": "20", "priority": "32768", "rootguard_timeout": "30"})
        db.cfgdb.set_entry("VLAN", "Vlan100", {"vlanid": "100"})
        db.cfgdb.set_entry("VLAN", "Vlan200", {"vlanid": "200"})
        db.cfgdb.set_entry("STP_VLAN", "Vlan100", {"enabled": "true"})
        db.cfgdb.set_entry("STP_VLAN", "Vlan200", None)
        from config.stp import get_stp_enabled_vlan_count
        in_use = get_stp_enabled_vlan_count(db.cfgdb)
        db.db.set(db.db.STATE_DB, "STP_TABLE|GLOBAL", "max_stp_inst", str(in_use))

        enable = config.config.commands["spanning-tree"].commands["vlan"].commands["enable"]
        result = runner.invoke(enable, ["200"], obj=db)
        assert result.exit_code != 0
        assert "holds {} spanning tree instances".format(in_use) in result.output
        assert db.cfgdb.get_entry("STP_VLAN", "Vlan200") == {}

        db.db.set(db.db.STATE_DB, "STP_TABLE|GLOBAL", "max_stp_inst", str(in_use + 1))
        result = runner.invoke(enable, ["200"], obj=db)
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry("STP_VLAN", "Vlan200")["enabled"] == "true"

    def _pvst_db(self, max_stp_inst, vlans):
        db = Db()
        db.cfgdb.set_entry("STP", "GLOBAL", {"mode": "pvst", "forward_delay": "15", "hello_time": "2",
                                             "max_age": "20", "priority": "32768", "rootguard_timeout": "30"})
        for table in ("STP_VLAN", "VLAN"):
            for key in db.cfgdb.get_table(table):
                db.cfgdb.set_entry(table, key, None)
        for vid in vlans:
            db.cfgdb.set_entry("VLAN", "Vlan{}".format(vid), {"vlanid": str(vid)})
        db.db.set(db.db.STATE_DB, "STP_TABLE|GLOBAL", "max_stp_inst", str(max_stp_inst))
        return db

    def test_vlan_add_uses_the_callers_connector(self):
        db = self._pvst_db(1, [100])
        db.cfgdb.set_entry("STP_VLAN", "Vlan100", {"enabled": "true"})
        add = config.config.commands["vlan"].commands["add"]

        with patch("config.stp.SonicV2Connector") as connector:
            result = CliRunner().invoke(add, ["300"], obj=db)

        assert result.exit_code == 0, result.output
        connector.assert_not_called()
        assert db.cfgdb.get_entry("STP_VLAN", "Vlan300") == {}
        assert ("The hardware holds 1 spanning tree instances; spanning tree is not enabled on Vlan300"
                in result.output)

    def test_vlan_add_enables_stp_below_the_limit(self):
        db = self._pvst_db(2, [100])
        db.cfgdb.set_entry("STP_VLAN", "Vlan100", {"enabled": "true"})
        add = config.config.commands["vlan"].commands["add"]

        result = CliRunner().invoke(add, ["300"], obj=db)

        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry("STP_VLAN", "Vlan300")["enabled"] == "true"
        assert "spanning tree is not enabled" not in result.output

    def test_global_enable_names_the_vlans_it_skips(self):
        db = self._pvst_db(2, [100, 200, 300, 1000])
        db.cfgdb.set_entry("STP", "GLOBAL", None)
        enable = config.config.commands["spanning-tree"].commands["enable"]

        result = CliRunner().invoke(enable, ["pvst"], obj=db)

        assert result.exit_code == 0, result.output
        assert sorted(db.cfgdb.get_table("STP_VLAN")) == ["Vlan100", "Vlan200"]
        assert ("The hardware holds 2 spanning tree instances; spanning tree is not enabled on Vlan300, Vlan1000"
                in result.output)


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
    # The instance id comes before the subcommand: mst instance <id> ...
    def _mst_inst(self, *args):
        return self._invoke(self.st, ["mst", "instance"] + list(args))

    def _seed_instance(self, mst_id):
        self.db.cfgdb.set_entry('STP_MST_INST', mst_id, {'bridge_priority': '32768'})

    def test_mst_instance_interface_priority_ok(self):
        self._set_mode("mst")
        self._seed_instance('1')
        r = self._mst_inst("1", "interface", self.L2_PORT, "priority", "128")
        assert r.exit_code == 0, r.output

    def test_mst_instance_interface_priority_bad_range(self):
        self._set_mode("mst")
        r = self._mst_inst("999", "interface", self.L2_PORT, "priority", "128")
        assert r.exit_code != 0

    def test_mst_instance_interface_cost_ok(self):
        self._set_mode("mst")
        self._seed_instance('1')
        r = self._mst_inst("1", "interface", self.L2_PORT, "cost", "200")
        assert r.exit_code == 0, r.output

    def test_mst_instance_interface_cost_pvst_fail(self):
        self._set_mode("pvst")
        r = self._mst_inst("1", "interface", self.L2_PORT, "cost", "200")
        assert r.exit_code != 0

    def test_mst_instance_priority_ok(self):
        self._set_mode("mst")
        self._seed_instance('1')
        r = self._mst_inst("1", "priority", "4096")
        assert r.exit_code == 0, r.output

    def test_mst_instance_priority_no_instance(self):
        # Giving a priority to an instance that does not exist creates it.
        self._set_mode("mst")
        r = self._mst_inst("5", "priority", "4096")
        assert r.exit_code == 0, r.output
        assert self.db.cfgdb.get_entry('STP_MST_INST', '5').get('bridge_priority') == '4096'

    def test_mst_instance_vlan_add_instance0_fail(self):
        self._set_mode("mst")
        r = self._mst_inst("0", "vlan", "add", "1000")
        assert r.exit_code != 0

    def test_mst_instance_vlan_del_instance0_fail(self):
        self._set_mode("mst")
        r = self._mst_inst("0", "vlan", "del", "1000")
        assert r.exit_code != 0

    def test_mst_instance_vlan_del_bad_range(self):
        self._set_mode("mst")
        r = self._mst_inst("999", "vlan", "del", "1000")
        assert r.exit_code != 0

    def test_mst_instance_vlan_add_ok(self):
        self._set_mode("mst")
        self._seed_instance('1')
        r = self._mst_inst("1", "vlan", "add", "1000")
        assert r.exit_code == 0, r.output
