"""IPv6 Neighbor Discovery and Router Advertisement configuration."""

import functools
import ipaddress

import click
import jsonpatch
import utilities_common.cli as clicommon
from generic_config_updater.gu_common import GenericConfigUpdaterError

from .validated_config_db_connector import ValidatedConfigDBConnector


ND_PARENT_TABLES = ("INTERFACE", "PORTCHANNEL_INTERFACE", "VLAN_INTERFACE", "VLAN_SUB_INTERFACE")


def _nd_parent_table(interface_name):
    """Return the parent ConfigDB table for ND, or None if ND does not apply."""
    if not interface_name:
        return None
    if "." in interface_name:
        parent = interface_name.split(".", 1)[0]
        # Long (Ethernet/PortChannel) and short (Eth/Po) VLAN subinterface names.
        if parent.startswith("Eth") or parent.startswith("Po"):
            return "VLAN_SUB_INTERFACE"
        return None
    if interface_name.startswith("Ethernet"):
        return "INTERFACE"
    if interface_name.startswith("PortChannel"):
        return "PORTCHANNEL_INTERFACE"
    if interface_name.startswith("Vlan"):
        return "VLAN_INTERFACE"
    return None


def parent_non_nd_fields(entry):
    """Return non-ND fields from a parent interface entry."""
    return {k: v for k, v in (entry or {}).items()
            if not k.startswith("nd_") and k != "NULL"}


def has_nd_ra_config(entry):
    """Return True if the entry has any nd_* fields."""
    return any(field.startswith("nd_") for field in entry)


def interface_nd_prefix_keys(db, interface_type, interface_name):
    """Return ND prefix keys for the given interface."""
    if interface_type not in ND_PARENT_TABLES:
        return []
    keys = []
    for key in db.get_keys(interface_type + "_ND_PREFIX"):
        key_interface = key[0] if isinstance(key, tuple) else str(key).split("|")[0]
        if key_interface == interface_name:
            keys.append(key)
    return keys


def is_nd_only_parent_row(db, table, interface_name):
    """Return True if the parent interface row holds nothing but ND configuration."""
    entry = db.get_entry(table, interface_name)
    if parent_non_nd_fields(entry):
        return False
    return has_nd_ra_config(entry) or bool(interface_nd_prefix_keys(db, table, interface_name))


def nd_prefix_exists(db, table, entry_key):
    """Return True if the ND prefix entry exists."""
    keys = db.get_keys(table)
    if entry_key in keys:
        return True
    if isinstance(entry_key, tuple):
        return "|".join(str(part) for part in entry_key) in keys
    return False


def _delete_nd_prefixes_for_interface(db, interface_type, interface_name):
    """Delete all ND prefixes for the given interface."""
    if interface_type not in ND_PARENT_TABLES:
        return
    table = interface_type + "_ND_PREFIX"
    for key in interface_nd_prefix_keys(db, interface_type, interface_name):
        db.set_entry(table, key, None)


def _interface_has_ip_keys(db, table, interface_name):
    """Return True if the interface has IP address entries."""
    return any(isinstance(key, tuple) and key[0] == interface_name
               for key in db.get_keys(table))


def maybe_remove_nd_parent_stub(db, table, interface_name):
    """Remove the parent interface entry if it exists only for ND."""
    if table not in ND_PARENT_TABLES or table == "VLAN_SUB_INTERFACE":
        return
    if _interface_has_ip_keys(db, table, interface_name):
        return
    entry = db.get_entry(table, interface_name) or {}
    if entry.get("vrf_name") or entry.get("vnet_name"):
        return
    parent_exists = interface_name in db.get_keys(table)
    if interface_nd_prefix_keys(db, table, interface_name):
        if not parent_exists:
            db.set_entry(table, interface_name, {"NULL": "NULL"})
        return
    if has_nd_ra_config(entry):
        return
    if entry.get("ipv6_use_link_local_only") == "enable":
        return
    leftover = {k: v for k, v in entry.items() if k != "NULL"}
    if leftover:
        return
    if parent_exists:
        db.set_entry(table, interface_name, None)


