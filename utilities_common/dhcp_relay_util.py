import click
import utilities_common.cli as clicommon

DHCPV4_SERVERS = "dhcp_servers"
DHCPV6_SERVERS = "dhcpv6_servers"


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


def check_dhcp_relay_dependencies(config, after_removal, cleared_interfaces):
    """Check the two legacy VLAN server must constraints that leafref lookup cannot see."""
    vlans = config.get("VLAN", {})
    cleared_vlans = cleared_interfaces.intersection(vlans)
    removed = {key for table, key in after_removal if table == "VLAN_INTERFACE" and "|" in key}
    if not cleared_vlans and not removed:
        return []
    remaining = config.get("VLAN_INTERFACE", {}).keys() - removed

    def interfaces_with_address(keys, version):
        return {key.split("|", 1)[0] for key in keys if "|" in key and (":" in key) == (version == 6)}

    problems = []
    for version, field in ((4, DHCPV4_SERVERS), (6, DHCPV6_SERVERS)):
        # Full address resets must check both families, even if one was already absent.
        affected = cleared_vlans | interfaces_with_address(removed, version)
        missing = affected - interfaces_with_address(remaining, version)
        for vlan in sorted(missing):
            servers = vlans.get(vlan, {}).get(field)
            if not servers:
                continue
            problems.append(
                f"Cannot leave interface {vlan} without an IPv{version} address, legacy DHCP servers are still "
                f"configured, remove them first: config vlan dhcp_relay del {vlan[4:]} {' '.join(servers)} "
                "--relay-type legacy")
    return problems
