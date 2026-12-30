import ipaddress
from collections import namedtuple
from types import SimpleNamespace
import click
import utilities_common.cli as clicommon

DHCPV4_RELAY_TABLE = "DHCPV4_RELAY"
DHCP_RELAY_TABLE = "DHCP_RELAY"
DHCPV4_SERVERS = "dhcp_servers"
DHCPV6_SERVERS = "dhcpv6_servers"
VALID_DEPENDENCY_OBJECT_TYPES = ("interface", "vrf", "vnet", "vlan",
                                 "interface_ip", "interface_vrf_bind", "interface_vrf_unbind")

# A DHCP relay configuration that blocks a command: the error message, and the entry, or with fields
# only those fields of it, that the command named in the message removes
Dependency = namedtuple("Dependency", ["message", "table", "key", "fields"])

force_option = click.option("-f", "--force-remove-dependencies", "force", is_flag=True,
                            help="Remove the DHCP relay configuration that blocks this command")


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


def _get_after_removal(db, object_name, object_type, ip_to_remove):
    """Return what the command leaves missing; this is the only function that knows the commands.

    no_ipv4: interfaces the command leaves without an IPv4 address
    no_ipv6: interfaces the command leaves without an IPv6 address
    no_intf: interfaces that no longer exist afterwards
    no_vrf: VRFs that no longer exist afterwards
    For example, config vrf del Vrf1 with Vlan1000 and Loopback1 bound to Vrf1 gives
    no_ipv4 = no_ipv6 = ['Vlan1000', 'Loopback1'], no_intf = ['Loopback1'] and no_vrf = ['Vrf1'].
    """
    after_removal = SimpleNamespace(no_ipv4=[], no_ipv6=[], no_intf=[], no_vrf=[])
    if object_type in ("interface", "vlan"):
        after_removal.no_intf.append(object_name)
        return after_removal

    if object_type in ("vrf", "vnet"):
        # Deleting a VRF or VNET removes all IPs and the entry of every interface bound to it. A VLAN
        # still exists afterwards (it is in the VLAN table), but a Loopback does not.
        bind_field = "vrf_name" if object_type == "vrf" else "vnet_name"
        intfs_bound_to_vrf_or_vnet = []
        for table in ("VLAN_INTERFACE", "LOOPBACK_INTERFACE"):
            for key, entry in db.get_table(table).items():
                # 'Vlan1000' is the interface itself and holds vrf_name/vnet_name; ('Vlan1000', ip) is one of its IPs
                if not isinstance(key, tuple) and entry.get(bind_field) == object_name:
                    intfs_bound_to_vrf_or_vnet.append(key)
        after_removal.no_ipv4 += intfs_bound_to_vrf_or_vnet
        after_removal.no_ipv6 += intfs_bound_to_vrf_or_vnet
        after_removal.no_intf += [intf for intf in intfs_bound_to_vrf_or_vnet if intf.startswith("Loopback")]
        if object_type == "vrf":
            after_removal.no_vrf.append(object_name)
        return after_removal

    # ip remove, vrf bind and vrf unbind act on one interface. Only VLANs (legacy DHCP servers) and
    # Loopbacks (DHCPV4_RELAY source_interface) matter here.
    if object_name.startswith("Vlan"):
        table = db.get_table("VLAN_INTERFACE")
    elif object_name.startswith("Loopback"):
        table = db.get_table("LOOPBACK_INTERFACE")
    else:
        # Ethernet ports, PortChannels and sub-interfaces end up here. No DHCP relay configuration
        # depends on their IPs or interface entries, so nothing is missing. The callers pass every
        # interface type so that they do not need to know which ones DHCP relay cares about; a rule
        # for another interface type in the future only needs a new elif above.
        return after_removal

    if object_type == "interface_ip":
        ips = {ipaddress.ip_interface(key[1]) for key in table
               if isinstance(key, tuple) and key[0] == object_name}
        # Removing one IP leaves no IPv4 (IPv6) only if it is the interface's only IPv4 (IPv6) address
        if {ip for ip in ips if ip.version == 4} == {ip_to_remove}:
            after_removal.no_ipv4.append(object_name)
        if {ip for ip in ips if ip.version == 6} == {ip_to_remove}:
            after_removal.no_ipv6.append(object_name)
        # Removing the last IP of a Loopback deletes its entry, unless it is bound to a VRF or VNET or
        # uses IPv6 link-local only mode
        entry = table.get(object_name)
        if (object_name.startswith("Loopback") and entry is not None and not ips - {ip_to_remove} and
                not entry.get("vrf_name") and not entry.get("vnet_name") and
                entry.get("ipv6_use_link_local_only") != "enable"):
            after_removal.no_intf.append(object_name)
    else:
        # vrf bind and vrf unbind remove all IPs of the interface; unbind also deletes its entry
        after_removal.no_ipv4.append(object_name)
        after_removal.no_ipv6.append(object_name)
        if (object_type == "interface_vrf_unbind" and object_name.startswith("Loopback") and
                object_name in table):
            after_removal.no_intf.append(object_name)
    return after_removal


