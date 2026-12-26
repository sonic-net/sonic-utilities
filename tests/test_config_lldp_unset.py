import pytest
from click.testing import CliRunner
from unittest.mock import patch

from utilities_common.db import Db

import config.lldp as lldp_config


GLOBAL_ENTRY = {
    "hello_time": "20",
    "multiplier": "3",
    "system_name": "lldp-test",
    "system_description": "test description",
    "supp_mgmt_address_tlv": "false",
    "supp_system_capabilities_tlv": "true",
    "enabled": "false",
    "mode": "RECEIVE",
}


@pytest.fixture
def db():
    db = Db()
    # The mocked connectors keep separate stores, unlike Redis. Send the
    # pipelined writes to the store the test reads.
    db.cfgdb_pipe = db.cfgdb
    return db


@pytest.fixture(autouse=True)
def skip_yang_validation():
    """The YANG model is exercised by sonic-yang-models tests; only the CLI is tested here"""
    with patch.object(lldp_config, "validate_config_or_raise") as validate:
        yield validate


def _set_global(db, entry=None):
    db.cfgdb.set_entry("LLDP", "GLOBAL", dict(GLOBAL_ENTRY if entry is None else entry))


def test_global_unset_single_field(db):
    _set_global(db)
    result = CliRunner().invoke(lldp_config.lldp_global_unset, ["system-name"], obj=db)
    assert result.exit_code == 0
    expected = dict(GLOBAL_ENTRY)
    expected.pop("system_name")
    assert db.cfgdb.get_entry("LLDP", "GLOBAL") == expected


def test_global_unset_multiple_fields(db):
    _set_global(db)
    result = CliRunner().invoke(lldp_config.lldp_global_unset,
                                ["hello-time", "multiplier", "mode", "enabled"], obj=db)
    assert result.exit_code == 0
    entry = db.cfgdb.get_entry("LLDP", "GLOBAL")
    for field in ("hello_time", "multiplier", "mode", "enabled"):
        assert field not in entry
    assert entry["system_name"] == "lldp-test"


def test_global_unset_every_field_deletes_entry(db):
    _set_global(db)
    result = CliRunner().invoke(lldp_config.lldp_global_unset,
                                sorted(lldp_config.LLDP_GLOBAL_FIELDS), obj=db)
    assert result.exit_code == 0
    assert not db.cfgdb.get_entry("LLDP", "GLOBAL")


def test_global_unset_field_not_set_is_ignored(db, skip_yang_validation):
    _set_global(db, {"hello_time": "20"})
    result = CliRunner().invoke(lldp_config.lldp_global_unset, ["system-name"], obj=db)
    assert result.exit_code == 0
    assert db.cfgdb.get_entry("LLDP", "GLOBAL") == {"hello_time": "20"}
    skip_yang_validation.assert_not_called()


def test_global_unset_without_entry_is_ignored(db):
    result = CliRunner().invoke(lldp_config.lldp_global_unset, ["mode"], obj=db)
    assert result.exit_code == 0
    assert not db.cfgdb.get_entry("LLDP", "GLOBAL")


def test_global_unset_invalid_field(db):
    _set_global(db)
    result = CliRunner().invoke(lldp_config.lldp_global_unset, ["bogus"], obj=db)
    assert result.exit_code != 0
    assert db.cfgdb.get_entry("LLDP", "GLOBAL") == GLOBAL_ENTRY


def test_global_unset_requires_field(db):
    result = CliRunner().invoke(lldp_config.lldp_global_unset, [], obj=db)
    assert result.exit_code != 0


def test_global_unset_yang_validation_failure(db):
    _set_global(db)
    with patch.object(lldp_config, "validate_config_or_raise", side_effect=Exception("invalid")):
        result = CliRunner().invoke(lldp_config.lldp_global_unset, ["mode"], obj=db)
    assert result.exit_code != 0
    assert "invalid" in result.output
    assert db.cfgdb.get_entry("LLDP", "GLOBAL") == GLOBAL_ENTRY


def test_global_reset(db):
    _set_global(db)
    result = CliRunner().invoke(lldp_config.lldp_global_reset, [], obj=db)
    assert result.exit_code == 0
    assert not db.cfgdb.get_entry("LLDP", "GLOBAL")


def test_global_reset_without_entry(db):
    result = CliRunner().invoke(lldp_config.lldp_global_reset, [], obj=db)
    assert result.exit_code == 0


def test_port_unset_mode(db):
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet0", {"enabled": "true", "mode": "RECEIVE"})
    result = CliRunner().invoke(lldp_config.lldp_port_unset, ["Ethernet0", "--mode"], obj=db)
    assert result.exit_code == 0
    assert db.cfgdb.get_entry("LLDP_PORT", "Ethernet0") == {"enabled": "true"}


