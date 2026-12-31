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


def child_marker():
    """Return the marker that a config command that this thread starts now with popen_lock_args inherits."""
    return flock.popen_lock_args().get("env", os.environ).get(flock.CONFIG_LOCK_ENV)


class TestConfigLock:
    def _decorated(self, lock_file, exclusive, calls=None):
        @flock.config_lock(lock_file, exclusive=exclusive)
        def cmd(bypass_lock=False):
            if calls is not None:
                calls.append(child_marker())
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
            assert len(inner_calls) == 2
            assert all(call.startswith(f"{lock.name}:exclusive:{os.getpid()}") for call in inner_calls)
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

    def test_exclusive_marker_without_the_lock_descriptor_proves_nothing(self, capsys):
        with tempfile.NamedTemporaryFile() as lock:
            parent = os.getppid()
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, parent)
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                # Nobody holds the lock
                assert flock._held_mode(lock.name) is None
                holder = open(lock.name, "r+")
                try:
                    # Somebody holds it, and the record still names the live process that exported the marker. It
                    # may be a writer that took the lock after the exporter released it, so the child must wait
                    assert flock.acquire_flock(holder, 0, shared=False)
                    holder.write("config, pid {}\n".format(parent))
                    holder.flush()
                    assert flock._held_mode(lock.name) is None
                    self._busy(self._decorated(lock.name, True), capsys)
                finally:
                    holder.close()
            # A shared hold cannot be proven, the child takes its own shared lock
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_SHARED, parent)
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
                result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                                        **flock.popen_lock_args())
            assert result.returncode == 1
            assert "only holds it shared" in result.stderr
            assert time.time() - start < 4

    def test_exclusive_after_parent_released_shared_lock_is_allowed(self):
        with tempfile.NamedTemporaryFile() as lock:
            marker = "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_SHARED, os.getppid())
            with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                with flock.config_lock_context(True, lock.name, "child"):
                    pass

    @pytest.mark.parametrize("exclusive", [True, False])
    def test_only_an_exclusive_holder_hands_out_its_lock_descriptor(self, exclusive):
        with tempfile.NamedTemporaryFile() as lock:
            with flock.config_lock_context(exclusive, lock.name, "holder"):
                args = flock.popen_lock_args()
                marker = args["env"][flock.CONFIG_LOCK_ENV]
                if exclusive:
                    fds = args["pass_fds"]
                    assert set(args) == {"env", "pass_fds"} and len(fds) == 1
                    assert marker == "{}:{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, os.getpid(), fds[0])
                else:
                    assert set(args) == {"env"}
                    assert marker == "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_SHARED, os.getpid())
                # The hold is named only in the environment of the commands, not in that of this process
                assert flock.CONFIG_LOCK_ENV not in os.environ
            assert flock.popen_lock_args() == {}

    def test_inherited_descriptor_proves_the_hold_without_its_exporter(self):
        gone = 2 ** 22 + 12345
        with tempfile.NamedTemporaryFile() as lock:
            fd = os.open(lock.name, os.O_RDWR)
            other = os.open(lock.name, os.O_RDWR)
            elsewhere = os.open(os.devnull, os.O_RDWR)

            def seen_with(descriptor):
                marker = "{}:{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, gone, descriptor)
                with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}):
                    args = flock.popen_lock_args()
                    passed_on = flock.CONFIG_LOCK_ENV in (args.get("env") or os.environ)
                    return flock._held_mode(lock.name), args.get("pass_fds", ()), passed_on

            try:
                # Nobody holds the lock
                assert seen_with(fd) == (None, (), False)
                assert flock.acquire_flock(fd, 0)
                os.pwrite(fd, "config, pid {}\n".format(gone).encode(), 0)
                assert seen_with(fd) == (flock.CONFIG_LOCK_EXCLUSIVE, (fd,), True)
                # A descriptor of another file, or one that does not hold the lock, proves nothing and is not passed on
                assert seen_with(elsewhere) == (None, (), False)
                assert seen_with(other) == (None, (), False)
                # The exporter clears the record before it releases the lock
                os.ftruncate(fd, 0)
                assert seen_with(fd) == (None, (), False)
            finally:
                for descriptor in (fd, other, elsewhere):
                    os.close(descriptor)

    def test_command_of_a_killed_holder_does_not_wait_for_the_lock_that_it_inherited(self):
        gone = 2 ** 22 + 12345
        with tempfile.NamedTemporaryFile() as lock:
            fd = os.open(lock.name, os.O_RDWR)
            try:
                assert flock.acquire_flock(fd, 0)
                os.pwrite(fd, "config, pid {}\n".format(gone).encode(), 0)
                marker = "{}:{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, gone, fd)
                with mock.patch.dict(os.environ, {flock.CONFIG_LOCK_ENV: marker}), \
                        mock.patch.object(flock, "CONFIG_LOCK_TIMEOUT", 0):
                    assert self._decorated(lock.name, True)() == "ran"
            finally:
                os.close(fd)

    def test_lock_stays_held_until_the_last_command_exits_when_the_holder_is_killed(self):
        """A writer that already waits must not get the lock while a command that inherited it still runs."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            lock_file, ready, stop = (os.path.join(tmp, name) for name in ("lock", "ready", "stop"))
            prologue = ("import os, subprocess, sys, time; sys.path.insert(0, {!r}); "
                        "from utilities_common import flock; flock.CONFIG_LOCK_TIMEOUT = 5\n").format(root)
            # The last command runs until it is told to stop, and gives up by itself after a minute
            last = prologue + (
                "@flock.config_lock({0!r})\n"
                "def run():\n"
                "    open({1!r}, 'w').close()\n"
                "    end = time.time() + 60\n"
                "    while not os.path.exists({2!r}) and time.time() < end:\n"
                "        time.sleep(0.05)\n"
                "run()\n").format(lock_file, ready, stop)
            # A command that starts the last one and exits at once
            middle = prologue + (
                "@flock.config_lock({0!r})\n"
                "def run():\n"
                "    subprocess.Popen([sys.executable, '-c', {1!r}], **flock.popen_lock_args())\n"
                "run()\n").format(lock_file, last)
            holder_code = prologue + (
                "with flock.config_lock_context(True, {0!r}, 'holder'):\n"
                "    subprocess.Popen([sys.executable, '-c', {1!r}], **flock.popen_lock_args())\n"
                "    time.sleep(60)\n").format(lock_file, middle)

            holder = subprocess.Popen([sys.executable, "-c", holder_code])
            try:
                deadline = time.time() + 30
                while not os.path.exists(ready) and time.time() < deadline:
                    time.sleep(0.05)
                assert os.path.exists(ready), "the last command did not run"

                waited = []

                def wait_for_lock():
                    fd = os.open(lock_file, os.O_RDWR)
                    waited.append(flock.acquire_flock(fd, 20))
                    os.close(fd)

                writer = threading.Thread(target=wait_for_lock, daemon=True)
                writer.start()
                holder.kill()
                holder.wait()
                # The writer tries every 0.2 s
                time.sleep(1.5)
                assert writer.is_alive() and not waited, "the writer got the lock while the last command runs"
                open(stop, "w").close()
                writer.join(20)
                assert waited == [True]
            finally:
                open(stop, "w").close()
                holder.kill()

    def test_lock_stays_held_while_a_command_runs_that_outlives_the_holder(self):
        """Leaving the block must not unlock the copy of the lock that a running command inherited."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            lock_file, left, checked, stop = (os.path.join(tmp, name) for name in ("lock", "left", "checked", "stop"))
            # The command waits until the holder has left, runs a locked command to show that it still has the
            # hold, and then runs until it is told to stop
            command = (
                "import os, sys, time; sys.path.insert(0, {0!r}); from utilities_common import flock\n"
                "flock.CONFIG_LOCK_TIMEOUT = 0\n"
                "def wait_for(path):\n"
                "    end = time.time() + 60\n"
                "    while not os.path.exists(path) and time.time() < end:\n"
                "        time.sleep(0.05)\n"
                "wait_for({1!r})\n"
                "assert flock.config_lock({2!r})(lambda: 'ok')() == 'ok'\n"
                "open({3!r}, 'w').close()\n"
                "wait_for({4!r})\n").format(root, left, lock_file, checked, stop)

            with flock.config_lock_context(True, lock_file, "holder"):
                running = subprocess.Popen([sys.executable, "-c", command], **flock.popen_lock_args())
            try:
                open(left, "w").close()
                deadline = time.time() + 30
                while not os.path.exists(checked) and running.poll() is None and time.time() < deadline:
                    time.sleep(0.05)
                assert os.path.exists(checked), "the command lost the hold when the holder left"

                other = os.open(lock_file, os.O_RDWR)
                try:
                    assert not flock.acquire_flock(other, 0), "the holder unlocked the lock of the running command"
                    open(stop, "w").close()
                    assert running.wait(20) == 0
                    assert flock.acquire_flock(other, 5)
                finally:
                    os.close(other)
            finally:
                open(stop, "w").close()
                if running.poll() is None:
                    running.kill()
                    running.wait()

    @pytest.mark.parametrize("naming_mode", ["default", "alias"])
    def test_run_command_starts_commands_with_the_lock_of_the_calling_thread(self, naming_mode):
        from utilities_common import cli as clicommon
        process = mock.MagicMock(returncode=0)
        process.communicate.return_value = ("", "")
        process.stdout.readline.return_value = ""
        process.poll.return_value = 0

        def run():
            with mock.patch.object(clicommon.subprocess, "Popen", return_value=process) as popen, \
                    mock.patch.object(clicommon, "get_interface_naming_mode", return_value=naming_mode):
                clicommon.run_command(["config", "interface", "startup", "Ethernet0"])
            return {name: value for name, value in popen.call_args.kwargs.items() if name in ("pass_fds", "env")}

        def run_in_other_thread():
            results = []
            thread = threading.Thread(target=lambda: results.append(run()))
            thread.start()
            thread.join()
            return results[0]

        with tempfile.NamedTemporaryFile() as lock:
            assert run() == {}
            with flock.config_lock_context(True, lock.name, "holder"):
                expected = flock.popen_lock_args()
                assert len(expected["pass_fds"]) == 1
                assert run() == expected
                # A thread that does not take part in the hold gets neither the descriptor nor the marker
                assert run_in_other_thread() == {}
                assert flock.CONFIG_LOCK_ENV not in os.environ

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

    @pytest.mark.parametrize("bypass", [False, True])
    def test_only_the_threads_in_the_hold_share_it_with_their_commands(self, bypass):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        def in_thread(func):
            results = []
            thread = threading.Thread(target=lambda: results.append(func()))
            thread.start()
            thread.join()
            return results[0]

        with tempfile.NamedTemporaryFile() as lock:
            child = ("import sys; sys.path.insert(0, {!r}); from utilities_common import flock; "
                     "flock.CONFIG_LOCK_TIMEOUT = 0; "
                     "print(flock.config_lock({!r}, exclusive=True)(lambda: 'ok')())").format(root, lock.name)

            def start_command():
                result = subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=20,
                                        **flock.popen_lock_args())
                return result.returncode, result.stdout.strip()

            # A bypass holds nothing, so let somebody else hold the lock that the commands ask for
            other = open(lock.name, "r") if bypass else None
            try:
                if bypass:
                    assert flock.acquire_flock(other, 0)
                hold = flock.config_lock_bypass(lock.name) if bypass else flock.config_lock_context(True, lock.name)
                with hold:
                    snapshot = flock.held_snapshot()

                    def start_in_worker():
                        with flock.adopt_held(snapshot):
                            return start_command()

                    own, worker, unrelated = start_command(), in_thread(start_in_worker), in_thread(start_command)
            finally:
                if other:
                    other.close()

            assert own == worker == (0, "ok")
            assert unrelated[0] == flock.CONFIG_LOCK_BUSY_EXIT

    def test_bypass_in_another_thread_leaves_the_hold_of_the_writer_alone(self):
        with tempfile.NamedTemporaryFile() as lock:
            seen = []
            running, leave = threading.Event(), threading.Event()

            def bypassed_command():
                with flock.config_lock_bypass(lock.name):
                    seen.append(flock.popen_lock_args())
                    running.set()
                    leave.wait(20)

            with flock.config_lock_context(True, lock.name, "writer"):
                before = flock.popen_lock_args()
                thread = threading.Thread(target=bypassed_command)
                thread.start()
                assert running.wait(20)
                during = flock.popen_lock_args()
                leave.set()
                thread.join(20)
                after = flock.popen_lock_args()

                fd = before["pass_fds"][0]
                assert before == during == after
                assert before["env"][flock.CONFIG_LOCK_ENV] == "{}:{}:{}:{}".format(
                    lock.name, flock.CONFIG_LOCK_EXCLUSIVE, os.getpid(), fd)

            # The commands of the bypassed thread see the bypass and no descriptor
            assert [args["env"][flock.CONFIG_LOCK_ENV] for args in seen] == [
                "{}:{}:{}".format(lock.name, flock.CONFIG_LOCK_BYPASSED, os.getpid())]
            assert "pass_fds" not in seen[0]
            assert flock.CONFIG_LOCK_ENV not in os.environ
            assert flock.popen_lock_args() == {}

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
                return subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=20,
                                      **flock.popen_lock_args())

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
                return subprocess.run([sys.executable, "-c", child], capture_output=True, text=True, timeout=20,
                                      **flock.popen_lock_args())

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

    def test_bypass_inside_a_hold_keeps_the_hold(self):
        with tempfile.NamedTemporaryFile() as lock:
            marks = []
            inner = self._decorated(lock.name, True, marks)

            @flock.config_lock(lock.name, exclusive=True)
            def outer():
                inner(bypass_lock=True)
                return {name: hold.mode for name, hold in flock.held_snapshot().items()}

            assert outer() == {lock.name: flock.CONFIG_LOCK_EXCLUSIVE}
            assert len(marks) == 1
            assert marks[0].startswith("{}:{}:{}:".format(lock.name, flock.CONFIG_LOCK_EXCLUSIVE, os.getpid()))
