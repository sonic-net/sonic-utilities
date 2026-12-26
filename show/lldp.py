import click
import utilities_common.cli as clicommon
from natsort import natsorted
from tabulate import tabulate

LLDP_GLOBAL_TABLE = "LLDP"
LLDP_GLOBAL_KEY = "GLOBAL"
LLDP_PORT_TABLE = "LLDP_PORT"
LLDP_CUSTOM_TLV_TABLE = "LLDP_CUSTOM_TLV"
LLDP_STATISTICS_TABLE = "LLDP_STATISTICS"
LLDP_STATISTICS_GLOBAL_KEY = "GLOBAL"
# Field of LLDP|GLOBAL and LLDP_PORT selecting the custom TLVs to advertise.
LLDP_CUSTOM_TLV_NAMES = "custom_tlv_names"

# COUNTERS_DB field -> CLI column. Labels and order match
# `lldpcli show statistics`. `Deleted` is not stored in COUNTERS_DB.
LLDP_STAT_FIELDS = (
    ("frame_out", "Transmitted"),
    ("frame_in", "Received"),
    ("frame_discard", "Discarded"),
    ("tlv_unknown", "Unrecognized"),
    ("entries_aged_out", "Ageout"),
    ("tlv_accepted", "Inserted"),
)

# Defaults of sonic-lldp.yang / lldpd used for the effective configuration.
LLDP_GLOBAL_DEFAULTS = {
    "enabled": "true",
    "hello_time": "30",
    "multiplier": "4",
    "supp_mgmt_address_tlv": "false",
    "supp_system_capabilities_tlv": "false",
}


def merge_global_defaults(entry):
    """Return LLDP|GLOBAL with the YANG defaults filled in"""
    return {**LLDP_GLOBAL_DEFAULTS, **(entry or {})}


def custom_tlv_names_display(*entries):
    """Return the custom TLVs selected by the entries as one display string"""
    names = set()
    for entry in entries:
        names.update((entry or {}).get(LLDP_CUSTOM_TLV_NAMES, []))
    return ", ".join(natsorted(names)) or "-"


def tlv_display_value(suppress):
    return "suppress" if suppress == "true" else "advertise"


def build_global_display_rows(entry):
    """Return key/value rows for the effective global LLDP configuration"""
    merged = merge_global_defaults(entry)
    rows = [
        ["Enabled", merged["enabled"]],
        ["Mode", merged.get("mode", "-")],
        ["Hello-time (sec)", merged["hello_time"]],
        ["Multiplier", merged["multiplier"]],
        ["System-name", merged.get("system_name", "-")],
        ["System-description", merged.get("system_description", "-")],
        ["Mgmt-addr-interface", merged.get("mgmt_addr_interface", "-")],
        ["Mgmt-address-TLV", tlv_display_value(merged["supp_mgmt_address_tlv"])],
        ["System-capabilities-TLV", tlv_display_value(merged["supp_system_capabilities_tlv"])],
        ["Custom-TLVs", custom_tlv_names_display(merged)],
    ]
    return rows


def build_port_display_rows(global_entry, port_table):
    """Return header and rows for per-port effective settings.

    A port without its own 'enabled' or 'mode' follows the global value. Its
    custom TLVs are the global ones plus its own.
    """
    merged = merge_global_defaults(global_entry)
    header = ["Interface", "Enabled", "Mode", "Custom-TLVs"]
    body = []
    for name in natsorted(port_table.keys()):
        entry = port_table[name] or {}
        body.append([
            name,
            entry.get("enabled", merged["enabled"]),
            entry.get("mode", merged.get("mode", "-")),
            custom_tlv_names_display(merged, entry),
        ])
    return header, body


