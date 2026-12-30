import copy
import os
import subprocess
import time
import sys
from types import ModuleType, SimpleNamespace
from unittest import mock

import pytest

from utilities_common import dhcp_relay_migration as migration


@pytest.mark.parametrize("selector", [None, "False", "false", "true", False])
def test_isc_helpers_win_over_dormant_native_options(selector):
    source = {"VLAN": {"Vlan1000": {"vlanid": "1000", "dhcp_servers": ["192.0.2.2", "192.0.2.1"]}},
              "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["198.51.100.9"],
                                            "source_interface": "Loopback1", "link_selection": "enable"}}}
    if selector is not None:
        source["DEVICE_METADATA"] = {"localhost": {migration.SELECTOR: selector}}
    original = copy.deepcopy(source)
    result = migration.normalize_config(source)
    assert result["DHCPV4_RELAY"]["Vlan1000"] == {
        "dhcpv4_servers": ["192.0.2.2", "192.0.2.1"],
        "agent_relay_mode": "discard", "max_hop_count": "10"}
    assert result["VLAN"]["Vlan1000"] == {"vlanid": "1000"}
    assert source == original
    assert migration.normalize_config(result) == result


@pytest.mark.parametrize("selector", ["True", True])
def test_native_settings_and_unrelated_configuration_survive(selector):
    source = {"DEVICE_METADATA": {"localhost": {migration.SELECTOR: selector}},
              "VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.1"]}},
              "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["198.51.100.1"],
                                            "source_interface": "Loopback1", "max_hop_count": "7"}},
              "DHCP_RELAY": {"Vlan1000": {"dhcpv6_servers": ["2001:db8::1"]}}}
    result = migration.normalize_config(source)
    assert result["DHCPV4_RELAY"] == source["DHCPV4_RELAY"]
    assert result["DHCP_RELAY"] == source["DHCP_RELAY"]


def test_conversion_does_not_activate_dormant_native_only_vlan():
    source = {"VLAN": {"Vlan1000": {"vlanid": "1000"}},
              "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["192.0.2.1"]}}}
    assert migration.normalize_config(source)["DHCPV4_RELAY"] == {}


def test_mixed_helpers_do_not_enable_ipv6_or_enter_native_ipv4_table():
    source = {"VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.1", "2001:db8::1"]}}}
    result = migration.normalize_config(source)
    assert result["VLAN"]["Vlan1000"]["dhcp_servers"] == ["2001:db8::1"]
    assert result["DHCPV4_RELAY"]["Vlan1000"]["dhcpv4_servers"] == ["192.0.2.1"]
    assert "DHCP_RELAY" not in result


@pytest.mark.parametrize("helpers", [["invalid"], "192.0.2.1", [42], None])
def test_invalid_legacy_helpers_fail_before_replacement(helpers):
    source = {"VLAN": {"Vlan1000": {"dhcp_servers": helpers}}}
    with pytest.raises(ValueError, match="Vlan1000"):
        migration.normalize_config(source)


def test_partial_native_update_without_selector_is_preserved():
    source = {"DHCPV4_RELAY": {"Vlan1000": {"max_hop_count": "8"}}}
    assert migration.normalize_config(source, partial=True)["DHCPV4_RELAY"] == source["DHCPV4_RELAY"]


def test_partial_ambiguous_import_requires_source_selector():
    source = {"VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.1"]}},
              "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["198.51.100.1"]}}}
    with pytest.raises(ValueError, match="Vlan1000.*both helper tables"):
        migration.normalize_config(source, partial=True)


def test_multiasic_saved_file_converts_each_scope():
    source = {"localhost": {"VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.1"]}}},
              "asic0": {"DEVICE_METADATA": {"localhost": {"hostname": "switch"}}}}
    result = migration.normalize_config(source)
    assert result["localhost"]["DHCPV4_RELAY"]["Vlan1000"]["max_hop_count"] == "10"
    assert result["asic0"]["DEVICE_METADATA"]["localhost"][migration.SELECTOR] == "True"