def clear_interface_nd_config(db, interface_name):
    """Remove ND prefixes and scalar ND RA settings from the given interface."""
    parent_table = _nd_parent_table(interface_name)
    if parent_table is None:
        return
    _delete_nd_prefixes_for_interface(db, parent_table, interface_name)
    leftover = parent_non_nd_fields(db.get_entry(parent_table, interface_name))
    if leftover:
        db.set_entry(parent_table, interface_name, leftover)
        return
    if interface_name not in db.get_keys(parent_table):
        return
    # VLAN subinterfaces are L3 objects of their own; never delete the parent row
    # when clearing ND. Keep a NULL stub if only ND fields were present.
    if parent_table == "VLAN_SUB_INTERFACE":
        db.set_entry(parent_table, interface_name, {"NULL": "NULL"})
        return
    db.set_entry(parent_table, interface_name,
                 {"NULL": "NULL"} if _interface_has_ip_keys(db, parent_table, interface_name) else None)


def get_ipv6_intf_type(ctx, db, interface_name):
    """Return the interface name and ConfigDB table for IPv6 ND."""
    from . import main as config_main

    if clicommon.get_interface_naming_mode() == "alias":
        interface_name = config_main.interface_alias_to_name(db, interface_name)
        if interface_name is None:
            ctx.fail("'interface_name' is None!")

    interface_type = _nd_parent_table(interface_name)
    if interface_type is None:
        ctx.fail("'interface_name' is not valid. Valid names [Ethernet/PortChannel/Vlan/subinterface]")

    if interface_type == "VLAN_INTERFACE":
        if not config_main.validate_vlan_exists(db, interface_name):
            ctx.fail("Interface name %s is invalid. Please enter a valid interface name!!" % (interface_name))
    else:
        if config_main.interface_name_is_valid(db, interface_name) is False:
            ctx.fail("Interface name %s is invalid. Please enter a valid interface name!!" % (interface_name))

    # L2 membership and access/trunk mode apply to the parent port or PortChannel,
    # not to a VLAN subinterface (which is already an L3 object).
    if interface_type != "VLAN_SUB_INTERFACE":
        portchannel_member_table = db.get_table('PORTCHANNEL_MEMBER')
        if config_main.interface_is_in_portchannel(portchannel_member_table, interface_name):
            ctx.fail("{} is configured as a member of portchannel. Cannot configure IPv6 ND!"
                     .format(interface_name))

        vlan_member_table = db.get_table('VLAN_MEMBER')
        if config_main.interface_is_in_vlan(vlan_member_table, interface_name):
            ctx.fail("{} is configured as a member of vlan. Cannot configure IPv6 ND!"
                     .format(interface_name))

        if interface_type in ("INTERFACE", "PORTCHANNEL_INTERFACE"):
            if clicommon.is_valid_port(db, interface_name):
                l2_entry = db.get_entry('PORT', interface_name)
            elif clicommon.is_valid_portchannel(db, interface_name):
                l2_entry = db.get_entry('PORTCHANNEL', interface_name)
            else:
                l2_entry = {}

            l2_mode = l2_entry.get("mode")
            if l2_mode in ("trunk", "access"):
                ctx.fail("Interface {} is in {} mode and needs to be in routed mode to configure IPv6 ND!"
                         .format(interface_name, l2_mode))

    return interface_name, interface_type


def _nd_bool_value(state):
    """Map enable/disable to ConfigDB, or None when the argument is omitted."""
    if state is None:
        return None
    return "true" if state == "enable" else "false"


def _mod_ipv6_nd_entry(db, table, key, data):
    """Update an ND entry. A None value removes the field."""
    to_set = {field: value for field, value in data.items() if value is not None}
    existing = db.get_entry(table, key) or {}
    to_remove = [field for field, value in data.items() if value is None and field in existing]
    if not to_remove:
        if to_set:
            # ValidatedConfigDBConnector.mod_entry cannot build a patch path from a tuple key
            db.mod_entry(table, "|".join(key) if isinstance(key, tuple) else key, to_set)
        return
    # ConfigDBConnector cannot delete a single field, so removal rewrites the whole row
    merged = {k: v for k, v in existing.items() if k not in to_remove and k != "NULL"}
    merged.update(to_set)
    db.set_entry(table, key, merged or {"NULL": "NULL"})
    if not merged:
        maybe_remove_nd_parent_stub(db, table, key)


def _config_db(ctx):
    """Return the ConfigDB connector, YANG-validated when validation is enabled."""
    return ValidatedConfigDBConnector(ctx.obj['config_db'])


