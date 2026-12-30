"""File lock utilities."""
import click
import contextlib
import fcntl
import functools
import inspect
import os
import re
import sys
import tempfile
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

    start_time = current_time = time.monotonic()
    ret = False
    while current_time - start_time <= timeout:
        try:
            fcntl.flock(fd, flags)
        except (IOError, OSError):
            ret = False
        else:
            ret = True
            break
        current_time = time.monotonic()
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
# Exit code of a command that gave up waiting for the lock and did nothing
CONFIG_LOCK_BUSY_EXIT = os.EX_TEMPFAIL
CONFIG_LOCK_ENV = "SONIC_CONFIG_LOCK_HELD"
CONFIG_LOCK_EXCLUSIVE = "exclusive"
CONFIG_LOCK_SHARED = "shared"
# Not a hold: the command was told to run without the lock (-b), and so are the config commands it starts
CONFIG_LOCK_BYPASSED = "bypassed"
# <lock file>:<mode>:<pid of the holder>, and for an exclusive hold also :<descriptor of the lock>
_MARKER = re.compile(
    rf"(.+):({CONFIG_LOCK_EXCLUSIVE}|{CONFIG_LOCK_SHARED}|{CONFIG_LOCK_BYPASSED}):(\d+)(?::(\d+))?")

# /run is root-only, unlike the world-writable /run/lock
CONFIG_LOCK_FILE = "/run/sonic-config.lock"
_unit_test_lockfile = None


def config_lock_path():
    """Return the config lock file; a private temporary file in unit tests."""
    global _unit_test_lockfile
    if os.environ.get("UTILITIES_UNIT_TESTING", "0") in ("1", "2"):
        if _unit_test_lockfile is None:
            _unit_test_lockfile = tempfile.NamedTemporaryFile()
        return _unit_test_lockfile.name
    return CONFIG_LOCK_FILE


class _Held(threading.local):
    """Config locks held by the current thread."""
    def __init__(self):
        self.modes = {}
        self.waited = set()


_held = _Held()


def _read_marker():
    """Return (lock_file, mode, pid, fd) from the marker that an ancestor process exported, or None.

    fd is the descriptor of the lock that an exclusive holder passes on (see held_fds), else None.
    """
    match = _MARKER.fullmatch(os.environ.get(CONFIG_LOCK_ENV, ""))
    if not match:
        return None
    lock_file, mode, pid, fd = match.groups()
    return lock_file, mode, int(pid), None if fd is None else int(fd)


def _held_mode(lock_file):
    """Return the mode in which a caller already holds lock_file, or None.

    The caller is either an enclosing command of this thread, or an ancestor
    process that exported CONFIG_LOCK_ENV. The marker is ignored in the process
    that set it so that other threads wait for the lock like any other client.
    """
    if lock_file in _held.modes:
        return _held.modes[lock_file]
    marker = _read_marker()
    if marker and marker[0] == lock_file and marker[2] != os.getpid():
        if _inherited_fd(lock_file) is not None or _marker_is_live(lock_file, marker[1], marker[2]):
            return marker[1]
    return None


def _inherited_fd(lock_file):
    """Return the descriptor on which an ancestor passed down its exclusive hold of lock_file, if it is in force.

    The kernel releases a flock when the last copy of its descriptor is closed. A command that inherited the
    descriptor keeps the lock when the ancestor is killed, so no other writer can take it in between. The ancestor
    clears the lock record before it releases the lock, so a record that still names it proves that it has not
    given the lock up.
    """
    marker = _read_marker()
    if not marker or marker[0] != lock_file or marker[1] != CONFIG_LOCK_EXCLUSIVE or marker[3] is None:
        return None
    pid, fd = marker[2:]
    try:
        if not os.path.samestat(os.fstat(fd), os.stat(lock_file)):
            return None
        if not os.pread(fd, 256, 0).decode(errors="replace").strip().endswith(f"pid {pid}"):
            return None
        # Changes nothing when this descriptor holds the lock, and fails when somebody else does
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return fd


def _shared_ancestor_alive(lock_file):
    """True if a live ancestor exported a shared hold of lock_file that is still in force."""
    marker = _read_marker()
    if marker and marker[0] == lock_file and marker[1] == CONFIG_LOCK_SHARED and marker[2] != os.getpid():
        try:
            os.kill(marker[2], 0)
            fd = os.open(lock_file, os.O_RDONLY)
        except OSError:
            return False
        try:
            # If an exclusive probe succeeds nobody holds the lock, so the parent has released it
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
        finally:
            os.close(fd)
    return False


