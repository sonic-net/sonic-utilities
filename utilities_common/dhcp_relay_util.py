import ipaddress
import click
import utilities_common.cli as clicommon

DHCPV4_RELAY_TABLE = "DHCPV4_RELAY"
DHCP_RELAY_TABLE = "DHCP_RELAY"
DHCPV4_SERVERS = "dhcp_servers"
DHCPV6_SERVERS = "dhcpv6_servers"
VALID_DEPENDENCY_OBJECT_TYPES = ("interface", "vrf", "vnet", "vlan", "vlan_ip")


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


def _get_target_vlans(db, object_name, object_type):
    """Return VLAN names whose IP addresses are affected by the operation.

    In VLAN_INTERFACE, base entries are strings ('Vlan1000', holding vrf_name/vnet_name)
    and IP entries are 2-tuples (('Vlan1000', '192.168.0.1/21')).
    """
    if object_type == "vlan_ip":
        return [object_name] if object_name.startswith("Vlan") else []
    if object_type in ("vrf", "vnet"):
        # Deleting a VRF or VNET strips all IPs from every VLAN bound to it.
        bind_field = "vrf_name" if object_type == "vrf" else "vnet_name"
        return [
            key for key, entry in db.get_table("VLAN_INTERFACE").items()
            if not isinstance(key, tuple) and entry.get(bind_field) == object_name
        ]
    return []


def _get_vlan_ipaddresses(db, vlan_name):
    """Return the set of ip_interface prefixes configured on vlan_name in VLAN_INTERFACE."""
    ipaddresses = set()
    for key in db.get_keys("VLAN_INTERFACE"):
        if isinstance(key, tuple) and len(key) == 2 and key[0] == vlan_name:
            ipaddresses.add(ipaddress.ip_interface(key[1]))
    return ipaddresses


