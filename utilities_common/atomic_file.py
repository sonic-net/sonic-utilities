"""Atomic file writing."""
import fcntl
import json
import os
import stat
import uuid


def _current_umask():
    """Return the umask of this process without changing it."""
    try:
        with open('/proc/self/status') as status:
            return next(int(line.split()[1], 8) for line in status if line.startswith('Umask:'))
    except (OSError, StopIteration, ValueError, IndexError):
        return 0o022


def _matching_standard_fd(st):
    """Return a standard descriptor referring to st, if any."""
    for fd in (1, 2, 0):
        try:
            fd_st = os.fstat(fd)
        except OSError:
            continue
        if (st.st_dev, st.st_ino) == (fd_st.st_dev, fd_st.st_ino):
            try:
                access_mode = fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE
            except OSError:
                continue
            if access_mode in (os.O_WRONLY, os.O_RDWR):
                return fd
    return None


def atomic_write_json(data, filename):
    """Write data as JSON to filename atomically: a unique temp file in the same
    directory is flushed, fsynced and renamed over the target, so readers never
    see a partial file. An existing file keeps its mode and owner, a new file
    follows the umask.

    Targets that refer to a writable standard stream are written through that
    descriptor so shell redirection semantics are preserved.

    The destination directory is opened once and every later step goes through
    that descriptor, so replacing the directory path cannot redirect the write.
    """
    try:
        st = os.stat(filename)
        standard_fd = _matching_standard_fd(st)
        if standard_fd is not None:
            with os.fdopen(os.dup(standard_fd), 'w') as out_file:
                json.dump(data, out_file, indent=4)
            return
        if not stat.S_ISREG(st.st_mode):
            # Device, FIFO and the like (e.g. /dev/stdout) cannot be replaced by rename
            with open(filename, 'w') as out_file:
                json.dump(data, out_file, indent=4)
            return
    except FileNotFoundError:
        pass
    filename = os.path.realpath(filename)
    name = os.path.basename(filename)
    dir_fd = os.open(os.path.dirname(filename), os.O_RDONLY | os.O_DIRECTORY)
    try:
        mode, owner = 0o666 & ~_current_umask(), None
        try:
            st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISREG(st.st_mode):
                raise OSError("{} is not a regular file".format(filename))
            mode, owner = stat.S_IMODE(st.st_mode), (st.st_uid, st.st_gid)
        # Not derived from the target name, which may already be close to the filename length limit
        tmp_name = ".atomic.{}.tmp".format(uuid.uuid4().hex)
        fd = os.open(tmp_name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=dir_fd)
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
            # A target that is a bind mount is not supported: rename cannot replace a mount point (EBUSY)
            os.replace(tmp_name, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        except BaseException:
            try:
                os.unlink(tmp_name, dir_fd=dir_fd)
            except FileNotFoundError:
                pass
            raise
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)