def test_saved_conversion_is_atomic_and_preserves_permissions(tmp_path, monkeypatch):
    path = tmp_path / "config_db.json"
    original = '{"VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.1"]}}}'
    path.write_text(original)
    path.chmod(0o600)
    replace = os.replace
    monkeypatch.setattr(migration.os, "replace", lambda *args: (_ for _ in ()).throw(OSError("interrupted")))
    with pytest.raises(OSError, match="interrupted"):
        migration.migrate_saved_config(str(path), validate=lambda data: None)
    assert path.read_text() == original
    assert list(tmp_path.iterdir()) == [path]
    monkeypatch.setattr(migration.os, "replace", replace)
    migration.migrate_saved_config(str(path), validate=lambda data: None)
    converted = path.read_bytes()
    migration.migrate_saved_config(str(path), validate=lambda data: None)
    assert path.read_bytes() == converted
    assert path.stat().st_mode & 0o777 == 0o600


class ConfigDB:
    CONFIG_DB = 4

    def __init__(self, client):
        self.client = client

    def get_redis_client(self, db):
        assert db == self.CONFIG_DB
        return self.client

    def get_config(self):
        result = {}
        for key in self.client.scan_iter():
            if "|" not in key:
                continue
            table, entry = key.split("|", 1)
            entry = tuple(entry.split("|")) if "|" in entry else entry
            fields = {}
            for field, value in self.client.hgetall(key).items():
                if field == "NULL":
                    continue
                name = field[:-1] if field.endswith("@") else field
                fields[name] = value.split(",") if field.endswith("@") else value
            result.setdefault(table, {})[entry] = fields
        return result


@pytest.fixture
def database(tmp_path):
    redis = pytest.importorskip("redis")
    socket = str(tmp_path / "redis.sock")
    process = subprocess.Popen(["redis-server", "--port", "0", "--unixsocket", socket,
                                "--save", "", "--appendonly", "no"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    client = redis.Redis(unix_socket_path=socket, db=4, decode_responses=True)
    try:
        for _ in range(50):
            try:
                if client.ping():
                    break
            except redis.ConnectionError:
                time.sleep(0.02)
        else:
            pytest.fail("Private Redis did not start")
        client.hset("VLAN|Vlan1000", mapping={"vlanid": "1000", "dhcp_servers@": "192.0.2.1"})
        client.hset("DEVICE_METADATA|localhost", mapping={migration.SELECTOR: "False", "hostname": "switch"})
        yield ConfigDB(client)
    finally:
        client.connection_pool.disconnect()
        process.terminate()
        process.wait(timeout=5)


def test_restored_database_conversion_and_retry(database):
    client = database.client
    calls = []

    def validate(config):
        assert config["DEVICE_METADATA"]["localhost"][migration.SELECTOR] == "True"
        assert "dhcp_servers" not in config["VLAN"]["Vlan1000"]
        if not calls:
            # A concurrent update to a watched key must survive the retry.
            client.hset("VLAN|Vlan1000", "description", "concurrent change")
        calls.append(config)

    migration.migrate_database(database, validate=validate)
    assert len(calls) == 2
    assert client.hget("VLAN|Vlan1000", "description") == "concurrent change"
    assert client.hget("DHCPV4_RELAY|Vlan1000", "dhcpv4_servers@") == "192.0.2.1"
    assert client.hget("DHCPV4_RELAY|Vlan1000", "max_hop_count") == "10"
    assert client.hget("DEVICE_METADATA|localhost", migration.SELECTOR) == "True"
    first = database.get_config()
    migration.migrate_database(database, validate=lambda data: None)
    assert database.get_config() == first


def test_failed_validation_does_not_change_database(database):
    original = database.get_config()

    def fail(config):
        raise ValueError("invalid source_interface")
    with pytest.raises(ValueError, match="invalid source_interface"):
        migration.migrate_database(database, validate=fail)
    assert database.get_config() == original


def test_partial_import_preserves_other_vlans_and_removes_staged_options(database):
    client = database.client
    client.hset("DHCPV4_RELAY|Vlan1000", mapping={"source_interface": "Loopback1", "link_selection": "enable"})
    client.hset("DHCPV4_RELAY|Vlan2000", mapping={"dhcpv4_servers@": "198.51.100.2"})
    migration.load_config(database, {"VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.2"]}}},
                          validate=lambda data: None)
    assert client.hget("DHCPV4_RELAY|Vlan2000", "dhcpv4_servers@") == "198.51.100.2"
    assert client.hgetall("DHCPV4_RELAY|Vlan1000") == {
        "dhcpv4_servers@": "192.0.2.2", "agent_relay_mode": "discard", "max_hop_count": "10"}
    assert client.hget("VLAN|Vlan1000", "dhcp_servers@") is None