def build_custom_tlv_display_rows(table, global_entry=None, port_table=None):
    """Return header and rows for the custom TLVs and where they are advertised"""
    header = ["Name", "Type", "OUI", "Subtype", "Value", "Advertised-on"]
    global_names = (global_entry or {}).get(LLDP_CUSTOM_TLV_NAMES, [])
    body = []
    for name in natsorted(table.keys()):
        entry = table.get(name) or {}
        if name in global_names:
            advertised_on = "all ports"
        else:
            advertised_on = ", ".join(natsorted(
                port for port, port_entry in (port_table or {}).items()
                if name in (port_entry or {}).get(LLDP_CUSTOM_TLV_NAMES, []))) or "-"
        body.append([
            name,
            entry.get("type", "127"),
            entry.get("oui", "-"),
            entry.get("oui_subtype", "-"),
            entry.get("value", "-") or "-",
            advertised_on,
        ])
    return header, body


def collect_lldp_statistics(counters_db, ifname=None):
    """Read the LLDP_STATISTICS hashes from COUNTERS_DB.

    Returns a list of (interface_or_GLOBAL, field_dict) tuples. Missing hashes
    are omitted, so a lookup of an unknown interface yields an empty list.
    """
    if counters_db is None:
        return []

    separator = counters_db.get_db_separator(counters_db.COUNTERS_DB)
    prefix = LLDP_STATISTICS_TABLE + separator
    if ifname:
        key_list = [prefix + ifname]
    else:
        key_list = counters_db.keys(counters_db.COUNTERS_DB, prefix + "*") or []

    entries = []
    for key in key_list:
        if isinstance(key, bytes):
            key = key.decode()
        fields = counters_db.get_all(counters_db.COUNTERS_DB, key)
        if not fields:
            continue
        name = key.split(separator, 1)[1] if separator in key else key
        decoded = {}
        for field, value in fields.items():
            if isinstance(field, bytes):
                field = field.decode()
            if isinstance(value, bytes):
                value = value.decode()
            decoded[field] = value
        entries.append((name, decoded))
    return entries


def build_statistics_display_rows(entries):
    """Return header and rows for LLDP statistics.

    Per-interface rows are natsorted and the GLOBAL row is last. Missing
    counters are displayed as 0.
    """
    header = ["Interface"] + [label for _, label in LLDP_STAT_FIELDS]
    by_name = {name: fields for name, fields in entries}
    ordered = natsorted(name for name in by_name if name != LLDP_STATISTICS_GLOBAL_KEY)
    if LLDP_STATISTICS_GLOBAL_KEY in by_name:
        ordered.append(LLDP_STATISTICS_GLOBAL_KEY)

    body = []
    for name in ordered:
        fields = by_name[name]
        body.append([name] + [fields.get(src, "0") for src, _ in LLDP_STAT_FIELDS])
    return header, body


#
# 'lldp' group ("show lldp ...")
#

@click.group(cls=clicommon.AliasedGroup)
def lldp():
    """Show LLDP information"""
    pass


def _to_port_name(interfacename):
    """Convert an interface alias to the SONiC interface name when in alias naming mode"""
    if clicommon.get_interface_naming_mode() == "alias":
        return clicommon.InterfaceAliasConverter().alias_to_name(interfacename)
    return interfacename


# Default 'lldp' command (called if no subcommands or their aliases were passed)
@lldp.command()
@click.argument('interfacename', required=False)
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def neighbors(interfacename, verbose):
    """Show LLDP neighbors"""
    cmd = ['sudo', 'lldpshow', '-d']

    if interfacename is not None:
        cmd += ['-p', str(_to_port_name(interfacename))]

    clicommon.run_command(cmd, display_cmd=verbose)


# 'table' subcommand ("show lldp table")
@lldp.command()
@click.option('--verbose', is_flag=True, help="Enable verbose output")
def table(verbose):
    """Show LLDP neighbors in tabular format"""
    cmd = ['sudo', 'lldpshow']
    clicommon.run_command(cmd, display_cmd=verbose)


