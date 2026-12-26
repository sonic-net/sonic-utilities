import pytest
from click.testing import CliRunner
from unittest.mock import patch

from utilities_common.db import Db

import config.lldp as lldp_config


@pytest.fixture
def db():
    return Db()


@pytest.fixture(autouse=True)
def skip_yang_validation():
    """The YANG model is exercised by sonic-yang-models tests; only the CLI is tested here"""
    with patch.object(lldp_config, "validate_config_or_raise"):
        yield


def test_normalize_oui():
    assert lldp_config.normalize_oui("00:90:69") == "00:90:69"
    assert lldp_config.normalize_oui("AA-BB-CC") == "aa:bb:cc"
    assert lldp_config.normalize_oui("009069") == "00:90:69"


@pytest.mark.parametrize("oui", ["0090", "00:90:69:01", "zz:90:69"])
def test_normalize_oui_invalid(oui):
    with pytest.raises(ValueError):
        lldp_config.normalize_oui(oui)


def test_normalize_hex_value():
    assert lldp_config.normalize_hex_value(None) == ""
    assert lldp_config.normalize_hex_value("") == ""
    assert lldp_config.normalize_hex_value("AA:bb") == "aabb"


@pytest.mark.parametrize("value", ["abc", "zz"])
def test_normalize_hex_value_invalid(value):
    with pytest.raises(ValueError):
        lldp_config.normalize_hex_value(value)


def test_lldp_custom_tlv_add_and_delete(db):
    runner = CliRunner()
    result = runner.invoke(lldp_config.lldp_custom_tlv_add,
                           ["vendor-serial", "00:90:69", "1", "AABB"], obj=db)
    assert result.exit_code == 0
    assert db.cfgdb.get_entry("LLDP_CUSTOM_TLV", "vendor-serial") == {
        "type": "127",
        "oui": "00:90:69",
        "oui_subtype": "1",
        "value": "aabb",
    }

    result = runner.invoke(lldp_config.lldp_custom_tlv_delete, ["vendor-serial"], obj=db)
    assert result.exit_code == 0
    assert not db.cfgdb.get_entry("LLDP_CUSTOM_TLV", "vendor-serial")


def test_lldp_custom_tlv_add_without_value_replaces_entry(db):
    runner = CliRunner()
    runner.invoke(lldp_config.lldp_custom_tlv_add, ["tlv1", "00:90:69", "1", "aabb"], obj=db)
    result = runner.invoke(lldp_config.lldp_custom_tlv_add, ["tlv1", "00:11:22", "2"], obj=db)
    assert result.exit_code == 0
    assert db.cfgdb.get_entry("LLDP_CUSTOM_TLV", "tlv1") == {
        "type": "127",
        "oui": "00:11:22",
        "oui_subtype": "2",
    }


def test_lldp_custom_tlv_add_invalid_oui(db):
    runner = CliRunner()
    result = runner.invoke(lldp_config.lldp_custom_tlv_add, ["bad", "0090", "1"], obj=db)
    assert result.exit_code != 0
    assert "OUI must be 3 bytes" in result.output
    assert not db.cfgdb.get_table("LLDP_CUSTOM_TLV")


def test_lldp_custom_tlv_add_invalid_value(db):
    runner = CliRunner()
    result = runner.invoke(lldp_config.lldp_custom_tlv_add, ["bad", "00:90:69", "1", "abc"], obj=db)
    assert result.exit_code != 0
    assert "even number of hex digits" in result.output
    assert not db.cfgdb.get_table("LLDP_CUSTOM_TLV")


def test_lldp_custom_tlv_add_invalid_subtype(db):
    runner = CliRunner()
    result = runner.invoke(lldp_config.lldp_custom_tlv_add, ["bad", "00:90:69", "256"], obj=db)
    assert result.exit_code != 0
    assert not db.cfgdb.get_table("LLDP_CUSTOM_TLV")


