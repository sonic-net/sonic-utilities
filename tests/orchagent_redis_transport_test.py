"""Check explicit local sockets and namespace initialization in task queries."""

import json
from unittest import mock

import pytest

from clear import orchagent as clear_orchagent
from show import orchagent as show_orchagent
from swsscommon.swsscommon import SonicDBConfig
from utilities_common import general, redis_protection


@pytest.fixture
def endpoint_policy(tmp_path, monkeypatch):
    path = tmp_path / 'local.json'
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', path)
    return path


@pytest.mark.parametrize('policy', [None, b'[]', b'false', b'[{}]', b'{"unix_socket":', b'\xff'])
def test_no_protected_endpoints_uses_legacy(endpoint_policy, policy):
    if policy is not None:
        endpoint_policy.write_bytes(policy)
    with mock.patch.object(general, 'load_db_config') as load:
        assert not redis_protection.redis_socket_is_protected('APPL_DB', 'asic0')
    load.assert_not_called()


@pytest.mark.parametrize('policy', [
    {'unix_socket': '/run/redis/asic0.sock'},
    [{'unix_socket': '/run/redis/asic0.sock'}],
])
def test_endpoint_policy_matches_configured_socket(endpoint_policy, policy):
    endpoint_policy.write_text(json.dumps(policy))
    with mock.patch.object(general, 'load_db_config') as load, \
         mock.patch.object(SonicDBConfig, 'getDbSock', side_effect=[
             '/run/redis/asic0.sock', '/run/redis/asic1.sock',
         ]) as get_socket:
        assert redis_protection.redis_socket_is_protected('APPL_DB', 'asic0')
        assert not redis_protection.redis_socket_is_protected('APPL_DB', 'asic1')
    assert load.call_count == 2
    assert get_socket.call_args_list == [mock.call('APPL_DB', 'asic0'), mock.call('APPL_DB', 'asic1')]


def native_mock(namespace, initialized):
    state = {'initialized': initialized}
    native = mock.MagicMock()
    native.Select.OBJECT = 0
    native.Select.TIMEOUT = 1
    native.Select.return_value.select.return_value = (native.Select.OBJECT, None)
    native.NotificationConsumer.return_value.pop.return_value = ('ok', '', [])
    native.FieldValuePairs.side_effect = lambda value: value
    native.SonicDBConfig.isGlobalInit.side_effect = lambda: state['initialized']
    native.SonicDBConfig.initializeGlobalConfig.side_effect = lambda: state.update(initialized=True)
    native.SonicDBConfig.getDbPort.side_effect = RuntimeError('transport must be explicit')

    def connect(*arguments):
        assert not namespace or state['initialized'], 'namespace used before initialization'
        return mock.Mock()

    native.DBConnector.side_effect = connect
    return native


@pytest.mark.parametrize('namespace', ['', 'asic0', 'asic3'])
@pytest.mark.parametrize('initialized', [False, True])
@pytest.mark.parametrize('protected', [False, True])
def test_clear_initializes_namespace_before_connection(namespace, initialized, protected):
    native = native_mock(namespace, initialized)
    with mock.patch.object(clear_orchagent, 'swsscommon', native), \
         mock.patch.object(clear_orchagent, 'redis_socket_is_protected', return_value=protected) as policy:
        clear_orchagent._send_clear(namespace)
        clear_orchagent._send_clear(namespace)

    assert policy.call_args_list == [mock.call('APPL_DB', namespace)] * 2
    expected = ('APPL_DB', clear_orchagent.REDIS_TIMEOUT_MSECS, not protected, namespace)
    expected += (True,) if protected else ()
    assert native.DBConnector.call_args_list == [mock.call(*expected)] * 2
    assert native.SonicDBConfig.initializeGlobalConfig.call_count == int(bool(namespace) and not initialized)
    native.SonicDBConfig.getDbPort.assert_not_called()
    assert native.NotificationProducer.return_value.send.call_args_list == [mock.call('clear', '', [])] * 2


@pytest.mark.parametrize('namespace', ['', 'asic0', 'asic3'])
@pytest.mark.parametrize('protected', [False, True])
def test_show_uses_the_selected_namespace_and_transport(namespace, protected):
    native = native_mock(namespace, True)
    with mock.patch.object(show_orchagent, 'swsscommon', native), \
         mock.patch.object(show_orchagent, 'redis_socket_is_protected', return_value=protected) as policy:
        assert show_orchagent._query_orchagent('show', namespace) == ('ok', '', [])

    policy.assert_called_once_with('APPL_DB', namespace)
    expected = ('APPL_DB', show_orchagent.REDIS_TIMEOUT_MSECS, not protected, namespace)
    native.DBConnector.assert_called_once_with(*(expected + (True,) if protected else expected))
    native.SonicDBConfig.getDbPort.assert_not_called()
    native.NotificationProducer.return_value.send.assert_called_once_with('show', '', [])


@pytest.mark.parametrize('module', [show_orchagent, clear_orchagent], ids=['show', 'clear'])
def test_socket_failure_propagates_without_tcp_fallback(module):
    native = native_mock('asic0', True)
    native.DBConnector.side_effect = RuntimeError('local socket unavailable')
    with mock.patch.object(module, 'swsscommon', native), \
         mock.patch.object(module, 'redis_socket_is_protected', return_value=True):
        with pytest.raises(RuntimeError, match='local socket unavailable'):
            if module is show_orchagent:
                module._query_orchagent('show', 'asic0')
            else:
                module._send_clear('asic0')

    native.DBConnector.assert_called_once_with('APPL_DB', module.REDIS_TIMEOUT_MSECS, False, 'asic0', True)
    native.SonicDBConfig.getDbPort.assert_not_called()