def _fail_on_invalid_config(func):
    """Report a ConfigDB write rejected by YANG validation as a CLI error."""
    @functools.wraps(func)
    def wrapper(ctx, *args, **kwargs):
        try:
            return func(ctx, *args, **kwargs)
        except (ValueError, jsonpatch.JsonPatchException, GenericConfigUpdaterError) as error:
            ctx.fail("Invalid ConfigDB. Error: {}".format(error))
    return wrapper


@click.group('nd')
def nd():
    """IPv6 Neighbor Discovery configuration"""
    pass


@nd.command('reachable-time')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('reachable_time', metavar='<reachable_time>', required=False, type=click.IntRange(1, 3600000))
def nd_ra_reachable_time(ctx, interface_name, reachable_time):
    """Configure IPv6 ND reachable time in milliseconds (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_reachable_time": reachable_time})


@nd.command('managed-config-flag')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('state', metavar='<enable|disable>', required=False, type=click.Choice(["enable", "disable"]))
def nd_ra_managed_flag(ctx, interface_name, state):
    """Configure IPv6 RA managed address configuration flag (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_managed_config_flag": _nd_bool_value(state)})


@nd.command('other-config-flag')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('state', metavar='<enable|disable>', required=False, type=click.Choice(["enable", "disable"]))
def nd_ra_other_flag(ctx, interface_name, state):
    """Configure IPv6 RA other configuration flag (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_other_config_flag": _nd_bool_value(state)})


def _get_effective_ra_interval_seconds(entry, new_interval=None, new_interval_msec=None, clearing=False):
    """Return the RA interval in seconds."""
    if new_interval is not None:
        return new_interval
    if new_interval_msec is not None:
        return new_interval_msec / 1000.0
    if clearing:
        return 600
    if "nd_ra_interval_msec" in entry:
        return int(entry["nd_ra_interval_msec"]) / 1000.0
    if "nd_ra_interval" in entry:
        return int(entry["nd_ra_interval"])
    return 600


def _get_effective_ra_lifetime_seconds(entry, new_lifetime=None):
    """Return the RA lifetime in seconds."""
    if new_lifetime is not None:
        return new_lifetime
    if "nd_ra_lifetime" in entry:
        return int(entry["nd_ra_lifetime"])
    return 1800


def _validate_ra_lifetime_vs_interval(ctx, db, interface_type, interface_name,
                                      new_interval=None, new_interval_msec=None, new_lifetime=None,
                                      clearing_interval=False):
    """Fail if RA lifetime is set and is less than the RA interval."""
    entry = db.get_entry(interface_type, interface_name) or {}
    effective_interval = _get_effective_ra_interval_seconds(entry, new_interval, new_interval_msec, clearing_interval)
    effective_lifetime = _get_effective_ra_lifetime_seconds(entry, new_lifetime)
    if effective_lifetime != 0 and effective_lifetime < effective_interval:
        ctx.fail("RA lifetime ({}) must be 0 or >= RA interval ({}) for interface {}"
                 .format(effective_lifetime, effective_interval, interface_name))


@nd.command('ra-interval')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interval', metavar='<interval>', required=False, type=click.IntRange(1, 1800))
def nd_ra_interval(ctx, interface_name, interval):
    """Configure IPv6 RA interval in seconds (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _validate_ra_lifetime_vs_interval(ctx, db, interface_type, interface_name,
                                      new_interval=interval, clearing_interval=interval is None)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_ra_interval": interval,
                        "nd_ra_interval_msec": None})


