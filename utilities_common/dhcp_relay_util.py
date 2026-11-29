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


def _get_ip_removals(db, object_name, object_type, ip_to_remove):
    """Return [(interface_name, ip)] for the interfaces the command removes IPs from; ip None means all.

    For example, config vrf del Vrf1 with Vlan1000 and Loopback1 bound to Vrf1 gives
    [('Vlan1000', None), ('Loopback1', None)]. For VRF or VNET deletion only VLANs and Loopbacks
    are listed, the interfaces that DHCP relay configuration depends on.
    """
    if object_type == "interface_ip":
        return [(object_name, ip_to_remove)]
    if object_type in ("interface_vrf_bind", "interface_vrf_unbind"):
        return [(object_name, None)]
    if object_type in ("vrf", "vnet"):
        # Deleting a VRF or VNET removes all IPs of every interface bound to it
        bind_field = "vrf_name" if object_type == "vrf" else "vnet_name"
        return [(key, None) for table in ("VLAN_INTERFACE", "LOOPBACK_INTERFACE")
                for key, entry in db.get_table(table).items()
                if not isinstance(key, tuple) and entry.get(bind_field) == object_name]
    return []


def _get_interface_removals(db, object_name, object_type, ip_to_remove=None):
    """Return the interfaces that the command removes, as YANG sees them.

    YANG finds an interface in PORT, PORTCHANNEL, VLAN or, for a Loopback, LOOPBACK_INTERFACE.
    Deleting a PortChannel, Loopback or VLAN removes that interface. IP and VRF commands do not
    change PORT, PORTCHANNEL or VLAN, but they can delete the LOOPBACK_INTERFACE entry of a Loopback.
    """
    if object_type in ("interface", "vlan"):
        return [object_name]
    if object_type == "interface_vrf_bind":
        # Binding a VRF deletes the interface entry and adds it back
        return []

    loopback_interface = db.get_table("LOOPBACK_INTERFACE")
    removals = []
    for interface_name, ip in _get_ip_removals(db, object_name, object_type, ip_to_remove):
        entry = loopback_interface.get(interface_name)
        if entry is None:
            continue
        if ip is not None:
            # Removing one IP deletes the entry only if no IP is left and the Loopback is not bound
            # to a VRF or VNET and does not use IPv6 link-local only mode
            ips_left = {ipaddress.ip_interface(key[1]) for key in loopback_interface
                        if isinstance(key, tuple) and key[0] == interface_name} - {ip}
            if (ips_left or entry.get("vrf_name") or entry.get("vnet_name") or
                    entry.get("ipv6_use_link_local_only") == "enable"):
                continue
        # Removing all IPs (vrf unbind, VRF or VNET deletion) deletes the entry
        removals.append(interface_name)
    return removals


def _check_legacy_dhcpv4_relay_dependencies(db, object_name, object_type, ip_to_remove):
    # YANG enforces that VLAN.dhcp_servers needs an IPv4 address on the same VLAN, so we check each
    # VLAN the command leaves without IPv4 and reject the command while VLAN.dhcp_servers is set.
    vlan_interface = db.get_table("VLAN_INTERFACE")
    problems = []
    for interface_name, ip in _get_ip_removals(db, object_name, object_type, ip_to_remove):
        # Removing all IPs leaves no IPv4; removing one leaves none only if it is the only IPv4 address
        if ip is not None:
            # Like YANG, an address without ':' is IPv4
            ipv4s = {ipaddress.ip_interface(key[1]) for key in vlan_interface
                     if isinstance(key, tuple) and key[0] == interface_name and ":" not in key[1]}
            if ipv4s != {ip}:
                continue
        dhcp_servers = db.get_entry("VLAN", interface_name).get(DHCPV4_SERVERS)
        if dhcp_servers:
            problems.append(
                "Cannot remove the last IPv4 address of interface {}, legacy DHCP servers are still configured,"
                " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                    interface_name, interface_name[len("Vlan"):], " ".join(dhcp_servers)))
    return problems


def _check_legacy_dhcpv6_relay_dependencies(db, object_name, object_type, ip_to_remove):
    # YANG enforces that VLAN.dhcpv6_servers needs an IPv6 address on the same VLAN, so we check each
    # VLAN the command leaves without IPv6 and reject the command while VLAN.dhcpv6_servers is set.
    vlan_interface = db.get_table("VLAN_INTERFACE")
    problems = []
    for interface_name, ip in _get_ip_removals(db, object_name, object_type, ip_to_remove):
        # Removing all IPs leaves no IPv6; removing one leaves none only if it is the only IPv6 address
        if ip is not None:
            # Like YANG, an address with ':' is IPv6
            ipv6s = {ipaddress.ip_interface(key[1]) for key in vlan_interface
                     if isinstance(key, tuple) and key[0] == interface_name and ":" in key[1]}
            if ipv6s != {ip}:
                continue
        dhcpv6_servers = db.get_entry("VLAN", interface_name).get(DHCPV6_SERVERS)
        if dhcpv6_servers:
            problems.append(
                "Cannot remove the last IPv6 address of interface {}, legacy DHCP servers are still configured,"
                " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                    interface_name, interface_name[len("Vlan"):], " ".join(dhcpv6_servers)))
    return problems


def _check_dhcpv4_relay_dependencies(db, object_name, object_type, ip_to_remove):
    relay_table = db.get_table(DHCPV4_RELAY_TABLE)
    interface_removals = _get_interface_removals(db, object_name, object_type, ip_to_remove)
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


def _check_dhcpv6_relay_dependencies(db, object_name, object_type, ip_to_remove):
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

    Runs every check, one per DHCP relay configuration; each check works out what the command
    removes that its configuration depends on:
        - legacy DHCPv4: VLAN.dhcp_servers needs an IPv4 prefix on its VLAN
        - legacy DHCPv6: VLAN.dhcpv6_servers needs an IPv6 prefix on its VLAN
        - SONiC DHCPv4: DHCPV4_RELAY needs its VLAN, source_interface and server_vrf
        - SONiC DHCPv6: DHCP_RELAY needs its VLAN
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

    problems = (_check_legacy_dhcpv4_relay_dependencies(db, object_name, object_type, ip_to_remove) +
                _check_legacy_dhcpv6_relay_dependencies(db, object_name, object_type, ip_to_remove) +
                _check_dhcpv4_relay_dependencies(db, object_name, object_type, ip_to_remove) +
                _check_dhcpv6_relay_dependencies(db, object_name, object_type, ip_to_remove))
    if problems:
        ctx.fail("\n".join(problems))
