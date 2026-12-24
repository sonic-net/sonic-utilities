import importlib.machinery
import importlib.util
import sys

from sonic_py_common import multi_asic
from swsscommon import swsscommon
from utilities_common.redis_transport import cli_uses_unix_socket

FEATURE_TABLE = "FEATURE"
FEATURE_HAS_PER_ASIC_SCOPE = 'has_per_asic_scope'
FEATURE_HAS_GLOBAL_SCOPE = 'has_global_scope'
BULK_READ_BATCH_SIZE = 1000

def load_module_from_source(module_name, file_path):
    """
    This function will load the Python source file specified by <file_path>
    as a module named <module_name> and return an instance of the module
    """
    loader = importlib.machinery.SourceFileLoader(module_name, file_path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)

    sys.modules[module_name] = module

    return module

def load_db_config():
    '''
    Load the correct database config file:
     - database_global.json for multi asic
     - database_config.json for single asic
    '''
    if multi_asic.is_multi_asic():
        if not swsscommon.SonicDBConfig.isGlobalInit():
            swsscommon.SonicDBConfig.load_sonic_global_db_config()
    else:
        if not swsscommon.SonicDBConfig.isInit():
            swsscommon.SonicDBConfig.load_sonic_db_config()


def is_copp_policer_stats_supported(namespace=None):
    '''
    Whether the underlying SAI advertises POLICER stats via
    sai_query_stats_capability — i.e. whether `show copp stats` can produce
    meaningful per-color RED/YELLOW/GREEN counters.

    swss/CoppOrch publishes this to STATE_DB:SWITCH_CAPABILITY|switch:
    COPP_POLICER_STATS_CAPABLE = "true" or "false" on orchagent boot. CLI
    callers should treat a missing key as "not supported" (fail-closed).

    In multi-ASIC topologies COPP runs per ASIC; pass `namespace` to query
    the matching STATE_DB. None reads the global / default namespace, which
    is correct for single-ASIC systems and a reasonable proxy in multi-ASIC.
    '''
    use_socket = cli_uses_unix_socket()
    try:
        db = swsscommon.SonicV2Connector(use_unix_socket_path=use_socket, namespace=namespace or "")
        db.connect(db.STATE_DB)
        val = db.get(db.STATE_DB, "SWITCH_CAPABILITY|switch",
                     "COPP_POLICER_STATS_CAPABLE")
    except Exception:
        return False
    return (val or "").lower() == "true"


def _get_pipeline_client(db, db_name, *, use_unix_socket):
    '''
    Return a redis-py client for <db_name> that supports pipelining.
    swsscommon's DBConnector has no pipeline, so open a redis-py connection to
    the same Redis instance, using the caller's selected transport.
    '''
    client = db.get_redis_client(db_name)
    if hasattr(client, 'pipeline'):
        return client

    import redis
    # Use the connector's namespace: the DBConnector that DBInterface builds from
    # a numeric DB id and socket path has an empty namespace, even for asicN.
    netns = db.getNamespace()
    db_id = swsscommon.SonicDBConfig.getDbId(db_name, netns)
    # Enforcement disables TCP for protected instances. Their default account
    # can still read over the Unix socket without credentials.
    if use_unix_socket:
        return redis.Redis(unix_socket_path=swsscommon.SonicDBConfig.getDbSock(db_name, netns),
                           db=db_id, decode_responses=True)
    return redis.Redis(host=swsscommon.SonicDBConfig.getDbHostname(db_name, netns),
                       port=swsscommon.SonicDBConfig.getDbPort(db_name, netns),
                       db=db_id, decode_responses=True)


def bulk_hgetall(db, db_name, keys, *, use_unix_socket, batch_size=BULK_READ_BATCH_SIZE):
    '''
    HGETALL many keys using pipelined batches instead of one round-trip per key.
    Returns a list of dicts in the same order as <keys>; a missing key yields {}.
    '''
    keys = list(keys)
    if not keys:
        return []

    client = _get_pipeline_client(db, db_name, use_unix_socket=use_unix_socket)
    results = []
    for start in range(0, len(keys), batch_size):
        pipe = client.pipeline(transaction=False)
        for key in keys[start:start + batch_size]:
            pipe.hgetall(key)
        results.extend(pipe.execute())
    return results


def get_vlan_id_map_from_bvids(db, bvids, *, use_unix_socket):
    '''
    Bulk equivalent of port_util.get_vlan_id_from_bvid(), without its per-call
    KEYS scan of the whole ASIC DB.
    Returns {bvid: vlan_id}; vlan_id is None if the VLAN object has no VLAN id.
    bvids whose VLAN object is missing from ASIC DB are not in the result.
    '''
    bvids = list(bvids)
    vlan_keys = ["ASIC_STATE:SAI_OBJECT_TYPE_VLAN:" + bvid for bvid in bvids]
    vlan_entries = bulk_hgetall(db, 'ASIC_DB', vlan_keys, use_unix_socket=use_unix_socket)
    return {bvid: ent.get("SAI_VLAN_ATTR_VLAN_ID") for bvid, ent in zip(bvids, vlan_entries) if ent}


def get_optional_value_for_key_in_config_tbl(config_db, port, key, table):
    info_dict = {}
    info_dict = config_db.get_entry(table, port)
    if info_dict is None:
        return None

    value = info_dict.get(key, None)
    return value


def get_feature_state_data(config_db, feature):
    '''
    Get feature state from FEATURE table from CONFIG_DB.
    return  global_scope, per_asic_scope
    - if feature state is disabled, return "False" for both global_scope and per_asic_scope
    - if is not a multi-asic, return feature state for global_scope ("True/False") and
      "False" for asic_scope
    '''
    global_scope = "False"
    asic_scope = "False"
    info_dict = {}
    info_dict = config_db.get_entry(FEATURE_TABLE, feature)
    if info_dict is None:
        return global_scope, asic_scope
    if multi_asic.is_multi_asic():
        if info_dict['state'].lower() == "enabled":
            global_scope = info_dict[FEATURE_HAS_GLOBAL_SCOPE]
            asic_scope = info_dict[FEATURE_HAS_PER_ASIC_SCOPE]
    else:
        if info_dict['state'].lower() == "enabled":
            global_scope = "True"
    return global_scope, asic_scope
