"""
LLDP configuration CLI ("config lldp ...").

Every command validates the resulting Config DB content against the
sonic-lldp YANG model (through ConfigMgmt) before writing it.

ValidatedConfigDBConnector is deliberately not used here:
- it validates only when DEVICE_METADATA yang_config_validation is "enable",
  and minigraph generates "disable", so by default invalid values would be
  written;
- it converts every field value with str(), which corrupts list fields such as
  custom_tlv_names.
"""

import copy

import click
import utilities_common.cli as clicommon
import utilities_common.general as general

from .config_mgmt import ConfigMgmt


# Load sonic-cfggen from source since /usr/local/bin/sonic-cfggen does not have .py extension.
sonic_cfggen = general.load_module_from_source('sonic_cfggen', '/usr/local/bin/sonic-cfggen')

LLDP_TABLE = "LLDP"
LLDP_GLOBAL_KEY = "GLOBAL"
LLDP_PORT_TABLE = "LLDP_PORT"
LLDP_CUSTOM_TLV_TABLE = "LLDP_CUSTOM_TLV"
# Field of LLDP|GLOBAL and LLDP_PORT selecting the custom TLVs to advertise.
LLDP_CUSTOM_TLV_NAMES = "custom_tlv_names"

# "config lldp global unset" field names mapped to the LLDP|GLOBAL fields.
LLDP_GLOBAL_FIELDS = {
    "hello-time": "hello_time",
    "multiplier": "multiplier",
    "system-name": "system_name",
    "system-description": "system_description",
    "supp-mgmt-address-tlv": "supp_mgmt_address_tlv",
    "mgmt-addr-interface": "mgmt_addr_interface",
    "supp-system-capabilities-tlv": "supp_system_capabilities_tlv",
    "enabled": "enabled",
    "mode": "mode",
}


def exit_with_error(*args, **kwargs):
    """ Print a message with click.secho and abort CLI.

    Args:
        args: Positional arguments to pass to click.secho
        kwargs: Keyword arguments to pass to click.secho
    """

    click.secho(*args, **kwargs)
    raise click.Abort()


def validate_config_or_raise(cfg):
    """ Validate config db data using ConfigMgmt.

    Args:
        cfg (Dict): Config DB data to validate.
    Raises:
        Exception: when cfg does not satisfy YANG schema.
    """

    try:
        cfg = sonic_cfggen.FormatConverter.to_serialized(copy.deepcopy(cfg))
        ConfigMgmt().loadData(cfg)
    except Exception as err:
        raise Exception('Failed to validate configuration: {}'.format(err))


def add_entry_validated(db, table, key, data):
    """ Add new entry in table and validate configuration.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        table (str): Table name to add new entry to.
        key (Union[str, Tuple]): Key name in the table.
        data (Dict): Entry data.
    Raises:
        Exception: when cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    cfg.setdefault(table, {})
    if key in cfg[table]:
        raise Exception(f"{key} already exists")

    cfg[table][key] = data

    validate_config_or_raise(cfg)
    db.set_entry(table, key, data)


def set_entry_validated(db, table, key, data):
    """ Create or replace an entry in table and validate configuration.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        table (str): Table name to set the entry in.
        key (Union[str, Tuple]): Key name in the table.
        data (Dict): Entry data.
    Raises:
        Exception: when cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    cfg.setdefault(table, {})
    cfg[table][key] = data

    validate_config_or_raise(cfg)
    db.set_entry(table, key, data)


def update_entry_validated(db, table, key, data, create_if_not_exists=False):
    """ Update entry in table and validate configuration.
    If attribute value in data is None, the attribute is deleted.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        table (str): Table name to add new entry to.
        key (Union[str, Tuple]): Key name in the table.
        data (Dict): Entry data.
        create_if_not_exists (bool):
            In case entry does not exists already a new entry
            is not created if this flag is set to False and
            creates a new entry if flag is set to True.
    Raises:
        Exception: when cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    cfg.setdefault(table, {})

    if not data:
        raise Exception(f"No field/values to update {key}")

    if create_if_not_exists:
        cfg[table].setdefault(key, {})

    if key not in cfg[table]:
        raise Exception(f"{key} does not exist")

    entry_changed = False
    for attr, value in data.items():
        if value == cfg[table][key].get(attr):
            continue
        entry_changed = True
        if value is None:
            cfg[table][key].pop(attr, None)
        else:
            cfg[table][key][attr] = value

    if not entry_changed:
        return

    validate_config_or_raise(cfg)
    db.set_entry(table, key, cfg[table][key])


def del_entry_validated(db, table, key):
    """ Delete entry in table and validate configuration.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        table (str): Table name to add new entry to.
        key (Union[str, Tuple]): Key name in the table.
    Raises:
        Exception: when cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    cfg.setdefault(table, {})
    if key not in cfg[table]:
        raise Exception(f"{key} does not exist")

    cfg[table].pop(key)

    validate_config_or_raise(cfg)
    db.set_entry(table, key, None)


