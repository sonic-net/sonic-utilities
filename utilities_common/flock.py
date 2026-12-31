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


class _Hold:
    """A hold of a config lock, shared by the thread that has it and the worker threads that adopted it."""
    def __init__(self, mode, pid, fd=None):
        self.mode = mode
        # The process that took the lock: an ancestor of this process if the hold was inherited
        self.pid = pid
        # The descriptor of the lock that commands inherit. Only an exclusive hold has one
        self.fd = fd
        # Set once popen_lock_args gave the descriptor to a command, which can outlive the hold
        self.passed_on = False

    def marker(self, lock_file):
        """Return the CONFIG_LOCK_ENV value by which a command learns about this hold."""
        marker = f"{lock_file}:{self.mode}:{self.pid}"
        return marker if self.fd is None else f"{marker}:{self.fd}"


class _Held(threading.local):
    """Config lock holds of the current thread."""
    def __init__(self):
        self.holds = {}
        self.waited = set()


_held = _Held()


def _read_marker():
    """Return (lock_file, mode, pid, fd) from the marker that an ancestor process passed down, or None.

    fd is the descriptor of the lock that an exclusive holder passes on (see popen_lock_args), else None.
    """
    match = _MARKER.fullmatch(os.environ.get(CONFIG_LOCK_ENV, ""))
    if not match:
        return None
    lock_file, mode, pid, fd = match.groups()
    return lock_file, mode, int(pid), None if fd is None else int(fd)


def _find_hold(lock_file):
    """Return the hold of lock_file that the caller already has, or None.

    The caller is either an enclosing command of this thread (or of the thread that started it), or an ancestor
    process that passed CONFIG_LOCK_ENV down. Other threads of the process that took the lock wait for it like any
    other client. An exclusive hold of an ancestor counts only if this process inherited the lock descriptor that
    the marker names. The marker alone proves nothing: the ancestor may have released the lock, and another writer
    may hold it now.
    """
    hold = _held.holds.get(lock_file)
    if hold:
        return hold
    marker = _read_marker()
    if marker and marker[0] == lock_file and marker[2] != os.getpid():
        if marker[1] == CONFIG_LOCK_EXCLUSIVE and _inherited_fd(marker) is not None:
            return _Hold(CONFIG_LOCK_EXCLUSIVE, marker[2], marker[3])
        if marker[1] == CONFIG_LOCK_BYPASSED and _is_alive(marker[2]):
            return _Hold(CONFIG_LOCK_BYPASSED, marker[2])
    return None


def _held_mode(lock_file):
    """Return the mode in which a caller already holds lock_file, or None."""
    hold = _find_hold(lock_file)
    return hold.mode if hold else None


