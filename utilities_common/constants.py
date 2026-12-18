#All the constant used in sonic-utilities

from enum import Enum


CONFIG_DB_SCHEMA_VERSION = 'version_202605_01'


class MigrationSource(str, Enum):
    """Source of configuration values used during database migration."""

    AUTO = 'auto'
    GOLDEN = 'golden'
    CONFIG_DB = 'config-db'
    __str__ = str.__str__


DEFAULT_NAMESPACE = ''

# NOTE: A duplicate of this list exists in generic_config_updater/field_operation_validators.py
# (kept separate to avoid a utilities_common dependency in the GCU wheel).
# If you update this list, update that copy too.
DEFAULT_VRF = 'default'
DEFAULT_SUPPORTED_FECS_LIST = [ 'rs', 'fc', 'none', 'auto']
DISPLAY_ALL = 'all'
DISPLAY_EXTERNAL = 'frontend'
BGP_NEIGH_OBJ = 'BGP_NEIGH'
PORT_CHANNEL_OBJ = 'PORT_CHANNEL'
PORT_OBJ = 'PORT'
IPV4 = 'v4'
IPV6 = 'v6'
VTYSH_COMMAND = 'vtysh'
RVTYSH_COMMAND = 'rvtysh'