def unset_entry_fields_validated(db, table, key, fields, missing_ok=False):
    """ Remove fields from an entry (reverting them to their defaults) and
    validate configuration. The entry itself is deleted when no field is left.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        table (str): Table name of the entry.
        key (Union[str, Tuple]): Key name in the table.
        fields (Iterable[str]): Names of the fields to remove.
        missing_ok (bool): Do nothing instead of raising when the entry does not exist.
    Raises:
        Exception: when the entry does not exist (and missing_ok is False)
                   or cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    cfg.setdefault(table, {})
    if key not in cfg[table]:
        if missing_ok:
            return
        raise Exception(f"{key} does not exist")

    entry = cfg[table][key]
    present = [field for field in fields if field in entry]
    if not present:
        return

    for field in present:
        entry.pop(field)

    validate_config_or_raise(cfg)
    db.set_entry(table, key, entry if entry else None)


def reset_all_validated(db, db_pipe):
    """ Delete LLDP|GLOBAL and every LLDP_PORT and LLDP_CUSTOM_TLV entry in one
    transaction after validating the configuration. Does nothing when none of
    them exist.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        db_pipe (swsscommon.ConfigDBPipeConnector): Connector used for the write.
    Raises:
        Exception: when cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    entries = []
    if LLDP_GLOBAL_KEY in cfg.get(LLDP_TABLE, {}):
        entries.append((LLDP_TABLE, LLDP_GLOBAL_KEY))
    for table in (LLDP_PORT_TABLE, LLDP_CUSTOM_TLV_TABLE):
        entries.extend((table, key) for key in cfg.get(table, {}))
    if not entries:
        return

    for table, key in entries:
        cfg[table].pop(key)

    validate_config_or_raise(cfg)
    deletions = {}
    for table, key in entries:
        deletions.setdefault(table, {})[key] = None
    db_pipe.mod_config(deletions)


def custom_tlv_with_oui_subtype(cfg, name, oui, subtype):
    """ Return the name of a custom TLV other than 'name' using the OUI (compared
    ignoring case) and subtype, or None. """

    for other, entry in cfg.get(LLDP_CUSTOM_TLV_TABLE, {}).items():
        if (other != name and entry.get("oui", "").lower() == oui.lower()
                and str(entry.get("oui_subtype")) == str(subtype)):
            return other
    return None


def custom_tlv_users(cfg, name):
    """ Return the LLDP|GLOBAL and LLDP_PORT entries selecting the custom TLV. """

    users = []
    if name in cfg.get(LLDP_TABLE, {}).get(LLDP_GLOBAL_KEY, {}).get(LLDP_CUSTOM_TLV_NAMES, []):
        users.append(f"{LLDP_TABLE}|{LLDP_GLOBAL_KEY}")
    for ifname, entry in cfg.get(LLDP_PORT_TABLE, {}).items():
        if name in entry.get(LLDP_CUSTOM_TLV_NAMES, []):
            users.append(f"{LLDP_PORT_TABLE}|{ifname}")
    return users


