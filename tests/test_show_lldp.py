import pytest
from click.testing import CliRunner

from utilities_common.db import Db

import show.lldp as show_lldp


@pytest.fixture
def db():
    return Db()


SAMPLE_LLDP_STATS = {
    "Ethernet0": {
        "frame_in": "200",
        "frame_out": "100",
        "frame_discard": "6",
        "tlv_unknown": "7",
        "tlv_accepted": "9",
        "entries_aged_out": "8",
    },
    "eth0": {
        "frame_in": "20",
        "frame_out": "10",
        "frame_discard": "1",
        "tlv_unknown": "2",
        "tlv_accepted": "4",
        "entries_aged_out": "3",
    },
    "GLOBAL": {
        "frame_in": "220",
        "frame_out": "110",
        "frame_discard": "7",
        "tlv_unknown": "9",
        "tlv_accepted": "13",
        "entries_aged_out": "11",
    },
}


def _clear_lldp_stats(db):
    for key in db.db.keys(db.db.COUNTERS_DB, "LLDP_STATISTICS:*") or []:
        db.db.delete(db.db.COUNTERS_DB, key)


def _load_lldp_stats(db):
    _clear_lldp_stats(db)
    for ifname, fields in SAMPLE_LLDP_STATS.items():
        key = "LLDP_STATISTICS:{}".format(ifname)
        for field, value in fields.items():
            db.db.set(db.db.COUNTERS_DB, key, field, value)


def test_merge_global_defaults_empty():
    merged = show_lldp.merge_global_defaults({})
    assert merged["enabled"] == "true"
    assert merged["hello_time"] == "30"
    assert merged["multiplier"] == "4"


def test_tlv_display_value():
    assert show_lldp.tlv_display_value("true") == "suppress"
    assert show_lldp.tlv_display_value("false") == "advertise"


def test_build_global_display_rows_with_config():
    entry = {
        "enabled": "false",
        "mode": "TRANSMIT",
        "hello_time": "45",
        "multiplier": "6",
        "system_name": "sw1",
        "system_description": "sonic",
        "mgmt_addr_interface": "Loopback0",
        "supp_mgmt_address_tlv": "true",
        "supp_system_capabilities_tlv": "false",
    }
    rows = dict(show_lldp.build_global_display_rows(entry))
    assert rows["Enabled"] == "false"
    assert rows["Mode"] == "TRANSMIT"
    assert rows["Hello-time (sec)"] == "45"
    assert rows["Multiplier"] == "6"
    assert rows["System-name"] == "sw1"
    assert rows["System-description"] == "sonic"
    assert rows["Mgmt-addr-interface"] == "Loopback0"
    assert rows["Mgmt-address-TLV"] == "suppress"
    assert rows["System-capabilities-TLV"] == "advertise"


def test_build_global_display_rows_defaults_only():
    rows = dict(show_lldp.build_global_display_rows({}))
    assert rows["Enabled"] == "true"
    assert rows["Hello-time (sec)"] == "30"
    assert rows["Multiplier"] == "4"
    assert rows["Mode"] == "-"
    assert rows["Mgmt-addr-interface"] == "-"


def test_build_port_display_rows_follow_global():
    header, body = show_lldp.build_port_display_rows(
        {"enabled": "false", "mode": "RECEIVE"},
        {"Ethernet4": {"enabled": "true"}, "Ethernet0": {"mode": "TRANSMIT"}},
    )
    assert header == ["Interface", "Enabled", "Mode", "Custom-TLVs"]
    assert body == [["Ethernet0", "false", "TRANSMIT", "-"], ["Ethernet4", "true", "RECEIVE", "-"]]


def test_show_lldp_config_global_only(db):
    db.cfgdb.set_entry("LLDP", "GLOBAL", {"hello_time": "45"})
    result = CliRunner().invoke(show_lldp.lldp.commands["config"], obj=db)
    assert result.exit_code == 0
    assert "Hello-time (sec)" in result.output
    assert "45" in result.output
    assert "Interface" not in result.output


def test_show_lldp_config_with_port_overrides(db):
    db.cfgdb.set_entry("LLDP", "GLOBAL", {"enabled": "true", "mode": "TRANSMIT"})
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet0", {"enabled": "false"})
    result = CliRunner().invoke(show_lldp.lldp.commands["config"], obj=db)
    assert result.exit_code == 0
    assert "Interface" in result.output
    assert "Ethernet0" in result.output
    assert "false" in result.output
    assert "TRANSMIT" in result.output


def test_build_statistics_display_rows_orders_global_last():
    header, body = show_lldp.build_statistics_display_rows([
        ("GLOBAL", SAMPLE_LLDP_STATS["GLOBAL"]),
        ("Ethernet4", {"frame_in": "1", "frame_out": "2"}),
        ("Ethernet0", SAMPLE_LLDP_STATS["Ethernet0"]),
    ])
    assert header == [
        "Interface", "Transmitted", "Received", "Discarded",
        "Unrecognized", "Ageout", "Inserted",
    ]
    assert body[0][:3] == ["Ethernet0", "100", "200"]
    assert body[1] == ["Ethernet4", "2", "1", "0", "0", "0", "0"]
    assert body[-1][:3] == ["GLOBAL", "110", "220"]


