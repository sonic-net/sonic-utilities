"""Config lock and atomic write helpers from utilities_common.

The standalone sonic-gcu wheel ships only this package and can be installed on a host whose sonic-utilities
predates the config lock. There the helpers are missing, so fall back to running without the lock and
writing files in place, as before the lock existed.
"""
import contextlib
import json

try:
    from utilities_common.atomic_file import atomic_write_json
    from utilities_common.flock import adopt_held, config_lock, config_lock_context, held_snapshot
except ImportError:
    @contextlib.contextmanager
    def config_lock_context(exclusive=True, lock_file=None, owner=None):
        yield

    @contextlib.contextmanager
    def adopt_held(snapshot):
        yield

    def held_snapshot():
        return {}

    def config_lock(lock_file=None, exclusive=True, shared_if=None, name=None):
        return lambda func: func

    def atomic_write_json(data, filename):
        with open(filename, 'w') as out_file:
            json.dump(data, out_file, indent=4)