def select_custom_tlvs_validated(db, table, key, names):
    """ Add custom TLV names to the selection of an entry, creating it if needed.

    Args:
        db (swsscommon.ConfigDBConnector): Config DB connector object.
        table (str): LLDP or LLDP_PORT.
        key (str): GLOBAL or the interface name.
        names (Iterable[str]): Names of defined LLDP_CUSTOM_TLV entries.
    Raises:
        Exception: when a TLV is not defined or cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    selected = list(cfg.get(table, {}).get(key, {}).get(LLDP_CUSTOM_TLV_NAMES, []))
    for name in names:
        if name not in cfg.get(LLDP_CUSTOM_TLV_TABLE, {}):
            raise Exception(f"Custom TLV {name} does not exist")
        if name not in selected:
            selected.append(name)

    update_entry_validated(db, table, key, {LLDP_CUSTOM_TLV_NAMES: selected}, create_if_not_exists=True)


def deselect_custom_tlvs_validated(db, table, key, names):
    """ Remove custom TLV names from the selection of an entry. The entry itself
    is deleted when no field is left.

    Raises:
        Exception: when a TLV is not selected or cfg does not satisfy YANG schema.
    """

    cfg = db.get_config()
    selected = cfg.get(table, {}).get(key, {}).get(LLDP_CUSTOM_TLV_NAMES, [])
    for name in names:
        if name not in selected:
            raise Exception(f"Custom TLV {name} is not selected on {key}")

    remaining = [name for name in selected if name not in names]
    if remaining:
        update_entry_validated(db, table, key, {LLDP_CUSTOM_TLV_NAMES: remaining})
    else:
        unset_entry_fields_validated(db, table, key, [LLDP_CUSTOM_TLV_NAMES])


def port_name_from_cli(db, ifname):
    """ Convert an interface alias to the SONiC interface name in alias naming mode. """

    if clicommon.get_interface_naming_mode() == "alias":
        return clicommon.InterfaceAliasConverter(db).alias_to_name(ifname)
    return ifname


def update_global_field(db, field, value):
    """ Set a single field of LLDP|GLOBAL, creating the entry if needed. """

    try:
        update_entry_validated(db.cfgdb, LLDP_TABLE, LLDP_GLOBAL_KEY, {field: value}, create_if_not_exists=True)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


#
# 'lldp' group ("config lldp ...")
#

@click.group(name="lldp", cls=clicommon.AliasedGroup)
def lldp():
    """LLDP configuration"""

    pass


@lldp.command(name="reset")
@click.option("-y", "--yes", is_flag=True, help="Do not ask for confirmation")
@clicommon.pass_db
def lldp_reset(db, yes):
    """ Revert all LLDP configuration to the defaults: the global settings,
the per-port settings and the custom TLVs. """

    if not yes:
        click.confirm("This removes all LLDP configuration, including custom TLVs. "
                      "Do you wish to continue?", abort=True)

    try:
        reset_all_validated(db.cfgdb, db.cfgdb_pipe)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


#
# 'global' group ("config lldp global ...")
#

@lldp.group(name="global", cls=clicommon.AliasedGroup)
def lldp_global():
    """Global LLDP configuration"""

    pass


@lldp_global.command(name="hello-time")
@click.argument("hello-time", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_hello_time(db, hello_time):
    """ It is the time interval at which periodic hellos are
exchanged. Default is 30 seconds """

    update_global_field(db, "hello_time", hello_time)


@lldp_global.command(name="multiplier")
@click.argument("multiplier", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_multiplier(db, multiplier):
    """ This multiplier value is used to determine the timeout
interval (i.e. hello-time x multiplier value) after
which LLDP neighbor entry is deleted. """

    update_global_field(db, "multiplier", multiplier)


@lldp_global.command(name="system-name")
@click.argument("system-name", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_system_name(db, system_name):
    """ System administratively assigned name """

    update_global_field(db, "system_name", system_name)


@lldp_global.command(name="system-description")
@click.argument("system-description", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_system_description(db, system_description):
    """ System description """

    update_global_field(db, "system_description", system_description)


@lldp_global.command(name="supp-mgmt-address-tlv")
@click.argument("supp-mgmt-address-tlv", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_supp_mgmt_address_tlv(db, supp_mgmt_address_tlv):
    """ Suppress sending of Management Address TLV in LLDP frames """

    update_global_field(db, "supp_mgmt_address_tlv", supp_mgmt_address_tlv)


@lldp_global.command(name="mgmt-addr-interface")
@click.argument("mgmt-addr-interface", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_mgmt_addr_interface(db, mgmt_addr_interface):
    """ Interface whose IP is advertised in the LLDP Management
