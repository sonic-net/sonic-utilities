"""Validate and persist target-image configuration for config-setup."""

import argparse
from contextlib import redirect_stderr, redirect_stdout
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

import click
from redis import Redis
from swsscommon.swsscommon import SonicDBConfig

from config import main
from utilities_common.constants import CONFIG_DB_SCHEMA_VERSION


def _copy_input(source, destination):
    """Freeze a regular file without following links or waiting on a FIFO."""
    fd = os.open(source, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as src:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Input must be a regular file")
        with destination.open('xb') as dst:
            shutil.copyfileobj(src, dst)


def _admit_snapshot(gold, init, *, trusted_identity=None, fresh=True, fill_mac=True):
    """Admit a private working copy and return the configuration that passed validation."""
    if main.multi_asic.is_multi_asic():
        raise ValueError("Native provisioning supports only a single ASIC")
    with click.Context(main.config) as ctx:
        ctx.meta['raw_command_output'] = True
        return main._validate_golden_native_config(
            str(gold), init_config_filename=str(init),
            trusted_identity=trusted_identity, fresh=fresh, fill_mac=fill_mac,
        )


def validate(gold, init, *, trusted_identity=None):
    """Check compatibility on private copies without modifying either caller input."""
    with tempfile.TemporaryDirectory() as workdir:
        selected, defaults = Path(workdir) / 'input.json', Path(workdir) / 'init.json'
        _copy_input(gold, selected)
        _copy_input(init, defaults)
        return _admit_snapshot(selected, defaults, trusted_identity=trusted_identity,
                               fill_mac=trusted_identity is None or trusted_identity.get('mac') is not None)


def _saved_tsa(previous):
    """Read only the maintenance intent from the previous startup."""
    with main._snapshot_golden_native_file(
            previous, 'previous startup', 'previous-startup.') as path:
        with open(path) as src:
            global_bgp = json.load(src).get('BGP_DEVICE_GLOBAL', {})
            state = global_bgp.get('STATE', {})
    if 'tsa_enabled' not in state:
        return None
    value = state['tsa_enabled']
    if value not in ('true', 'false'):
        raise ValueError("Invalid saved TSA state")
    return value


def _private_workdir(workdir):
    """Return an existing caller-owned directory with no group or other access."""
    workdir = Path(workdir)
    info = workdir.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077):
        raise ValueError("Native boot requires a private work directory")
    return workdir


def prepare(gold, init, workdir, previous=None):
    """Create admitted replacement inputs in the caller's private directory."""
    workdir = _private_workdir(workdir)
    selected, defaults = workdir / 'input.json', workdir / 'init.json'
    _copy_input(gold, selected)
    _copy_input(init, defaults)
    expected = _admit_snapshot(selected, defaults)
    unversioned = 'VERSIONS' not in expected
    if unversioned:
        expected['VERSIONS'] = {
            'DATABASE': {'VERSION': CONFIG_DB_SCHEMA_VERSION}
        }
    tsa = _saved_tsa(previous) if previous is not None else None
    if tsa is not None:
        state = expected.setdefault('BGP_DEVICE_GLOBAL', {})
        state.setdefault('STATE', {})['tsa_enabled'] = tsa
    if unversioned or tsa is not None:
        with selected.open('w') as dst:
            json.dump(expected, dst)
        _admit_snapshot(selected, defaults)


def _live_config():
    """Export cfggen-format JSON without waiting for readiness."""
    db = main.ConfigDBPipeConnector(use_unix_socket_path=True)
    db.connect(False)
    return main.sonic_cfggen.FormatConverter.to_serialized(db.get_config())


def _missing_rows(required, live):
    """Yield (table, key, missing fields) for absent or incomplete rows, excluding VERSIONS."""
    for table, rows in required.items():
        if table == 'VERSIONS':
            continue  # Only the historical chain may advance the restored DB.
        current = live.get(table, {})
        for key, fields in rows.items():
            missing = fields.keys() - current.get(key, {}).keys()
            if missing or key not in current:
                yield table, key, missing