def _marker_is_live(lock_file, mode, pid):
    """Check that the exporting process still holds the exclusive lock, or still bypasses it.

    This is the proof for a child that did not inherit the lock descriptor (see _inherited_fd). A marker
    inherited from a killed parent, or from one that released the lock, must not let such a child skip it.
    Only an exclusive hold can be proven: its holder writes its pid into the lock file. A child of a shared
    holder takes the shared lock itself, which cannot deadlock because shared holders do not block each other.
    A bypass holds nothing, so it is live as long as the process that was told to bypass the lock is.
    """
    if mode not in (CONFIG_LOCK_EXCLUSIVE, CONFIG_LOCK_BYPASSED):
        return False
    try:
        os.kill(pid, 0)
        if mode == CONFIG_LOCK_BYPASSED:
            return True
        fd = os.open(lock_file, os.O_RDONLY)
    except OSError:
        return False
    try:
        if not (_lock_owner(fd) or "").endswith(f"pid {pid}"):
            return False
        # The record is cleared before the lock is released, so a record of a live holder means it holds the lock
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except OSError:
        return True
    finally:
        os.close(fd)
    return False


_env_mutex = threading.Lock()
_env_holders = 0
_env_previous = None


def _export_marker(lock_file, mode, fd=None):
    """Name this process as the holder of lock_file in the marker that its child processes inherit."""
    global _env_holders, _env_previous
    with _env_mutex:
        if _env_holders == 0:
            _env_previous = os.environ.get(CONFIG_LOCK_ENV)
        _env_holders += 1
        os.environ[CONFIG_LOCK_ENV] = f"{lock_file}:{mode}:{os.getpid()}" + ("" if fd is None else f":{fd}")


def _restore_marker():
    """Undo _export_marker; the marker is restored once the last holder in this process is done."""
    global _env_holders
    with _env_mutex:
        _env_holders -= 1
        if _env_holders == 0:
            if _env_previous is None:
                os.environ.pop(CONFIG_LOCK_ENV, None)
            else:
                os.environ[CONFIG_LOCK_ENV] = _env_previous


def _enter_held(lock_file, mode, waited=False, fd=None):
    """Record that this thread holds lock_file and export the marker for child processes.

    fd is the descriptor of an exclusive hold, which child commands may inherit (see held_fds).
    """
    _held.modes[lock_file] = mode
    if waited:
        _held.waited.add(lock_file)
    _export_marker(lock_file, mode, fd)


def _exit_held(lock_file):
    """Undo _enter_held."""
    del _held.modes[lock_file]
    _held.waited.discard(lock_file)
    _restore_marker()


def held_fds():
    """Return the descriptor of the exclusive config lock that a command started by this process must inherit.

    Pass it as pass_fds when you start a config command. The kernel keeps a flock until every copy of its
    descriptor is closed, so if the process that took the lock is killed, the lock stays held until the last
    command that inherited it has exited. A command started without it is recognised while the holder runs,
    but it does not keep the lock when the holder is killed.
    """
    marker = _read_marker()
    if marker and marker[1] == CONFIG_LOCK_EXCLUSIVE and marker[3] is not None:
        if marker[2] == os.getpid() or _inherited_fd(marker[0]) is not None:
            return (marker[3],)
    return ()


def waited_for_lock(lock_file):
    """True if the command of this thread had to wait for the config lock that it holds now.

    The system can have changed while it waited, so a command that must not act on stale facts checks them again.
    """
    return lock_file in _held.waited


def held_snapshot():
    """Return the config locks held by the current thread, to hand to a worker thread."""
    return dict(_held.modes)


@contextlib.contextmanager
def adopt_held(snapshot):
    """Run a worker thread under the config lock hold of the thread that started it."""
    previous = _held.modes
    _held.modes = dict(snapshot)
    try:
        yield
    finally:
        _held.modes = previous


def _lock_owner(fd):
    """Return the "<command>, pid <n>" record of a live exclusive holder, or None."""
    try:
        record = os.pread(fd, 256, 0).decode(errors="replace").strip()
        pid = int(record.rsplit("pid", 1)[1])
        os.kill(pid, 0)
    except (OSError, IndexError, ValueError):
        return None
    return record


