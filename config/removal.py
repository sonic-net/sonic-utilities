"""Preflight for CLI commands that remove CONFIG_DB rows."""

import ipaddress

import sonic_yang
from generic_config_updater.gu_common import ConfigWrapper, PathAddressing
from sonic_py_common import multi_asic
from sonic_py_common.interface import get_interface_table_name
from utilities_common import dhcp_relay_util

from .config_mgmt import sonic_cfggen


INTERFACE_TABLES = ('INTERFACE', 'PORTCHANNEL_INTERFACE', 'VLAN_INTERFACE', 'LOOPBACK_INTERFACE',
                    'VLAN_SUB_INTERFACE')
VNET_ROUTE_TABLES = ('VNET_ROUTE_TUNNEL', 'VNET_ROUTE')


def _get_after_removal(config, name, operation, ip_to_remove=None):
    """Return disappearing (table, key) pairs and interfaces whose addresses are all cleared."""
    cleared_interfaces = set()
    if operation in ('VLAN', 'PORTCHANNEL'):
        return {(operation, name)}, cleared_interfaces

    if operation in ('VRF', 'VNET'):
        rows = {(operation, name)}
        binding = 'vrf_name' if operation == 'VRF' else 'vnet_name'
        for table in INTERFACE_TABLES:
            entries = config.get(table, {})
            bound = {key for key, entry in entries.items() if '|' not in key and entry.get(binding) == name}
            cleared_interfaces.update(bound)
            rows.update((table, key) for key in entries if key.partition('|')[0] in bound)
        if operation == 'VNET':
            rows.update((table, key) for table in VNET_ROUTE_TABLES
                        for key in config.get(table, {}) if key.startswith(name + '|'))
        return rows, cleared_interfaces

    table = operation if operation == 'LOOPBACK_INTERFACE' else get_interface_table_name(name)
    entries = config.get(table, {})
    addresses = {key for key in entries if key.startswith(name + '|')}
    if operation == 'interface_ip':
        # Match equivalent IPv6 spellings but keep the stored CONFIG_DB key for GCU.
        removed = {key for key in addresses if ipaddress.ip_interface(key.split('|', 1)[1]) == ip_to_remove}
        entry = entries.get(name, {})
        keep_interface = bool(
            addresses != removed or entry.get('vrf_name') or entry.get('vnet_name') or
            entry.get('ipv6_use_link_local_only') == 'enable'
        )
    elif operation in ('interface_vrf_bind', 'interface_vrf_unbind', 'LOOPBACK_INTERFACE'):
        # A bind can clear all addresses without removing a single existing row.
        cleared_interfaces.add(name)
        removed = addresses
        keep_interface = operation == 'interface_vrf_bind'
    else:
        raise ValueError(f"Unsupported removal operation: {operation}")
    rows = {(table, key) for key in removed}
    if not keep_interface and table != 'VLAN_SUB_INTERFACE' and name in entries:
        rows.add((table, name))
    return rows, cleared_interfaces


def check_removal_dependencies(config, after_removal, scope):
    """Return only YANG references whose owning row survives the command."""
    if not after_removal:
        return []
    paths = PathAddressing(ConfigWrapper(scope=scope))
    targets = [paths.create_path(row) for row in sorted(after_removal)]
    return [ref for ref in paths.find_ref_paths(targets, config)
            if tuple(paths.get_path_tokens(ref)[:2]) not in after_removal]


def check_config_removal(ctx, db, name, operation, ip_to_remove=None):
    """Return the checked rows, or report all blockers before the first write."""
    config = db.get_config()
    sonic_cfggen.FormatConverter.to_serialized(config)
    after_removal, cleared_interfaces = _get_after_removal(config, name, operation, ip_to_remove)

    problems = dhcp_relay_util.check_dhcp_relay_dependencies(config, after_removal, cleared_interfaces)
    if operation not in ('VLAN', 'PORTCHANNEL'):
        # Bind and unbind pass the raw connector, not a ValidatedConfigDBConnector.
        scope = getattr(db, 'namespace', None) or multi_asic.DEFAULT_NAMESPACE
        try:
            refs = check_removal_dependencies(config, after_removal, scope)
        except (sonic_yang.SonicYangException, KeyError, ValueError) as err:
            # An incomplete relay entry can itself prevent YANG loading. Still list its path.
            problems.append(f"Cannot remove {name}: failed to check YANG references: {err}")
            refs = dhcp_relay_util.get_relay_references(config, after_removal)
    else:
        # Commands not yet using full YANG discovery retain their existing relay checks.
        refs = dhcp_relay_util.get_relay_references(config, after_removal)

    if refs:
        problems.append(f"Cannot remove {name}. Remove these references first:\n" + "\n".join(refs))
    if problems:
        ctx.fail("\n".join(problems))
    return after_removal
