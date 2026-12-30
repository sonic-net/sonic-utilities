import os
import pytest
import subprocess
import sys
import tempfile
import threading
import time

from unittest import mock
from utilities_common import flock


f0_exit = threading.Event()
f1_exit = threading.Event()
f2_exit = threading.Event()


def dummy_f0():
    while not f0_exit.is_set():
        time.sleep(1)


def dummy_f1(bypass_lock=False):
    while not f1_exit.is_set():
        time.sleep(1)


def dummy_f2(bypass_lock=True):
    while not f2_exit.is_set():
        time.sleep(1)


class TestFLock:
    def setup_method(self):
        print("SETUP")
        f0_exit.clear()
        f1_exit.clear()
        f2_exit.clear()

    def test_flock_acquire_lock_non_blocking(self):
        """Test flock non-blocking acquire lock."""
        with tempfile.NamedTemporaryFile() as fd0:
            fd1 = open(fd0.name, "r")

            assert flock.acquire_flock(fd0.fileno(), 0)
            assert not flock.acquire_flock(fd1.fileno(), 0)

            flock.release_flock(fd0.fileno())

            assert flock.acquire_flock(fd1.fileno(), 0)
            flock.release_flock(fd1.fileno())

    def test_flock_acquire_lock_blocking(self):
        """Test flock blocking acquire."""
        with tempfile.NamedTemporaryFile() as fd0:
            fd1 = open(fd0.name, "r")
            res = []

            assert flock.acquire_flock(fd0.fileno(), 0)
            thrd = threading.Thread(target=lambda: res.append(flock.acquire_flock(fd1.fileno(), -1)))
            thrd.start()

            time.sleep(5)
            assert thrd.is_alive()

            flock.release_flock(fd0.fileno())
            thrd.join()
            assert len(res) == 1 and res[0]

            fd2 = open(fd0.name, "r")
            assert not flock.acquire_flock(fd2.fileno(), 0)

            flock.release_flock(fd1.fileno())
            assert flock.acquire_flock(fd2.fileno(), 0)
            flock.release_flock(fd2.fileno())

    def test_flock_acquire_lock_timeout(self):
        """Test flock timeout acquire."""
        with tempfile.NamedTemporaryFile() as fd0:
            def acquire_helper():
                nonlocal elapsed
                start = time.time()
                res.append(flock.acquire_flock(fd1.fileno(), 5))
                end = time.time()
                elapsed = end - start

            fd1 = open(fd0.name, "r")
            elapsed = 0
            res = []

            assert flock.acquire_flock(fd0.fileno(), 0)
            thrd = threading.Thread(target=acquire_helper)
            thrd.start()

            thrd.join()
            assert ((len(res) == 1) and (not res[0]))
            assert elapsed >= 5

            flock.release_flock(fd0.fileno())

    @pytest.mark.parametrize("step", [3600, -5])
    def test_flock_acquire_lock_timeout_ignores_wall_clock_steps(self, step):
        """A step of the wall clock after the wait has started does not change how long the wait lasts."""
        real_time = time.time
        calls = []

        def stepped_time():
            calls.append(None)
            return real_time() + (step if len(calls) > 1 else 0)

        with tempfile.NamedTemporaryFile() as holder, open(holder.name, "r") as waiter:
            assert flock.acquire_flock(holder.fileno(), 0)
            with mock.patch.object(flock, "time", mock.Mock(wraps=time, time=stepped_time)):
                start = time.monotonic()
                assert not flock.acquire_flock(waiter.fileno(), 1)
                elapsed = time.monotonic() - start

        assert 1 <= elapsed < 3

    @mock.patch("click.echo")
    def test_try_lock(self, mock_echo):
        """Test try_lock decorator."""
        with tempfile.NamedTemporaryFile() as fd0:
            def get_file_content(fd):
                fd.seek(0)
                return fd.read()

            f0_with_try_lock = flock.try_lock(fd0.name, timeout=0)(dummy_f0)
            f1_with_try_lock = flock.try_lock(fd0.name, timeout=0)(dummy_f1)

            thrd = threading.Thread(target=f0_with_try_lock)
            thrd.start()
            time.sleep(2)

            try:
                assert mock_echo.call_args_list == [mock.call(f"Acquired lock on {fd0.name}")]
                assert b"dummy_f0" in get_file_content(fd0)

                with pytest.raises(SystemExit):
                    f1_with_try_lock()
                assert mock_echo.call_args_list == [mock.call(f"Acquired lock on {fd0.name}"),
                                                    mock.call(f"Failed to acquire lock on {fd0.name}")]
            finally:
                f0_exit.set()
                thrd.join()

            assert b"dummy_f0" not in get_file_content(fd0)

            thrd = threading.Thread(target=f1_with_try_lock)
            thrd.start()
            time.sleep(2)

            try:
                assert mock_echo.call_args_list == [mock.call(f"Acquired lock on {fd0.name}"),
                                                    mock.call(f"Failed to acquire lock on {fd0.name}"),
                                                    mock.call(f"Released lock on {fd0.name}"),
                                                    mock.call(f"Acquired lock on {fd0.name}")]
                assert b"dummy_f1" in get_file_content(fd0)
            finally:
                f1_exit.set()
                thrd.join()

            assert b"dummy_f1" not in get_file_content(fd0)

    @mock.patch("click.echo")
    def test_try_lock_with_bypass(self, mock_echo):
        with tempfile.NamedTemporaryFile() as fd0:
            def get_file_content(fd):
                fd.seek(0)
                return fd.read()

            f1_with_try_lock = flock.try_lock(fd0.name, timeout=0)(dummy_f1)

            thrd = threading.Thread(target=f1_with_try_lock, args=(True,))
            thrd.start()
            time.sleep(2)

            try:
                assert mock_echo.call_args_list == [mock.call(f"Bypass lock on {fd0.name}")]
                assert b"dummy_f1" not in get_file_content(fd0)
            finally:
                f1_exit.set()
                thrd.join()

    @mock.patch("click.echo")
    def test_try_lock_with_bypass_default(self, mock_echo):
        with tempfile.NamedTemporaryFile() as fd0:
            def get_file_content(fd):
                fd.seek(0)
                return fd.read()

            f2_with_try_lock = flock.try_lock(fd0.name, timeout=0)(dummy_f2)

            thrd = threading.Thread(target=f2_with_try_lock)
            thrd.start()
            time.sleep(2)

            try:
                assert mock_echo.call_args_list == [mock.call(f"Bypass lock on {fd0.name}")]
                assert b"dummy_f2" not in get_file_content(fd0)
            finally:
                f2_exit.set()
                thrd.join()

    def teardown_method(self):
        print("TEARDOWN")
        f0_exit.clear()
        f1_exit.clear()
        f2_exit.clear()


