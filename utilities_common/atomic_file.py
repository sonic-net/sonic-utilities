"""Atomic file writing."""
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


def atomic_write_json(data, filename):
    """Write data as JSON to filename atomically: a unique temp file in the same
    directory is flushed, fsynced and renamed over the target, so readers never
    see a partial file. An existing file keeps its mode and owner, a new file
    follows the umask.

    The destination directory is opened once and every later step goes through
    that descriptor, so replacing the directory path cannot redirect the write.
    """
    try:
        if not stat.S_ISREG(os.stat(filename).st_mode):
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
