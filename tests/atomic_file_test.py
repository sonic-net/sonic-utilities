import contextlib
import json
import os
import sys
from unittest import mock

import pytest

from utilities_common.atomic_file import atomic_write_json


@contextlib.contextmanager
def redirect_fd(fd, path, flags):
    saved_fd = os.dup(fd)
    redirected_fd = os.open(str(path), flags)
    try:
        os.dup2(redirected_fd, fd)
        yield
    finally:
        os.dup2(saved_fd, fd)
        os.close(redirected_fd)
        os.close(saved_fd)


def test_atomic_write_json_writes_in_place_for_stdout_alias(tmp_path):
    target = tmp_path / "output.log"
    target.write_text("before\n")

    with redirect_fd(1, target, os.O_WRONLY | os.O_APPEND):
        atomic_write_json({"value": 1}, str(target))

    assert target.read_text() == "before\n" + json.dumps({"value": 1}, indent=4)


@pytest.mark.skipif(sys.platform != "linux", reason="/dev/stdout behavior is Linux-specific")
def test_atomic_write_json_writes_in_place_for_dev_stdout(tmp_path):
    target = tmp_path / "output.log"
    target.write_text("before\n")

    with redirect_fd(1, target, os.O_WRONLY | os.O_APPEND):
        atomic_write_json({"value": 1}, "/dev/stdout")

    assert target.read_text() == "before\n" + json.dumps({"value": 1}, indent=4)


def test_atomic_write_json_replaces_normal_path(tmp_path):
    target = tmp_path / "config.json"
    target.write_text('{"old": true}')

    with mock.patch("utilities_common.atomic_file.os.replace", wraps=os.replace) as replace:
        atomic_write_json({"value": 1}, str(target))

    replace.assert_called_once()
    assert json.loads(target.read_text()) == {"value": 1}


def test_atomic_write_json_does_not_reuse_read_only_stdin(tmp_path):
    target = tmp_path / "config.json"
    target.write_text('{"old": true}')

    with redirect_fd(0, target, os.O_RDONLY), \
            mock.patch("utilities_common.atomic_file.os.replace", wraps=os.replace) as replace:
        atomic_write_json({"value": 1}, str(target))

    replace.assert_called_once()
    assert json.loads(target.read_text()) == {"value": 1}