# 'global' subcommand ("show lldp global")
@lldp.command('global')
@clicommon.pass_db
def lldp_global(db):
    """Show global LLDP configuration (LLDP|GLOBAL)"""
    entry = db.cfgdb.get_entry(LLDP_GLOBAL_TABLE, LLDP_GLOBAL_KEY)

    header = ['Field', 'Value']
    fields = [
        ('hello_time', 'Hello Time'),
        ('multiplier', 'Multiplier'),
        ('system_name', 'System Name'),
        ('system_description', 'System Description'),
        ('mgmt_addr_interface', 'Mgmt Address Interface'),
        ('supp_mgmt_address_tlv', 'Suppress Mgmt Address TLV'),
        ('supp_system_capabilities_tlv', 'Suppress System Capabilities TLV'),
        ('enabled', 'Enabled'),
        ('mode', 'Mode'),
    ]
    body = [[label, entry.get(key, 'N/A')] for key, label in fields]
    body.append(['Custom TLVs', ', '.join(entry.get(LLDP_CUSTOM_TLV_NAMES, [])) or 'N/A'])
    click.echo(tabulate(body, header))


# 'port' subcommand ("show lldp port")
@lldp.command('port')
@click.argument('interfacename', required=False)
@clicommon.pass_db
def lldp_port(db, interfacename):
    """Show per-port LLDP configuration (LLDP_PORT)"""
    table = db.cfgdb.get_table(LLDP_PORT_TABLE)

    if interfacename is not None:
        interfacename = _to_port_name(interfacename)
        table = {k: v for k, v in table.items() if k == interfacename}

    header = ['Interface', 'Enabled', 'Mode', 'Custom TLVs']
    body = []
    for key in natsorted(table):
        entry = table[key]
        body.append([key, entry.get('enabled', 'N/A'), entry.get('mode', 'N/A'),
                     ', '.join(entry.get(LLDP_CUSTOM_TLV_NAMES, [])) or 'N/A'])
    click.echo(tabulate(body, header))


# 'config' subcommand ("show lldp config")
@lldp.command('config')
@clicommon.pass_db
def lldp_config(db):
    """Show the effective LLDP configuration (LLDP|GLOBAL and LLDP_PORT merged with defaults)"""
    entry = db.cfgdb.get_entry(LLDP_GLOBAL_TABLE, LLDP_GLOBAL_KEY)
    click.echo(tabulate(build_global_display_rows(entry), headers=["Parameter", "Value"], tablefmt="simple"))

    port_table = db.cfgdb.get_table(LLDP_PORT_TABLE)
    if port_table:
        header, body = build_port_display_rows(entry, port_table)
        click.echo("")
        click.echo(tabulate(body, headers=header, tablefmt="simple"))


# 'custom-tlv' subcommand ("show lldp custom-tlv")
@lldp.command('custom-tlv')
@clicommon.pass_db
def lldp_custom_tlv(db):
    """Show the custom LLDP TLVs (LLDP_CUSTOM_TLV) and where they are advertised"""
    table = db.cfgdb.get_table(LLDP_CUSTOM_TLV_TABLE)
    if not table:
        click.echo("No LLDP custom TLVs configured")
        return
    header, body = build_custom_tlv_display_rows(
        table,
        db.cfgdb.get_entry(LLDP_GLOBAL_TABLE, LLDP_GLOBAL_KEY),
        db.cfgdb.get_table(LLDP_PORT_TABLE))
    click.echo(tabulate(body, headers=header, tablefmt="simple"))


# 'statistics' subcommand ("show lldp statistics")
@lldp.command('statistics')
@click.argument('interfacename', required=False)
@clicommon.pass_db
def lldp_statistics(db, interfacename):
    """Show LLDP statistics from COUNTERS_DB"""
    if interfacename is not None:
        interfacename = _to_port_name(interfacename)

    entries = collect_lldp_statistics(db.db, interfacename)
    if not entries:
        if interfacename:
            click.echo("No LLDP statistics found for {}".format(interfacename))
        else:
            click.echo("No LLDP statistics found")
        return

    header, body = build_statistics_display_rows(entries)
    click.echo(tabulate(body, headers=header, tablefmt="simple"))
