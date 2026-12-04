"""Look up protected Redis endpoints in the policy published at startup."""

import json
from pathlib import Path


REDIS_ENDPOINT_POLICY = Path("/run/redis-auth/local.json")


def redis_socket_is_protected(db_name, namespace=""):
    """Select the transport using the nonsecret policy published at startup."""
    try:
        policy_text = REDIS_ENDPOINT_POLICY.read_text()
    except OSError:
        return False
    policy = json.loads(policy_text)
    if isinstance(policy, dict):
        policy = [policy]
    if not isinstance(policy, list) or any(
        not isinstance(entry, dict) or not isinstance(entry.get("unix_socket"), str)
        or not entry["unix_socket"] for entry in policy
    ):
        raise ValueError("Invalid Redis endpoint policy")
    if not policy:
        return False

    from swsscommon.swsscommon import SonicDBConfig
    from utilities_common.general import load_db_config

    load_db_config()
    socket_path = SonicDBConfig.getDbSock(db_name, namespace)
    return any(entry["unix_socket"] == socket_path for entry in policy)