class TestConfigLock:
    def _decorated(self, lock_file, exclusive, calls=None):
        @flock.config_lock(lock_file, exclusive=exclusive)
        def cmd(bypass_lock=False):
            if calls is not None:
                calls.append(os.environ.get(flock.CONFIG_LOCK_ENV))
            return "ran"
        return cmd

    def _busy(self, cmd, capsys):
        with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
            with pytest.raises(SystemExit) as exc:
                cmd()
        assert exc.value.code == os.EX_TEMPFAIL
        err = capsys.readouterr().err
        assert "config is busy" in err
        return err

    def test_modes(self, capsys):
        with tempfile.NamedTemporaryFile() as lock:
            holder = open(lock.name, "r")
            try:
                # Readers share the lock, writers are excluded by readers.
                assert flock.acquire_flock(holder, 0, shared=True)
                assert self._decorated(lock.name, False)() == "ran"
                self._busy(self._decorated(lock.name, True), capsys)
                flock.release_flock(holder)

                # A writer excludes readers and other writers.
                assert flock.acquire_flock(holder, 0)
                self._busy(self._decorated(lock.name, False), capsys)
                self._busy(self._decorated(lock.name, True), capsys)
                flock.release_flock(holder)

                assert self._decorated(lock.name, True)() == "ran"
            finally:
                holder.close()

    def test_waits_for_release(self):
        with tempfile.NamedTemporaryFile() as lock:
            holder = open(lock.name, "r")
            assert flock.acquire_flock(holder, 0)
            timer = threading.Timer(0.5, flock.release_flock, args=(holder,))
            timer.start()
            try:
                with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 10):
                    assert self._decorated(lock.name, True)() == "ran"
            finally:
                timer.join()
                holder.close()

    @pytest.mark.parametrize("exclusive", [True, False])
    def test_command_can_tell_that_it_waited_for_the_lock(self, exclusive):
        with tempfile.NamedTemporaryFile() as lock:
            seen = []

            @flock.config_lock(lock.name, exclusive=exclusive)
            def cmd():
                seen.append(flock.waited_for_lock(lock.name))

            cmd()
            holder = open(lock.name, "r")
            assert flock.acquire_flock(holder, 0)
            timer = threading.Timer(0.5, flock.release_flock, args=(holder,))
            timer.start()
            try:
                with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 10):
                    cmd()
            finally:
                timer.join()
                holder.close()
            cmd()

            assert seen == [False, True, False]
            assert not flock.waited_for_lock(lock.name)

    def test_nested_does_not_deadlock(self):
        with tempfile.NamedTemporaryFile() as lock:
            inner_calls = []
            inner_shared = self._decorated(lock.name, False, inner_calls)
            inner_excl = self._decorated(lock.name, True, inner_calls)

            @flock.config_lock(lock.name, exclusive=True)
            def outer():
                return inner_shared(), inner_excl()

            with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
                assert outer() == ("ran", "ran")
            assert inner_calls == [f"{lock.name}:exclusive:{os.getpid()}"] * 2
            assert flock.CONFIG_LOCK_ENV not in os.environ

    def test_other_thread_is_not_nested(self, capsys):
        with tempfile.NamedTemporaryFile() as lock:
            inside = threading.Event()
            leave = threading.Event()

            @flock.config_lock(lock.name, exclusive=True)
            def holder():
                inside.set()
                leave.wait(10)

            thread = threading.Thread(target=holder)
            thread.start()
            try:
                assert inside.wait(10)
                err = self._busy(self._decorated(lock.name, True), capsys)
                assert f"held by holder, pid {os.getpid()}" in err
            finally:
                leave.set()
                thread.join()
            # The record of the holder is gone once it is done
            with open(lock.name) as record:
                assert record.read() == ""

    def test_shared_if_downgrades_to_shared(self, capsys):
        with tempfile.NamedTemporaryFile() as lock:
            @flock.config_lock(lock.name, exclusive=True, shared_if="dry_run")
            def cmd(dry_run):
                return "ran"

            holder = open(lock.name, "r")
            try:
                assert flock.acquire_flock(holder, 0, shared=True)
                assert cmd(dry_run=True) == "ran"
                with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
                    with pytest.raises(SystemExit):
                        cmd(dry_run=False)
            finally:
                holder.close()

    def test_shared_if_callable_decides_from_arguments(self):
        with tempfile.NamedTemporaryFile() as lock:
            @flock.config_lock(lock.name, exclusive=True, shared_if=lambda args: args["dry_run"] and not args["multi"])
            def cmd(dry_run, multi):
                return "ran"

            holder = open(lock.name, "r")
            try:
                assert flock.acquire_flock(holder, 0, shared=True)
                assert cmd(dry_run=True, multi=False) == "ran"
                with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
                    with pytest.raises(SystemExit):
                        cmd(dry_run=True, multi=True)
            finally:
                holder.close()

    def test_inherited_marker_needs_the_exporter_to_hold_the_lock(self):
        with tempfile.NamedTemporaryFile() as lock:
            parent = os.getppid()
            exclusive = flock.CONFIG_LOCK_EXCLUSIVE
            marker = "{}:{}:{}".format(lock.name, exclusive, parent)
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                # Nobody holds the lock
                assert flock._held_mode(lock.name) is None
                holder = open(lock.name, "r+")
                try:
                    assert flock.acquire_flock(holder, 0, shared=False)
                    # An unrelated writer holds it, not the exporter
                    holder.write("other, pid 1\n")
                    holder.flush()
                    assert flock._held_mode(lock.name) is None
                    holder.seek(0)
                    holder.truncate()
                    holder.write("config, pid {}\n".format(parent))
                    holder.flush()
                    assert flock._held_mode(lock.name) == exclusive
                finally:
                    holder.close()
            # A shared hold cannot be proven, the child takes its own shared lock
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_SHARED, parent)
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                assert flock._held_mode(lock.name) is None
            # The exporting process is gone
            marker = "{}:{}:{}".format(lock.name, exclusive, 2 ** 22 + 12345)
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                assert flock._held_mode(lock.name) is None

    def test_exclusive_child_of_shared_holder_is_rejected(self):
        with tempfile.NamedTemporaryFile() as lock:
            code = ("import sys; sys.path.insert(0, {!r}); from utilities_common import flock; "
                    "flock.CONFIG_LOCK_TIMEOUT = 5; "
                    "flock.config_lock_context(True, {!r}, 'child').__enter__()").format(
                        os.path.dirname(os.path.dirname(os.path.abspath(flock.__file__))), lock.name)
            with flock.config_lock_context(False, lock.name, "parent"):
                start = time.time()
                result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
            assert result.returncode == 1
            assert "only holds it shared" in result.stderr
            assert time.time() - start < 4

    def test_exclusive_after_parent_released_shared_lock_is_allowed(self):
        with tempfile.NamedTemporaryFile() as lock:
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_SHARED, os.getppid())
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                with flock.config_lock_context(True, lock.name, "child"):
                    pass

    def test_child_takes_lock_over_when_exclusive_parent_dies(self):
        with tempfile.NamedTemporaryFile() as lock:
            parent = os.getppid()
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, parent)
            holder = open(lock.name, "r+")
            assert flock.acquire_flock(holder, 0, shared=False)
            holder.write("config, pid {}\n".format(parent))
            holder.flush()
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                with flock.config_lock_context(True, lock.name, "child"):
                    assert flock.held_snapshot() == {lock.name: flock.CONFIG_LOCK_EXCLUSIVE}
                    # The parent goes away: its lock is released
                    holder.close()
                    time.sleep(0.6)
                    # A nested call and a worker thread reuse the hold instead of waiting on the watcher's lock
                    with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
                        with flock.config_lock_context(True, lock.name, "nested"):
                            pass
                    other = open(lock.name, "r")
                    try:
                        assert not flock.acquire_flock(other, 0, shared=True)
                    finally:
                        other.close()
                assert flock.held_snapshot() == {}
                other = open(lock.name, "r")
                try:
                    assert flock.acquire_flock(other, 0, shared=False)
                finally:
                    other.close()

    def test_child_of_a_command_that_took_the_lock_over_does_not_wait_for_it(self):
        with tempfile.NamedTemporaryFile() as lock:
            parent = os.getppid()
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, parent)
            child = (
                "import sys; sys.path.insert(0, %r); from utilities_common import flock;"
                "flock.CONFIG_LOCK_TIMEOUT = 0;"
                "f = flock.config_lock(%r, exclusive=True)(lambda: 'ok'); print(f())"
                % (os.path.dirname(os.path.dirname(os.path.abspath(__file__))), lock.name)
            )
            holder = open(lock.name, "r+")
            assert flock.acquire_flock(holder, 0, shared=False)
            holder.write("config, pid {}\n".format(parent))
            holder.flush()
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                with flock.config_lock_context(True, lock.name, "child"):
                    # The parent goes away: the watcher takes the lock over and names this process as the holder
                    holder.close()
                    taken_over = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, os.getpid())
                    deadline = time.time() + 5
                    while os.environ.get(flock.CONFIG_LOCK_ENV) != taken_over and time.time() < deadline:
                        time.sleep(0.05)
                    assert os.environ[flock.CONFIG_LOCK_ENV] == taken_over
                    # A command started now must not wait for the lock that this process holds
                    result = subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=20)
                assert os.environ[flock.CONFIG_LOCK_ENV] == marker
            assert result.returncode == 0, result.stderr
            assert result.stdout.strip() == "ok"

    def test_worker_thread_shares_hold(self):
        with tempfile.NamedTemporaryFile() as lock:
            worker = self._decorated(lock.name, True)

            @flock.config_lock(lock.name, exclusive=True)
            def outer():
                held = flock.held_snapshot()
                results = []

                def run(snapshot):
                    with flock.adopt_held(snapshot):
                        results.append(worker())

                thread = threading.Thread(target=run, args=(held,))
                thread.start()
                thread.join()
                return results

            with mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
                assert outer() == ["ran"]

    def test_nested_exclusive_in_shared_fails(self, capsys):
        with tempfile.NamedTemporaryFile() as lock:
            inner = self._decorated(lock.name, True)

            @flock.config_lock(lock.name, exclusive=False)
            def outer():
                inner()

            with pytest.raises(SystemExit) as exc:
                outer()
            assert exc.value.code == 1
            assert "exclusive config lock" in capsys.readouterr().err

    def test_child_process_inherits_marker(self):
        with tempfile.NamedTemporaryFile() as lock:
            child = (
                "import sys; sys.path.insert(0, %r); import os; from utilities_common import flock;"
                "f = flock.config_lock(%r, exclusive=False)(lambda: 'ok'); print(f())"
                % (os.path.dirname(os.path.dirname(os.path.abspath(__file__))), lock.name)
            )

            @flock.config_lock(lock.name, exclusive=True)
            def outer():
                return subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=20)

            result = outer()
            assert result.returncode == 0, result.stderr
            assert result.stdout.strip() == "ok"

    def test_lock_file_is_root_only(self):
        with tempfile.NamedTemporaryFile() as lock:
            os.chmod(lock.name, 0o644)
            assert self._decorated(lock.name, False)() == "ran"
            assert (os.stat(lock.name).st_mode & 0o777) == 0o600

    def test_bypass_lock(self):
        with tempfile.NamedTemporaryFile() as lock:
            holder = open(lock.name, "r")
            try:
                assert flock.acquire_flock(holder, 0)
                assert self._decorated(lock.name, True)(bypass_lock=True) == "ran"
            finally:
                holder.close()

    def test_bypass_marks_the_command_for_the_commands_it_starts(self):
        with tempfile.NamedTemporaryFile() as lock:
            marks = []
            before = os.environ.get(flock.CONFIG_LOCK_ENV)

            assert self._decorated(lock.name, True, marks)(bypass_lock=True) == "ran"

            assert marks == ["{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_BYPASSED, os.getpid())]
            assert os.environ.get(flock.CONFIG_LOCK_ENV) == before
            assert flock.held_snapshot() == {}

    def test_child_of_a_bypassed_command_does_not_wait_for_the_lock(self):
        with tempfile.NamedTemporaryFile() as lock:
            child = (
                "import sys; sys.path.insert(0, %r); from utilities_common import flock;"
                "flock.CONFIG_LOCK_TIMEOUT = 0;"
                "f = flock.config_lock(%r, exclusive=True)(lambda: 'ok'); print(f())"
                % (os.path.dirname(os.path.dirname(os.path.abspath(__file__))), lock.name)
            )

            def run_child():
                return subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=20)

            @flock.config_lock(lock.name, exclusive=True)
            def command(bypass_lock=False):
                return run_child()

            holder = open(lock.name, "r")
            try:
                assert flock.acquire_flock(holder, 0)
                # Somebody else holds the lock, so the child cannot take it itself
                assert run_child().returncode == flock.CONFIG_LOCK_BUSY_EXIT

                result = command(bypass_lock=True)
                assert result.returncode == 0, result.stderr
                assert result.stdout.strip() == "ok"
            finally:
                holder.close()

    def test_bypass_marker_is_live_while_the_exporter_runs(self):
        with tempfile.NamedTemporaryFile() as lock:
            bypassed = flock.CONFIG_LOCK_BYPASSED
            live = "{}:{}:{}".format(lock.name, bypassed, os.getppid())
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: live}):
                assert flock._held_mode(lock.name) == bypassed
            # The exporting process is gone
            dead = "{}:{}:{}".format(lock.name, bypassed, 2 ** 22 + 12345)
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: dead}):
                assert flock._held_mode(lock.name) is None

    def test_inherited_bypass_lets_an_exclusive_command_run_unwatched(self):
        with tempfile.NamedTemporaryFile() as lock:
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_BYPASSED, os.getppid())
            holder = open(lock.name, "r")
            try:
                assert flock.acquire_flock(holder, 0, shared=True)
                with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}), \
                        mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0), \
                        mock.patch.object(flock, "_takeover_watch") as watch:
                    assert self._decorated(lock.name, True)() == "ran"
                # There is no lock to take over when the bypassing parent dies
                watch.assert_not_called()
            finally:
                holder.close()

    def test_bypass_inside_a_hold_keeps_the_hold(self):
        with tempfile.NamedTemporaryFile() as lock:
            marks = []
            inner = self._decorated(lock.name, True, marks)

            @flock.config_lock(lock.name, exclusive=True)
            def outer():
                inner(bypass_lock=True)
                return flock.held_snapshot()

            assert outer() == {lock.name: flock.CONFIG_LOCK_EXCLUSIVE}
            assert marks == ["{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, os.getpid())]