def _check_legacy_dhcpv4_relay_dependencies(db, after_removal):
    # YANG enforces that VLAN.dhcp_servers needs an IPv4 address on the same VLAN, so we check each
    # VLAN the command leaves without IPv4 and reject the command while VLAN.dhcp_servers is set.
    problems = []
    for interface_name in after_removal.no_ipv4:
        dhcp_servers = db.get_entry("VLAN", interface_name).get(DHCPV4_SERVERS)
        if dhcp_servers:
            problems.append(Dependency(
                "Cannot leave interface {} without an IPv4 address, legacy DHCP servers are still configured,"
                " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                    interface_name, interface_name[len("Vlan"):], " ".join(dhcp_servers)),
                "VLAN", interface_name, (DHCPV4_SERVERS,)))
    return problems


def _check_legacy_dhcpv6_relay_dependencies(db, after_removal):
    # YANG enforces that VLAN.dhcpv6_servers needs an IPv6 address on the same VLAN, so we check each
    # VLAN the command leaves without IPv6 and reject the command while VLAN.dhcpv6_servers is set.
    problems = []
    for interface_name in after_removal.no_ipv6:
        dhcpv6_servers = db.get_entry("VLAN", interface_name).get(DHCPV6_SERVERS)
        if dhcpv6_servers:
            problems.append(Dependency(
                "Cannot leave interface {} without an IPv6 address, legacy DHCP servers are still configured,"
                " remove them first: config vlan dhcp_relay del {} {} --relay-type legacy".format(
                    interface_name, interface_name[len("Vlan"):], " ".join(dhcpv6_servers)),
                "VLAN", interface_name, (DHCPV6_SERVERS,)))
    return problems


def _check_dhcpv4_relay_dependencies(db, after_removal):
    relay_table = db.get_table(DHCPV4_RELAY_TABLE)
    problems = []

    # YANG enforces that each DHCPV4_RELAY key is an existing VLAN, so we check the interfaces that
    # no longer exist and reject the command while DHCPV4_RELAY has an entry for one of them.
    for relay_vlan in relay_table:
        if relay_vlan in after_removal.no_intf:
            problems.append(Dependency(
                f"{relay_vlan} cannot be removed as it is being used in {DHCPV4_RELAY_TABLE} table, "
                f"remove it first: config dhcpv4_relay del {relay_vlan}",
                DHCPV4_RELAY_TABLE, relay_vlan, None))

    # YANG enforces that DHCPV4_RELAY.source_interface is an existing port, PortChannel, VLAN or
    # Loopback, so we check the interfaces that no longer exist and reject the command while a
    # DHCPV4_RELAY entry uses one of them as source_interface.
    for relay_vlan, entry in relay_table.items():
        source_interface = entry.get("source_interface")
        # An entry whose own VLAN is removed is already reported above, and removing it removes this too
        if source_interface not in after_removal.no_intf or relay_vlan in after_removal.no_intf:
            continue
        # YANG also enforces that an enabled link_selection needs source_interface, and that
        # server_vrf needs an enabled link_selection, so the named command removes them as well.
        fields = ["source_interface"]
        if entry.get("link_selection") == "enable":
            fields.append("link_selection")
            if entry.get("server_vrf"):
                fields.append("server_vrf")
        del_options = " ".join("--" + field.replace("_", "-") for field in fields)
        problems.append(Dependency(f"Interface '{source_interface}' is in use by {relay_vlan}, remove it first: "
                                   f"config dhcpv4_relay del {relay_vlan} {del_options}",
                                   DHCPV4_RELAY_TABLE, relay_vlan, tuple(fields)))

    # YANG enforces that DHCPV4_RELAY.server_vrf is an existing VRF, so we check the VRFs that no
    # longer exist and reject the command while a DHCPV4_RELAY entry uses one of them as server_vrf.
    for relay_vlan, entry in relay_table.items():
        server_vrf = entry.get("server_vrf")
        if server_vrf in after_removal.no_vrf:
            problems.append(Dependency(f"VRF '{server_vrf}' is in use for dhcp_relay configurations for {relay_vlan}, "
                                       f"remove it first: config dhcpv4_relay del {relay_vlan} --server-vrf",
                                       DHCPV4_RELAY_TABLE, relay_vlan, ("server_vrf",)))
    return problems


