"""Look up protected Redis endpoints in the policy published at startup."""

import json
from pathlib import Path


REDIS_ENDPOINT_POLICY = Path("/run/redis-auth/local.json")


def redis_socket_is_protected(db_name, namespace=""):
    """Select the transport using the nonsecret policy published at startup.

    A missing or malformed policy leaves callers on their legacy TCP path.
    """
    try:
        policy = json.loads(REDIS_ENDPOINT_POLICY.read_text(encoding="utf-8"))
    except (FileNotFoundError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if isinstance(policy, dict):
        policy = [policy]
    if not isinstance(policy, list) or not policy or any(
        not isinstance(entry, dict) or not isinstance(entry.get("unix_socket"), str)
        or not entry["unix_socket"] for entry in policy
    ):
        return False

    from swsscommon.swsscommon import SonicDBConfig
    from utilities_common.general import load_db_config

    load_db_config()
    socket_path = SonicDBConfig.getDbSock(db_name, namespace)
    return any(entry["unix_socket"] == socket_path for entry in policy)
