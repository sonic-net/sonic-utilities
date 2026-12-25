"""File lock utilities."""
import click
import fcntl
import functools
import inspect
import os
import sys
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

            held_path, _, held_mode = os.environ.get(CONFIG_LOCK_ENV, "").rpartition(":")
            if held_path == lock_file:
                if exclusive and held_mode != CONFIG_LOCK_EXCLUSIVE:
                    click.echo(f"Error: {func.__name__} needs the exclusive config lock "
                               f"but this process tree only holds it shared", err=True)
                    sys.exit(1)
                return func(*args, **kwargs)

            fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o644)
            if not acquire_flock(fd, CONFIG_LOCK_TIMEOUT, shared=not exclusive):
                os.close(fd)
                msg = (f"Error: config is busy, could not get the {mode} config lock "
                       f"{lock_file} within {CONFIG_LOCK_TIMEOUT}s. Try again later.")
                log.log_notice(f"{func.__name__}: {msg}")
                click.echo(msg, err=True)
                sys.exit(1)

            os.environ[CONFIG_LOCK_ENV] = f"{lock_file}:{mode}"
            try:
                return func(*args, **kwargs)
            finally:
                os.environ.pop(CONFIG_LOCK_ENV, None)
                release_flock(fd)
                os.close(fd)
        return _wrapper
    return _decorator