def _check_dhcpv6_relay_dependencies(db, after_removal):
    # YANG enforces that each DHCP_RELAY key is an existing VLAN, so we check the interfaces that no
    # longer exist and reject the command while DHCP_RELAY has an entry for one of them.
    relay_keys = db.get_keys(DHCP_RELAY_TABLE)
    problems = []
    for vlan_name in after_removal.no_intf:
        if vlan_name not in relay_keys:
            continue
        dhcpv6_servers = db.get_entry(DHCP_RELAY_TABLE, vlan_name).get(DHCPV6_SERVERS, [])
        if not dhcpv6_servers:
            problems.append(Dependency(
                f"{vlan_name} cannot be removed as it is being used in {DHCP_RELAY_TABLE} table.",
                DHCP_RELAY_TABLE, vlan_name, None))
            continue
        problems.append(Dependency(
            f"{vlan_name} cannot be removed as it is being used in {DHCP_RELAY_TABLE} table, remove it first: "
            f"config dhcp_relay ipv6 destination del {vlan_name[len('Vlan'):]} {' '.join(dhcpv6_servers)}",
            DHCP_RELAY_TABLE, vlan_name, None))
    return problems


def check_dhcp_relay_dependencies(ctx, db, object_name, object_type, ip_to_remove=None, force=False):
    """Abort the CLI command if deleting or changing the target object would leave DHCP relay
    configuration that YANG rejects, or with force remove that configuration.

    First works out what the command leaves missing (_get_after_removal), then runs every check, one
    per DHCP relay configuration:
        - legacy DHCPv4: VLAN.dhcp_servers needs an IPv4 address on its VLAN
        - legacy DHCPv6: VLAN.dhcpv6_servers needs an IPv6 address on its VLAN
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
        force: Remove what each problem names, the same as its command, instead of failing.
    """
    if object_type not in VALID_DEPENDENCY_OBJECT_TYPES:
        raise ValueError("Unsupported object_type: {}".format(object_type))

    after_removal = _get_after_removal(db, object_name, object_type, ip_to_remove)
    problems = (_check_legacy_dhcpv4_relay_dependencies(db, after_removal) +
                _check_legacy_dhcpv6_relay_dependencies(db, after_removal) +
                _check_dhcpv4_relay_dependencies(db, after_removal) +
                _check_dhcpv6_relay_dependencies(db, after_removal))
    if problems and not force:
        ctx.fail("\n".join(problem.message for problem in problems) +
                 "\nOr rerun with -f/--force-remove-dependencies to remove all of the above.")

    restart = False
    for problem in problems:
        if problem.fields is None:
            db.set_entry(problem.table, problem.key, None)
            click.echo(f"Removed {problem.key} from {problem.table} table")
        else:
            entry = db.get_entry(problem.table, problem.key)
            for field in problem.fields:
                entry.pop(field, None)
            db.set_entry(problem.table, problem.key, entry)
            click.echo(f"Removed {', '.join(problem.fields)} from {problem.key} in {problem.table} table")
        # dhcp6relay and ISC dhcrelay read their configuration only when they start; dhcp4relay follows
        # DHCPV4_RELAY changes and nothing reads the legacy DHCPv6 servers
        restart = restart or problem.table == DHCP_RELAY_TABLE or (
            problem.fields == (DHCPV4_SERVERS,) and
            db.get_entry("DEVICE_METADATA", "localhost").get("has_sonic_dhcpv4_relay") != "True")
    if restart:
        handle_restart_dhcp_relay_service()