@contextlib.contextmanager
def config_lock_context(exclusive=True, lock_file=None, owner=None):
    """Hold the config reader-writer lock for the duration of the block.

    exclusive=True is for multi-step writers, exclusive=False is for snapshot
    readers. Waits up to CONFIG_LOCK_TIMEOUT seconds, then exits with
    CONFIG_LOCK_BUSY_EXIT and a "config is busy" error. The exclusive holder
    records its command and pid in the lock file. While the lock is held,
    CONFIG_LOCK_ENV is set so that a nested config command (in-process or a
    child process) does not take the lock again. An exclusive holder also names
    its lock descriptor there, and a child command that inherits it (see
    held_fds) keeps the lock until it exits, also when the holder is killed.
    """
    lock_file = lock_file or config_lock_path()
    mode = CONFIG_LOCK_EXCLUSIVE if exclusive else CONFIG_LOCK_SHARED
    owner = owner or os.path.basename(sys.argv[0])

    held_mode = _held_mode(lock_file)
    if held_mode:
        if exclusive and held_mode == CONFIG_LOCK_SHARED:
            click.echo(f"Error: {owner} needs the exclusive config lock "
                       f"but the caller only holds it shared", err=True)
            sys.exit(1)
        if lock_file in _held.modes:
            yield
            return
        # The hold belongs to an ancestor process. Record it for this thread so nested calls and worker threads
        # reuse it
        _held.modes[lock_file] = held_mode
        try:
            yield
        finally:
            del _held.modes[lock_file]
        return

    if exclusive and _shared_ancestor_alive(lock_file):
        click.echo(f"Error: {owner} needs the exclusive config lock "
                   f"but the caller only holds it shared", err=True)
        sys.exit(1)

    # Root only: a reader of a world-readable lock file could hold it forever
    fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        os.fchmod(fd, 0o600)
    except PermissionError:
        pass
    waited = not acquire_flock(fd, 0, shared=not exclusive)
    if waited and not acquire_flock(fd, CONFIG_LOCK_TIMEOUT, shared=not exclusive):
        holder = _lock_owner(fd)
        os.close(fd)
        msg = (f"Error: config is busy, could not get the {mode} config lock "
               f"{lock_file} within {CONFIG_LOCK_TIMEOUT}s"
               f"{f', held by {holder}' if holder else ''}. Try again later.")
        log.log_notice(f"{owner}: {msg}")
        click.echo(msg, err=True)
        sys.exit(CONFIG_LOCK_BUSY_EXIT)

    if exclusive:
        os.ftruncate(fd, 0)
        os.pwrite(fd, f"{owner}, pid {os.getpid()}\n".encode(), 0)
    _enter_held(lock_file, mode, waited, fd if exclusive else None)
    try:
        yield
    finally:
        _exit_held(lock_file)
        if exclusive:
            os.ftruncate(fd, 0)
        release_flock(fd)
        os.close(fd)


@contextlib.contextmanager
def config_lock_bypass(lock_file=None):
    """Run the block without the config lock, and mark it so that the config commands it starts skip it too.

    Without the mark, a child command would wait for a lock that its parent was told not to take.
    """
    lock_file = lock_file or config_lock_path()
    if _held_mode(lock_file):
        yield
        return
    _enter_held(lock_file, CONFIG_LOCK_BYPASSED)
    try:
        yield
    finally:
        _exit_held(lock_file)


def config_lock(lock_file=None, exclusive=True, shared_if=None, name=None):
    """Decorator to run a config command under the config reader-writer lock.

    See config_lock_context. shared_if names a boolean argument of the command
    (such as dry_run) that downgrades the lock to shared when set; it may also be
    a callable that takes the bound arguments and returns True. A command
    with a true bypass_lock argument runs without the lock, and so do the
    config commands it starts (see config_lock_bypass).
    """
    def _decorator(func):
        func_signature = inspect.signature(func)

        @functools.wraps(func)
        def _wrapper(*args, **kwargs):
            wants_exclusive = exclusive
            if "bypass_lock" in func_signature.parameters or shared_if:
                func_ba = func_signature.bind(*args, **kwargs)
                func_ba.apply_defaults()
                if func_ba.arguments.get("bypass_lock"):
                    with config_lock_bypass(lock_file):
                        return func(*args, **kwargs)
                if shared_if:
                    shared = shared_if(func_ba.arguments) if callable(shared_if) else func_ba.arguments[shared_if]
                    if shared:
                        wants_exclusive = False
            with config_lock_context(wants_exclusive, lock_file, name or func.__name__):
                return func(*args, **kwargs)
        return _wrapper
    return _decorator
