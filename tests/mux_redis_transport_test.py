"""Exercise local Redis transport selection and CLI policy errors."""

import ast
from importlib import import_module
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, call

from click.testing import CliRunner
import pytest

from utilities_common import redis_protection, redis_transport


@pytest.mark.parametrize("protected, override, expected", [
    (False, None, False),
    (True, None, True),
    (False, "unix", True),
    (True, "tcp", False),
])
def test_cli_transport_uses_runtime_policy_unless_explicitly_selected(
        tmp_path, monkeypatch, protected, override, expected):
    policy = tmp_path / "local.json"
    if protected:
        policy.write_text('[{"unix_socket": "/run/redis/redis.sock"}]')
    monkeypatch.setattr(redis_transport, "REDIS_ENDPOINT_POLICY", policy)
    if override is None:
        monkeypatch.delenv("SONIC_REDIS_TRANSPORT", raising=False)
    else:
        monkeypatch.setenv("SONIC_REDIS_TRANSPORT", override)
    assert redis_transport.cli_uses_unix_socket() is expected


@pytest.mark.parametrize('database', ['APPL_DB', 'STATE_DB'])
@pytest.mark.parametrize('namespace', ['', 'asic0', 'asic3'])
@pytest.mark.parametrize('protected', [False, True])
def test_local_connector_preserves_database_and_namespace(database, namespace, protected):
    tree = ast.parse((Path(__file__).resolve().parents[1] / 'show/muxcable.py').read_text())
    function = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'db_connect')
    requests = []
    result = object()

    def connect(*arguments):
        requests.append(arguments)
        return result

    scope = {'swsscommon': SimpleNamespace(DBConnector=connect),
             'redis_socket_is_protected': lambda db, ns: protected and (db, ns) == (database, namespace),
             'REDIS_TIMEOUT_MSECS': 0, 'EMPTY_NAMESPACE': ''}
    exec(compile(ast.Module(body=[function], type_ignores=[]), 'muxcaller', 'exec'), scope)
    assert scope['db_connect'](database, namespace) is result
    expected = (database, 0, False, namespace, True) if protected else (database, 0, True, namespace)
    assert requests == [expected]


def test_missing_runtime_policy_preserves_legacy_without_database_lookup(tmp_path, monkeypatch):
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', tmp_path / 'missing.json')
    assert not redis_transport.redis_socket_is_protected('APPL_DB', 'asic0')


@pytest.mark.parametrize('error', [PermissionError, OSError])
def test_runtime_policy_read_error_preserves_legacy(monkeypatch, error):
    policy = SimpleNamespace(read_text=Mock(side_effect=error))
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', policy)
    assert not redis_transport.redis_socket_is_protected('APPL_DB', 'asic0')


def test_runtime_policy_selects_only_the_matching_namespace_socket(tmp_path, monkeypatch):
    policy = tmp_path / 'local.json'
    policy.write_text('[{"unix_socket": "/run/redis/asic0.sock"}]')
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', policy)
    sockets = {'asic0': '/run/redis/asic0.sock', 'asic1': '/run/redis/asic1.sock'}
    config = SimpleNamespace(getDbSock=Mock(side_effect=lambda db, ns: sockets[ns]))
    load_config = Mock()
    monkeypatch.setitem(sys.modules, 'swsscommon.swsscommon', SimpleNamespace(SonicDBConfig=config))
    monkeypatch.setitem(sys.modules, 'utilities_common.general', SimpleNamespace(load_db_config=load_config))
    assert redis_transport.redis_socket_is_protected('APPL_DB', 'asic0')
    assert not redis_transport.redis_socket_is_protected('APPL_DB', 'asic1')
    assert load_config.call_count == 2


@pytest.mark.parametrize('payload', [b'bad json', b'[{}]', b'false', b'\xff'])
def test_invalid_runtime_policy_is_an_error(tmp_path, monkeypatch, payload):
    policy = tmp_path / 'local.json'
    policy.write_bytes(payload)
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', policy)
    with pytest.raises(redis_protection.InvalidRedisEndpointPolicy):
        redis_transport.redis_socket_is_protected('APPL_DB', 'asic0')


@pytest.mark.parametrize('payload', [b'bad json', b'[{}]', b'\xff'])
def test_show_muxcable_reports_invalid_policy_on_one_line(tmp_path, monkeypatch, payload):
    from show import main, muxcable

    policy = tmp_path / 'local.json'
    policy.write_bytes(payload)
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', policy)
    connect = Mock()
    monkeypatch.setattr(muxcable, 'Db', connect)

    result = CliRunner().invoke(main.cli, ['muxcable', 'status'])

    assert result.exit_code == 1
    assert result.output == f'Error: Invalid Redis endpoint policy in {policy}\n'
    connect.assert_not_called()


@pytest.fixture
def malformed_policy(tmp_path, monkeypatch):
    policy = tmp_path / 'local.json'
    policy.write_text('bad json')
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', policy)
    monkeypatch.delenv('SONIC_REDIS_TRANSPORT', raising=False)
    return f'Error: Invalid Redis endpoint policy in {policy}\n'