def test_port_unset_all_fields_deletes_entry(db):
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet0", {"enabled": "false", "mode": "RECEIVE"})
    result = CliRunner().invoke(lldp_config.lldp_port_unset,
                                ["Ethernet0", "--enabled", "--mode"], obj=db)
    assert result.exit_code == 0
    assert not db.cfgdb.get_entry("LLDP_PORT", "Ethernet0")


def test_port_unset_requires_option(db):
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet0", {"enabled": "false"})
    result = CliRunner().invoke(lldp_config.lldp_port_unset, ["Ethernet0"], obj=db)
    assert result.exit_code != 0
    assert "No field to unset" in result.output
    assert db.cfgdb.get_entry("LLDP_PORT", "Ethernet0") == {"enabled": "false"}


def test_port_unset_unknown_port(db):
    result = CliRunner().invoke(lldp_config.lldp_port_unset, ["Ethernet99", "--mode"], obj=db)
    assert result.exit_code != 0
    assert "does not exist" in result.output


def _populate_all(db):
    _set_global(db)
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet0", {"enabled": "false"})
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet4", {"mode": "RECEIVE"})
    db.cfgdb.set_entry("LLDP_CUSTOM_TLV", "tlv1",
                       {"type": "127", "oui": "00:90:69", "oui_subtype": "1"})
    db.cfgdb.set_entry("LLDP_CUSTOM_TLV", "tlv2",
                       {"type": "127", "oui": "00:90:69", "oui_subtype": "2", "value": "aabb"})


def test_reset_all(db, skip_yang_validation):
    _populate_all(db)
    result = CliRunner().invoke(lldp_config.lldp_reset, ["--yes"], obj=db)
    assert result.exit_code == 0
    assert not db.cfgdb.get_entry("LLDP", "GLOBAL")
    assert not db.cfgdb.get_table("LLDP_PORT")
    assert not db.cfgdb.get_table("LLDP_CUSTOM_TLV")
    skip_yang_validation.assert_called_once()


def test_reset_all_keeps_other_tables(db):
    _populate_all(db)
    db.cfgdb.set_entry("DEVICE_METADATA", "localhost", {"hostname": "sonic"})
    result = CliRunner().invoke(lldp_config.lldp_reset, ["--yes"], obj=db)
    assert result.exit_code == 0
    assert db.cfgdb.get_entry("DEVICE_METADATA", "localhost") == {"hostname": "sonic"}


def test_reset_all_without_config(db, skip_yang_validation):
    result = CliRunner().invoke(lldp_config.lldp_reset, ["--yes"], obj=db)
    assert result.exit_code == 0
    skip_yang_validation.assert_not_called()


def test_reset_all_yang_validation_failure(db):
    _populate_all(db)
    with patch.object(lldp_config, "validate_config_or_raise", side_effect=Exception("invalid")):
        result = CliRunner().invoke(lldp_config.lldp_reset, ["--yes"], obj=db)
    assert result.exit_code != 0
    assert "invalid" in result.output
    assert db.cfgdb.get_entry("LLDP", "GLOBAL") == GLOBAL_ENTRY
    assert len(db.cfgdb.get_table("LLDP_PORT")) == 2
    assert len(db.cfgdb.get_table("LLDP_CUSTOM_TLV")) == 2


@pytest.mark.parametrize("answer, kept", [("n\n", True), ("\n", True), ("y\n", False)])
def test_reset_all_asks_for_confirmation(db, answer, kept):
    _populate_all(db)
    result = CliRunner().invoke(lldp_config.lldp_reset, [], obj=db, input=answer)
    assert "Do you wish to continue?" in result.output
    assert (result.exit_code != 0) == kept
    assert bool(db.cfgdb.get_entry("LLDP", "GLOBAL")) == kept
    assert bool(db.cfgdb.get_table("LLDP_CUSTOM_TLV")) == kept


def test_reset_all_is_a_single_write(db):
    _populate_all(db)
    with patch.object(db.cfgdb_pipe, "mod_config") as mod_config, \
            patch.object(db.cfgdb, "set_entry") as set_entry:
        result = CliRunner().invoke(lldp_config.lldp_reset, ["-y"], obj=db)
    assert result.exit_code == 0
    set_entry.assert_not_called()
    mod_config.assert_called_once_with({
        "LLDP": {"GLOBAL": None},
        "LLDP_PORT": {"Ethernet0": None, "Ethernet4": None},
        "LLDP_CUSTOM_TLV": {"tlv1": None, "tlv2": None},
    })
