"""Per-user display baselines for cumulative gearbox FEC counters."""

import fcntl
import json
import os
import sys

from utilities_common.cli import UserCache


GEARBOX_CACHE_KEY = '_gearbox'
GB_COUNTERS_DB = 'GB_COUNTERS_DB'
FEC_HISTOGRAM_BINS = tuple(
    'SAI_PORT_STAT_IF_IN_FEC_CODEWORD_ERRORS_S{}'.format(i) for i in range(16)
)
FEC_COUNTERS = FEC_HISTOGRAM_BINS + (
    'SAI_PORT_STAT_IF_IN_FEC_CORRECTABLE_FRAMES',
    'SAI_PORT_STAT_IF_IN_FEC_NOT_CORRECTABLE_FRAMES',
    'SAI_PORT_STAT_IF_IN_FEC_SYMBOL_ERRORS',
    'SAI_PORT_STAT_IF_IN_FEC_CORRECTED_BITS',
)


def snapshot_gearbox_counters(db):
    """Read both sides from an already connected ASIC, without clearing Redis."""
    if GB_COUNTERS_DB not in db.get_db_list():
        return {}
    port_map = db.get_all(GB_COUNTERS_DB, 'COUNTERS_PORT_NAME_MAP') or {}
    ports = {}
    for oid in set(port_map.values()):
        counters = db.get_all(GB_COUNTERS_DB, 'COUNTERS:' + oid) or {}
        ports[oid] = {name: counters[name] for name in FEC_COUNTERS if name in counters}
    return ports


def _cache_path():
    return os.path.join(UserCache(app_name='portstat').get_directory(), 'portstat')


def load_gearbox_baseline(namespace):
    """Read the default portstat snapshot for the same user and namespace."""
    try:
        with open(_cache_path()) as stream:
            saved = json.load(stream)
        baseline = saved.get(GEARBOX_CACHE_KEY, {}).get(namespace or '', {})
        if not isinstance(baseline, dict) or any(not isinstance(v, dict) for v in baseline.values()):
            raise ValueError('Expected gearbox counter dictionaries')
        for counters in baseline.values():
            for name in FEC_COUNTERS:
                if name in counters:
                    int(counters[name])
        return baseline
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, AttributeError, TypeError) as e:
        print('Warning: failed to read gearbox counter baseline: {}'.format(e), file=sys.stderr)
        return {}


def _persist_baseline_resets(namespace, oid, reset_names):
    """Atomically zero the given baseline counters on disk.

    Uses the same lock as portstat -c to prevent races with concurrent clears.
    """
    path = _cache_path()
    lock_path = path + '.lock'
    try:
        lock_file = open(lock_path, 'w')
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            with open(path) as f:
                saved = json.load(f)
            ns_key = namespace or ''
            gb = saved.get(GEARBOX_CACHE_KEY, {})
            ns_data = gb.get(ns_key, {})
            oid_data = ns_data.get(oid, {})
            for name in reset_names:
                oid_data[name] = '0'
            ns_data[oid] = oid_data
            gb[ns_key] = ns_data
            saved[GEARBOX_CACHE_KEY] = gb
            tmp_path = path + '.tmp'
            with open(tmp_path, 'w') as f:
                json.dump(saved, f)
            os.replace(tmp_path, path)
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()
    except (FileNotFoundError, OSError, ValueError, TypeError):
        pass


def subtract_gearbox_baseline(counters, baseline, namespace=None, oid=None):
    """Subtract integer counts; a decreased count starts a new counter lifetime.

    When namespace and oid are provided and a counter reset is detected,
    the invalidation is persisted to the on-disk cache so that subsequent
    invocations see the zeroed baseline.
    """
    result = dict(counters)
    reset_names = []
    for name in FEC_COUNTERS:
        if name not in counters or name not in baseline:
            continue
        try:
            current, previous = int(counters[name]), int(baseline[name])
        except (ValueError, TypeError):
            continue
        if current < previous:
            baseline[name] = '0'
            reset_names.append(name)
        result[name] = str(current - int(baseline[name]))
    if reset_names and namespace is not None and oid is not None:
        _persist_baseline_resets(namespace, oid, reset_names)
    return result


def get_gearbox_fec_max_t(counters, fallback):
    """Find the highest histogram bin with codewords since the saved baseline."""
    if any(name not in counters for name in FEC_HISTOGRAM_BINS):
        return fallback
    return str(max((i for i, name in enumerate(FEC_HISTOGRAM_BINS)
                    if int(counters[name]) > 0), default=-1))
