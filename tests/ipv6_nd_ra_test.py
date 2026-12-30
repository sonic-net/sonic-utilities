import os
from unittest import mock

import pytest
from click.testing import CliRunner

import config.main as config
import show.main as show
from utilities_common.db import Db


class TestIPv6NdRa(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")

    def _nd(self):
        return config.config.commands["interface"].commands["ipv6"].commands["nd"]

    def _prefix_add(self):
        return self._nd().commands["prefix"].commands["add"]

    def _prefix_del(self):
        return self._nd().commands["prefix"].commands["del"]

    # ---- scalar RA options ----

    def test_reachable_time_set_and_clear(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0", "5000"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_reachable_time") == "5000"

        # omit value clears it
        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_reachable_time" not in entry

    def test_reachable_time_out_of_range(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0", "0"], obj=obj)
        assert result.exit_code != 0

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0", "3600001"], obj=obj)
        assert result.exit_code != 0

    def test_managed_config_flag(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["managed-config-flag"], ["Ethernet0", "enable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_managed_config_flag") == "true"

        result = runner.invoke(self._nd().commands["managed-config-flag"], ["Ethernet0", "disable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_managed_config_flag") == "false"

        result = runner.invoke(self._nd().commands["managed-config-flag"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_managed_config_flag" not in entry

    def test_other_config_flag(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["other-config-flag"], ["Ethernet0", "enable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_other_config_flag") == "true"

        result = runner.invoke(self._nd().commands["other-config-flag"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_other_config_flag" not in entry

    def test_ra_interval(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-interval"], ["Ethernet0", "600"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_interval") == "600"

        result = runner.invoke(self._nd().commands["ra-interval"], ["Ethernet0", "1801"], obj=obj)
        assert result.exit_code != 0

    def test_ra_interval_msec(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-interval-msec"], ["Ethernet0", "1000"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_interval_msec") == "1000"

        result = runner.invoke(self._nd().commands["ra-interval-msec"], ["Ethernet0", "69"], obj=obj)
        assert result.exit_code != 0

    def test_ra_lifetime(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-lifetime"], ["Ethernet0", "0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_lifetime") == "0"

        result = runner.invoke(self._nd().commands["ra-lifetime"], ["Ethernet0", "9001"], obj=obj)
        assert result.exit_code != 0

    def test_ra_hop_limit(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-hop-limit"], ["Ethernet0", "64"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_hop_limit") == "64"

        result = runner.invoke(self._nd().commands["ra-hop-limit"], ["Ethernet0", "256"], obj=obj)
        assert result.exit_code != 0

    def test_ra_retrans_interval(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-retrans-interval"], ["Ethernet0", "1000"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_retrans_interval") == "1000"

    def test_ra_router_preference(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-router-preference"], ["Ethernet0", "high"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_router_preference") == "high"

        result = runner.invoke(self._nd().commands["ra-router-preference"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_router_preference" not in entry

        result = runner.invoke(self._nd().commands["ra-router-preference"], ["Ethernet0", "invalid"], obj=obj)
        assert result.exit_code != 0

    def test_ra_mtu(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-mtu"], ["Ethernet0", "1500"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_mtu") == "1500"

        result = runner.invoke(self._nd().commands["ra-mtu"], ["Ethernet0", "0"], obj=obj)
        assert result.exit_code != 0

    def test_ra_adv_interval_option(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-adv-interval-option"], ["Ethernet0", "enable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_adv_interval_option") == "true"

        result = runner.invoke(self._nd().commands["ra-adv-interval-option"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_adv_interval_option" not in entry

    def test_ra_fast_retrans(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-fast-retrans"], ["Ethernet0", "disable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_fast_retrans") == "false"

        result = runner.invoke(self._nd().commands["ra-fast-retrans"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_ra_fast_retrans" not in entry

    def test_suppress_ra(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["suppress-ra"], ["Ethernet0", "enable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_suppress_ra") == "true"

        result = runner.invoke(self._nd().commands["suppress-ra"], ["Ethernet0", "disable"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_suppress_ra") == "false"

        result = runner.invoke(self._nd().commands["suppress-ra"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_suppress_ra" not in entry

    def test_suppress_ra_invalid_state(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["suppress-ra"], ["Ethernet0", "invalid"], obj=obj)
        assert result.exit_code != 0

    def test_scalar_command_on_portchannel_and_vlan(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["PortChannel0001", "1000"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("PORTCHANNEL_INTERFACE", "PortChannel0001")
        assert entry.get("nd_reachable_time") == "1000"

        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan1000", "1000"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("VLAN_INTERFACE", "Vlan1000")
        assert entry.get("nd_reachable_time") == "1000"

    def test_scalar_command_on_invalid_interface(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet500", "1000"], obj=obj)
        assert result.exit_code != 0

        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4093", "1000"], obj=obj)
        assert result.exit_code != 0

    def test_scalar_command_on_vlan_subinterface(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.10", "1000"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Ethernet0.10")
        assert entry.get("nd_reachable_time") == "1000"
        assert entry.get("admin_status") == "up"
        assert "Ethernet0.10" not in db.cfgdb.get_keys("INTERFACE")

        result = runner.invoke(self._nd().commands["reachable-time"], ["Eth36.10", "2000"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Eth36.10")
        assert entry.get("nd_reachable_time") == "2000"
        assert entry.get("vrf_name") == "Vrf1"

        result = runner.invoke(self._nd().commands["reachable-time"], ["Po0001.10", "3000"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Po0001.10")
        assert entry.get("nd_reachable_time") == "3000"

    def test_command_rejected_on_nonexistent_subinterface(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.99", "1000"], obj=obj)
        assert result.exit_code != 0
        assert "invalid" in result.output

        result = runner.invoke(self._prefix_add(), ["PortChannel0001.10", "2001:db8::/64"], obj=obj)
        assert result.exit_code != 0
        assert "invalid" in result.output
        assert not self._prefix_row_exists(
            db, "PORTCHANNEL_INTERFACE_ND_PREFIX", ("PortChannel0001.10", "2001:db8::/64"))
        assert not self._prefix_row_exists(
            db, "VLAN_SUB_INTERFACE_ND_PREFIX", ("PortChannel0001.10", "2001:db8::/64"))

    def test_command_rejected_on_portchannel_member(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet112", "1000"], obj=obj)
        assert result.exit_code != 0
        assert "member of portchannel" in result.output

    def test_command_rejected_on_vlan_member(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet4", "1000"], obj=obj)
        assert result.exit_code != 0
        assert "member of vlan" in result.output

    def test_ra_interval_and_msec_are_mutually_clearing(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-interval"], ["Ethernet0", "600"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_interval") == "600"

        result = runner.invoke(self._nd().commands["ra-interval-msec"], ["Ethernet0", "1000"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_interval_msec") == "1000"
        assert "nd_ra_interval" not in entry

        result = runner.invoke(self._nd().commands["ra-interval"], ["Ethernet0", "900"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert entry.get("nd_ra_interval") == "900"
        assert "nd_ra_interval_msec" not in entry

    def test_ra_lifetime_rejected_when_less_than_interval(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-interval"], ["Ethernet0", "600"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(self._nd().commands["ra-lifetime"], ["Ethernet0", "300"], obj=obj)
        assert result.exit_code != 0
        assert "must be 0 or >=" in result.output

    # ---- prefix RA options ----

    def test_prefix_no_advertise(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8::/64", "--no-advertise"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8::/64"))
        assert entry.get("nd_prefix_no_advertise") == "true"
        assert "nd_prefix_valid_lifetime" not in entry

    def test_prefix_with_lifetimes_and_flags(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:1::/64",
                                "--valid-lifetime", "3600",
                                "--preferred-lifetime", "1800",
                                "--router-address",
                                "--off-link",
                                "--no-autoconfig"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:1::/64"))
        assert entry.get("nd_prefix_valid_lifetime") == "3600"
        assert entry.get("nd_prefix_preferred_lifetime") == "1800"
        assert entry.get("nd_prefix_router_address") == "true"
        assert entry.get("nd_prefix_off_link") == "true"
        assert entry.get("disable_autoconfiguration") == "true"
        assert "nd_prefix_no_advertise" not in entry or \
               entry.get("nd_prefix_no_advertise") != "true"

    def test_prefix_no_advertise_mutually_exclusive_with_other_opts(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:2::/64",
                                "--no-advertise", "--valid-lifetime", "3600"], obj=obj)
        assert result.exit_code != 0
        assert "cannot be combined" in result.output

    def test_prefix_other_opts_transition_from_no_advertise_to_advertise(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:3::/64", "--no-advertise"], obj=obj)
        assert result.exit_code == 0

        # Supplying an advertised option implicitly clears no-advertise.
        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:3::/64", "--valid-lifetime", "3600",
                                "--preferred-lifetime", "1800"], obj=obj)
        assert result.exit_code == 0

        entry = db.cfgdb.get_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:3::/64"))
        assert entry.get("nd_prefix_no_advertise") != "true"
        assert entry.get("nd_prefix_valid_lifetime") == "3600"

    def test_prefix_remove(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:4::/64",
                                "--valid-lifetime", "3600", "--preferred-lifetime", "1800"], obj=obj)
        assert result.exit_code == 0
        assert db.cfgdb.get_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:4::/64"))

        result = runner.invoke(self._prefix_del(),
                               ["Ethernet0", "2001:db8:4::/64"], obj=obj)
        assert result.exit_code == 0
        assert not db.cfgdb.get_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:4::/64"))

    def test_prefix_remove_nonexistent_fails(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_del(),
                               ["Ethernet0", "2001:db8:5::/64"], obj=obj)
        assert result.exit_code != 0
        assert "is not configured" in result.output

    def test_prefix_rejects_ipv4(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "10.0.0.0/24", "--no-advertise"], obj=obj)
        assert result.exit_code != 0
        assert "must be an IPv6 prefix" in result.output

    def test_prefix_rejects_invalid_prefix(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "not-a-prefix", "--no-advertise"], obj=obj)
        assert result.exit_code != 0

    def test_prefix_rejects_preferred_greater_than_valid(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:4::/64",
                                "--valid-lifetime", "1800",
                                "--preferred-lifetime", "3600"], obj=obj)
        assert result.exit_code != 0
        assert "cannot be greater than valid lifetime" in result.output

    def test_prefix_rejects_preferred_greater_than_existing_valid(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:5::/64", "--valid-lifetime", "1800",
                                "--preferred-lifetime", "900"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:5::/64", "--preferred-lifetime", "3600"], obj=obj)
        assert result.exit_code != 0
        assert "cannot be greater than valid lifetime" in result.output

    def test_prefix_accepts_preferred_within_existing_valid(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:6::/64", "--valid-lifetime", "3600",
                                "--preferred-lifetime", "3600"], obj=obj)
        assert result.exit_code == 0

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:6::/64", "--preferred-lifetime", "1800"], obj=obj)
        assert result.exit_code == 0
        entry = db.cfgdb.get_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:6::/64"))
        assert entry.get("nd_prefix_preferred_lifetime") == "1800"
        assert entry.get("nd_prefix_valid_lifetime") == "3600"

    def _prefix_row_exists(self, db, table, key):
        keys = db.cfgdb.get_keys(table)
        if key in keys:
            return True
        if isinstance(key, tuple):
            return "|".join(key) in keys
        return False

    def test_prefix_keys_only_add_and_del(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        key = ("Ethernet0", "2001:db8:7::/64")

        result = runner.invoke(self._prefix_add(), ["Ethernet0", "2001:db8:7::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert self._prefix_row_exists(db, "INTERFACE_ND_PREFIX", key)
        entry = db.cfgdb.get_entry("INTERFACE_ND_PREFIX", key)
        assert entry.get("nd_prefix_no_advertise") != "true"

        result = runner.invoke(self._prefix_del(), ["Ethernet0", "2001:db8:7::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert not self._prefix_row_exists(db, "INTERFACE_ND_PREFIX", key)

    def test_prefix_rejects_preferred_without_valid(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:8::/64", "--preferred-lifetime", "1800"], obj=obj)
        assert result.exit_code != 0
        assert "nd_prefix_valid_lifetime must be configured" in result.output

    def test_prefix_rejects_valid_without_preferred(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(),
                               ["Ethernet0", "2001:db8:8::/64", "--valid-lifetime", "3600"], obj=obj)
        assert result.exit_code != 0
        assert "nd_prefix_preferred_lifetime must be configured" in result.output
        assert not self._prefix_row_exists(db, "INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:8::/64"))

    def test_prefix_add_del_on_vlan_and_portchannel(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Vlan1000", "2001:db8:9::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert self._prefix_row_exists(db, "VLAN_INTERFACE_ND_PREFIX", ("Vlan1000", "2001:db8:9::/64"))

        result = runner.invoke(self._prefix_del(), ["Vlan1000", "2001:db8:9::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(self._prefix_add(), ["PortChannel0001", "2001:db8:a::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert self._prefix_row_exists(db, "PORTCHANNEL_INTERFACE_ND_PREFIX",
                                       ("PortChannel0001", "2001:db8:a::/64"))

        result = runner.invoke(self._prefix_del(), ["PortChannel0001", "2001:db8:a::/64"], obj=obj)
        assert result.exit_code == 0, result.output

    def test_prefix_add_del_on_vlan_subinterface(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Ethernet0.10", "2001:db8:20::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX",
                                       ("Ethernet0.10", "2001:db8:20::/64"))
        assert not self._prefix_row_exists(db, "INTERFACE_ND_PREFIX",
                                           ("Ethernet0.10", "2001:db8:20::/64"))
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Ethernet0.10")
        assert entry.get("admin_status") == "up"

        result = runner.invoke(self._prefix_del(), ["Ethernet0.10", "2001:db8:20::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert not self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX",
                                           ("Ethernet0.10", "2001:db8:20::/64"))
        assert "Ethernet0.10" in db.cfgdb.get_keys("VLAN_SUB_INTERFACE")

        result = runner.invoke(self._prefix_add(), ["Po0001.10", "2001:db8:21::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX",
                                       ("Po0001.10", "2001:db8:21::/64"))

        result = runner.invoke(self._prefix_del(), ["Po0001.10", "2001:db8:21::/64"], obj=obj)
        assert result.exit_code == 0, result.output

    def test_last_ip_remove_rejected_when_nd_prefix_configured(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Ethernet0", "2001:db8:b::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet0", "14.14.0.1/24"], obj=obj)
        assert result.exit_code != 0
        assert "IPv6 ND prefix configuration" in result.output
        assert self._prefix_row_exists(db, "INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:b::/64"))

    def test_last_ip_remove_rejected_when_nd_prefix_on_subinterface(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Ethernet0.10", "2001:db8:22::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["interface"].commands["ip"].commands["remove"],
                               ["Ethernet0.10", "10.11.12.13/24"], obj=obj)
        assert result.exit_code != 0
        assert "IPv6 ND prefix configuration" in result.output
        assert self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX",
                                       ("Ethernet0.10", "2001:db8:22::/64"))
        assert ('Ethernet0.10', '10.11.12.13/24') in db.cfgdb.get_table('VLAN_SUB_INTERFACE')

    def test_nd_clear_keeps_vlan_subinterface_row(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.10", "1000"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.10"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Ethernet0.10")
        assert "nd_reachable_time" not in entry
        assert entry.get("admin_status") == "up"

    def test_subinterface_del_removes_nd_config(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        sub_obj = {'db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Ethernet0.10", "2001:db8:23::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.10", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["subinterface"].commands["del"],
                               ["Ethernet0.10"], obj=sub_obj)
        assert result.exit_code == 0, result.output
        assert not self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX",
                                           ("Ethernet0.10", "2001:db8:23::/64"))
        assert "Ethernet0.10" not in db.cfgdb.get_keys("VLAN_SUB_INTERFACE")

    def test_vrf_unbind_does_not_restore_subinterface_nd(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        vrf_obj = {'config_db': db.cfgdb, 'namespace': db.db.namespace}
        prefix = ("Eth36.10", "2001:db8:30::/64")

        result = runner.invoke(self._nd().commands["reachable-time"], ["Eth36.10", "1000"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._prefix_add(), ["Eth36.10", "2001:db8:30::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["unbind"],
                               ["Eth36.10"], obj=vrf_obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Eth36.10")
        assert "vrf_name" not in entry
        assert "nd_reachable_time" not in entry
        assert entry.get("admin_status") == "up"
        assert entry.get("vlan") == "100"
        assert not self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX", prefix)

    def test_vnet_unbind_does_not_restore_subinterface_nd(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb, 'namespace': db.db.namespace}
        intf_obj = {'db': db.cfgdb, 'namespace': db.db.namespace}
        prefix = ("Ethernet0.102", "2001:db8:31::/64")

        db.cfgdb.set_entry("VXLAN_TUNNEL", "tunnel1", {"src_ip": "10.1.0.1", "dst_port": "4789"})
        result = runner.invoke(config.config.commands["vnet"].commands["add"],
                               ["Vnet_1000", "222", "tunnel1"], obj=db)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["subinterface"].commands["add"],
                               ["Ethernet0.102"], obj=intf_obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["bind"],
                               ["Ethernet0.102", "Vnet_1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.102", "1000"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._prefix_add(), ["Ethernet0.102", "2001:db8:31::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["interface"].commands["vrf"].commands["unbind"],
                               ["Ethernet0.102"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Ethernet0.102")
        assert "vnet_name" not in entry
        assert "nd_reachable_time" not in entry
        assert entry.get("admin_status") == "up"
        assert not self._prefix_row_exists(db, "VLAN_SUB_INTERFACE_ND_PREFIX", prefix)

    def test_nd_parent_stub_removed_after_last_prefix_del(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        assert "Vlan4000" not in db.cfgdb.get_keys("VLAN_INTERFACE")
        result = runner.invoke(self._prefix_add(), ["Vlan4000", "2001:db8:c::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Vlan4000" in db.cfgdb.get_keys("VLAN_INTERFACE")

        result = runner.invoke(self._prefix_del(), ["Vlan4000", "2001:db8:c::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Vlan4000" not in db.cfgdb.get_keys("VLAN_INTERFACE")

    def test_last_scalar_clear_removes_nd_only_parent_stub(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4000", "1000"], obj=obj)
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry("VLAN_INTERFACE", "Vlan4000").get("nd_reachable_time") == "1000"

        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4000"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Vlan4000" not in db.cfgdb.get_keys("VLAN_INTERFACE")

    def test_last_boolean_clear_removes_nd_only_parent_stub(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["managed-config-flag"], ["Vlan4000", "enable"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["managed-config-flag"], ["Vlan4000", "disable"], obj=obj)
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry("VLAN_INTERFACE", "Vlan4000").get("nd_managed_config_flag") == "false"
        assert "Vlan4000" in db.cfgdb.get_keys("VLAN_INTERFACE")

        result = runner.invoke(self._nd().commands["managed-config-flag"], ["Vlan4000"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Vlan4000" not in db.cfgdb.get_keys("VLAN_INTERFACE")

    def test_stub_removed_after_prefix_then_scalar_cleared(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Vlan4000", "2001:db8:10::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4000", "1000"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._prefix_del(), ["Vlan4000", "2001:db8:10::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Vlan4000" in db.cfgdb.get_keys("VLAN_INTERFACE")

        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4000"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Vlan4000" not in db.cfgdb.get_keys("VLAN_INTERFACE")

    def test_vlan_del_removes_nd_config(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(config.config.commands["vlan"].commands["add"], ["4093"], obj=db)
        assert result.exit_code == 0, result.output

        result = runner.invoke(self._prefix_add(), ["Vlan4093", "2001:db8:d::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4093", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["vlan"].commands["del"], ["4093"], obj=db)
        assert result.exit_code == 0, result.output
        assert not self._prefix_row_exists(db, "VLAN_INTERFACE_ND_PREFIX", ("Vlan4093", "2001:db8:d::/64"))
        assert "Vlan4093" not in db.cfgdb.get_keys("VLAN_INTERFACE")
        assert "Vlan4093" not in db.cfgdb.get_keys("VLAN")

    def test_vlan_del_keeps_nd_config_when_rejected(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["Vlan4000", "2001:db8:d::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan4000", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["vlan"].commands["del"], ["4000"], obj=db)
        assert result.exit_code != 0
        assert "members" in result.output
        assert self._prefix_row_exists(db, "VLAN_INTERFACE_ND_PREFIX", ("Vlan4000", "2001:db8:d::/64"))
        assert db.cfgdb.get_entry("VLAN_INTERFACE", "Vlan4000").get("nd_reachable_time") == "1000"

    def test_vlan_del_with_ip_keeps_nd_config(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Vlan1000", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["vlan"].commands["del"], ["1000"], obj=db)
        assert result.exit_code != 0
        assert "First remove IP addresses" in result.output
        assert db.cfgdb.get_entry("VLAN_INTERFACE", "Vlan1000").get("nd_reachable_time") == "1000"

    def test_portchannel_del_removes_nd_config(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        po_obj = {'db': db.cfgdb}

        result = runner.invoke(config.config.commands["portchannel"].commands["add"],
                               ["PortChannel0005"], obj=po_obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(self._prefix_add(), ["PortChannel0005", "2001:db8:e::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["PortChannel0005", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["portchannel"].commands["del"],
                               ["PortChannel0005"], obj=po_obj)
        assert result.exit_code == 0, result.output
        assert not self._prefix_row_exists(db, "PORTCHANNEL_INTERFACE_ND_PREFIX",
                                           ("PortChannel0005", "2001:db8:e::/64"))
        assert "PortChannel0005" not in db.cfgdb.get_keys("PORTCHANNEL_INTERFACE")
        assert "PortChannel0005" not in db.cfgdb.get_keys("PORTCHANNEL")

    def test_portchannel_del_keeps_nd_config_when_rejected(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        po_obj = {'db': db.cfgdb}

        result = runner.invoke(self._prefix_add(), ["PortChannel0001", "2001:db8:e::/64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["PortChannel0001", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(config.config.commands["portchannel"].commands["del"],
                               ["PortChannel0001"], obj=po_obj)
        assert result.exit_code != 0
        assert "members" in result.output
        assert self._prefix_row_exists(db, "PORTCHANNEL_INTERFACE_ND_PREFIX",
                                       ("PortChannel0001", "2001:db8:e::/64"))
        assert db.cfgdb.get_entry("PORTCHANNEL_INTERFACE", "PortChannel0001").get("nd_reachable_time") == "1000"

    def _link_local_enable(self):
        return config.config.commands["interface"].commands["ipv6"].commands["enable"].commands["use-link-local-only"]

    def _link_local_disable(self):
        return config.config.commands["interface"].commands["ipv6"].commands["disable"].commands["use-link-local-only"]

    def _patch_show_db(self, db, unix_socket_args=None):
        class _Cfg(object):
            def __init__(self, namespace=None, use_unix_socket_path=False):
                if unix_socket_args is not None:
                    unix_socket_args.append(use_unix_socket_path)

            def connect(self):
                pass

            def get_table(self, table):
                return db.cfgdb.get_table(table)

        return mock.patch("show.main.ConfigDBConnector", _Cfg)

    def test_link_local_disable_without_nd_removes_parent(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._link_local_enable(), ["Ethernet36"], obj=obj)
        assert result.exit_code == 0, result.output
        assert db.cfgdb.get_entry("INTERFACE", "Ethernet36").get("ipv6_use_link_local_only") == "enable"

        result = runner.invoke(self._link_local_disable(), ["Ethernet36"], obj=obj)
        assert result.exit_code == 0, result.output
        assert "Ethernet36" not in db.cfgdb.get_keys("INTERFACE")

    def test_link_local_disable_keeps_nd_scalars(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._link_local_enable(), ["Ethernet36"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet36", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(self._link_local_disable(), ["Ethernet36"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet36")
        assert entry.get("nd_reachable_time") == "1000"
        assert "ipv6_use_link_local_only" not in entry

    def test_link_local_disable_keeps_nd_prefix(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._link_local_enable(), ["Ethernet36"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._prefix_add(), ["Ethernet36", "2001:db8:11::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        result = runner.invoke(self._link_local_disable(), ["Ethernet36"], obj=obj)
        assert result.exit_code == 0, result.output
        assert self._prefix_row_exists(db, "INTERFACE_ND_PREFIX", ("Ethernet36", "2001:db8:11::/64"))
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet36")
        assert "ipv6_use_link_local_only" not in entry
        assert "Ethernet36" in db.cfgdb.get_keys("INTERFACE")

    def test_link_local_disable_keeps_vlan_subinterface_with_nd(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        for key in db.cfgdb.get_keys("VLAN_SUB_INTERFACE"):
            if isinstance(key, tuple) and key[0] == "Ethernet0.10":
                db.cfgdb.set_entry("VLAN_SUB_INTERFACE", key, None)
        db.cfgdb.mod_entry("VLAN_SUB_INTERFACE", "Ethernet0.10", {"ipv6_use_link_local_only": "enable"})
        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.10", "1000"], obj=obj)
        assert result.exit_code == 0, result.output

        config.set_ipv6_link_local_only_on_interface(
            db.cfgdb, db.cfgdb.get_table("VLAN_SUB_INTERFACE"), "VLAN_SUB_INTERFACE", "Ethernet0.10", "disable")
        entry = db.cfgdb.get_entry("VLAN_SUB_INTERFACE", "Ethernet0.10")
        assert "ipv6_use_link_local_only" not in entry
        assert entry.get("admin_status") == "up"
        assert entry.get("nd_reachable_time") == "1000"

    def test_show_ipv6_nd_interfaces_and_prefix(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0", "5000"], obj=obj)
        assert result.exit_code == 0
        result = runner.invoke(self._prefix_add(), ["Ethernet0", "2001:db8:f::/64"], obj=obj)
        assert result.exit_code == 0

        with self._patch_show_db(db):
            result = runner.invoke(show.cli.commands["ipv6"].commands["nd"].commands["interfaces"], ["Ethernet0"])
            assert result.exit_code == 0, result.output
            assert "Ethernet0" in result.output
            assert "5000" in result.output

            result = runner.invoke(show.cli.commands["ipv6"].commands["nd"].commands["prefix"], ["Ethernet0"])
            assert result.exit_code == 0, result.output
            assert "2001:db8:f::/64" in result.output

    def test_show_ipv6_nd_on_vlan_subinterface(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["reachable-time"], ["Ethernet0.10", "5000"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._prefix_add(), ["Ethernet0.10", "2001:db8:24::/64"], obj=obj)
        assert result.exit_code == 0, result.output

        with self._patch_show_db(db):
            result = runner.invoke(show.cli.commands["ipv6"].commands["nd"].commands["interfaces"],
                                   ["Ethernet0.10"])
            assert result.exit_code == 0, result.output
            assert "Ethernet0.10" in result.output
            assert "5000" in result.output

            result = runner.invoke(show.cli.commands["ipv6"].commands["nd"].commands["prefix"],
                                   ["Ethernet0.10"])
            assert result.exit_code == 0, result.output
            assert "2001:db8:24::/64" in result.output
            assert "Ethernet0.10" in result.output

    @pytest.mark.parametrize("uses_unix_socket", [True, False])
    def test_show_ipv6_nd_uses_cli_redis_transport(self, uses_unix_socket):
        runner = CliRunner()
        db = Db()
        unix_socket_args = []

        with self._patch_show_db(db, unix_socket_args), \
                mock.patch("show.main.cli_uses_unix_socket", return_value=uses_unix_socket):
            for command in ("interfaces", "prefix"):
                result = runner.invoke(show.cli.commands["ipv6"].commands["nd"].commands[command], [])
                assert result.exit_code == 0, result.output
        assert unix_socket_args == [uses_unix_socket, uses_unix_socket]

    # ---- YANG validation ----

    @mock.patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled",
                mock.Mock(return_value=True))
    def test_scalar_uses_validated_write(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        with mock.patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry") \
                as mock_mod_entry, \
                mock.patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_set_entry") \
                as mock_set_entry:
            result = runner.invoke(self._nd().commands["ra-hop-limit"], ["Ethernet0", "64"], obj=obj)
        assert result.exit_code == 0, result.output
        mock_set_entry.assert_not_called()
        mock_mod_entry.assert_called_once_with("INTERFACE", "Ethernet0", {"nd_ra_hop_limit": 64})

    @mock.patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled",
                mock.Mock(return_value=True))
    def test_prefix_modify_uses_validated_mod_entry_with_string_key(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        db.cfgdb.set_entry("INTERFACE_ND_PREFIX", ("Ethernet0", "2001:db8:30::/64"), {"NULL": "NULL"})

        with mock.patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry") \
                as mock_mod_entry:
            result = runner.invoke(self._prefix_add(),
                                   ["Ethernet0", "2001:db8:30::/64", "--off-link"], obj=obj)
        assert result.exit_code == 0, result.output
        mock_mod_entry.assert_called_once_with("INTERFACE_ND_PREFIX", "Ethernet0|2001:db8:30::/64",
                                               {"nd_prefix_off_link": "true"})

    def test_scalar_clear_keeps_other_fields(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-hop-limit"], ["Ethernet0", "64"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["ra-mtu"], ["Ethernet0", "1500"], obj=obj)
        assert result.exit_code == 0, result.output
        result = runner.invoke(self._nd().commands["ra-hop-limit"], ["Ethernet0"], obj=obj)
        assert result.exit_code == 0, result.output
        entry = db.cfgdb.get_entry("INTERFACE", "Ethernet0")
        assert "nd_ra_hop_limit" not in entry
        assert entry.get("nd_mtu") == "1500"

    @mock.patch("validated_config_db_connector.device_info.is_yang_config_validation_enabled",
                mock.Mock(return_value=True))
    @mock.patch("config.validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry",
                mock.Mock(side_effect=ValueError("must condition failed")))
    def test_scalar_rejected_by_yang_validation(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        result = runner.invoke(self._nd().commands["ra-hop-limit"], ["Ethernet0", "64"], obj=obj)
        assert result.exit_code != 0
        assert "Invalid ConfigDB. Error: must condition failed" in result.output
        assert "nd_ra_hop_limit" not in db.cfgdb.get_entry("INTERFACE", "Ethernet0")

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
