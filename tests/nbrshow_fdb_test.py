import os
import sys
from unittest import mock

import pytest

from .mock_tables import dbconnector
from utilities_common import general
from utilities_common.general import load_module_from_source

test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")
fdbshow_input_path = os.path.join(test_path, "fdbshow_input")

nbrshow = load_module_from_source('nbrshow', os.path.join(scripts_path, 'nbrshow'))

arp_n_output = """\
Address                  HWtype  HWaddress           Flags Mask            Iface
192.168.3.10             ether   11:22:33:66:55:44   C                     Vlan3
192.168.2.10             ether   11:22:33:44:55:66   C                     Vlan2
192.168.4.10             ether   aa:bb:cc:dd:ee:ff   C                     Vlan4
10.0.0.1                 ether   52:54:00:87:8f:2c   C                     PortChannel0001
10.0.0.9                         (incomplete)                              Ethernet8
"""

arp_n_output_no_vlan = """\
Address                  HWtype  HWaddress           Flags Mask            Iface
10.0.0.1                 ether   52:54:00:87:8f:2c   C                     PortChannel0001
10.0.0.3                 ether   52:54:00:87:8f:2d   C                     Ethernet4
"""

ip_6_neigh_output = """\
fc00::72 dev PortChannel0001 lladdr 52:54:00:87:8f:2c router REACHABLE
fc00::76 dev Ethernet4 lladdr 52:54:00:33:90:d0 STALE
fc00::7a dev Ethernet8  FAILED
"""

show_arp_output = """\
Address       MacAddress         Iface            Vlan
------------  -----------------  ---------------  ------
10.0.0.1      52:54:00:87:8f:2c  PortChannel0001  -
192.168.2.10  11:22:33:44:55:66  Ethernet0        2
192.168.3.10  11:22:33:66:55:44  Ethernet4        3
192.168.4.10  aa:bb:cc:dd:ee:ff  -                4
""" + "Total number of entries 4 \n"

show_arp_count_output = "Total number of entries 4 \n"

show_ndp_count_output = "Total number of entries 2 \n"


class TestNbrshow(object):
    @pytest.fixture(autouse=True)
    def fdb_db(self):
        dbconnector.dedicated_dbs['ASIC_DB'] = os.path.join(fdbshow_input_path, 'asic_db')
        dbconnector.dedicated_dbs['COUNTERS_DB'] = os.path.join(fdbshow_input_path, 'counters_db')
        yield
        dbconnector.dedicated_dbs.pop('ASIC_DB')
        dbconnector.dedicated_dbs.pop('COUNTERS_DB')

    def run_nbrshow(self, args, kernel_output):
        with mock.patch.object(sys, 'argv', ['nbrshow'] + args), \
                mock.patch.object(nbrshow.NbrBase, 'fetch_nbr_data', return_value=kernel_output):
            nbrshow.main()

    def test_show_arp(self, capsys):
        self.run_nbrshow(['-4'], arp_n_output)
        assert capsys.readouterr().out == show_arp_output

    def test_show_arp_count(self, capsys):
        with mock.patch.object(nbrshow.NbrBase, 'fetch_fdb_data') as fetch_fdb_data:
            self.run_nbrshow(['-c', '-4'], arp_n_output)
        assert capsys.readouterr().out == show_arp_count_output
        fetch_fdb_data.assert_not_called()

    def test_show_arp_without_vlan_neighbors_skips_fdb(self, capsys):
        with mock.patch.object(nbrshow.port_util, 'get_bridge_port_map') as get_bridge_port_map:
            self.run_nbrshow(['-4'], arp_n_output_no_vlan)
        assert "Total number of entries 2" in capsys.readouterr().out
        get_bridge_port_map.assert_not_called()

    def test_show_ndp_count(self, capsys):
        with mock.patch.object(nbrshow.NbrBase, 'fetch_fdb_data') as fetch_fdb_data:
            self.run_nbrshow(['-c', '-6'], ip_6_neigh_output)
        assert capsys.readouterr().out == show_ndp_count_output
        fetch_fdb_data.assert_not_called()


class TestBulkHgetall(object):
    def swss_db(self, namespace):
        # As with the real SonicV2Connector, only the connector knows the
        # namespace; the DBConnector it hands out reports an empty one.
        client = mock.MagicMock(spec=['getNamespace'])
        client.getNamespace.return_value = ''
        db = mock.MagicMock()
        db.getNamespace.return_value = namespace
        db.get_redis_client.return_value = client
        return db

    @pytest.mark.parametrize("namespace,use_unix_socket,port,expected_kwargs", [
        ('', False, 6379, {'host': '127.0.0.1', 'port': 6379, 'db': 1, 'decode_responses': True}),
        ('', True, 0, {'unix_socket_path': '/var/run/redis/redis.sock', 'db': 1, 'decode_responses': True}),
        ('asic0', True, 6379, {'unix_socket_path': '/var/run/redis0/redis.sock', 'db': 1, 'decode_responses': True}),
    ])
    def test_swsscommon_connector_uses_redis_py_pipeline(self, namespace, use_unix_socket, port, expected_kwargs):
        config = mock.MagicMock()
        config.getDbId.return_value = 1
        config.getDbHostname.return_value = '127.0.0.1'
        config.getDbPort.return_value = port
        config.getDbSock.side_effect = lambda db_name, netns: {
            '': '/var/run/redis/redis.sock',
            'asic0': '/var/run/redis0/redis.sock',
        }[netns]
        keys = ['K{}'.format(i) for i in range(5)]

        with mock.patch.object(general.swsscommon, 'SonicDBConfig', config), \
                mock.patch('redis.Redis') as redis_cls:
            pipe = redis_cls.return_value.pipeline.return_value
            pipe.execute.side_effect = [[{'a': '0'}, {'a': '1'}], [{}, {'a': '3'}], [{'a': '4'}]]
            result = general.bulk_hgetall(
                self.swss_db(namespace), 'ASIC_DB', keys, use_unix_socket=use_unix_socket, batch_size=2,
            )

        redis_cls.assert_called_once_with(**expected_kwargs)
        redis_cls.return_value.pipeline.assert_called_with(transaction=False)
        assert pipe.hgetall.call_args_list == [mock.call(k) for k in keys]
        assert result == [{'a': '0'}, {'a': '1'}, {}, {'a': '3'}, {'a': '4'}]

    def test_no_keys(self):
        db = mock.MagicMock()
        assert general.bulk_hgetall(db, 'ASIC_DB', [], use_unix_socket=True) == []
        db.get_redis_client.assert_not_called()
