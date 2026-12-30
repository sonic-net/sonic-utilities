import json
import copy
import shlex
from pathlib import Path
import pytest
from unittest import mock

from click.testing import CliRunner

import config.main as config
from utilities_common import dhcp_relay_migration as migration


@pytest.fixture(autouse=True)
def scripts_on_path(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))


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
            mock.patch.object(migration, "migrate_saved_config") as saved, \
            mock.patch.object(db_migrator, "SonicV2Connector"):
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


@pytest.mark.parametrize("namespace", [None, "asic0", "asic1"])
@pytest.mark.parametrize("failure", ["database", "saved", None])
def test_relay_failure_isolated_and_readiness_scoped_to_namespace(monkeypatch, namespace, failure):
    import db_migrator
    migrator = db_migrator.DBMigrator.__new__(db_migrator.DBMigrator)
    migrator.namespace = namespace
    migrator.configDB = mock.Mock()
    monkeypatch.setattr(migration, "native_only", lambda: True)
    state = mock.Mock()
    with mock.patch.object(db_migrator, "SonicV2Connector", return_value=state) as connector, \
            mock.patch.object(migration, "migrate_database") as database, \
            mock.patch.object(migration, "migrate_saved_config") as saved:
        if failure == "database":
            database.side_effect = ValueError("Vlan1000\ninvalid source_interface")
        elif failure == "saved":
            saved.side_effect = OSError("No space left on device")
        migrator.migrate_dhcp_relay()
    connector.assert_called_once_with(use_unix_socket_path=True, namespace=namespace, authenticate=True)
    state.set.assert_not_called()
    assert state.hmset.call_count == 2
    with open("/proc/sys/kernel/random/boot_id") as stream:
        boot_id = stream.read().strip()
    records = []
    for call in state.hmset.call_args_list:
        assert call.args[:2] == (state.STATE_DB, migration.MIGRATION_STATE_KEY)
        record = call.args[2]
        assert set(record) == {"state", "boot_id", "error"}
        assert record["boot_id"] == boot_id
        assert "\n" not in record["error"] and "\r" not in record["error"]
        records.append(record)
    assert records[0] == {"state": "pending", "boot_id": boot_id, "error": ""}
    assert records[1]["state"] == ("failed" if failure else "ready")
    if failure:
        assert records[1]["error"]
    else:
        assert records[1]["error"] == ""
        suffix = namespace.removeprefix("asic") if namespace else ""
        saved.assert_called_once_with("/etc/sonic/config_db{}.json".format(suffix))


@pytest.mark.parametrize("target", [
    {},
    {"DEVICE_METADATA": {}},
    {"DEVICE_METADATA": {"localhost": {"hostname": "switch"}}},
])
def test_gcu_cannot_remove_native_compatibility_field(monkeypatch, target):
    from generic_config_updater.gu_common import ConfigWrapper, IllegalPatchOperationError
    monkeypatch.setattr(migration, "native_only", lambda: True)
    original = {"DEVICE_METADATA": {"localhost": {migration.SELECTOR: "True", "hostname": "switch"}}}
    with pytest.raises(IllegalPatchOperationError, match="Cannot remove.*has_sonic_dhcpv4_relay"):
        ConfigWrapper().validate_field_operation(original, target)


def test_retained_ipv6_does_not_block_ipv4_address_or_vrf_changes(monkeypatch):
    monkeypatch.setattr(migration, "native_only", lambda: True)
    from utilities_common.dhcp_relay_util import check_dhcp_relay_dependencies
    from types import SimpleNamespace
    from ipaddress import ip_interface
    db = mock.Mock()
    db.get_entry.return_value = {"dhcp_servers": ["2001:db8::1"]}
    db.get_table.side_effect = lambda table: {
        "VLAN_INTERFACE": {("Vlan1000", "192.0.2.1/24"): {}, "Vlan1000": {}},
        "DHCPV4_RELAY": {},
    }.get(table, {})
    db.get_keys.return_value = []
    ctx = SimpleNamespace(fail=lambda message: pytest.fail(message))
    for operation in ("interface_ip", "interface_vrf_bind", "interface_vrf_unbind"):
        check_dhcp_relay_dependencies(ctx, db, "Vlan1000", operation, ip_interface("192.0.2.1/24"))
    db.get_entry.return_value = {"dhcp_servers": ["192.0.2.10", "2001:db8::1"]}
    ctx.fail = mock.Mock()
    check_dhcp_relay_dependencies(ctx, db, "Vlan1000", "interface_vrf_bind")
    assert "192.0.2.10" in ctx.fail.call_args.args[0]
    assert "2001:db8::1" not in ctx.fail.call_args.args[0]


