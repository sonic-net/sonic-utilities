import ipaddress
import click
import utilities_common.cli as clicommon

DHCPV4_RELAY_TABLE = "DHCPV4_RELAY"
DHCP_RELAY_TABLE = "DHCP_RELAY"
DHCPV4_SERVERS = "dhcp_servers"
DHCPV6_SERVERS = "dhcpv6_servers"
# Commands that remove IPs of one interface: ip remove, vrf bind, vrf unbind
INTERFACE_IP_OBJECT_TYPES = ("interface_ip", "interface_vrf_bind", "interface_vrf_unbind")
VALID_DEPENDENCY_OBJECT_TYPES = ("interface", "vrf", "vnet", "vlan") + INTERFACE_IP_OBJECT_TYPES


def restart_dhcp_relay_service():
    """
    Restart dhcp_relay service
    """
    click.echo("Restarting DHCP relay service...")
    clicommon.run_command(["systemctl", "stop", "dhcp_relay"], display_cmd=False)
    clicommon.run_command(["systemctl", "reset-failed", "dhcp_relay"], display_cmd=False)
    clicommon.run_command(["systemctl", "start", "dhcp_relay"], display_cmd=False)


def handle_restart_dhcp_relay_service():
    try:
        restart_dhcp_relay_service()
    except SystemExit as e:
        ctx = click.get_current_context()
        ctx.fail("Restart service dhcp_relay failed with error {}".format(e))


def _get_vlan_prefixes(db, object_name, object_type):
    """Return {vlan_name: set of ipaddress.ip_interface} for each VLAN whose prefixes the command removes."""
    # VLAN_INTERFACE keys: 'Vlan1000' holds vrf_name/vnet_name,
    # ('Vlan1000', '192.168.0.1/21') is one IP prefix of Vlan1000
    vlan_interface = db.get_table("VLAN_INTERFACE")
    if object_type in INTERFACE_IP_OBJECT_TYPES:
        vlans = [object_name] if object_name.startswith("Vlan") else []
    elif object_type in ("vrf", "vnet"):
        # Deleting a VRF or VNET removes the prefixes of each VLAN bound to it
        bind_field = "vrf_name" if object_type == "vrf" else "vnet_name"
        vlans = [key for key, entry in vlan_interface.items()
                 if not isinstance(key, tuple) and entry.get(bind_field) == object_name]
    else:
        return {}

    prefixes = {vlan_name: set() for vlan_name in vlans}
    for key in vlan_interface:
        if isinstance(key, tuple) and len(key) == 2 and key[0] in prefixes:
            prefixes[key[0]].add(ipaddress.ip_interface(key[1]))
    return prefixes


def _get_vlan_ipv4_removals(db, object_name, object_type, ip_to_remove=None):
    """Return the VLANs that the command leaves without IPv4, among those that have IPv4 before it."""
    removals = []
    for vlan_name, prefixes in _get_vlan_prefixes(db, object_name, object_type).items():
        ipv4_prefixes = {prefix for prefix in prefixes if prefix.version == 4}
        # ip remove removes its one prefix; the other commands remove every prefix
        if ipv4_prefixes and (object_type != "interface_ip" or ipv4_prefixes == {ip_to_remove}):
            removals.append(vlan_name)
    return removals


def _get_vlan_ipv6_removals(db, object_name, object_type, ip_to_remove=None):
    """Return the VLANs that the command leaves without IPv6, among those that have IPv6 before it."""
    removals = []
    for vlan_name, prefixes in _get_vlan_prefixes(db, object_name, object_type).items():
        ipv6_prefixes = {prefix for prefix in prefixes if prefix.version == 6}
        # ip remove removes its one prefix; the other commands remove every prefix
        if ipv6_prefixes and (object_type != "interface_ip" or ipv6_prefixes == {ip_to_remove}):
            removals.append(vlan_name)
    return removals


