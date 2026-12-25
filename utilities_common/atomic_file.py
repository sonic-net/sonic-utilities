"""Atomic file writing."""
import json
import os
import stat
import tempfile


def _current_umask():
    """Return the umask of this process without changing it."""
    try:
        with open('/proc/self/status') as status:
            return next(int(line.split()[1], 8) for line in status if line.startswith('Umask:'))
    except (OSError, StopIteration, ValueError, IndexError):
        return 0o022


def atomic_write_json(data, filename):
    """Write data as JSON to filename atomically: a unique temp file in the same
    directory is flushed, fsynced and renamed over the target, so readers never
    see a partial file. An existing file keeps its mode and owner, a new file
    follows the umask.
    """
    owner = None
    mode = 0o666 & ~_current_umask()
    try:
        st = os.stat(filename)
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISREG(st.st_mode):
            # Device, FIFO and the like (e.g. /dev/stdout) cannot be replaced by rename
            with open(filename, 'w') as out_file:
                json.dump(data, out_file, indent=4)
            return
    # Resolve symlinks once and act on the resolved path only
    filename = os.path.realpath(filename)
    try:
        st = os.stat(filename)
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISREG(st.st_mode):
            raise OSError("{} is not a regular file".format(filename))
        mode, owner = stat.S_IMODE(st.st_mode), (st.st_uid, st.st_gid)
    directory = os.path.dirname(filename)
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".{}.".format(os.path.basename(filename)), suffix=".tmp")
    try:
        with os.fdopen(fd, 'w') as tmp_file:
            # Set owner and mode through the descriptor so a swapped path cannot redirect them
            if owner is not None:
                try:
                    os.fchown(tmp_file.fileno(), *owner)
                except PermissionError:
                    pass
            os.fchmod(tmp_file.fileno(), mode)
            json.dump(data, tmp_file, indent=4)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, filename)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass
        raise
    dir_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)