def test_lldp_custom_tlv_delete_unknown(db):
    runner = CliRunner()
    result = runner.invoke(lldp_config.lldp_custom_tlv_delete, ["nosuch"], obj=db)
    assert result.exit_code != 0
    assert "does not exist" in result.output


def test_lldp_custom_tlv_yang_validation_failure(db):
    runner = CliRunner()
    with patch.object(lldp_config, "validate_config_or_raise", side_effect=Exception("invalid")):
        result = runner.invoke(lldp_config.lldp_custom_tlv_add,
                               ["tlv1", "00:90:69", "1"], obj=db)
    assert result.exit_code != 0
    assert "invalid" in result.output
    assert not db.cfgdb.get_table("LLDP_CUSTOM_TLV")


def _invoke(command, args, db):
    return CliRunner().invoke(command, args, obj=db)


def _define(db, *names):
    for subtype, name in enumerate(names):
        assert _invoke(lldp_config.lldp_custom_tlv_add, [name, "00:11:22", str(subtype)], db).exit_code == 0


def _selected(db, table, key):
    return db.cfgdb.get_entry(table, key).get("custom_tlv_names")


def test_lldp_global_custom_tlv_add_and_delete(db):
    _define(db, "site", "rack")
    assert _invoke(lldp_config.lldp_global_custom_tlv_add, ["site", "rack", "site"], db).exit_code == 0
    assert _selected(db, "LLDP", "GLOBAL") == ["site", "rack"]

    assert _invoke(lldp_config.lldp_global_custom_tlv_delete, ["site"], db).exit_code == 0
    assert _selected(db, "LLDP", "GLOBAL") == ["rack"]

    assert _invoke(lldp_config.lldp_global_custom_tlv_delete, ["rack"], db).exit_code == 0
    assert not db.cfgdb.get_entry("LLDP", "GLOBAL")


def test_lldp_global_custom_tlv_keeps_other_fields(db):
    _define(db, "site")
    db.cfgdb.set_entry("LLDP", "GLOBAL", {"hello_time": "45"})
    assert _invoke(lldp_config.lldp_global_custom_tlv_add, ["site"], db).exit_code == 0
    assert _invoke(lldp_config.lldp_global_custom_tlv_delete, ["site"], db).exit_code == 0
    assert db.cfgdb.get_entry("LLDP", "GLOBAL") == {"hello_time": "45"}


def test_lldp_port_custom_tlv_add_and_delete(db):
    _define(db, "rack")
    assert _invoke(lldp_config.lldp_port_custom_tlv_add, ["Ethernet0", "rack"], db).exit_code == 0
    assert _selected(db, "LLDP_PORT", "Ethernet0") == ["rack"]

    assert _invoke(lldp_config.lldp_port_custom_tlv_delete, ["Ethernet0", "rack"], db).exit_code == 0
    assert not db.cfgdb.get_entry("LLDP_PORT", "Ethernet0")


def test_lldp_port_custom_tlv_accepts_interface_alias(db):
    _define(db, "rack")
    with patch.object(lldp_config.clicommon, "get_interface_naming_mode", return_value="alias"):
        result = _invoke(lldp_config.lldp_port_custom_tlv_add, ["etp1", "rack"], db)
    assert result.exit_code == 0
    assert _selected(db, "LLDP_PORT", "Ethernet0") == ["rack"]


@pytest.mark.parametrize("command, args", [
    ("lldp_global_custom_tlv_add", ["nosuch"]),
    ("lldp_port_custom_tlv_add", ["Ethernet0", "nosuch"]),
])
def test_lldp_select_undefined_custom_tlv(db, command, args):
    result = _invoke(getattr(lldp_config, command), args, db)
    assert result.exit_code != 0
    assert "Custom TLV nosuch does not exist" in result.output
    assert not db.cfgdb.get_table("LLDP_PORT")