def test_boot_fallback_loads_raw_helpers_for_isolated_migration(tmp_path, monkeypatch):
    source = tmp_path / "config_db.json"
    source.write_text(json.dumps({
        "DEVICE_METADATA": {"localhost": {"platform": "test", "mac": "00:11:22:33:44:55"}},
        "VLAN": {"Vlan1000": {"vlanid": "1000", "dhcp_servers": ["invalid"]}},
    }))
    monkeypatch.setattr(config, "DEFAULT_CONFIG_DB_FILE", str(source))
    monkeypatch.setattr(config, "INIT_CFG_FILE", str(tmp_path / "missing_init.json"))
    monkeypatch.setattr(migration, "native_only", lambda: True)
    monkeypatch.setenv("SONIC_DHCP_RELAY_BOOT_MIGRATION", "1")
    client, database = mock.Mock(), mock.Mock()
    with mock.patch.object(config, "flush_configdb", return_value=(client, database)), \
            mock.patch.object(config, "delete_transceiver_tables"), \
            mock.patch.object(config, "delete_bgp_peer_table"), \
            mock.patch.object(config, "migrate_db_to_lastest"), \
            mock.patch.object(config, "update_sonic_environment"):
        result = CliRunner().invoke(config.config.commands["reload"], ["-y", "-n", "-f"])
    assert result.exit_code == 0, (result.output, result.exception)
    written = database.mod_config.call_args.args[0]
    assert written["VLAN"]["Vlan1000"]["dhcp_servers"] == ["invalid"]
    assert "DHCPV4_RELAY" not in written


@pytest.mark.parametrize("success", [True, False])
def test_explicit_relay_migration_command_reports_failure(monkeypatch, success):
    import db_migrator
    import sys
    migrator = mock.Mock()
    migrator.migrate_dhcp_relay.return_value = success
    monkeypatch.setattr(sys, "argv", ["db_migrator.py", "-o", "migrate_dhcp_relay"])
    with mock.patch.object(db_migrator, "SonicDBConfig"), \
            mock.patch.object(db_migrator, "DBMigrator", return_value=migrator), \
            pytest.raises(SystemExit) as result:
        db_migrator.main()
    assert result.value.code == (0 if success else 1)


@pytest.mark.parametrize("num_asics", [1, 2])
def test_native_config_load_requests_writer_authentication(tmp_path, monkeypatch, num_asics):
    monkeypatch.setattr(migration, "native_only", lambda: True)
    monkeypatch.setattr(config.multi_asic, "get_num_asics", lambda: num_asics)
    monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: num_asics > 1)
    namespaces = [None] + (["asic0", "asic1"] if num_asics > 1 else [])
    paths = []
    for index in range(len(namespaces)):
        path = tmp_path / "config_{}.json".format(index)
        path.write_text("{}")
        paths.append(str(path))
    with mock.patch.object(config, "ConfigDBConnector") as connector, \
            mock.patch.object(migration, "load_config") as load:
        result = CliRunner().invoke(config.config.commands["load"], ["-y", ",".join(paths)])
    assert result.exit_code == 0, (result.output, result.exception)
    assert connector.call_args_list == [
        mock.call(use_unix_socket_path=True, namespace=namespace, authenticate=True) for namespace in namespaces]
    assert connector.return_value.connect.call_count == len(namespaces)
    assert load.call_count == len(namespaces)


def test_native_config_load_reports_exhausted_retries(tmp_path, monkeypatch):
    path = tmp_path / "config_db.json"
    path.write_text("{}")
    monkeypatch.setattr(migration, "native_only", lambda: True)
    with mock.patch.object(config, "ConfigDBConnector"), \
            mock.patch.object(migration, "load_config",
                              side_effect=migration.ConcurrentConfigUpdateError("retry import")):
        result = CliRunner().invoke(config.config.commands["load"], ["-y", str(path)])
    assert result.exit_code != 0
    assert "retry import" in result.output


def test_general_migration_does_not_propagate_relay_only_failure(monkeypatch):
    import db_migrator
    migrator = db_migrator.DBMigrator.__new__(db_migrator.DBMigrator)
    migrator.namespace = None
    migrator.configDB = mock.Mock()
    migrator.get_version = lambda: "version_202605_01"
    migrator.common_migration_ops = mock.Mock()
    monkeypatch.setattr(migration, "native_only", lambda: True)
    with mock.patch.object(db_migrator, "SonicV2Connector") as connector, \
            mock.patch.object(migration, "migrate_database", side_effect=ValueError("invalid helper")), \
            mock.patch.object(migration, "migrate_saved_config") as saved:
        assert migrator.migrate() is None
    saved.assert_not_called()
    assert connector.return_value.hmset.call_args.args[2]["state"] == "failed"


