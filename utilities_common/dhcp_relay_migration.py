"""Normalize ISC-era DHCPv4 configuration on images that contain only dhcp4relay."""

import copy
from contextlib import contextmanager
import ipaddress
import json
import os
import stat
import tempfile

NATIVE_ONLY_MARKER = "/usr/share/sonic/dhcpv4-relay-native-only"
SELECTOR = "has_sonic_dhcpv4_relay"
ISC_DEFAULTS = {"agent_relay_mode": "discard", "max_hop_count": "10"}
MIGRATION_STATE_KEY = "DHCP_RELAY_MIGRATION|STATE"
MAX_TRANSACTION_ATTEMPTS = 3
RELAY_CONFIG_TABLES = {
    "DHCPV4_RELAY", "VLAN", "PORT", "PORTCHANNEL", "LOOPBACK_INTERFACE",
    "VRF", "DEVICE_METADATA",
}


class ConcurrentConfigUpdateError(RuntimeError):
    """The configuration changed during every allowed conversion attempt."""


def native_only():
    """Host utilities may land before the image removes ISC."""
    return os.path.isfile(NATIVE_ONLY_MARKER)


def _addresses(value, vlan, field):
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError("{} {} must be a list of IP addresses".format(vlan, field))
    for item in value:
        try:
            ipaddress.ip_address(item)
        except ValueError as exc:
            raise ValueError("{} {} contains an invalid IP address: {}".format(vlan, field, item)) from exc
    return value


def normalize_config(config, partial=False, native_selected=None):
    """Return a copy with the formerly active helpers in DHCPV4_RELAY.

    Full previous-release files without a selector used ISC. A partial native
    table update without a selector is already canonical. IPv6 values left in
    the old helper field remain inactive; they must never become native IPv4
    helpers or enable an IPv6 relay.
    """
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")
    result = copy.deepcopy(config)
    if "localhost" in result and "DEVICE_METADATA" not in result:
        for scope, data in result.items():
            result[scope] = normalize_config(data, partial, native_selected)
        return result
    metadata_table = result.get("DEVICE_METADATA", {})
    if not isinstance(metadata_table, dict):
        raise ValueError("DEVICE_METADATA must be an object")
    metadata = metadata_table.get("localhost", {})
    if not isinstance(metadata, dict):
        raise ValueError("DEVICE_METADATA localhost must be an object")
    selector = metadata.get(SELECTOR)
    allowed_selectors = ("True", "False", "true", "false", True, False)
    if selector is not None and (type(selector) not in (str, bool) or selector not in allowed_selectors):
        raise ValueError("Invalid {} value".format(SELECTOR))
    # The old Supervisor template selected native only for the exact
    # string "True"; lowercase "true" was valid metadata but still ran ISC.
    selected = (selector == "True" or selector is True) if native_selected is None else native_selected
    vlans = result.get("VLAN", {})
    relays = result.get("DHCPV4_RELAY", {})
    if partial and vlans is None:
        vlans = {}
    if partial and relays is None:
        relays = {}
    if not isinstance(vlans, dict) or not isinstance(relays, dict):
        raise ValueError("VLAN and DHCPV4_RELAY must be objects")
    for vlan in set(vlans) | set(relays):
        row = vlans.get(vlan, {})
        relay = relays.get(vlan, {})
        if partial and (row is None or relay is None):
            continue
        if not isinstance(row, dict) or not isinstance(relay, dict):
            raise ValueError("{} relay configuration must be an object".format(vlan))
        legacy_present = "dhcp_servers" in row
        old = _addresses(row.get("dhcp_servers", []), vlan, "dhcp_servers")
        ipv4 = [item for item in old if ipaddress.ip_address(item).version == 4]
        other = [item for item in old if ipaddress.ip_address(item).version != 4]
        if partial and selector is None and legacy_present and vlan in relays:
            raise ValueError("{} supplies both helper tables without a source selector".format(vlan))
        use_native = selected or (partial and selector is None and not legacy_present)
        if use_native:
            if "dhcpv4_servers" in relay:
                servers = _addresses(relay["dhcpv4_servers"], vlan, "dhcpv4_servers")
                if any(ipaddress.ip_address(item).version != 4 for item in servers):
                    raise ValueError("{} dhcpv4_servers must contain only IPv4 addresses".format(vlan))
            elif ipv4 and native_selected is None:
                relays.setdefault(vlan, {})["dhcpv4_servers"] = ipv4
        elif ipv4:
            relays[vlan] = dict(ISC_DEFAULTS, dhcpv4_servers=ipv4)
        elif not partial or legacy_present:
            relays.pop(vlan, None)
        if legacy_present:
            if other:
                row["dhcp_servers"] = other
            else:
                row.pop("dhcp_servers")
    if relays or ("DHCPV4_RELAY" in result and result["DHCPV4_RELAY"] is not None):
        result["DHCPV4_RELAY"] = relays
    if not partial or SELECTOR in metadata or "VLAN" in result or "DHCPV4_RELAY" in result:
        result.setdefault("DEVICE_METADATA", {}).setdefault("localhost", {})[SELECTOR] = "True"
    return result