def _is_alive(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _inherited_fd(marker):
    """Return the descriptor on which an ancestor passed down its exclusive hold, if it is in force.

    marker is what _read_marker returned. The kernel releases a flock when the last copy of its descriptor is
    closed. A command that inherited the descriptor keeps the lock when the ancestor is killed or leaves, so no
    other writer can take it in between. An ancestor that releases the lock clears the lock record first, so a
    record that no longer names it shows that the lock was given up. An ancestor that handed the descriptor to
    commands leaves the record alone and only closes its own copy.
    """
    lock_file, mode, pid, fd = marker
    if mode != CONFIG_LOCK_EXCLUSIVE or fd is None:
        return None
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
    """True if a live ancestor passed down a shared hold of lock_file that is still in force."""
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


def _enter_held(lock_file, hold, waited=False):
    """Record that this thread has the hold of lock_file."""
    _held.holds[lock_file] = hold
    if waited:
        _held.waited.add(lock_file)


def _exit_held(lock_file):
    """Undo _enter_held."""
    del _held.holds[lock_file]
    _held.waited.discard(lock_file)


def popen_lock_args():
    """Return the keyword arguments with which this thread starts a config command under its config lock hold.

    Pass them to subprocess.Popen whenever you start a config command; a config command started any other way
    does not share the hold, and waits for the lock like any other client. The command gets the marker of the hold
    of this thread in its environment and, for an exclusive hold, the lock descriptor. This process sets no marker
    in its own environment, so what the commands of this thread inherit does not depend on the holds, the bypasses
    or the exits of other threads. The kernel keeps a flock until every copy of its descriptor is closed, so if the
    process that took the lock is killed or leaves the hold, the lock stays held until the last command that
    inherited it has exited.

    The process that took the lock shares the hold only with the threads that hold or adopted it. The command of
    any other thread gets neither the marker nor the descriptor. A process that inherited the hold shares it
    with all its threads, because the whole process runs on behalf of the holder.
    """
    if _held.holds:
        lock_file, hold = list(_held.holds.items())[-1]
        env = dict(os.environ)
        env[CONFIG_LOCK_ENV] = hold.marker(lock_file)
        if hold.fd is None:
            return {"env": env}
        hold.passed_on = True
        return {"env": env, "pass_fds": (hold.fd,)}
    marker = _read_marker()
    if not marker:
        return {}
    _, mode, pid, fd = marker
    if pid == os.getpid() or (mode == CONFIG_LOCK_EXCLUSIVE and _inherited_fd(marker) is None):
        return {"env": {name: value for name, value in os.environ.items() if name != CONFIG_LOCK_ENV}}
    return {"pass_fds": (fd,)} if mode == CONFIG_LOCK_EXCLUSIVE else {}


def waited_for_lock(lock_file):
    """True if the command of this thread had to wait for the config lock that it holds now.

    The system can have changed while it waited, so a command that must not act on stale facts checks them again.
    """
    return lock_file in _held.waited


def held_snapshot():
    """Return the config lock holds of the current thread, to hand to a worker thread."""
    return dict(_held.holds)


@contextlib.contextmanager
def adopt_held(snapshot):
    """Run a worker thread under the config lock hold of the thread that started it."""
    previous = _held.holds
    _held.holds = dict(snapshot)
    try:
        yield
    finally:
        _held.holds = previous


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
    records its command and pid in the lock file. A command of the same thread
    reuses the hold, and so does a worker thread that adopted it. A child
    process that the holder starts with popen_lock_args learns about the hold
    from CONFIG_LOCK_ENV in its environment, and reuses an exclusive hold only
    if it inherited the lock descriptor that CONFIG_LOCK_ENV names. It keeps the
    lock until it exits, also when the holder is killed or leaves the block
    first: a holder that gave the descriptor to a command closes only its own
    copy of it, so that the lock is not released while a copy is open.
    """
    lock_file = lock_file or config_lock_path()
    mode = CONFIG_LOCK_EXCLUSIVE if exclusive else CONFIG_LOCK_SHARED
    owner = owner or os.path.basename(sys.argv[0])

    hold = _find_hold(lock_file)
    if hold:
        if exclusive and hold.mode == CONFIG_LOCK_SHARED:
            click.echo(f"Error: {owner} needs the exclusive config lock "
                       f"but the caller only holds it shared", err=True)
            sys.exit(1)
        if lock_file in _held.holds:
            yield
            return
        # The hold belongs to an ancestor process. Record it for this thread so nested calls and worker threads
        # reuse it
        _held.holds[lock_file] = hold
        try:
            yield
        finally:
            del _held.holds[lock_file]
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
    hold = _Hold(mode, os.getpid(), fd if exclusive else None)
    _enter_held(lock_file, hold, waited)
    try:
        yield
    finally:
        _exit_held(lock_file)
        # A worker thread that still has the hold must not pass on a descriptor that is closed
        hold.fd = None
        if hold.passed_on:
            # A command that got the descriptor may still run, and unlocking would unlock its copy too. Close
            # only our copy: the kernel keeps the lock until the last copy is closed. The record stays for these
            # commands to recognize the hold, and the next writer replaces it.
            os.close(fd)
        else:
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
    _enter_held(lock_file, _Hold(CONFIG_LOCK_BYPASSED, os.getpid()))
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