def test_full_saved_import_uses_previous_default_when_selector_is_missing(database):
    source = {"VERSIONS": {"DATABASE": {"VERSION": "version_202605_01"}},
              "DEVICE_METADATA": {"localhost": {"hostname": "switch"}},
              "VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.3"]}},
              "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["198.51.100.1"]}}}
    migration.load_config(database, source, validate=lambda data: None)
    assert database.client.hget("DHCPV4_RELAY|Vlan1000", "dhcpv4_servers@") == "192.0.2.3"


def test_native_only_is_an_image_capability(tmp_path, monkeypatch):
    marker = tmp_path / "native-only"
    monkeypatch.setattr(migration, "NATIVE_ONLY_MARKER", str(marker))
    assert not migration.native_only()
    marker.touch()
    assert migration.native_only()


@pytest.mark.parametrize("selector", [1, "invalid", [], {}])
def test_invalid_selector_is_rejected(selector):
    with pytest.raises(ValueError, match=migration.SELECTOR):
        migration.normalize_config({"DEVICE_METADATA": {"localhost": {migration.SELECTOR: selector}}})


@pytest.mark.parametrize("fragment", [
    {"DHCPV4_RELAY": {"Vlan1000": None}},
    {"DHCPV4_RELAY": None},
])
def test_partial_native_deletion_is_preserved(database, fragment):
    migration.migrate_database(database, validate=lambda data: None)
    migration.load_config(database, fragment, validate=lambda data: None)
    assert not database.client.exists("DHCPV4_RELAY|Vlan1000")


def test_native_fragment_with_hostname_preserves_helpers_and_options(database):
    migration.migrate_database(database, validate=lambda data: None)
    database.client.hset("DHCPV4_RELAY|Vlan1000", "source_interface", "Loopback1")
    migration.load_config(database, {
        "DEVICE_METADATA": {"localhost": {"hostname": "renamed"}},
        "DHCPV4_RELAY": {"Vlan1000": {"max_hop_count": "8"}},
    }, validate=lambda data: None)
    row = database.client.hgetall("DHCPV4_RELAY|Vlan1000")
    assert row["dhcpv4_servers@"] == "192.0.2.1"
    assert row["source_interface"] == "Loopback1"
    assert row["max_hop_count"] == "8"
    assert database.client.hget("DEVICE_METADATA|localhost", "hostname") == "renamed"


def test_hostname_fragment_does_not_change_source_selection():
    fragment = {"DEVICE_METADATA": {"localhost": {"hostname": "renamed"}}}
    assert migration.normalize_config(fragment, partial=True) == fragment


def test_unrelated_import_does_not_validate_or_change_relay(database):
    before = database.client.hgetall("VLAN|Vlan1000")
    database.client.hset("DEPLOYMENT_EXTENSION|local", "value", "retained")

    def fail(config):
        pytest.fail("An unrelated import must not add relay validation")

    migration.load_config(database, {"NTP_SERVER": {"192.0.2.123": {}}}, validate=fail)
    assert database.client.hgetall("VLAN|Vlan1000") == before
    assert database.client.hget("DEPLOYMENT_EXTENSION|local", "value") == "retained"
    assert database.client.hgetall("NTP_SERVER|192.0.2.123") == {"NULL": "NULL"}


def test_relay_import_validates_before_any_change(database):
    original = database.get_config()

    def fail(config):
        raise ValueError("invalid relay source")

    with pytest.raises(ValueError, match="invalid relay source"):
        migration.load_config(database, {"DHCPV4_RELAY": {"Vlan1000": {"source_interface": "missing"}}},
                              validate=fail)
    assert database.get_config() == original


def test_lowercase_true_import_uses_isc_helpers(database):
    migration.load_config(database, {
        "DEVICE_METADATA": {"localhost": {migration.SELECTOR: "true"}},
        "VLAN": {"Vlan1000": {"dhcp_servers": ["192.0.2.3"]}},
        "DHCPV4_RELAY": {"Vlan1000": {"dhcpv4_servers": ["198.51.100.1"], "max_hop_count": "2"}},
    }, validate=lambda data: None)
    assert database.client.hgetall("DHCPV4_RELAY|Vlan1000") == {
        "dhcpv4_servers@": "192.0.2.3", "agent_relay_mode": "discard", "max_hop_count": "10"}


