import json
import os
import subprocess
import sys
from unittest import mock

import pytest
from swsscommon.swsscommon import ConfigDBConnector
from utilities_common.general import load_module_from_source

test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")
sys.path.insert(0, modules_path)

# Load the file under test
neighbor_advertiser_path = os.path.join(scripts_path, 'neighbor_advertiser')
neighbor_advertiser = load_module_from_source('neighbor_advertiser', neighbor_advertiser_path)


class TestNeighborAdvertiser(object):
    @pytest.fixture
    def ferret_request_mocks(self):
        with mock.patch.multiple(
                neighbor_advertiser,
                connect_config_db=mock.DEFAULT, connect_app_db=mock.DEFAULT,
                config_db=mock.DEFAULT, log=mock.DEFAULT,
                construct_neighbor_advertiser_slice=mock.DEFAULT, get_switch_name=mock.DEFAULT,
                save_as_json=mock.DEFAULT, is_dip_in_device_vlan=mock.DEFAULT,
                set_vxlan_tunnel=mock.DEFAULT, set_mirror_tunnel=mock.DEFAULT) as patched:
            patched['construct_neighbor_advertiser_slice'].return_value = {'switchInfo': {'name': 'fixture'}}
            patched['get_switch_name'].return_value = 'fixture'
            patched['is_dip_in_device_vlan'].return_value = False
            yield patched

    @pytest.mark.parametrize('ca_bundle', ['', 'approved-ca-fixture.pem'])
    def test_wrapped_ferret_request_verifies_tls(self, ca_bundle):
        endpoint = 'https://ferret.invalid:448/Ferret/NeighborAdvertiser/Slices/fixture'
        request_slice = {'switchInfo': {'name': 'fixture'}}
        response = mock.Mock()
        with mock.patch.dict(os.environ, {'REQUESTS_CA_BUNDLE': ca_bundle, 'CURL_CA_BUNDLE': ''}), \
                mock.patch.object(neighbor_advertiser.requests.sessions.Session, 'send',
                                  return_value=response) as send:
            assert neighbor_advertiser.wrapped_ferret_request(request_slice, endpoint) is response

        request = send.call_args[0][0]
        assert send.call_count == 1
        assert request.method == 'POST'
        assert request.url == endpoint
        assert json.loads(request.body) == request_slice
        assert send.call_args[1]['verify'] == (ca_bundle or True)
        assert send.call_args[1]['timeout'] == neighbor_advertiser.DEFAULT_REQUEST_TIMEOUT
        response.raise_for_status.assert_called_once_with()

    @pytest.mark.parametrize('failure', ['empty', 'http_error'])
    def test_wrapped_ferret_request_rejects_failed_response(self, failure):
        response = None if failure == 'empty' else mock.Mock()
        error = RuntimeError if response is None else neighbor_advertiser.requests.exceptions.HTTPError
        if response is not None:
            response.raise_for_status.side_effect = error('inert HTTP error')
        with mock.patch.object(neighbor_advertiser.requests, 'post', return_value=response), \
                pytest.raises(error):
            neighbor_advertiser.wrapped_ferret_request({}, 'https://ferret.invalid:448/')

    @pytest.mark.parametrize('error_type', [
        neighbor_advertiser.requests.exceptions.SSLError,
        neighbor_advertiser.requests.exceptions.ConnectTimeout,
    ])
    def test_main_request_failure_does_not_configure(self, ferret_request_mocks, error_type):
        vip = '192.0.2.10'
        error = error_type('inert transport failure')
        with mock.patch.object(sys, 'argv', ['neighbor_advertiser', '-s', vip, '-m', 'set']), \
                mock.patch.object(neighbor_advertiser.requests, 'post', side_effect=error) as post, \
                pytest.raises(SystemExit) as result:
            neighbor_advertiser.main()

        assert result.value.code == 1
        post.assert_called_once()
        ferret_request_mocks['set_vxlan_tunnel'].assert_not_called()
        ferret_request_mocks['set_mirror_tunnel'].assert_not_called()
        ferret_request_mocks['config_db'].set_entry.assert_not_called()
        ferret_request_mocks['is_dip_in_device_vlan'].assert_not_called()
        ferret_request_mocks['save_as_json'].assert_called_once_with(
            ferret_request_mocks['construct_neighbor_advertiser_slice'].return_value,
            neighbor_advertiser.NEIGHBOR_ADVERTISER_REQUEST_SLICE_PATH)
        ferret_request_mocks['log'].log_error.assert_any_call(
            'The request failed, vip: {}, error: {}'.format(vip, error))

    def test_main_certificate_failure_tries_next_vip(self, ferret_request_mocks):
        response = mock.Mock(content=json.dumps({'ipv4Addr': '192.0.2.20'}))
        with mock.patch.object(sys, 'argv',
                               ['neighbor_advertiser', '-s', '192.0.2.10,192.0.2.11', '-m', 'set']), \
                mock.patch.object(neighbor_advertiser.requests, 'post', side_effect=[
                    neighbor_advertiser.requests.exceptions.SSLError('inert certificate failure'), response,
                ]) as post, pytest.raises(SystemExit) as result:
            neighbor_advertiser.main()

        assert result.value.code == 0
        request_slice = ferret_request_mocks['construct_neighbor_advertiser_slice'].return_value
        prefix = neighbor_advertiser.FERRET_NEIGHBOR_ADVERTISER_API_PREFIX
        assert post.call_args_list == [
            mock.call('https://{}:448{}fixture'.format(vip, prefix),
                      json=request_slice, timeout=neighbor_advertiser.DEFAULT_REQUEST_TIMEOUT)
            for vip in ['192.0.2.10', '192.0.2.11']
        ]
        ferret_request_mocks['set_vxlan_tunnel'].assert_called_once_with('192.0.2.20')
        ferret_request_mocks['set_mirror_tunnel'].assert_called_once_with('192.0.2.20')
        ferret_request_mocks['save_as_json'].assert_any_call(
            {'ipv4Addr': '192.0.2.20'}, neighbor_advertiser.NEIGHBOR_ADVERTISER_RESPONSE_CONFIG_PATH)

    @pytest.fixture
    def set_up(self):
        neighbor_advertiser.connect_config_db()
        neighbor_advertiser.connect_app_db()

    def test_neighbor_advertiser_slice(self, set_up):
        neighbor_advertiser.get_link_local_addr = mock.MagicMock(return_value='fe80::1e34:daff:fe1e:2800')
        output = neighbor_advertiser.construct_neighbor_advertiser_slice()
        expected_output = dict(
            {
                'respondingSchemes': {'durationInSec': 300},
                'switchInfo': {'ipv6Addr': '', 'hwSku': 'Mellanox-SN3800-D112C8', 'ipv4Addr': '', 'name': 'sonic-switch'},
                'vlanInterfaces': [{
                        'ipv4AddrMappings': [
                            {'macAddr': '1d:34:db:16:a6:00', 'ipAddr': '192.168.0.1', 'ipPrefixLen': '32'}
                        ],
                        'ipv6AddrMappings': [
                            {'macAddr': '1d:34:db:16:a6:00', 'ipAddr': 'fc02:1000::1', 'ipPrefixLen': '128'},
                            {'macAddr': '1d:34:db:16:a6:00', 'ipAddr': 'fe80::1e34:daff:fe1e:2800', 'ipPrefixLen': '128'}
                        ],
                        'vxlanId': '1000',
                        'vlanId': '1000',
                        'vxlanPort': '13550'
                    },
                    {
                        'ipv4AddrMappings': [
                            {'macAddr': '1d:34:db:16:a6:00', 'ipAddr': '192.168.0.10', 'ipPrefixLen': '21'}
                        ],
                        'ipv6AddrMappings': [
                            {'macAddr': '1d:34:db:16:a6:00', 'ipAddr': 'fc02:1011::1', 'ipPrefixLen': '64'},
                            {'macAddr': '1d:34:db:16:a6:00', 'ipAddr': 'fe80::1e34:daff:fe1e:2800', 'ipPrefixLen': '128'}
                        ],
                        'vxlanId': '2000',
                        'vlanId': '2000',
                        'vxlanPort': '13550'
                    }]
            }
        )
        assert output == expected_output

    def test_set_vxlan(self, set_up):
        assert(neighbor_advertiser.check_existing_tunnel())
        neighbor_advertiser.add_vxlan_tunnel_map()
        tunnel_mapping = neighbor_advertiser.config_db.get_table('VXLAN_TUNNEL_MAP')
        expected_mapping = {("vtep1", "map_1"): {"vni": "1000", "vlan": "Vlan1000"}, ("vtep1", "map_2"): {"vni": "2000", "vlan": "Vlan2000"}}
        for key in expected_mapping.keys():
            assert(key in tunnel_mapping.keys())
            assert(expected_mapping[key] == tunnel_mapping[key])

    def test_add_vxlan_tunnel_sets_pipe_ttl_mode(self):
        config_db = mock.MagicMock()
        with mock.patch.object(neighbor_advertiser, 'get_loopback_addr', return_value='10.0.0.1'), \
                mock.patch.object(neighbor_advertiser, 'config_db', config_db):
            neighbor_advertiser.add_vxlan_tunnel('10.0.0.2')

        config_db.set_entry.assert_called_once_with(
            'VXLAN_TUNNEL',
            neighbor_advertiser.VXLAN_TUNNEL_NAME,
            {
                'src_ip': '10.0.0.1',
                'dst_ip': '10.0.0.2',
                'ttl_mode': 'pipe'
            }
        )
