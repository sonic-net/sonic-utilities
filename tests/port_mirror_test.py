"""Tests for the shared sampling configuration lock."""
import importlib.util
import tempfile
from unittest import mock

import pytest

from utilities_common import port_mirror
from utilities_common.flock import acquire_flock, release_flock


@pytest.mark.parametrize('test_mode', ['1', '2'])
def test_sampling_lock_test_mode_set_after_import(monkeypatch, test_mode):
    monkeypatch.setenv('UTILITIES_UNIT_TESTING', '0')
    spec = importlib.util.spec_from_file_location('isolated_port_mirror', port_mirror.__file__)
    isolated = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(isolated)
    assert isolated.get_sampling_config_lock() == '/etc/sonic/sampling.lock'
    assert isolated._temp_sampling_lockfile is None

    with tempfile.NamedTemporaryFile() as lock:
        with mock.patch.object(isolated.tempfile, 'NamedTemporaryFile', return_value=lock) as factory:
            monkeypatch.setenv('UTILITIES_UNIT_TESTING', test_mode)
            assert isolated.get_sampling_config_lock() == lock.name
            assert isolated.get_sampling_config_lock() == lock.name
            with isolated.sampling_config_lock():
                assert not acquire_flock(lock.fileno(), 0)
            assert acquire_flock(lock.fileno(), 0)
            release_flock(lock.fileno())
            factory.assert_called_once_with()


def test_sampling_lock_resolves_default_at_call_time(monkeypatch, tmp_path):
    lock_file = str(tmp_path / 'sampling.lock')
    monkeypatch.setattr(port_mirror, 'get_sampling_config_lock', lambda: lock_file)
    with port_mirror.sampling_config_lock():
        with pytest.raises(RuntimeError, match='Failed to acquire lock'):
            with port_mirror.sampling_config_lock():
                pytest.fail('A competing context acquired the shared lock')
    with port_mirror.sampling_config_lock():
        pass


def test_sampling_lock_explicit_path_overrides_default(tmp_path):
    lock_file = str(tmp_path / 'sampling.lock')
    with mock.patch.object(port_mirror, 'get_sampling_config_lock') as get_lock:
        with port_mirror.sampling_config_lock(lock_file):
            with open(lock_file) as lock:
                assert not acquire_flock(lock.fileno(), 0)
        get_lock.assert_not_called()
