"""Explicit transport setting for command-line Redis readers."""

import os

import click

from utilities_common.redis_protection import InvalidRedisEndpointPolicy, REDIS_ENDPOINT_POLICY
from utilities_common.redis_protection import redis_socket_is_protected as _redis_socket_is_protected


class RedisPolicyGroup(click.Group):
    """Report an invalid Redis endpoint policy at the command boundary."""

    def invoke(self, ctx):
        try:
            return super().invoke(ctx)
        except InvalidRedisEndpointPolicy as exc:
            raise click.ClickException(str(exc)) from exc


def redis_socket_is_protected(db_name, namespace=""):
    """Select a protected endpoint, surfacing malformed startup policy."""
    return _redis_socket_is_protected(db_name, namespace, strict_policy=True)


def redis_front_end_namespaces():
    """Discover front-end ASICs even when some CONFIG_DB TCP listeners are disabled."""
    from sonic_py_common import multi_asic

    if not REDIS_ENDPOINT_POLICY.is_file():
        return multi_asic.get_front_end_namespaces()
    if not multi_asic.is_multi_asic():
        return [multi_asic.DEFAULT_NAMESPACE]

    namespaces = []
    for asic in range(multi_asic.get_num_asics()):
        namespace = f"{multi_asic.ASIC_NAME_PREFIX}{asic}"
        config_db = multi_asic.connect_config_db_for_ns(
            namespace, use_tcp=not redis_socket_is_protected("CONFIG_DB", namespace),
        )
        metadata = config_db.get_entry("DEVICE_METADATA", "localhost")
        if metadata["sub_role"] == multi_asic.FRONTEND_ASIC_SUB_ROLE:
            namespaces.append(namespace)
    return namespaces


def cli_uses_unix_socket(db_name=None, namespace=""):
    """Honor explicit transport and select the configured socket for a protected database."""
    transport = os.environ.get("SONIC_REDIS_TRANSPORT")
    if transport is None:
        if db_name is not None:
            return redis_socket_is_protected(db_name, namespace or "")
        return REDIS_ENDPOINT_POLICY.is_file()
    if transport not in ("tcp", "unix"):
        raise ValueError("SONIC_REDIS_TRANSPORT must be tcp or unix")
    return transport == "unix"
