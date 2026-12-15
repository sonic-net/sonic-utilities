import json
import copy
import pytest
from unittest import mock

from click.testing import CliRunner

import config.main as config
from utilities_common import dhcp_relay_migration as migration


def test_reload_rejects_invalid_helpers_before_stopping_services(tmp_path, monkeypatch):
    source = tmp_path / "config_db.json"
    source.write_text(json.dumps({"VLAN": {"Vlan1000": {"dhcp_servers": ["invalid"]}}}))
    monkeypatch.setattr(config, "DEFAULT_CONFIG_DB_FILE", str(source))
    monkeypatch.setattr(migration, "native_only", lambda: True)
    with mock.patch.object(config, "_stop_services") as stop, \
            mock.patch.object(config, "flush_configdb") as flush:
        result = CliRunner().invoke(config.config.commands["reload"], ["-y", "-f"])
    assert result.exit_code != 0
    assert "Vlan1000" in result.output
    stop.assert_not_called()
    flush.assert_not_called()


def test_file_validation_sees_converted_helpers(tmp_path, monkeypatch):
    source = tmp_path / "config_db.json"
    original = {"DEVICE_METADATA": {"localhost": {migration.SELECTOR: "False"}},
                "VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.1"]}}}
    source.write_text(json.dumps(original))
    monkeypatch.setattr(migration, "native_only", lambda: True)
    validator = mock.Mock(tablesWithOutYang={})
    with mock.patch.object(config.sonic_yang, "SonicYang", return_value=validator):
        assert config.config_file_yang_validation(str(source))
    converted = validator.loadData.call_args.kwargs["configdbJson"]
    assert "dhcp_servers" not in converted["VLAN"]["Vlan1000"]
    assert converted["DHCPV4_RELAY"]["Vlan1000"]["max_hop_count"] == "10"
    assert json.loads(source.read_text()) == original


def test_boot_conversion_runs_even_when_schema_version_is_current(monkeypatch):
    import db_migrator
    migrator = db_migrator.DBMigrator.__new__(db_migrator.DBMigrator)
    migrator.namespace = None
    migrator.configDB = mock.Mock()
    migrator.get_version = lambda: "version_202605_01"
    migrator.common_migration_ops = mock.Mock()
    monkeypatch.setattr(migration, "native_only", lambda: True)
    with mock.patch.object(migration, "migrate_database") as database, \
            mock.patch.object(migration, "migrate_saved_config") as saved:
        migrator.migrate()
    database.assert_called_once_with(migrator.configDB)
    saved.assert_called_once_with("/etc/sonic/config_db.json")
    assert not migrator.check_has_sonic_dhcpv4_relay_flag()


def test_boot_validation_checks_relay_fields_without_rejecting_extension_tables():
    source = {"VLAN": {"Vlan1000": {"vlanid": "1000"}},
              "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["192.0.2.1"], "max_hop_count": "10"}},
              "DEPLOYMENT_EXTENSION": {"local": {"value": "retained"}}}
    migration.validate_relay_config(source)
    invalid = copy.deepcopy(source)
    invalid["DHCPV4_RELAY"]["Vlan1000"]["max_hop_count"] = "17"
    with pytest.raises(config.sonic_yang.SonicYangException):
        migration.validate_relay_config(invalid)


def test_forced_reload_rejects_invalid_native_relay_before_flush(tmp_path, monkeypatch):
    source = tmp_path / "config_db.json"
    source.write_text(json.dumps({
        "DEVICE_METADATA": {"localhost": {migration.SELECTOR: "True"}},
        "VLAN": {"Vlan1000": {"vlanid": "1000"}},
        "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["192.0.2.1"], "max_hop_count": "17"}},
    }))
    monkeypatch.setattr(config, "DEFAULT_CONFIG_DB_FILE", str(source))
    monkeypatch.setattr(migration, "native_only", lambda: True)
    with mock.patch.object(config, "_stop_services") as stop, \
            mock.patch.object(config, "flush_configdb") as flush:
        result = CliRunner().invoke(config.config.commands["reload"], ["-y", "-f"])
    assert result.exit_code != 0
    stop.assert_not_called()
    flush.assert_not_called()


def test_native_reload_writes_converted_helpers(tmp_path, monkeypatch):
    source = tmp_path / "config_db.json"
    source.write_text(json.dumps({
        "DEVICE_METADATA": {"localhost": {"platform": "test", "mac": "00:11:22:33:44:55"}},
        "VLAN": {"Vlan1000": {"vlanid": "1000", "dhcp_servers": ["192.0.2.1"]}},
    }))
    monkeypatch.setattr(config, "DEFAULT_CONFIG_DB_FILE", str(source))
    monkeypatch.setattr(config, "INIT_CFG_FILE", str(tmp_path / "missing_init.json"))
    monkeypatch.setattr(migration, "native_only", lambda: True)
    client, database = mock.Mock(), mock.Mock()
    with mock.patch.object(config, "flush_configdb", return_value=(client, database)), \
            mock.patch.object(config, "delete_transceiver_tables"), \
            mock.patch.object(config, "delete_bgp_peer_table"), \
            mock.patch.object(config, "migrate_db_to_lastest"), \
            mock.patch.object(config, "update_sonic_environment"):
        result = CliRunner().invoke(config.config.commands["reload"], ["-y", "-n", "-f"])
    assert result.exit_code == 0, (result.output, result.exception)
    written = database.mod_config.call_args.args[0]
    assert written["DHCPV4_RELAY"]["Vlan1000"]["dhcpv4_servers"] == ["192.0.2.1"]
    assert written["DHCPV4_RELAY"]["Vlan1000"]["max_hop_count"] == "10"
    assert "dhcp_servers" not in written["VLAN"]["Vlan1000"]
    assert written["DEVICE_METADATA"]["localhost"][migration.SELECTOR] == "True"