Address TLV. lldpmgrd resolves the IP at runtime. """

    update_global_field(db, "mgmt_addr_interface", port_name_from_cli(db, mgmt_addr_interface))


@lldp_global.command(name="supp-system-capabilities-tlv")
@click.argument("supp-system-capabilities-tlv", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_supp_system_capabilities_tlv(db, supp_system_capabilities_tlv):
    """ Suppress sending of System Capabilities TLV in LLDP frames """

    update_global_field(db, "supp_system_capabilities_tlv", supp_system_capabilities_tlv)


@lldp_global.command(name="enabled")
@click.argument("enabled", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_enabled(db, enabled):
    """ Enable/Disable LLDP """

    update_global_field(db, "enabled", enabled)


@lldp_global.command(name="mode")
@click.argument("mode", nargs=1, required=True)
@clicommon.pass_db
def lldp_global_mode(db, mode):
    """ RX/TX mode for LLDP frames """

    update_global_field(db, "mode", mode)


@lldp_global.command(name="unset")
@click.argument("fields", metavar="<field>...", nargs=-1, required=True,
                type=click.Choice(sorted(LLDP_GLOBAL_FIELDS)))
@clicommon.pass_db
def lldp_global_unset(db, fields):
    """ Revert global LLDP fields to their defaults.

    \b
    <field> is one or more of:
      hello-time, multiplier, system-name, system-description,
      supp-mgmt-address-tlv, mgmt-addr-interface,
      supp-system-capabilities-tlv, enabled, mode """

    try:
        unset_entry_fields_validated(db.cfgdb, LLDP_TABLE, LLDP_GLOBAL_KEY,
                                     [LLDP_GLOBAL_FIELDS[field] for field in fields],
                                     missing_ok=True)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_global.command(name="reset")
@clicommon.pass_db
def lldp_global_reset(db):
    """ Revert all global LLDP configuration to the defaults. """

    try:
        if LLDP_GLOBAL_KEY in db.cfgdb.get_config().get(LLDP_TABLE, {}):
            del_entry_validated(db.cfgdb, LLDP_TABLE, LLDP_GLOBAL_KEY)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_global.group(name="custom-tlv", cls=clicommon.AliasedGroup)
def lldp_global_custom_tlv():
    """Custom TLVs advertised on every port"""

    pass


@lldp_global_custom_tlv.command(name="add")
@click.argument("names", metavar="<name>...", nargs=-1, required=True)
@clicommon.pass_db
def lldp_global_custom_tlv_add(db, names):
    """ Advertise defined custom TLVs on every port. """

    try:
        select_custom_tlvs_validated(db.cfgdb, LLDP_TABLE, LLDP_GLOBAL_KEY, names)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_global_custom_tlv.command(name="delete")
@click.argument("names", metavar="<name>...", nargs=-1, required=True)
@clicommon.pass_db
def lldp_global_custom_tlv_delete(db, names):
    """ Stop advertising custom TLVs on every port. """

    try:
        deselect_custom_tlvs_validated(db.cfgdb, LLDP_TABLE, LLDP_GLOBAL_KEY, names)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


#
# 'port' group ("config lldp port ...")
#

@lldp.group(name="port", cls=clicommon.AliasedGroup)
def lldp_port():
    """Per-port LLDP configuration"""

    pass


@lldp_port.command(name="add")
@click.argument("ifname", nargs=1, required=True)
@click.option("--enabled", help="Enable/Disable LLDP")
@click.option("--mode", help="RX/TX mode for LLDP frames")
@clicommon.pass_db
def lldp_port_add(db, ifname, enabled, mode):
    """ Add object in LLDP_PORT. """

    data = {}
    if enabled is not None:
        data["enabled"] = enabled
    if mode is not None:
        data["mode"] = mode

    try:
        add_entry_validated(db.cfgdb, LLDP_PORT_TABLE, port_name_from_cli(db, ifname), data)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_port.command(name="update")
@click.argument("ifname", nargs=1, required=True)
@click.option("--enabled", help="Enable/Disable LLDP")
@click.option("--mode", help="RX/TX mode for LLDP frames")
@clicommon.pass_db
def lldp_port_update(db, ifname, enabled, mode):
    """ Update object in LLDP_PORT. """

    data = {}
    if enabled is not None:
        data["enabled"] = enabled
    if mode is not None:
        data["mode"] = mode

    try:
        update_entry_validated(db.cfgdb, LLDP_PORT_TABLE, port_name_from_cli(db, ifname), data)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_port.command(name="delete")
@click.argument("ifname", nargs=1, required=True)
@clicommon.pass_db
def lldp_port_delete(db, ifname):
    """ Delete object in LLDP_PORT. """

    try:
        del_entry_validated(db.cfgdb, LLDP_PORT_TABLE, port_name_from_cli(db, ifname))
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_port.command(name="unset")
@click.argument("ifname", nargs=1, required=True)
@click.option("--enabled", is_flag=True, help="Revert the port to the global enabled setting")
@click.option("--mode", is_flag=True, help="Revert the port to the global mode setting")
@clicommon.pass_db
def lldp_port_unset(db, ifname, enabled, mode):
    """ Remove fields of an LLDP_PORT object so that the port follows the global setting.
