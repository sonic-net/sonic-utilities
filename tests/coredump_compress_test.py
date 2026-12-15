import gzip
import os
import stat
import subprocess
import time

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "coredump-compress")


@pytest.fixture
def compress_script(tmp_path):
    """coredump-compress with /var/core redirected to a temp directory."""
    core_dir = tmp_path / "core"
    core_dir.mkdir()
    with open(SCRIPT) as f:
        body = f.read()
    assert "/var/core/" in body
    script = tmp_path / "coredump-compress"
    script.write_text(body.replace("/var/core/", str(core_dir) + "/"))
    script.chmod(0o755)
    return script, core_dir


def run_compress(script, data, umask=0o022):
    # Same argument shape as kernel.core_pattern: %e %t %p %P. The last
    # argument is read as a PID; use our own so /proc lookups succeed.
    args = [str(script), "orchagent", "1700000000", "4242", str(os.getpid())]
    subprocess.run(args, input=data, check=True, cwd=script.parent,
                   preexec_fn=lambda: os.umask(umask),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def core_file(core_dir):
    return core_dir / "orchagent.1700000000.4242.core.gz"


class TestCoredumpCompress:

    def test_core_file_is_owner_only_with_permissive_umask(self, compress_script):
        script, core_dir = compress_script
        run_compress(script, b"secret process memory", umask=0o022)

        path = core_file(core_dir)
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        with gzip.open(path) as f:
            assert f.read() == b"secret process memory"

    def test_existing_world_readable_core_is_replaced_not_reused(self, compress_script):
        script, core_dir = compress_script
        path = core_file(core_dir)
        path.write_bytes(b"stale")
        path.chmod(0o644)
        old_inode = path.stat().st_ino

        # A reader holding the old file open must not see the new core.
        with open(path, "rb") as early_reader:
            run_compress(script, b"new core")
            early_reader.seek(0)
            assert early_reader.read() == b"stale"

        st = path.stat()
        assert st.st_ino != old_inode
        assert stat.S_IMODE(st.st_mode) == 0o600
        with gzip.open(path) as f:
            assert f.read() == b"new core"

    def test_core_is_owner_only_while_being_written(self, compress_script):
        script, core_dir = compress_script
        path = core_file(core_dir)
        path.write_bytes(b"stale")
        path.chmod(0o644)
        old_inode = path.stat().st_ino

        # Hold the stale file open so its inode number cannot be reused for the new core.
        with open(path, "rb"):
            args = [str(script), "orchagent", "1700000000", "4242", str(os.getpid())]
            proc = subprocess.Popen(args, stdin=subprocess.PIPE, cwd=script.parent,
                                    preexec_fn=lambda: os.umask(0o022),
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                proc.stdin.write(b"partial core")
                proc.stdin.flush()
                # The script unlinks the stale file concurrently, so the path can
                # briefly be missing; stat once per iteration and retry.
                st = None
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    try:
                        st = path.stat()
                    except FileNotFoundError:
                        st = None
                    else:
                        if st.st_ino != old_inode:
                            break
                    time.sleep(0.01)
                assert st is not None and st.st_ino != old_inode
                assert stat.S_IMODE(st.st_mode) == 0o600
            finally:
                proc.stdin.close()
                proc.wait(timeout=10)

    def test_no_temp_files_left_behind(self, compress_script):
        script, core_dir = compress_script
        run_compress(script, b"core")

        assert sorted(p.name for p in core_dir.iterdir()) == [core_file(core_dir).name]

    def test_no_stray_file_in_working_directory(self, compress_script):
        script, core_dir = compress_script
        run_compress(script, b"core")

        assert not (script.parent / "0").exists()