def serialized_config(config):
    """Convert ConfigDB tuple keys without changing field values."""
    return {table: {"|".join(key) if isinstance(key, tuple) else key: fields
                    for key, fields in copy.deepcopy(entries).items()}
            for table, entries in config.items()}


def validate_config(config):
    import sonic_yang
    validator = sonic_yang.SonicYang("/usr/local/yang-models")
    validator.loadYangModel()
    validator.loadData(configdbJson=serialized_config(config))
    validator.validate_data_tree()
    validator.tablesWithOutYang.pop("bgpraw", None)
    if validator.tablesWithOutYang:
        raise ValueError("Config tables are missing YANG models: {}".format(
            ", ".join(validator.tablesWithOutYang)))


def validate_relay_config(config):
    """Validate relay records and references without rejecting unrelated features.

    Boot migration also runs after a forced config reload, which deliberately
    permits unrelated tables without YANG models. Keep that existing behavior.
    """
    if "localhost" in config and "DEVICE_METADATA" not in config:
        for scope in config.values():
            validate_relay_config(scope)
        return
    relays = config.get("DHCPV4_RELAY", {})
    if not relays:
        return
    context = {"DHCPV4_RELAY": copy.deepcopy(relays)}
    source_interfaces = {row.get("source_interface") for row in relays.values()}
    references = {
        "VLAN": set(relays) | source_interfaces,
        "PORT": source_interfaces,
        "PORTCHANNEL": source_interfaces,
        "LOOPBACK_INTERFACE": source_interfaces,
        "VRF": {row.get("server_vrf") for row in relays.values()},
    }
    required_fields = {"PORT": ("lanes", "speed"), "PORTCHANNEL": ("admin_status",)}
    for table, names in references.items():
        entries = {name: {key: value for key, value in row.items()
                          if key in required_fields.get(table, ())}
                   for name, row in config.get(table, {}).items() if name in names}
        if entries:
            context[table] = entries
    metadata = config.get("DEVICE_METADATA", {}).get("localhost", {})
    context["DEVICE_METADATA"] = {"localhost": {
        key: value for key, value in metadata.items()
        if key in (SELECTOR, "asic_name", "switch_type", "hwsku")
    }}
    validate_config(context)


def _redis_fields(fields):
    result = {}
    for name, value in fields.items():
        if isinstance(value, list):
            result[name + "@"] = ",".join(value)
        else:
            result[name] = value
    return result or {"NULL": "NULL"}


@contextmanager
def _transaction_client(config_db):
    client = config_db.get_redis_client(config_db.CONFIG_DB)
    if hasattr(client, "transaction"):
        # Older swsssdk supplies its existing redis-py client and login.
        yield client
        return
    # Native SWSS supplies a DBConnector. Keep the redis-py transaction on
    # the same namespace, with peer verification and writer login in C++.
    from redis import Redis
    from swsscommon.redis import connection_pool
    from swsscommon.swsscommon import SonicDBConfig
    name = client.getDbName() or "CONFIG_DB"
    socket = SonicDBConfig.getDbSock(name, config_db.getNamespace())
    if not socket:
        raise ValueError("A local ConfigDB socket is required for DHCP relay conversion")
    pool = connection_pool(unix_socket_path=socket, authenticate=True,
                           db=client.getDbId(), decode_responses=True)
    try:
        yield Redis(connection_pool=pool)
    finally:
        pool.disconnect()