@pytest.mark.parametrize("save_mode", ["single", "separate", "combined"])
@pytest.mark.parametrize("scenario", ["legacy", "no_selector", "both_isc", "native", "mixed"])
@pytest.mark.parametrize("native_only", [True, False], ids=["native_only", "isc_capable"])
def test_save_preserves_relay_configuration(tmp_path, monkeypatch, save_mode, scenario, native_only):
    # Boot conversion may have failed before changing the legacy ConfigDB rows.
    namespaces = [config.DEFAULT_NAMESPACE]
    if save_mode != "single":
        namespaces += ["asic0", "asic1"]
    monkeypatch.setattr(migration, "native_only", lambda: native_only)
    monkeypatch.setattr(config.multi_asic, "get_num_asics", lambda: len(namespaces) - 1 if len(namespaces) > 1 else 1)
    monkeypatch.setattr(config.multi_asic, "is_multi_asic", lambda: len(namespaces) > 1)
    original, expected = {}, {}
    for index, namespace in enumerate(namespaces, 1):
        ipv4 = "192.0.2.{}".format(index)
        ipv6 = "2001:db8::{}".format(index)
        row = {"DEVICE_METADATA": {"localhost": {"hostname": namespace or "host"}},
               "VLAN": {"Vlan1000": {"vlanid": "1000", "dhcp_servers": [ipv4]}}}
        if scenario != "no_selector":
            row["DEVICE_METADATA"]["localhost"][migration.SELECTOR] = "True" if scenario == "native" else "False"
        if scenario in ("both_isc", "native"):
            row["DHCPV4_RELAY"] = {"Vlan1000": {
                "dhcpv4_servers": ["198.51.100.{}".format(index)],
                "agent_relay_mode": "replace", "max_hop_count": "7"}}
        if scenario == "mixed":
            row["VLAN"]["Vlan1000"]["dhcp_servers"].append(ipv6)
        original[namespace] = row
        saved = copy.deepcopy(row)
        if native_only:
            saved["DEVICE_METADATA"]["localhost"][migration.SELECTOR] = "True"
            if scenario == "mixed":
                saved["VLAN"]["Vlan1000"]["dhcp_servers"] = [ipv6]
            else:
                saved["VLAN"]["Vlan1000"].pop("dhcp_servers")
            if scenario != "native":
                saved["DHCPV4_RELAY"] = {"Vlan1000": {
                    "dhcpv4_servers": [ipv4], "agent_relay_mode": "discard", "max_hop_count": "10"}}
        expected[namespace] = saved

    def export_config(command, **kwargs):
        # Fake only sonic-cfggen's DB export; keep the actual save CLI and files.
        args = shlex.split(command)
        namespace = args[args.index("-n") + 1] if "-n" in args else config.DEFAULT_NAMESPACE
        Path(args[-1]).write_text(json.dumps(sources[namespace]))

    monkeypatch.setattr(config.clicommon, "run_command", export_config)
    db = config.Db.__new__(config.Db)
    db.cfgdb_clients = {}
    for namespace in namespaces:
        client = mock.Mock()
        client.get_config.side_effect = lambda ns=namespace: copy.deepcopy(sources[ns])
        db.cfgdb_clients[namespace] = client
    paths = {namespace: tmp_path / "config_{}.json".format(index)
             for index, namespace in enumerate(namespaces)}
    combined_path = tmp_path / "all_config_db.json"
    filename = str(combined_path) if save_mode == "combined" else ",".join(str(path) for path in paths.values())
    runner = CliRunner()
    for snapshot in (original, expected):
        sources = copy.deepcopy(snapshot)
        result = runner.invoke(config.config.commands["save"], ["-y", filename], obj=db)
        assert result.exit_code == 0, (result.output, result.exception)
        if save_mode == "combined":
            combined = json.loads(combined_path.read_text())
            saved = {namespace: combined["localhost" if namespace == config.DEFAULT_NAMESPACE else namespace]
                     for namespace in namespaces}
            assert set(combined) == {"localhost", "asic0", "asic1"}
        else:
            saved = {namespace: json.loads(path.read_text()) for namespace, path in paths.items()}
        assert saved == expected
        assert sources == snapshot
        assert all("DHCP_RELAY" not in row for row in saved.values())