The object is deleted when no field is left. """

    fields = []
    if enabled:
        fields.append("enabled")
    if mode:
        fields.append("mode")

    try:
        if not fields:
            raise Exception("No field to unset, use --enabled and/or --mode")
        unset_entry_fields_validated(db.cfgdb, LLDP_PORT_TABLE, port_name_from_cli(db, ifname), fields)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_port.group(name="custom-tlv", cls=clicommon.AliasedGroup)
def lldp_port_custom_tlv():
    """Custom TLVs advertised on a port, in addition to the global ones"""

    pass


@lldp_port_custom_tlv.command(name="add")
@click.argument("ifname", nargs=1, required=True)
@click.argument("names", metavar="<name>...", nargs=-1, required=True)
@clicommon.pass_db
def lldp_port_custom_tlv_add(db, ifname, names):
    """ Advertise defined custom TLVs on a port. """

    try:
        select_custom_tlvs_validated(db.cfgdb, LLDP_PORT_TABLE, port_name_from_cli(db, ifname), names)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_port_custom_tlv.command(name="delete")
@click.argument("ifname", nargs=1, required=True)
@click.argument("names", metavar="<name>...", nargs=-1, required=True)
@clicommon.pass_db
def lldp_port_custom_tlv_delete(db, ifname, names):
    """ Stop advertising custom TLVs on a port. """

    try:
        deselect_custom_tlvs_validated(db.cfgdb, LLDP_PORT_TABLE, port_name_from_cli(db, ifname), names)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


#
# 'custom-tlv' group ("config lldp custom-tlv ...")
#

def _strip_hex(value):
    return "".join(ch for ch in value if ch not in ":,- \t")


def normalize_oui(oui):
    """ Return the OUI as aa:bb:cc. Raises ValueError when it is not 3 hex bytes. """

    cleaned = _strip_hex(oui)
    if len(cleaned) != 6:
        raise ValueError("OUI must be 3 bytes (for example 00:90:69)")
    try:
        bytes.fromhex(cleaned)
    except ValueError:
        raise ValueError("OUI must be hexadecimal")
    return "{}:{}:{}".format(cleaned[0:2], cleaned[2:4], cleaned[4:6]).lower()


def normalize_hex_value(value):
    """ Return the TLV value as contiguous lower case hex ('' when not given). """

    if not value:
        return ""
    cleaned = _strip_hex(value)
    if len(cleaned) % 2:
        raise ValueError("TLV value must be an even number of hex digits")
    try:
        bytes.fromhex(cleaned)
    except ValueError:
        raise ValueError("TLV value must be hexadecimal")
    return cleaned.lower()


@lldp.group(name="custom-tlv", cls=clicommon.AliasedGroup)
def lldp_custom_tlv():
    """Define organizationally specific LLDP TLVs"""

    pass


@lldp_custom_tlv.command(name="add")
@click.argument("name", metavar="<name>", required=True)
@click.argument("oui", metavar="<oui>", required=True)
@click.argument("subtype", metavar="<subtype>", required=True, type=click.IntRange(0, 255))
@click.argument("value", metavar="[<hex-value>]", required=False)
@clicommon.pass_db
def lldp_custom_tlv_add(db, name, oui, subtype, value):
    """ Define or replace a custom TLV. It is advertised once selected with
'config lldp global custom-tlv add' or 'config lldp port custom-tlv add'. """

    try:
        data = {
            "type": "127",
            "oui": normalize_oui(oui),
            "oui_subtype": str(subtype),
        }
        hex_value = normalize_hex_value(value)
        if hex_value:
            data["value"] = hex_value
    except ValueError as err:
        exit_with_error(f"Error: {err}", fg="red")

    try:
        other = custom_tlv_with_oui_subtype(db.cfgdb.get_config(), name, data["oui"], subtype)
        if other:
            raise Exception(f"Custom TLV {other} already uses OUI {data['oui']} subtype {subtype}")
        set_entry_validated(db.cfgdb, LLDP_CUSTOM_TLV_TABLE, name, data)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")


@lldp_custom_tlv.command(name="delete")
@click.argument("name", metavar="<name>", required=True)
@clicommon.pass_db
def lldp_custom_tlv_delete(db, name):
    """ Remove a custom TLV definition. It must not be selected anywhere. """

    try:
        users = custom_tlv_users(db.cfgdb.get_config(), name)
        if users:
            raise Exception(f"Custom TLV {name} is in use by {', '.join(users)}")
        del_entry_validated(db.cfgdb, LLDP_CUSTOM_TLV_TABLE, name)
    except Exception as err:
        exit_with_error(f"Error: {err}", fg="red")