def _get_interface_removals(db, object_name, object_type, ip_to_remove=None):
    """Return the interfaces that the command removes, as YANG sees them.

    YANG finds an interface in PORT, PORTCHANNEL, VLAN or, for a Loopback, LOOPBACK_INTERFACE.
    Deleting a PortChannel, Loopback or VLAN removes that interface. IP and VRF commands do not
    change PORT, PORTCHANNEL or VLAN, but they can delete the LOOPBACK_INTERFACE entry of a Loopback.
    """
    if object_type in ("interface", "vlan"):
        return [object_name]

    loopback_interface = db.get_table("LOOPBACK_INTERFACE")
    if object_type in ("vrf", "vnet"):
        # Deleting a VRF or VNET deletes the entry of each Loopback bound to it
        bind_field = "vrf_name" if object_type == "vrf" else "vnet_name"
        return [key for key, entry in loopback_interface.items()
                if not isinstance(key, tuple) and entry.get(bind_field) == object_name]

    if object_type not in INTERFACE_IP_OBJECT_TYPES or object_name not in loopback_interface:
        return []
    if object_type == "interface_vrf_unbind":
        # Unbinding a VRF deletes the interface entry
        return [object_name]
    if object_type == "interface_ip":
        # Removing the last IP of a Loopback deletes its entry, unless it is bound to a VRF or VNET
        # or uses IPv6 link-local only mode
        entry = loopback_interface[object_name]
        current = {ipaddress.ip_interface(key[1]) for key in loopback_interface
                   if isinstance(key, tuple) and len(key) == 2 and key[0] == object_name}
        remaining = current - {ip_to_remove}
        if (not remaining and not entry.get("vrf_name") and not entry.get("vnet_name") and
                entry.get("ipv6_use_link_local_only") != "enable"):
            return [object_name]
    # Binding a VRF deletes the interface entry and adds it back
    return []