def _check_legacy_dhcpv4_relay_dependencies(db, object_name, object_type, ips_to_remove=None):
    # YANG enforces that legacy VLAN.dhcp_servers requires an IPv4 prefix in VLAN_INTERFACE
    # on the same VLAN, so check VLAN IP removals and reject removing the last IPv4 prefix
    # while VLAN.dhcp_servers is configured.
    remove_all = object_type in ("vrf", "vnet") or ips_to_remove is None
    for vlan_name in _get_target_vlans(db, object_name, object_type):
        current_v4 = {ip for ip in _get_vlan_ipaddresses(db, vlan_name) if ip.version == 4}
        removing_v4 = current_v4 if remove_all else current_v4 & set(ips_to_remove)
        if removing_v4 and not (current_v4 - removing_v4):
            dhcp_servers = db.get_entry("VLAN", vlan_name).get(DHCPV4_SERVERS)
            if dhcp_servers:
                raise ValueError(
                    "Cannot remove the last IPv4 address of interface {}, legacy DHCP servers are still configured,"
                    " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                        vlan_name, vlan_name[len("Vlan"):], " ".join(dhcp_servers)))


def _check_legacy_dhcpv6_relay_dependencies(db, object_name, object_type, ips_to_remove=None):
    # YANG enforces that legacy VLAN.dhcpv6_servers requires an IPv6 prefix in VLAN_INTERFACE
    # on the same VLAN, so check VLAN IP removals and reject removing the last IPv6 prefix
    # while VLAN.dhcpv6_servers is configured.
    remove_all = object_type in ("vrf", "vnet") or ips_to_remove is None
    for vlan_name in _get_target_vlans(db, object_name, object_type):
        current_v6 = {ip for ip in _get_vlan_ipaddresses(db, vlan_name) if ip.version == 6}
        removing_v6 = current_v6 if remove_all else current_v6 & set(ips_to_remove)
        if removing_v6 and not (current_v6 - removing_v6):
            dhcpv6_servers = db.get_entry("VLAN", vlan_name).get(DHCPV6_SERVERS)
            if dhcpv6_servers:
                raise ValueError(
                    "Cannot remove the last IPv6 address of interface {}, legacy DHCP servers are still configured,"
                    " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                        vlan_name, vlan_name[len("Vlan"):], " ".join(dhcpv6_servers)))


def _check_dhcpv4_relay_dependencies(db, object_name, object_type):
    if object_type == "vlan":
        if object_name in db.get_table(DHCPV4_RELAY_TABLE):
            raise ValueError(
                f"{object_name} cannot be removed as it is being used in {DHCPV4_RELAY_TABLE} table, "
                f"remove it first: config dhcpv4_relay del {object_name}"
            )
        return

    if object_type not in ("interface", "vrf"):
        return

    # Preserve existing gate: interface/vrf source_interface/server_vrf checks run when SONiC DHCPv4 relay is enabled
    feature_table = db.get_table("DEVICE_METADATA")
    dhcp_relay_feature = feature_table.get("localhost", {})
    if dhcp_relay_feature.get("has_sonic_dhcpv4_relay") != "True":
        return

    for relay_vlan, data in db.get_table(DHCPV4_RELAY_TABLE).items():
        if object_type == "interface":
            if data.get("source_interface") == object_name:
                raise ValueError(f"Interface '{object_name}' is in use by {relay_vlan}")
        elif object_type == "vrf":
            if data.get("server_vrf") == object_name:
                raise ValueError(f"VRF '{object_name}' is in use for dhcp_relay configurations for {relay_vlan}")


def _check_dhcpv6_relay_dependencies(db, object_name, object_type):
    if object_type != "vlan":
        return
    if object_name in db.get_keys(DHCP_RELAY_TABLE):
        dhcpv6_servers = db.get_entry(DHCP_RELAY_TABLE, object_name).get(DHCPV6_SERVERS, [])
        if not dhcpv6_servers:
            raise ValueError(f"{object_name} cannot be removed as it is being used in {DHCP_RELAY_TABLE} table.")
        vid = object_name[len("Vlan"):]
        raise ValueError(
            f"{object_name} cannot be removed as it is being used in {DHCP_RELAY_TABLE} table, remove it first: "
            f"config dhcp_relay ipv6 destination del {vid} {' '.join(dhcpv6_servers)}"
        )


def check_dhcp_relay_dependencies(ctx, db, object_name, object_type, ips_to_remove=None):
    """Abort the CLI command if deleting or modifying the target object breaks
    legacy VLAN DHCP, SONiC DHCPv4 relay, or DHCPv6 relay dependencies.

    Args:
        ctx: Active Click context used to call ctx.fail() on violation.
        db: ConfigDBConnector-compatible handle.
        object_name: Name of the specific object being deleted or modified
            (e.g. 'PortChannel0001', 'Loopback0', 'Vrf1', 'Vnet_1000', 'Vlan1000').
        object_type: Kind of target object:
            - 'interface': PortChannel/Loopback deletion (DHCPV4_RELAY source_interface).
            - 'vrf': VRF deletion (DHCPV4_RELAY server_vrf and bound VLANs' legacy DHCP IPs).
            - 'vnet': VNET deletion (bound VLANs' legacy DHCP IPs).
            - 'vlan': VLAN deletion (DHCPV4_RELAY and DHCP_RELAY entries).
            - 'vlan_ip': VLAN IP removal, including VRF/VNET bind/unbind (legacy DHCP IPs).
        ips_to_remove: For 'vlan_ip', iterable of ip_interface objects being removed;
            None means all IPs of object_name are being removed.
    """
    if object_type not in VALID_DEPENDENCY_OBJECT_TYPES:
        raise ValueError("Unsupported object_type: {}".format(object_type))

    try:
        _check_legacy_dhcpv4_relay_dependencies(db, object_name, object_type, ips_to_remove)
        _check_legacy_dhcpv6_relay_dependencies(db, object_name, object_type, ips_to_remove)
        _check_dhcpv4_relay_dependencies(db, object_name, object_type)
        _check_dhcpv6_relay_dependencies(db, object_name, object_type)
    except ValueError as e:
        ctx.fail(str(e))
