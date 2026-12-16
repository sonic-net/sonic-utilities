"""Look up protected Redis endpoints in the policy published at startup."""

import json
from pathlib import Path


REDIS_ENDPOINT_POLICY = Path("/run/redis-auth/local.json")


class InvalidRedisEndpointPolicy(ValueError):
    """The published policy cannot be parsed or has an invalid structure."""

    def __init__(self, path):
        super().__init__(f"Invalid Redis endpoint policy in {path}")


def redis_socket_is_protected(db_name, namespace="", *, strict_policy=False):
    """Select the transport using the nonsecret policy published at startup.

    With strict policy, reject malformed data and treat unreadable policy as absent.
    """
    try:
        policy = json.loads(REDIS_ENDPOINT_POLICY.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False
    except OSError:
        if strict_policy:
            return False
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        if strict_policy:
            raise InvalidRedisEndpointPolicy(REDIS_ENDPOINT_POLICY) from exc
        return False
    if isinstance(policy, dict):
        policy = [policy]
    if not isinstance(policy, list) or any(
        not isinstance(entry, dict) or not isinstance(entry.get("unix_socket"), str)
        or not entry["unix_socket"] for entry in policy
    ):
        if strict_policy:
            raise InvalidRedisEndpointPolicy(REDIS_ENDPOINT_POLICY)
        return False
    if not policy:
        return False

    from swsscommon.swsscommon import SonicDBConfig
    from utilities_common.general import load_db_config

    load_db_config()
    socket_path = SonicDBConfig.getDbSock(db_name, namespace)
    return any(entry["unix_socket"] == socket_path for entry in policy)