def restore(init, workdir):
    """Convert restored state first, without hiding gaps with init values."""
    workdir = _private_workdir(workdir)
    defaults = workdir / 'init.json'
    _copy_input(init, defaults)
    required = main._read_init_config(str(defaults))
    subprocess.run([main.DB_MIGRATOR_PATH, '-o', 'migrate_restored',
                    '--config-source', 'config-db', '--init-config-file',
                    str(defaults)], check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    live = _live_config()
    if not main._has_target_version(live):
        raise ValueError("Restored migration did not reach the target version")
    if any(_missing_rows(required, live)):
        (workdir / 'reference-needed').touch(exist_ok=False)


def reference(gold, workdir):
    """Admit one reference, then write only still-absent required fields."""
    workdir = _private_workdir(workdir)
    selected, defaults = workdir / 'input.json', workdir / 'init.json'
    _copy_input(gold, selected)
    admitted = _admit_snapshot(selected, defaults, fresh=False, fill_mac=False)
    required = main._read_init_config(str(defaults))
    name = 'CONFIG_DB'
    if not SonicDBConfig.isInit():
        SonicDBConfig.initialize()
    sep = SonicDBConfig.getSeparator(name)
    rows = {(table, key): sep.join((table.upper(), key))
            for table, entries in required.items() if table != 'VERSIONS'
            for key in entries}
    if not rows:
        return
    # Only the warm writer needs this target-image dependency, not offline validation.
    from swsscommon.redis import connection_pool

    encode = main.ConfigDBConnector(use_unix_socket_path=True).typed_to_raw
    # The boot lock excludes reload, not independent CONFIG_DB writers.
    # WATCH aborts the whole fill if a required row changes after inspection.
    pool = connection_pool(unix_socket_path=SonicDBConfig.getDbSock(name),
                           db=SonicDBConfig.getDbId(name), authenticate=True)
    try:
        with Redis(connection_pool=pool) as client, client.pipeline() as tx:
            tx.watch(*rows.values())
            gaps = list(_missing_rows(required, _live_config()))
            if 'mac' not in admitted['DEVICE_METADATA']['localhost'] and any(
                    t == 'DEVICE_METADATA' and k == 'localhost' and 'mac' in fields for t, k, fields in gaps):
                admitted = _admit_snapshot(selected, defaults, fresh=False)
            updates = [(t, k, {f: admitted[t][k][f] for f in missing})
                       for t, k, missing in gaps]
            tx.multi()
            for table, key, fields in updates:
                tx.hset(rows[table, key], mapping=encode(fields))
            tx.execute()
    finally:
        pool.disconnect()
    actual = _live_config()
    if any(_missing_rows(required, actual)):
        raise ValueError("Restored configuration is missing required paths")
    for table, key, fields in updates:
        values = {field: actual[table][key][field] for field in fields}
        if encode(values) != encode(fields):
            raise ValueError("Restored reference fields failed readback")


def _entries(config, encode):
    """Encode rows for readback comparison, ignoring empty tables but retaining empty rows."""
    # 1000 and "1000" persist identically. Empty tables disappear in Redis;
    # empty entries and leaf-lists remain meaningful.
    return {table: {key: encode(fields) for key, fields in entries.items()}
            for table, entries in config.items() if entries != {}}


def commit(selected, startup):
    """Verify live state, atomically save startup, then read both back."""
    with open(selected) as src:
        expected = json.load(src)
    encode = main.ConfigDBConnector(use_unix_socket_path=True).typed_to_raw
    expected = _entries(expected, encode)
    actual = _live_config()
    if _entries(actual, encode) != expected:
        raise ValueError("Migrated CONFIG_DB differs from admitted input")

    startup = Path(startup)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(
                mode='w', dir=startup.parent, prefix='.config-db-',
                delete=False) as dst:
            staged = dst.name
            json.dump(main.sort_dict(actual), dst, indent=4)
            dst.flush()
            os.fsync(dst.fileno())
        with click.Context(main.config) as ctx:
            ctx.meta['raw_command_output'] = True
            main.update_sonic_environment(config_file=staged)
        os.replace(staged, startup)
        staged = None
        directory = os.open(startup.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        with startup.open() as src:
            saved = _entries(json.load(src), encode)
        if saved != expected or _entries(_live_config(), encode) != expected:
            raise ValueError("Persisted or live configuration failed readback")
    finally:
        if staged is not None:
            os.unlink(staged)


def _main():
    """Dispatch a native configuration operation and return its exit status."""
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='operation', required=True)
    check = actions.add_parser('validate', help='Check without applying')
    check.add_argument('gold')
    check.add_argument('init')
    check.add_argument('--platform', help='Trusted target platform')
    check.add_argument('--mac', help='Target system MAC to use if the input omits it (with --platform)')
    sub = actions.add_parser('prepare')
    sub.add_argument('gold')
    sub.add_argument('init')
    sub.add_argument('workdir')
    sub.add_argument('--previous')
    sub = actions.add_parser('restore')
    sub.add_argument('init')
    sub.add_argument('workdir')
    sub = actions.add_parser('reference')
    sub.add_argument('gold')
    sub.add_argument('workdir')
    sub = actions.add_parser('commit')
    sub.add_argument('selected')
    sub.add_argument('startup')
    args = parser.parse_args()
    if args.operation == 'validate' and args.mac is not None and args.platform is None:
        parser.error("--mac requires --platform")
    deferred_mac = False
    try:
        # Model diagnostics can include configuration data.
        with open(os.devnull, 'w') as discard, \
                redirect_stdout(discard), redirect_stderr(discard):
            if args.operation == 'validate':
                identity = None
                if args.platform is not None:
                    identity = {'platform': args.platform, 'mac': args.mac}
                admitted = validate(args.gold, args.init, trusted_identity=identity)
                deferred_mac = 'mac' not in admitted['DEVICE_METADATA']['localhost']
            elif args.operation == 'commit':
                commit(args.selected, args.startup)
            elif args.operation == 'restore':
                restore(args.init, args.workdir)
            elif args.operation == 'reference':
                reference(args.gold, args.workdir)
            else:
                prepare(args.gold, args.init, args.workdir, args.previous)
    except (Exception, SystemExit) as exc:
        reason = exc.reason if isinstance(exc, main.NativeConfigError) else type(exc).__name__
        message = f"Native configuration {args.operation} failed ({reason})"
        print(message, file=sys.stderr)
        if args.operation == 'prepare' and isinstance(exc, main.NativeConfigError):
            main.log.log_error(message)
        if isinstance(exc, subprocess.CalledProcessError):
            rc = exc.returncode
            return rc if rc > 0 else 128 - rc
        return 1
    if deferred_mac:
        print("Compatibility checked; system MAC resolution deferred to the target.", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(_main())