def test_collect_and_show_lldp_statistics(db):
    _load_lldp_stats(db)
    try:
        parsed = dict(show_lldp.collect_lldp_statistics(db.db))
        assert parsed["Ethernet0"]["frame_in"] == "200"
        assert parsed["eth0"]["frame_out"] == "10"
        assert parsed["GLOBAL"]["tlv_accepted"] == "13"

        result = CliRunner().invoke(show_lldp.lldp.commands["statistics"], obj=db)
        assert result.exit_code == 0
        assert "Ethernet0" in result.output
        assert "eth0" in result.output
        data_rows = [ln for ln in result.output.splitlines() if ln.strip()]
        assert "GLOBAL" in data_rows[-1]
    finally:
        _clear_lldp_stats(db)


def test_show_lldp_statistics_one_interface(db):
    _load_lldp_stats(db)
    try:
        result = CliRunner().invoke(show_lldp.lldp.commands["statistics"], ["Ethernet0"], obj=db)
        assert result.exit_code == 0
        assert "Ethernet0" in result.output
        assert "200" in result.output
        assert "eth0" not in result.output
        assert "GLOBAL" not in result.output
    finally:
        _clear_lldp_stats(db)


def test_show_lldp_statistics_missing(db):
    _clear_lldp_stats(db)
    runner = CliRunner()
    result = runner.invoke(show_lldp.lldp.commands["statistics"], obj=db)
    assert result.exit_code == 0
    assert "No LLDP statistics found" in result.output

    result = runner.invoke(show_lldp.lldp.commands["statistics"], ["Ethernet0"], obj=db)
    assert result.exit_code == 0
    assert "No LLDP statistics found for Ethernet0" in result.output


def test_build_custom_tlv_display_rows():
    header, body = show_lldp.build_custom_tlv_display_rows({
        "vendor-serial": {"type": "127", "oui": "00:90:69", "oui_subtype": "1", "value": "aabb"},
        "no-value": {"oui": "00:11:22", "oui_subtype": "2"},
    })
    assert header == ["Name", "Type", "OUI", "Subtype", "Value", "Advertised-on"]
    assert body == [
        ["no-value", "127", "00:11:22", "2", "-", "-"],
        ["vendor-serial", "127", "00:90:69", "1", "aabb", "-"],
    ]


def test_show_lldp_custom_tlv(db):
    db.cfgdb.set_entry("LLDP_CUSTOM_TLV", "vendor-serial", {
        "type": "127", "oui": "00:90:69", "oui_subtype": "1", "value": "aabb",
    })
    result = CliRunner().invoke(show_lldp.lldp.commands["custom-tlv"], obj=db)
    assert result.exit_code == 0
    assert "vendor-serial" in result.output
    assert "00:90:69" in result.output


def test_show_lldp_custom_tlv_empty(db):
    result = CliRunner().invoke(show_lldp.lldp.commands["custom-tlv"], obj=db)
    assert result.exit_code == 0
    assert "No LLDP custom TLVs configured" in result.output


def test_build_custom_tlv_display_rows_advertised_on():
    tlv = {"oui": "00:11:22", "oui_subtype": "1"}
    _, body = show_lldp.build_custom_tlv_display_rows(
        {"site": tlv, "rack": tlv, "unused": tlv},
        {"custom_tlv_names": ["site"]},
        {"Ethernet8": {"custom_tlv_names": ["rack"]}, "Ethernet0": {"custom_tlv_names": ["rack", "site"]}},
    )
    assert [(row[0], row[-1]) for row in body] == [
        ("rack", "Ethernet0, Ethernet8"), ("site", "all ports"), ("unused", "-")]


def test_build_port_display_rows_adds_global_custom_tlvs():
    _, body = show_lldp.build_port_display_rows(
        {"custom_tlv_names": ["site"]},
        {"Ethernet0": {"custom_tlv_names": ["rack", "site"]}, "Ethernet4": {"enabled": "false"}},
    )
    assert body == [["Ethernet0", "true", "-", "rack, site"], ["Ethernet4", "false", "-", "site"]]


def test_show_lldp_global_uses_the_cli_db(db):
    db.cfgdb.set_entry("LLDP", "GLOBAL", {"hello_time": "45", "custom_tlv_names": ["site"]})
    result = CliRunner().invoke(show_lldp.lldp.commands["global"], obj=db)
    assert result.exit_code == 0
    assert "45" in result.output
    assert "site" in result.output


def test_show_lldp_port_uses_the_cli_db(db):
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet0", {"mode": "TRANSMIT"})
    db.cfgdb.set_entry("LLDP_PORT", "Ethernet4", {"custom_tlv_names": ["rack"]})
    runner = CliRunner()
    result = runner.invoke(show_lldp.lldp.commands["port"], obj=db)
    assert result.exit_code == 0
    assert "TRANSMIT" in result.output
    assert "rack" in result.output

    result = runner.invoke(show_lldp.lldp.commands["port"], ["Ethernet4"], obj=db)
    assert result.exit_code == 0
    assert "Ethernet4" in result.output
    assert "Ethernet0" not in result.output
