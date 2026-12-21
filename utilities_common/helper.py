from .db import Db
import copy
import re

# DEVICE_METADATA hwsku is later expanded in host shell (docker_image_ctl / sonic-environment).
# \A and \Z, not ^ and $: $ also matches before a trailing newline, so "SafeSKU\n"
# would pass with match(). Covered by test_safe_patterns_reject_trailing_newline_under_match.
# Same pattern as the DEVICE_METADATA|localhost hwsku/platform leaves in
# sonic-device_metadata.yang. The leading alphanumeric also rules out '-opt',
# '.' and '..', which would be read as an option or walk out of the device tree.
_SAFE_HWSKU_RE = re.compile(r'\A[A-Za-z0-9][A-Za-z0-9._-]*\Z')

# /etc/sonic/sonic-environment is sourced by the root container start scripts, so
# every rendered line must be a plain assignment whose value cannot be split into
# a command. A value holding whitespace runs the remainder as a command, and a
# value holding a newline contributes a whole line of its own.
_SAFE_ENV_ASSIGNMENT_RE = re.compile(r'\A[A-Za-z_][A-Za-z0-9_]*=[A-Za-z0-9._:/=+@,-]*\Z')

# Rendered keys that end up as a pathname component of a docker bind mount.
_DEVICE_PATH_ENV_KEYS = ('PLATFORM', 'HWSKU')

# Keys rendered by sonic-utilities-data/templates/sonic-environment.j2. Any other
# key means a value carried a newline and contributed a line of its own, so the
# file is rejected. An injected line that happens to look like an assignment is
# just as dangerous as one that does not: the start scripts source this file
# after setting SONIC_DB_CLI/SONIC_CFGGEN and before running them, so an
# injected PATH or SONIC_DB_CLI would redirect a command that runs as root.
# Used only when the template that produced the file cannot be read.
_EXPECTED_ENV_KEYS = ('SONIC_VERSION', 'PLATFORM', 'HWSKU', 'DEVICE_TYPE', 'ASIC_TYPE')

# An assignment in the template, e.g. HWSKU={{ DEVICE_METADATA.localhost.hwsku }}.
_ENV_TEMPLATE_KEY_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)=', re.MULTILINE)


def get_sonic_environment_keys(template_path):
    """Return the assignment keys a sonic-environment template can render.

    Read from the template rather than hardcoded, because sonic-installer
    renders the template of the image being installed: a new image adding a
    variable must not be rejected by the validator built into the running
    image. Keys the template cannot produce are still refused, which is what
    rejects an assignment injected through a CONFIG_DB value.
    """
    try:
        with open(template_path) as template:
            keys = set(_ENV_TEMPLATE_KEY_RE.findall(template.read()))
    except OSError:
        keys = set()
    # An unreadable or fully templated file leaves nothing to go on, so keep
    # the keys this version knows about instead of rejecting everything.
    return keys or set(_EXPECTED_ENV_KEYS)


def is_safe_hwsku(hwsku):
    """Return True if hwsku is a single safe pathname component.

    The value is checked exactly as stored. Leading or trailing whitespace is
    rejected rather than trimmed, because the untrimmed value is what gets
    rendered into sonic-environment and expanded by the start scripts. Callers
    that need to strip a command-output terminator must do so before calling.
    """
    if hwsku is None:
        return False
    return _SAFE_HWSKU_RE.fullmatch(str(hwsku)) is not None


def is_sonic_environment_safe(env_text, allowed_keys=None):
    """Return True if rendered sonic-environment content is safe to source as root.

    allowed_keys are the keys the template being rendered can produce, from
    get_sonic_environment_keys. An unset PLATFORM/HWSKU is accepted: the
    database container mounts no hwsku directory, and the start scripts fall
    back to machine.conf and CONFIG_DB.
    """
    if not isinstance(env_text, str):
        return False
    if allowed_keys is None:
        allowed_keys = _EXPECTED_ENV_KEYS
    seen = set()
    # splitlines() discards carriage returns and other separators, changing the
    # value the shell would source. Keep every non-LF byte in the line so the
    # assignment regex rejects it instead.
    for line in env_text.split('\n'):
        if not line:
            continue
        if not _SAFE_ENV_ASSIGNMENT_RE.fullmatch(line):
            return False
        key, value = line.split('=', 1)
        if key not in allowed_keys or key in seen:
            return False
        seen.add(key)
        if key in _DEVICE_PATH_ENV_KEYS and value and not is_safe_hwsku(value):
            return False
    return True


def get_port_acl_binding(db_wrap, port, ns):
    """
    Verify if the port is not bound to any ACL Table
    
    Args:
        db_wrap: utilities_common.Db() object
        port: Iface name
        ns: namespace

    Returns:
        list: ACL_TABLE names if found, 
                otherwise empty
    """ 
    ACL = "ACL_TABLE" # Table to look for port bindings
    if not isinstance(db_wrap, Db):
        raise Exception("db_wrap object is not of type utilities_common.Db")

    from dump import match_infra, match_helper
    conn_pool = match_infra.ConnectionPool()
    conn_pool.fill(ns, db_wrap.db_clients[ns], db_wrap.db_list)
    m_engine = match_infra.MatchEngine(conn_pool)
    req = match_infra.MatchRequest(db="CONFIG_DB",
                                   table=ACL,
                                   key_pattern="*",
                                   field="ports@",
                                   value=port,
                                   ns=ns,
                                   match_entire_list=False)
    ret = m_engine.fetch(req)
    acl_tables, _ = match_helper.get_matched_keys(ret)
    return acl_tables


def get_port_pbh_binding(db_wrap, port, ns):
    """
    Verify if the port is not bound to any PBH Table
    
    Args:
        db_wrap: Db() object
        port: Iface name
        ns: namespace

    Returns:
        list: PBH_TABLE names if found, 
                otherwise empty
    """ 
    PBH = "PBH_TABLE" # Table to look for port bindings
    if not isinstance(db_wrap, Db):
        raise Exception("db_wrap object is not of type utilities_common.Db")

    from dump import match_infra, match_helper
    conn_pool = match_infra.ConnectionPool()
    conn_pool.fill(ns, db_wrap.db_clients[ns], db_wrap.db_list)
    m_engine = match_infra.MatchEngine(conn_pool)
    req = match_infra.MatchRequest(db="CONFIG_DB",
                                   table=PBH,
                                   key_pattern="*",
                                   field="interface_list@",
                                   value=port,
                                   ns=ns,
                                   match_entire_list=False)
    ret = m_engine.fetch(req)
    pbh_tables, _ = match_helper.get_matched_keys(ret)
    return pbh_tables


def update_config(current_config, config_input, deepcopy=True):
    """
    Override current config with golden config
    Shallow copy only copies the references to the original object,
    so any changes to one object will also change the other.
    Therefore, we should be careful when using shallow copy to avoid unwanted modifications.

    Args:
        current_config: current config
        config_input: input golden config
        deepcopy: True for deep copy, False for shallow copy

    Returns:
        Final config after overriding
    """
    if deepcopy:
        # Deep copy for safety
        updated_config = copy.deepcopy(current_config)
    else:
        # Shallow copy for better performance
        updated_config = current_config
    # Override current config with golden config
    for table in config_input:
        updated_config[table] = config_input[table]
    return updated_config