def test_continuous_write_conflicts_have_a_finite_retry_budget(database):
    calls = []

    def conflict(config):
        calls.append(config)
        database.client.hset("VLAN|Vlan1000", "description", "concurrent-{}".format(len(calls)))

    with pytest.raises(migration.ConcurrentConfigUpdateError, match="retry the operation"):
        migration.migrate_database(database, validate=conflict)
    assert len(calls) == migration.MAX_TRANSACTION_ATTEMPTS
    assert database.client.hget("VLAN|Vlan1000", "dhcp_servers@") == "192.0.2.1"
    assert database.client.hget("DEVICE_METADATA|localhost", migration.SELECTOR) == "False"
    assert not database.client.exists("DHCPV4_RELAY|Vlan1000")
    # No failed attempt leaves MULTI/WATCH active on a pooled connection.
    assert database.client.ping()


@pytest.fixture
def native_pool_api(monkeypatch):
    sdk = ModuleType("swsscommon.swsscommon")
    sdk.SonicDBConfig = SimpleNamespace(getDbSock=mock.Mock(return_value="/run/redis-asic/redis.sock"))
    adapter = ModuleType("swsscommon.redis")
    adapter.connection_pool = mock.Mock()
    package = ModuleType("swsscommon")
    package.__path__ = []
    package.swsscommon = sdk
    package.redis = adapter
    for name, module in [("swsscommon", package), ("swsscommon.swsscommon", sdk),
                         ("swsscommon.redis", adapter)]:
        monkeypatch.setitem(sys.modules, name, module)
    return sdk.SonicDBConfig.getDbSock, adapter.connection_pool


@pytest.mark.parametrize("namespace", ["", "asic0", "asic1"])
@pytest.mark.parametrize("failure", [False, True])
def test_native_transaction_pool_authenticates_and_uses_owner_namespace(native_pool_api, namespace, failure):
    socket_lookup, factory = native_pool_api
    # A numeric DBConnector can lose the owner's namespace. Do not resolve its
    # endpoint using this empty value on an ASIC instance.
    connector = mock.Mock(spec=["getDbName", "getDbId", "getNamespace"])
    connector.getDbName.return_value = ""
    connector.getDbId.return_value = 4
    connector.getNamespace.return_value = ""
    database = mock.Mock(CONFIG_DB="CONFIG_DB")
    database.get_redis_client.return_value = connector
    database.getNamespace.return_value = namespace
    with mock.patch("redis.Redis") as redis_class:
        if failure:
            with pytest.raises(ValueError, match="injected failure"):
                with migration._transaction_client(database):
                    raise ValueError("injected failure")
        else:
            with migration._transaction_client(database) as client:
                assert client is redis_class.return_value
        redis_class.assert_called_once_with(connection_pool=factory.return_value)
    socket_lookup.assert_called_once_with("CONFIG_DB", namespace)
    factory.assert_called_once_with(unix_socket_path="/run/redis-asic/redis.sock", authenticate=True,
                                    db=4, decode_responses=True)
    factory.return_value.disconnect.assert_called_once_with()
    connector.getNamespace.assert_not_called()


def test_transaction_pool_does_not_fall_back_after_native_login_failure(native_pool_api):
    from redis.exceptions import AuthenticationError
    _, factory = native_pool_api
    connector = mock.Mock(spec=["getDbName", "getDbId"])
    connector.getDbName.return_value = "CONFIG_DB"
    connector.getDbId.return_value = 4
    database = mock.Mock(CONFIG_DB="CONFIG_DB")
    database.get_redis_client.return_value = connector
    database.getNamespace.return_value = ""
    factory.side_effect = AuthenticationError("native writer login failed")
    with mock.patch("redis.Redis") as redis_class, pytest.raises(AuthenticationError, match="native writer login"):
        with migration._transaction_client(database):
            pytest.fail("Failed native authentication must not yield a client")
    redis_class.assert_not_called()


def test_transaction_pool_requires_a_configured_unix_endpoint(native_pool_api):
    socket_lookup, factory = native_pool_api
    socket_lookup.return_value = ""
    connector = mock.Mock(spec=["getDbName"])
    connector.getDbName.return_value = "CONFIG_DB"
    database = mock.Mock(CONFIG_DB="CONFIG_DB")
    database.get_redis_client.return_value = connector
    database.getNamespace.return_value = "asic0"
    with pytest.raises(ValueError, match="local ConfigDB socket"):
        with migration._transaction_client(database):
            pytest.fail("An unconfigured endpoint must not yield a client")
    factory.assert_not_called()
