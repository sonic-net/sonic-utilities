"""File lock utilities."""
import click
import fcntl
import functools
import inspect
import os
import sys
import threading
import time

from sonic_py_common import logger


log = logger.Logger()


def acquire_flock(fd, timeout=-1, shared=False):
    """Acquire the flock, exclusive unless shared is set."""
    flags = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
    if timeout >= 0:
        flags |= fcntl.LOCK_NB
    else:
        timeout = 0

    start_time = current_time = time.time()
    ret = False
    while current_time - start_time <= timeout:
        try:
            fcntl.flock(fd, flags)
        except (IOError, OSError):
            ret = False
        else:
            ret = True
            break
        current_time = time.time()
        if timeout != 0:
            time.sleep(0.2)
    return ret


def release_flock(fd):
    """Release the flock."""
    fcntl.flock(fd, fcntl.LOCK_UN)


def try_lock(lock_file, timeout=-1):
    """Decorator to try lock file using fcntl.flock."""
    def _decorator(func):
        @functools.wraps(func)
        def _wrapper(*args, **kwargs):
            bypass_lock = False

            # Get the bypass_lock argument from the function signature
            func_signature = inspect.signature(func)
            has_bypass_lock = "bypass_lock" in func_signature.parameters
            if has_bypass_lock:
                func_ba = func_signature.bind(*args, **kwargs)
                func_ba.apply_defaults()
                bypass_lock = func_ba.arguments["bypass_lock"]

            if bypass_lock:
                click.echo(f"Bypass lock on {lock_file}")
                return func(*args, **kwargs)
            else:
                fd = os.open(lock_file, os.O_CREAT | os.O_RDWR)
                if acquire_flock(fd, timeout):
                    click.echo(f"Acquired lock on {lock_file}")
                    os.truncate(fd, 0)
                    # Write pid and the function name to the lock file as a record
                    os.write(fd, f"{func.__name__}, pid {os.getpid()}\n".encode())
                    try:
                        return func(*args, **kwargs)
                    finally:
                        release_flock(fd)
                        click.echo(f"Released lock on {lock_file}")
                        os.truncate(fd, 0)
                        os.close(fd)
                else:
                    click.echo(f"Failed to acquire lock on {lock_file}")
                    lock_owner = os.read(fd, 1024).decode()
                    if not lock_owner:
                        lock_owner = "unknown"
                    log.log_notice(
                        (f"{func.__name__} failed to acquire lock on {lock_file},"
                         f" which is taken by {lock_owner}")
                    )
                    os.close(fd)
                    sys.exit(1)
        return _wrapper
    return _decorator


# Reader-writer lock shared by every config CLI command that reads or writes the
# config as a whole (CONFIG_DB and /etc/sonic/config_db*.json).
CONFIG_LOCK_TIMEOUT = 60
CONFIG_LOCK_ENV = "SONIC_CONFIG_LOCK_HELD"
CONFIG_LOCK_EXCLUSIVE = "exclusive"
CONFIG_LOCK_SHARED = "shared"


class _Held(threading.local):
    """Config locks held by the current thread."""
    def __init__(self):
        self.modes = {}


_held = _Held()


def _held_mode(lock_file):
    """Return the mode in which a caller already holds lock_file, or None.

    The caller is either an enclosing command of this thread, or an ancestor
    process that exported CONFIG_LOCK_ENV. The marker is ignored in the process
    that set it so that other threads wait for the lock like any other client.
    """
    if lock_file in _held.modes:
        return _held.modes[lock_file]
    parts = os.environ.get(CONFIG_LOCK_ENV, "").rsplit(":", 2)
    if len(parts) == 3 and parts[0] == lock_file and parts[2].isdigit() and int(parts[2]) != os.getpid():
        return parts[1]
    return None


_env_mutex = threading.Lock()
_env_holders = 0
_env_previous = None


def _enter_held(lock_file, mode):
    """Record that this thread holds lock_file and export the marker for child processes."""
    global _env_holders, _env_previous
    _held.modes[lock_file] = mode
    with _env_mutex:
        if _env_holders == 0:
            _env_previous = os.environ.get(CONFIG_LOCK_ENV)
        _env_holders += 1
        os.environ[CONFIG_LOCK_ENV] = f"{lock_file}:{mode}:{os.getpid()}"


def _exit_held(lock_file):
    """Undo _enter_held; the marker is restored once the last holder in this process is done."""
    global _env_holders
    del _held.modes[lock_file]
    with _env_mutex:
        _env_holders -= 1
        if _env_holders == 0:
            if _env_previous is None:
                os.environ.pop(CONFIG_LOCK_ENV, None)
            else:
                os.environ[CONFIG_LOCK_ENV] = _env_previous


def config_lock(lock_file, exclusive=True):
    """Decorator to run a config command under the config reader-writer lock.

    exclusive=True is for multi-step writers, exclusive=False is for snapshot
    readers. Waits up to CONFIG_LOCK_TIMEOUT seconds, then exits with a
    "config is busy" error. While the lock is held, CONFIG_LOCK_ENV is set so
    that a nested config command (in-process or a child process) does not take
    the lock again.
    """
    mode = CONFIG_LOCK_EXCLUSIVE if exclusive else CONFIG_LOCK_SHARED

    def _decorator(func):
        @functools.wraps(func)
        def _wrapper(*args, **kwargs):
            func_signature = inspect.signature(func)
            if "bypass_lock" in func_signature.parameters:
                func_ba = func_signature.bind(*args, **kwargs)
                func_ba.apply_defaults()
                if func_ba.arguments["bypass_lock"]:
                    return func(*args, **kwargs)

            held_mode = _held_mode(lock_file)
            if held_mode:
                if exclusive and held_mode != CONFIG_LOCK_EXCLUSIVE:
                    click.echo(f"Error: {func.__name__} needs the exclusive config lock "
                               f"but the caller only holds it shared", err=True)
                    sys.exit(1)
                return func(*args, **kwargs)

            # Root only: a reader of a world-readable lock file could hold it forever
            fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
            try:
                os.fchmod(fd, 0o600)
            except PermissionError:
                pass
            if not acquire_flock(fd, CONFIG_LOCK_TIMEOUT, shared=not exclusive):
                os.close(fd)
                msg = (f"Error: config is busy, could not get the {mode} config lock "
                       f"{lock_file} within {CONFIG_LOCK_TIMEOUT}s. Try again later.")
                log.log_notice(f"{func.__name__}: {msg}")
                click.echo(msg, err=True)
                sys.exit(1)

            _enter_held(lock_file, mode)
            try:
                return func(*args, **kwargs)
            finally:
                _exit_held(lock_file)
                release_flock(fd)
                os.close(fd)
        return _wrapper
    return _decorator