def _commit(config_db, transform, validate, extra_keys=()):
    """Validate a watched snapshot, with a finite retry budget under write churn."""
    from redis.exceptions import WatchError

    def convert(pipe):
        before = config_db.get_config()
        after = transform(before)
        validate(after)
        changes = []
        for table in set(before) | set(after):
            old_table = before.get(table, {})
            new_table = after.get(table, {})
            for key in set(old_table) | set(new_table):
                old = old_table.get(key)
                new = new_table.get(key)
                if old != new:
                    name = "|".join(key) if isinstance(key, tuple) else key
                    changes.append((table + "|" + name, new))
        pipe.multi()
        for key, fields in changes:
            pipe.delete(key)
            if fields is not None:
                pipe.hset(key, mapping=_redis_fields(fields))

    with _transaction_client(config_db) as client:
        for _ in range(MAX_TRANSACTION_ATTEMPTS):
            # Validation can inspect referenced tables. Retain the broad
            # snapshot watch, but never repeat validation indefinitely.
            watched = set(client.scan_iter())
            watched.update(extra_keys)
            watched.add("DEVICE_METADATA|localhost")
            for key in client.scan_iter(match="VLAN|*"):
                if isinstance(key, bytes):
                    key = key.decode()
                watched.add("DHCPV4_RELAY|" + key.split("|", 1)[1])
            with client.pipeline() as pipe:
                try:
                    pipe.watch(*watched)
                    convert(pipe)
                    pipe.execute()
                    return
                except WatchError:
                    continue
    raise ConcurrentConfigUpdateError(
        "ConfigDB changed during all {} DHCP relay conversion attempts; retry the operation".format(
            MAX_TRANSACTION_ATTEMPTS))


def migrate_database(config_db, validate=validate_relay_config):
    """Validate first, then commit helpers and the selector in one transaction."""
    _commit(config_db, normalize_config, validate)


def load_config(config_db, fragment, validate=validate_relay_config):
    """Merge an import while replacing converted ISC entries as complete rows."""
    if not isinstance(fragment, dict):
        raise ValueError("Configuration must be a JSON object")
    metadata_table = fragment.get("DEVICE_METADATA", {})
    if not isinstance(metadata_table, dict):
        raise ValueError("DEVICE_METADATA must be an object")
    metadata = metadata_table.get("localhost")
    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError("DEVICE_METADATA localhost must be an object")
    # Saved ConfigDB dumps include the database version. DEVICE_METADATA
    # alone is also common in partial hostname/platform updates.
    full_file = "DATABASE" in (fragment.get("VERSIONS") or {})
    selector = (metadata or {}).get(SELECTOR)
    native_source = selector == "True" or selector is True
    converted = normalize_config(fragment, partial=not full_file)

    def merge(current):
        result = copy.deepcopy(current)
        for table, entries in converted.items():
            if entries is None:
                result.pop(table, None)
                continue
            target = result.setdefault(table, {})
            for key, fields in entries.items():
                # ConfigDB returns compound keys as tuples.
                key = tuple(key.split("|")) if "|" in key else key
                if fields is None:
                    target.pop(key, None)
                else:
                    target.setdefault(key, {}).update(fields)
        affected = set(fragment.get("VLAN") or {})
        if full_file and not native_source:
            affected.update(fragment.get("DHCPV4_RELAY", {}))
        for vlan in affected:
            row = (fragment.get("VLAN") or {}).get(vlan, {}) or {}
            legacy_present = "dhcp_servers" in row
            if not native_source and (legacy_present or full_file):
                target = result.setdefault("DHCPV4_RELAY", {})
                if vlan in converted.get("DHCPV4_RELAY", {}):
                    target[vlan] = copy.deepcopy(converted["DHCPV4_RELAY"][vlan])
                else:
                    target.pop(vlan, None)
            if legacy_present and "dhcp_servers" not in converted["VLAN"][vlan]:
                result["VLAN"][vlan].pop("dhcp_servers", None)
        return result

    keys = [table + "|" + key for table, entries in converted.items()
            if isinstance(entries, dict) for key in entries]
    keys += ["DHCPV4_RELAY|" + vlan for vlan in (fragment.get("VLAN") or {})]
    validator = validate if RELAY_CONFIG_TABLES.intersection(fragment) else lambda config: None
    _commit(config_db, merge, validator, keys)


def persist_config(path, config):
    """Replace a saved configuration atomically, preserving its permissions."""
    info = os.stat(path)
    fd, temporary = tempfile.mkstemp(prefix=".dhcp-relay-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w") as stream:
            os.fchmod(stream.fileno(), stat.S_IMODE(info.st_mode))
            os.fchown(stream.fileno(), info.st_uid, info.st_gid)
            json.dump(config, stream, indent=4)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(os.path.dirname(path), os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def migrate_saved_config(path, validate=validate_relay_config):
    if not os.path.isfile(path):
        return
    with open(path) as stream:
        before = json.load(stream)
    after = normalize_config(before)
    validate(after)
    if before != after:
        persist_config(path, after)
