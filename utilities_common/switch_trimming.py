from utilities_common import db

from sonic_py_common import multi_asic
from swsscommon.swsscommon import CFG_SWITCH_TRIMMING_TABLE_NAME as CFG_SWITCH_TRIMMING  # noqa: F401
from swsscommon.swsscommon import STATE_SWITCH_CAPABILITY_TABLE_NAME as STATE_SWITCH_CAPABILITY  # noqa: F401


#
# Constants -----------------------------------------------------------------------------------------------------------
#

STATE_CAP_TRIMMING_CAPABLE_KEY = "SWITCH_TRIMMING_CAPABLE"
STATE_CAP_DSCP_MODE_KEY = "SWITCH|PACKET_TRIMMING_DSCP_RESOLUTION_MODE"
STATE_CAP_QUEUE_MODE_KEY = "SWITCH|PACKET_TRIMMING_QUEUE_RESOLUTION_MODE"
STATE_CAP_TC_NUM_KEY = "SWITCH|NUMBER_OF_TRAFFIC_CLASSES"
STATE_CAP_QUEUE_NUM_KEY = "SWITCH|NUMBER_OF_UNICAST_QUEUES"

STATE_CAP_DSCP_MODE_DSCP_VALUE = "DSCP_VALUE"
STATE_CAP_DSCP_MODE_FROM_TC = "FROM_TC"

STATE_CAP_QUEUE_MODE_DYNAMIC = "DYNAMIC"
STATE_CAP_QUEUE_MODE_STATIC = "STATIC"

CFG_TRIM_DSCP_VALUE_FROM_TC = "from-tc"
CFG_TRIM_QUEUE_INDEX_DYNAMIC = "dynamic"

CFG_TRIM_KEY = "GLOBAL"
STATE_CAP_KEY = "switch"

DSCP_MIN = 0
DSCP_MAX = 63

UINT32_MAX = 4294967295
UINT8_MAX = 255

SYSLOG_IDENTIFIER = "switch_trimming"


#
# Helpers -------------------------------------------------------------------------------------------------------------
#

def get_db_list(ctx):
    """ Get DB objects of the target namespaces: the one given with -n, else all """
    db_clients = ctx.find_object(db.Db).db_clients
    return [db_clients[ns] for ns in multi_asic.get_namespace_list(ctx.params.get("namespace"))]


def to_str(obj_dict):
    """ Convert dict to comma-separated representation """
    return ", ".join(["{}={}".format(k, v) for k, v in obj_dict.items() if v])