@pytest.mark.parametrize('module, entry_point, args', [
    ('clear.main', 'cli', ['pbh', 'statistics']),
    ('pfcwd.main', 'cli', ['show', 'stats']),
    ('consutil.main', 'consutil', ['show']),
    ('consutil.main', 'consutil', ['refresh-state', '1']),
    ('connect.main', 'connect', ['line', '1']),
    ('config.main', 'config', ['mirror_session', 'remove', 'session1']),
])
def test_redis_commands_report_invalid_policy_on_one_line(
        monkeypatch, malformed_policy, module, entry_point, args):
    command_module = import_module(module)
    command = getattr(command_module, entry_point)
    if module == 'config.main':
        monkeypatch.setattr(command_module.os, 'geteuid', lambda: 0)
        monkeypatch.setattr(command_module, 'Db', Mock())
        monkeypatch.setattr(command_module.multi_asic, 'get_all_namespaces', lambda: {'front_ns': []})
    elif args[0] == 'refresh-state':
        monkeypatch.setattr(command_module, 'require_root', Mock())

    result = CliRunner().invoke(command, args)

    assert result.exit_code == 1
    lines = result.output.splitlines(keepends=True)
    if module == 'config.main':
        # Mirror removal reports its normal lock acquisition and release on stdout.
        lines = [line for line in lines if not line.startswith(('Acquired lock on ', 'Released lock on '))]
    assert lines == [malformed_policy]


def test_console_session_reports_invalid_policy_and_reaps_child(monkeypatch, capsys, malformed_policy):
    from consutil import lib

    child = Mock()
    child.poll.return_value = None
    monkeypatch.setattr(lib.subprocess, 'Popen', Mock(return_value=child))
    refresh = Mock()
    monkeypatch.setattr(lib.subprocess, 'run', refresh)

    assert lib.run_console_session_cli('1', 'picocom /dev/ttyUSB1-PTS') == 1
    capture = capsys.readouterr()
    assert capture.out == ''
    assert capture.err == malformed_policy
    child.terminate.assert_called_once_with()
    child.wait.assert_called_once_with(timeout=5)
    refresh.assert_not_called()


@pytest.mark.parametrize('front_only', [False, True])
def test_discovery_uses_config_db_transport_per_namespace(tmp_path, monkeypatch, front_only):
    policy = tmp_path / 'local.json'
    policy.write_text('[]')
    monkeypatch.setattr(redis_transport, 'REDIS_ENDPOINT_POLICY', policy)
    monkeypatch.setattr(redis_transport, 'redis_socket_is_protected',
                        lambda db, ns: db == 'CONFIG_DB' and ns == 'asic0')
    connections = Mock(side_effect=[
        SimpleNamespace(get_entry=Mock(return_value={'sub_role': role}))
        for role in ('FrontEnd', 'BackEnd', 'Fabric')
    ])
    multi_asic = SimpleNamespace(is_multi_asic=lambda: True, get_num_asics=lambda: 3,
                                 ASIC_NAME_PREFIX='asic', FRONTEND_ASIC_SUB_ROLE='FrontEnd',
                                 BACKEND_ASIC_SUB_ROLE='BackEnd', FABRIC_ASIC_SUB_ROLE='Fabric',
                                 connect_config_db_for_ns=connections)
    monkeypatch.setitem(sys.modules, 'sonic_py_common', SimpleNamespace(multi_asic=multi_asic))
    if front_only:
        assert redis_transport.redis_front_end_namespaces() == ['asic0']
    else:
        assert redis_transport.redis_all_namespaces() == {
            'front_ns': ['asic0'], 'back_ns': ['asic1'], 'fabric_ns': ['asic2'],
        }
    assert connections.call_args_list == [
        call('asic0', use_tcp=False), call('asic1', use_tcp=True), call('asic2', use_tcp=True),
    ]


@pytest.mark.parametrize('protected', [False, True])
def test_watermark_display_uses_reader_transport(monkeypatch, protected, capsys):
    from .utils import load_source

    path = Path(__file__).resolve().parents[1] / 'scripts/watermarkcfg'
    watermarkcfg = load_source('watermarkcfg', str(path))
    policy = Mock(return_value=protected)
    connector = Mock()
    connector.return_value.get_entry.return_value = {'interval': '30'}
    monkeypatch.setattr(watermarkcfg, 'cli_uses_unix_socket', policy)
    monkeypatch.setattr(watermarkcfg, 'ConfigDBConnector', connector)

    watermarkcfg.Watermarkcfg().show_interval()

    policy.assert_called_once_with('CONFIG_DB')
    connector.assert_called_once_with(use_unix_socket_path=protected)
    connector.return_value.connect.assert_called_once_with()
    assert 'Telemetry interval: 30 second(s)' in capsys.readouterr().out