def test_lldp_deselect_custom_tlv_which_is_not_selected(db):
    result = _invoke(lldp_config.lldp_port_custom_tlv_delete, ["Ethernet0", "rack"], db)
    assert result.exit_code != 0
    assert "is not selected on Ethernet0" in result.output


def test_lldp_custom_tlv_delete_while_selected(db):
    _define(db, "site")
    _invoke(lldp_config.lldp_global_custom_tlv_add, ["site"], db)
    _invoke(lldp_config.lldp_port_custom_tlv_add, ["Ethernet0", "site"], db)

    result = _invoke(lldp_config.lldp_custom_tlv_delete, ["site"], db)
    assert result.exit_code != 0
    assert "in use by LLDP|GLOBAL, LLDP_PORT|Ethernet0" in result.output
    assert db.cfgdb.get_entry("LLDP_CUSTOM_TLV", "site")


@pytest.mark.parametrize("oui", ["00:90:aa", "00:90:AA", "0090aa"])
def test_lldp_custom_tlv_add_duplicate_oui_subtype(db, oui):
    db.cfgdb.set_entry("LLDP_CUSTOM_TLV", "first", {"type": "127", "oui": "00:90:AA", "oui_subtype": "1"})
    result = _invoke(lldp_config.lldp_custom_tlv_add, ["second", oui, "1"], db)
    assert result.exit_code != 0
    assert "Custom TLV first already uses OUI 00:90:aa subtype 1" in result.output
    assert not db.cfgdb.get_entry("LLDP_CUSTOM_TLV", "second")


def test_lldp_custom_tlv_add_shared_oui_or_subtype(db):
    assert _invoke(lldp_config.lldp_custom_tlv_add, ["first", "00:90:69", "1"], db).exit_code == 0
    assert _invoke(lldp_config.lldp_custom_tlv_add, ["other-subtype", "00:90:69", "2"], db).exit_code == 0
    assert _invoke(lldp_config.lldp_custom_tlv_add, ["other-oui", "00:90:6a", "1"], db).exit_code == 0
    # Redefining a TLV with its own OUI and subtype is not a duplicate.
    assert _invoke(lldp_config.lldp_custom_tlv_add, ["first", "00:90:69", "1", "ab"], db).exit_code == 0
    assert db.cfgdb.get_entry("LLDP_CUSTOM_TLV", "first")["value"] == "ab"


def test_lldp_port_commands_accept_interface_alias(db):
    with patch.object(lldp_config.clicommon, "get_interface_naming_mode", return_value="alias"):
        assert _invoke(lldp_config.lldp_port_add, ["etp1", "--enabled", "false"], db).exit_code == 0
        assert db.cfgdb.get_entry("LLDP_PORT", "Ethernet0") == {"enabled": "false"}

        assert _invoke(lldp_config.lldp_port_update, ["etp1", "--mode", "RECEIVE"], db).exit_code == 0
        assert db.cfgdb.get_entry("LLDP_PORT", "Ethernet0") == {"enabled": "false", "mode": "RECEIVE"}

        assert _invoke(lldp_config.lldp_port_unset, ["etp1", "--mode"], db).exit_code == 0
        assert db.cfgdb.get_entry("LLDP_PORT", "Ethernet0") == {"enabled": "false"}

        assert _invoke(lldp_config.lldp_port_delete, ["etp1"], db).exit_code == 0
        assert not db.cfgdb.get_table("LLDP_PORT")


@pytest.mark.parametrize("given, stored", [("etp1", "Ethernet0"), ("Loopback0", "Loopback0")])
def test_lldp_mgmt_addr_interface_accepts_interface_alias(db, given, stored):
    with patch.object(lldp_config.clicommon, "get_interface_naming_mode", return_value="alias"):
        assert _invoke(lldp_config.lldp_global_mgmt_addr_interface, [given], db).exit_code == 0
    assert db.cfgdb.get_entry("LLDP", "GLOBAL")["mgmt_addr_interface"] == stored