def _check_legacy_dhcpv4_relay_dependencies(db, vlan_ipv4_removals):
    # YANG enforces that VLAN.dhcp_servers needs an IPv4 prefix on the same VLAN in VLAN_INTERFACE,
    # so we check each VLAN the command leaves without IPv4 and reject the command while
    # VLAN.dhcp_servers is set.
    problems = []
    for vlan_name in vlan_ipv4_removals:
        dhcp_servers = db.get_entry("VLAN", vlan_name).get(DHCPV4_SERVERS)
        if dhcp_servers:
            problems.append(
                "Cannot remove the last IPv4 address of interface {}, legacy DHCP servers are still configured,"
                " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                    vlan_name, vlan_name[len("Vlan"):], " ".join(dhcp_servers)))
    return problems


def _check_legacy_dhcpv6_relay_dependencies(db, vlan_ipv6_removals):
    # YANG enforces that VLAN.dhcpv6_servers needs an IPv6 prefix on the same VLAN in VLAN_INTERFACE,
    # so we check each VLAN the command leaves without IPv6 and reject the command while
    # VLAN.dhcpv6_servers is set.
    problems = []
    for vlan_name in vlan_ipv6_removals:
        dhcpv6_servers = db.get_entry("VLAN", vlan_name).get(DHCPV6_SERVERS)
        if dhcpv6_servers:
            problems.append(
                "Cannot remove the last IPv6 address of interface {}, legacy DHCP servers are still configured,"
                " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                    vlan_name, vlan_name[len("Vlan"):], " ".join(dhcpv6_servers)))
    return problems


def _check_dhcpv4_relay_dependencies(db, object_name, object_type, interface_removals):
    relay_table = db.get_table(DHCPV4_RELAY_TABLE)
    problems = []

    if object_type == "vlan" and object_name in relay_table:
        # YANG enforces that each DHCPV4_RELAY key is an existing VLAN, so we check VLAN deletion
        # and reject it while DHCPV4_RELAY has an entry for that VLAN.
        problems.append(
            f"{object_name} cannot be removed as it is being used in {DHCPV4_RELAY_TABLE} table, "
            f"remove it first: config dhcpv4_relay del {object_name}"
        )

    # YANG enforces that DHCPV4_RELAY.source_interface is an existing port, PortChannel, VLAN or
    # Loopback, so we check every interface the command removes and reject it while a
    # DHCPV4_RELAY entry uses that interface as source_interface.
    for relay_vlan, entry in relay_table.items():
        source_interface = entry.get("source_interface")
        if source_interface not in interface_removals:
            continue
        if object_type == "vlan" and relay_vlan == object_name:
            # The VLAN's own entry is already reported above, and removing it removes this too
            continue
        # YANG also enforces that an enabled link_selection needs source_interface, and that
        # server_vrf needs an enabled link_selection, so the named command removes them as well.
        del_options = "--source-interface"
        if entry.get("link_selection") == "enable":
            del_options += " --link-selection"
            if entry.get("server_vrf"):
                del_options += " --server-vrf"
        problems.append(f"Interface '{source_interface}' is in use by {relay_vlan}, remove it first: "
                        f"config dhcpv4_relay del {relay_vlan} {del_options}")

    if object_type == "vrf":
        # YANG enforces that DHCPV4_RELAY.server_vrf is an existing VRF, so we check VRF deletion and
        # reject it while a DHCPV4_RELAY entry uses that VRF as server_vrf.
        for relay_vlan, entry in relay_table.items():
            if entry.get("server_vrf") == object_name:
                problems.append(f"VRF '{object_name}' is in use for dhcp_relay configurations for {relay_vlan}, "
                                f"remove it first: config dhcpv4_relay del {relay_vlan} --server-vrf")
    return problems


def _check_dhcpv6_relay_dependencies(db, object_name, object_type):
    # YANG enforces that each DHCP_RELAY key is an existing VLAN, so we check VLAN deletion and
    # reject it while DHCP_RELAY has an entry for that VLAN.
    if object_type != "vlan" or object_name not in db.get_keys(DHCP_RELAY_TABLE):
        return []
    dhcpv6_servers = db.get_entry(DHCP_RELAY_TABLE, object_name).get(DHCPV6_SERVERS, [])
    if not dhcpv6_servers:
        return [f"{object_name} cannot be removed as it is being used in {DHCP_RELAY_TABLE} table."]
    vid = object_name[len("Vlan"):]
    return [
        f"{object_name} cannot be removed as it is being used in {DHCP_RELAY_TABLE} table, remove it first: "
        f"config dhcp_relay ipv6 destination del {vid} {' '.join(dhcpv6_servers)}"
    ]


def check_dhcp_relay_dependencies(ctx, db, object_name, object_type, ip_to_remove=None):
    """Abort the CLI command if deleting or changing the target object would leave DHCP relay
    configuration that YANG rejects.

    First works out what the command removes: the VLANs left without IPv4 (used by the legacy DHCPv4
    check), the VLANs left without IPv6 (used by the legacy DHCPv6 check) and the interfaces (used by
    the SONiC DHCPv4 check). Then runs every check, one per DHCP relay configuration:
        - legacy DHCPv4: VLAN.dhcp_servers
        - legacy DHCPv6: VLAN.dhcpv6_servers
        - SONiC DHCPv4: DHCPV4_RELAY table
        - SONiC DHCPv6: DHCP_RELAY table
    Each check returns all the problems it finds; the command fails with all of them, one per line,
    so the user can fix everything in one go.

    Args:
        ctx: Active Click context used to call ctx.fail() on violation.
        db: ConfigDBConnector-compatible handle.
        object_name: Name of the object being deleted or changed
            (e.g. 'PortChannel0001', 'Loopback0', 'Vrf1', 'Vnet_1000', 'Vlan1000').
        object_type: Kind of object and command:
            - 'interface': PortChannel or Loopback deletion.
            - 'vrf': VRF deletion; also removes the IPs and entries of the interfaces bound to it.
            - 'vnet': VNET deletion; also removes the IPs and entries of the interfaces bound to it.
            - 'vlan': VLAN deletion.
            - 'interface_ip': config interface ip remove.
            - 'interface_vrf_bind': config interface vrf bind; removes all IPs of the interface.
            - 'interface_vrf_unbind': config interface vrf unbind; removes all IPs and the entry
              of the interface.
        ip_to_remove: For 'interface_ip', the ip_interface object being removed.
            Not used by other object types.
    """
    if object_type not in VALID_DEPENDENCY_OBJECT_TYPES:
        raise ValueError("Unsupported object_type: {}".format(object_type))

    vlan_ipv4_removals = _get_vlan_ipv4_removals(db, object_name, object_type, ip_to_remove)
    vlan_ipv6_removals = _get_vlan_ipv6_removals(db, object_name, object_type, ip_to_remove)
    interface_removals = _get_interface_removals(db, object_name, object_type, ip_to_remove)
    problems = (_check_legacy_dhcpv4_relay_dependencies(db, vlan_ipv4_removals) +
                _check_legacy_dhcpv6_relay_dependencies(db, vlan_ipv6_removals) +
                _check_dhcpv4_relay_dependencies(db, object_name, object_type, interface_removals) +
                _check_dhcpv6_relay_dependencies(db, object_name, object_type))
    if problems:
        ctx.fail("\n".join(problems))