@nd.command('ra-interval-msec')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('interval_msec', metavar='<interval_msec>', required=False, type=click.IntRange(70, 1800000))
def nd_ra_interval_msec(ctx, interface_name, interval_msec):
    """Configure IPv6 RA interval in milliseconds (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _validate_ra_lifetime_vs_interval(ctx, db, interface_type, interface_name,
                                      new_interval_msec=interval_msec, clearing_interval=interval_msec is None)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_ra_interval_msec": interval_msec,
                        "nd_ra_interval": None})


@nd.command('ra-lifetime')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('lifetime', metavar='<lifetime>', required=False, type=click.IntRange(0, 9000))
def nd_ra_lifetime(ctx, interface_name, lifetime):
    """Configure IPv6 RA router lifetime in seconds (0 = non-default gw; omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    if lifetime is not None:
        _validate_ra_lifetime_vs_interval(ctx, db, interface_type, interface_name, new_lifetime=lifetime)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_ra_lifetime": lifetime})


@nd.command('ra-hop-limit')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('hop_limit', metavar='<hop_limit>', required=False, type=click.IntRange(0, 255))
def nd_ra_hop_limit(ctx, interface_name, hop_limit):
    """Configure IPv6 RA current hop limit (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_ra_hop_limit": hop_limit})


@nd.command('ra-retrans-interval')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('retrans_interval', metavar='<retrans_interval>', required=False,
                type=click.IntRange(0, 4294967295))
def nd_ra_retrans_interval(ctx, interface_name, retrans_interval):
    """Configure IPv6 ND neighbor solicitation retransmit interval in milliseconds (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_ra_retrans_interval": retrans_interval})


@nd.command('ra-router-preference')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('preference', metavar='<high|medium|low>', required=False,
                type=click.Choice(["high", "medium", "low"]))
def nd_ra_router_preference(ctx, interface_name, preference):
    """Configure IPv6 RA default router preference (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_router_preference": preference})


@nd.command('ra-mtu')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('mtu', metavar='<mtu>', required=False, type=click.IntRange(1, 65535))
def nd_ra_mtu(ctx, interface_name, mtu):
    """Configure IPv6 RA MTU option (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name, {"nd_mtu": mtu})


@nd.command('ra-adv-interval-option')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('state', metavar='<enable|disable>', required=False, type=click.Choice(["enable", "disable"]))
def nd_ra_adv_interval_option(ctx, interface_name, state):
    """Include the Advertisement Interval option in IPv6 Router Advertisements (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_adv_interval_option": _nd_bool_value(state)})


@nd.command('ra-fast-retrans')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('state', metavar='<enable|disable>', required=False, type=click.Choice(["enable", "disable"]))
def nd_ra_fast_retrans(ctx, interface_name, state):
    """Enable or disable fast retransmit of IPv6 Router Advertisements (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_ra_fast_retrans": _nd_bool_value(state)})


@nd.command('suppress-ra')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('state', metavar='<enable|disable>', required=False, type=click.Choice(["enable", "disable"]))
def nd_suppress_ra(ctx, interface_name, state):
    """Enable or disable suppression of IPv6 Router Advertisements (omit value to clear)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    _mod_ipv6_nd_entry(db, interface_type, interface_name,
                       {"nd_suppress_ra": _nd_bool_value(state)})


def _validate_ipv6_prefix(ctx, prefix):
    """Return a canonical IPv6 prefix, or fail if the value is invalid."""
    try:
        ip_net = ipaddress.ip_network(prefix, strict=False)
    except ValueError as err:
        ctx.fail("Prefix {} is not valid: {}".format(prefix, err))
    if ip_net.version != 6:
        ctx.fail("Prefix {} must be an IPv6 prefix".format(prefix))
    return str(ip_net)


# Prefix attributes that cannot be set with no-advertise.
_ND_PREFIX_MUTEX_ATTRS = (
    "nd_prefix_valid_lifetime",
    "nd_prefix_preferred_lifetime",
    "nd_prefix_router_address",
    "nd_prefix_off_link",
    "disable_autoconfiguration",
)


@nd.group('prefix')
def nd_prefix():
    """Configure IPv6 prefixes in Router Advertisements"""
    pass


@nd_prefix.command('add')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('prefix', metavar='<ipv6_prefix>', required=True)
@click.option('--no-advertise', 'no_advertise', is_flag=True, default=False,
              help="Restrict (do not advertise) the prefix in RA. Mutually exclusive with all other prefix options.")
@click.option('--valid-lifetime', 'valid_lifetime', type=click.IntRange(0, 4294967295), default=None,
              help="Valid lifetime in seconds for this prefix")
@click.option('--preferred-lifetime', 'preferred_lifetime', type=click.IntRange(0, 4294967295), default=None,
              help="Preferred lifetime in seconds for this prefix")
@click.option('--router-address/--no-router-address', 'router_address', default=None,
              help="Set/unset the Router Address flag on this prefix")
@click.option('--off-link/--on-link', 'off_link', default=None,
              help="Do not use this prefix for onlink determination")
@click.option('--no-autoconfig/--autoconfig', 'no_autoconfig', default=None,
              help="Do not use this prefix for autoconfiguration")
def nd_ra_prefix_add(ctx, interface_name, prefix, no_advertise, valid_lifetime, preferred_lifetime,
                     router_address, off_link, no_autoconfig):
    """Add/modify an IPv6 prefix in Router Advertisements (advertised by default)"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    canonical_prefix = _validate_ipv6_prefix(ctx, prefix)
    nd_prefix_type = interface_type + "_ND_PREFIX"

    other_opts_given = any(v is not None for v in (valid_lifetime, preferred_lifetime,
                                                   router_address, off_link, no_autoconfig))
    if no_advertise and other_opts_given:
        ctx.fail("--no-advertise cannot be combined with valid/preferred lifetime, "
                 "router-address, off-link or no-autoconfig options")

    entry_key = (interface_name, canonical_prefix)

    def _write_prefix_entry(entry):
        if len(db.get_entry(interface_type, interface_name)) == 0:
            db.set_entry(interface_type, interface_name, {"NULL": "NULL"})
        if nd_prefix_exists(db, nd_prefix_type, entry_key):
            _mod_ipv6_nd_entry(db, nd_prefix_type, entry_key, entry)
        else:
            fields = {k: v for k, v in entry.items() if v is not None}
            db.set_entry(nd_prefix_type, entry_key, fields or {"NULL": "NULL"})

    if no_advertise:
        entry = {"nd_prefix_no_advertise": "true"}
        for attr in _ND_PREFIX_MUTEX_ATTRS:
            entry[attr] = None
        _write_prefix_entry(entry)
        return

    existing_entry = db.get_entry(nd_prefix_type, entry_key) or {}

    def _effective(new_value, field_name):
        if new_value is not None:
            return new_value
        existing_value = existing_entry.get(field_name)
        if existing_value is None:
            return None
        return int(existing_value)

    if valid_lifetime is not None or preferred_lifetime is not None:
        effective_valid_lifetime = _effective(valid_lifetime, "nd_prefix_valid_lifetime")
        effective_preferred_lifetime = _effective(preferred_lifetime, "nd_prefix_preferred_lifetime")
        if effective_preferred_lifetime is not None and effective_valid_lifetime is None:
            ctx.fail("nd_prefix_valid_lifetime must be configured when nd_prefix_preferred_lifetime is set.")
        if effective_valid_lifetime is not None and effective_preferred_lifetime is None:
            ctx.fail("nd_prefix_preferred_lifetime must be configured when nd_prefix_valid_lifetime is set.")
        if effective_preferred_lifetime > effective_valid_lifetime:
            ctx.fail("Preferred lifetime ({}) cannot be greater than valid lifetime ({}) for prefix {}"
                     .format(effective_preferred_lifetime, effective_valid_lifetime, canonical_prefix))

    entry = {"nd_prefix_no_advertise": None}
    if valid_lifetime is not None:
        entry["nd_prefix_valid_lifetime"] = valid_lifetime
    if preferred_lifetime is not None:
        entry["nd_prefix_preferred_lifetime"] = preferred_lifetime
    if router_address is not None:
        entry["nd_prefix_router_address"] = "true" if router_address else None
    if off_link is not None:
        entry["nd_prefix_off_link"] = "true" if off_link else None
    if no_autoconfig is not None:
        entry["disable_autoconfiguration"] = "true" if no_autoconfig else None
    _write_prefix_entry(entry)


@nd_prefix.command('del')
@click.pass_context
@_fail_on_invalid_config
@click.argument('interface_name', metavar='<interface_name>', required=True)
@click.argument('prefix', metavar='<ipv6_prefix>', required=True)
def nd_ra_prefix_del(ctx, interface_name, prefix):
    """Remove an IPv6 prefix from Router Advertisements"""
    db = _config_db(ctx)
    interface_name, interface_type = get_ipv6_intf_type(ctx, db, interface_name)
    canonical_prefix = _validate_ipv6_prefix(ctx, prefix)
    nd_prefix_type = interface_type + "_ND_PREFIX"
    entry_key = (interface_name, canonical_prefix)
    if not nd_prefix_exists(db, nd_prefix_type, entry_key):
        ctx.fail("Prefix {} is not configured on interface {}".format(canonical_prefix, interface_name))
    db.set_entry(nd_prefix_type, entry_key, None)
    maybe_remove_nd_parent_stub(db, interface_type, interface_name)
