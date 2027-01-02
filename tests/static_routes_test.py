import os
import traceback
import importlib
from unittest.mock import patch

from click.testing import CliRunner

import config.main as config
import show.main as show
from utilities_common.db import Db

ERROR_STR = '''
Error: argument is not in pattern prefix'''
ERROR_STR_INVALID_NEXTHOP_PATTERN = '''
Error: nexthop is not in pattern!
'''
ERROR_STR_MISS_PREFIX = '''
Error: argument is incomplete, prefix not found!
'''
ERROR_STR_MISS_NEXTHOP = '''
Error: argument is incomplete, nexthop not found!
'''
ERROR_STR_DEL_NONEXIST_KEY = '''
Error: Route {} doesn't exist
'''
ERROR_STR_DEL_NONEXIST_ENTRY = '''
Error: Not found {} in {}
'''
ERROR_STR_INVALID_IP = '''
Error: ip address is not valid.
'''
ERROR_STR_INVALID_PORTCHANNEL = '''
Error: portchannel does not exist.
'''
ERROR_STR_INVALID_VLAN = '''
Error: vlan interface does not exist.
'''
ERROR_STR_INVALID_NH_VRF = '''
Error: Nexthop VRF {} does not exist!
'''
ERROR_STR_INVALID_DEV = '''
Error: interface {} does not exist.
'''
ERROR_STR_NO_DEL_MULTI_NH = '''
Error: Only one nexthop can be deleted at a time
'''
ERROR_STR_DUPLICATE_NEXTHOP = "already exists for route"


class TestStaticRoutes(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "1"
        print("SETUP")

    def test_simple_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 1.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '1.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|1.2.3.4/32') == {'nexthop': '30.0.0.5',
                                                                            'blackhole': 'false',
                                                                            'distance': '0',
                                                                            'ifname': '',
                                                                            'nexthop-vrf': 'default'}

        # config route del prefix 1.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["del"], \
        ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert not '1.2.3.4/32' in db.cfgdb.get_table('STATIC_ROUTE')

    def test_invalid_portchannel_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 1.2.3.4/32 nexthop dev PortChannel0101
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "1.2.3.4/32", "nexthop", "dev", "PortChannel0101"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_INVALID_PORTCHANNEL in result.output

    def test_invalid_vlan_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 1.2.3.4/32 nexthop dev Vlan800
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "1.2.3.4/32", "nexthop", "dev", "Vlan800"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_INVALID_VLAN in result.output

    def test_static_route_invalid_prefix_ip(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 1.2.3/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "1.2.3/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_INVALID_IP in result.output

    def test_static_route_invalid_nexthop_ip(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 1.2.3.4/32 nexthop 30.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "1.2.3.4/32", "nexthop", "30.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_INVALID_IP in result.output

    def test_vrf_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix vrf Vrf-BLUE 2.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-BLUE"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf-BLUE", "2.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ('Vrf-BLUE', '2.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'Vrf-BLUE|2.2.3.4/32') == \
            {'nexthop': '30.0.0.6', 'blackhole': 'false',
             'distance': '0', 'ifname': '', 'nexthop-vrf': 'Vrf-BLUE'}

        # config route del prefix vrf Vrf-BLUE 2.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "vrf", "Vrf-BLUE", "2.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('Vrf-BLUE', '2.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_default_vrf_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix vrf default 2.2.3.4/32 nexthop vrf Vrf1 30.0.0.6
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf1"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "default", "2.2.3.4/32", "nexthop", "vrf", "Vrf1", "30.0.0.6"],
                               obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '2.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|2.2.3.4/32') == \
            {'nexthop': '30.0.0.6', 'blackhole': 'false',
             'distance': '0', 'ifname': '', 'nexthop-vrf': 'Vrf1'}

        # config route del prefix vrf default 2.2.3.4/32 nexthop vrf Vrf1 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "vrf", "default", "2.2.3.4/32", "nexthop", "vrf", "Vrf1", "30.0.0.6"],
                               obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '2.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_dest_vrf_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 3.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.6
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-RED"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "3.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        print(db.cfgdb.get_table('STATIC_ROUTE'))
        assert ('default', '3.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|3.2.3.4/32') == \
            {'nexthop': '30.0.0.6', 'nexthop-vrf': 'Vrf-RED',
             'blackhole': 'false', 'distance': '0', 'ifname': ''}

        # config route del prefix 3.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "3.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('3.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

        # config route add prefix vrf Vrf-BLUE 3.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.6
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-BLUE"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf-BLUE", "3.2.3.4/32",
                                "nexthop", "vrf", "Vrf-RED", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        print(db.cfgdb.get_table('STATIC_ROUTE'))
        assert ('Vrf-BLUE', '3.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'Vrf-BLUE|3.2.3.4/32') == {'nexthop': '30.0.0.6',
                                                                             'nexthop-vrf': 'Vrf-RED',
                                                                             'blackhole': 'false',
                                                                             'distance': '0',
                                                                             'ifname': ''}

        # config route del prefix vrf Vrf-BLUE 3.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "vrf", "Vrf-BLUE", "3.2.3.4/32",
                                "nexthop", "vrf", "Vrf-RED", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('3.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_dest_default_vrf_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix vrf Vrf1 3.2.3.4/32 nexthop vrf default 30.0.0.6
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf1"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf1", "3.2.3.4/32", "nexthop", "vrf", "default", "30.0.0.6"],
                               obj=obj)
        print(result.exit_code, result.output)
        print(db.cfgdb.get_table('STATIC_ROUTE'))
        assert ('Vrf1', '3.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'Vrf1|3.2.3.4/32') == \
            {'nexthop': '30.0.0.6', 'nexthop-vrf': 'default',
             'blackhole': 'false', 'distance': '0', 'ifname': ''}

        # config route del prefix vrf Vrf1 3.2.3.4/32 nexthop vrf default 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "vrf", "Vrf1", "3.2.3.4/32", "nexthop", "vrf", "default", "30.0.0.6"],
                               obj=obj)
        print(result.exit_code, result.output)
        assert not ('Vrf1', '3.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_nonexistent_dest_vrf_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 3.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "3.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        print(db.cfgdb.get_table('STATIC_ROUTE'))
        assert ('default', '3.2.3.4/32') not in db.cfgdb.get_table('STATIC_ROUTE')
        assert ERROR_STR_INVALID_NH_VRF.format("Vrf-RED") in result.output

    def test_multiple_nexthops_with_vrf_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        ''' Add '''
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-RED"], obj=obj)
        print(result.exit_code, result.output)
        # config route add prefix 6.2.3.4/32 nexthop vrf Vrf-RED "30.0.0.6,30.0.0.7"
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "6.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.6,30.0.0.7"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {'nexthop': '30.0.0.6,30.0.0.7', 'blackhole': 'false,false',
             'distance': '0,0', 'ifname': ',', 'nexthop-vrf': 'Vrf-RED,Vrf-RED'}

        ''' Del '''
        # config route del prefix 6.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.7
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "6.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.7"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {'nexthop': '30.0.0.6', 'blackhole': 'false', 'distance': '0', 'ifname': '', 'nexthop-vrf': 'Vrf-RED'}

        # config route del prefix 6.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "6.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_multiple_nexthops_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        ''' Add '''
        # config route add prefix 6.2.3.4/32 nexthop "30.0.0.6,30.0.0.7"
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "6.2.3.4/32", "nexthop", "30.0.0.6,30.0.0.7"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {'nexthop': '30.0.0.6,30.0.0.7', 'blackhole': 'false,false',
             'distance': '0,0', 'ifname': ',', 'nexthop-vrf': 'default,default'}

        # config route add prefix 6.2.3.4/32 nexthop 30.0.0.8
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "6.2.3.4/32", "nexthop", "30.0.0.8"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {'nexthop': '30.0.0.6,30.0.0.7,30.0.0.8', 'blackhole': 'false,false,false',
             'distance': '0,0,0', 'ifname': ',,', 'nexthop-vrf': 'default,default,default'}

        # config route add prefix 6.2.3.4/32 nexthop dev Ethernet0
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "6.2.3.4/32", "nexthop", "dev", "Ethernet0"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {'nexthop': '30.0.0.6,30.0.0.7,30.0.0.8,', 'blackhole': 'false,false,false,false',
             'distance': '0,0,0,0', 'ifname': ',,,Ethernet0', 'nexthop-vrf': 'default,default,default,default'}

        ''' Del '''
        # config route del prefix 6.2.3.4/32 nexthop dev Ethernet0
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "6.2.3.4/32", "nexthop", "dev", "Ethernet0"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {"nexthop": '30.0.0.6,30.0.0.7,30.0.0.8', 'blackhole': 'false,false,false',
             'distance': '0,0,0', 'ifname': ',,', 'nexthop-vrf': 'default,default,default'}

        # config route del prefix 6.2.3.4/32 nexthop 30.0.0.8
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "6.2.3.4/32", "nexthop", "30.0.0.8"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {"nexthop": '30.0.0.6,30.0.0.7', 'blackhole': 'false,false',
             'distance': '0,0', 'ifname': ',', 'nexthop-vrf': 'default,default'}

        # config route del prefix 6.2.3.4/32 nexthop 30.0.0.7
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "6.2.3.4/32", "nexthop", "30.0.0.7"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|6.2.3.4/32') == \
            {'nexthop': '30.0.0.6', 'blackhole': 'false',
             'distance': '0', 'ifname': '', 'nexthop-vrf': 'default'}

        # config route del prefix 6.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "6.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('6.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_static_route_miss_prefix(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["add"], ["nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_MISS_PREFIX in result.output

    def test_static_route_miss_nexthop(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 7.2.3.4/32
        result = runner.invoke(config.config.commands["route"].commands["add"], ["prefix", "7.2.3.4/32"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_MISS_NEXTHOP in result.output

    def test_static_route_ECMP_nexthop(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        ''' Add '''
        # config route add prefix 10.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "10.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '10.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|10.2.3.4/32') == \
            {'nexthop': '30.0.0.5', 'blackhole': 'false',
             'distance': '0', 'ifname': '', 'nexthop-vrf': 'default'}

        # config route add prefix 10.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "10.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '10.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|10.2.3.4/32') == \
            {'nexthop': '30.0.0.5,30.0.0.6', 'blackhole': 'false,false',
             'distance': '0,0', 'ifname': ',', 'nexthop-vrf': 'default,default'}

        ''' Del '''
        # config route del prefix 10.2.3.4/32 nexthop 30.0.0.5,30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "10.2.3.4/32", "nexthop", "30.0.0.5,30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '10.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert ERROR_STR_NO_DEL_MULTI_NH in result.output

        # config route del prefix 10.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "10.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '10.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|10.2.3.4/32') == {'nexthop': '30.0.0.6',
                                                                             'blackhole': 'false',
                                                                             'distance': '0',
                                                                             'ifname': '',
                                                                             'nexthop-vrf': 'default'}

        # config route del prefix 1.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "10.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('10.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_static_route_ECMP_nexthop_with_vrf(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        ''' Add '''
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-RED"], obj=obj)
        print(result.exit_code, result.output)
        # config route add prefix 11.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "11.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '11.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|11.2.3.4/32') == {'nexthop': '30.0.0.5',
                                                                             'nexthop-vrf': 'Vrf-RED',
                                                                             'blackhole': 'false',
                                                                             'distance': '0',
                                                                             'ifname': ''}

        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-BLUE"], obj=obj)
        print(result.exit_code, result.output)
        # config route add prefix 11.2.3.4/32 nexthop vrf Vrf-BLUE 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "11.2.3.4/32", "nexthop", "vrf", "Vrf-BLUE", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '11.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|11.2.3.4/32') == {"nexthop": "30.0.0.5,30.0.0.6", "nexthop-vrf": "Vrf-RED,Vrf-BLUE", 'blackhole': 'false,false', 'distance': '0,0', 'ifname': ','}

        ''' Del '''
        # config route del prefix 11.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["del"], \
        ["prefix", "11.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '11.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|11.2.3.4/32') == {"nexthop": "30.0.0.6", "nexthop-vrf": "Vrf-BLUE", 'blackhole': 'false', 'distance': '0', 'ifname': ''}

        # config route del prefix 11.2.3.4/32 nexthop vrf Vrf-BLUE 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"], \
        ["prefix", "11.2.3.4/32", "nexthop", "vrf", "Vrf-BLUE", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '11.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_static_route_ECMP_mixed_nextfop(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        ''' Add '''
        # config route add prefix 12.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "12.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '12.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|12.2.3.4/32') == {'nexthop': '30.0.0.6',
                                                                             'blackhole': 'false',
                                                                             'distance': '0',
                                                                             'ifname': '',
                                                                             'nexthop-vrf': 'default'}

        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-RED"], obj=obj)
        print(result.exit_code, result.output)
        # config route add prefix 12.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.7
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "12.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.7"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '12.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|12.2.3.4/32') == {'nexthop': '30.0.0.6,30.0.0.7',
                                                                             'nexthop-vrf': 'default,Vrf-RED',
                                                                             'blackhole': 'false,false',
                                                                             'distance': '0,0',
                                                                             'ifname': ','}

        ''' Del '''
        # config route del prefix 12.2.3.4/32 nexthop vrf Vrf-Red 30.0.0.7
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "12.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.7"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '12.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|12.2.3.4/32') == {'nexthop': '30.0.0.6',
                                                                             'nexthop-vrf': 'default',
                                                                             'ifname': '',
                                                                             'blackhole': 'false',
                                                                             'distance': '0'}

        # config route del prefix 12.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"], \
        ["prefix", "12.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '12.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_del_nonexist_key_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route del prefix 10.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "17.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_DEL_NONEXIST_KEY.format("default|17.2.3.4/32") in result.output

    def test_del_nonexist_entry_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 13.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "13.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '13.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|13.2.3.4/32') == \
            {'nexthop': '30.0.0.5', 'blackhole': 'false', 'distance': '0', 'ifname': '', 'nexthop-vrf': 'default'}

        # config route del prefix 13.2.3.4/32 nexthop 30.0.0.6 <- nh ip that doesnt exist
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "13.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_DEL_NONEXIST_ENTRY.format(('30.0.0.6', 'default', ''), "default|13.2.3.4/32") in result.output

        # config route del prefix 13.2.3.4/32 nexthop 30.0.0.5 vrf Vrf-RED <- nh vrf that doesnt exist
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-RED"], obj=obj)
        print(result.exit_code, result.output)
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "13.2.3.4/32", "nexthop", "vrf", "Vrf-RED", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_DEL_NONEXIST_ENTRY.format(('30.0.0.5', 'Vrf-RED', ''), "default|13.2.3.4/32") in result.output

        # config route del prefix 13.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "13.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '13.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_del_entire_ECMP_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 14.2.3.4/32 nexthop 30.0.0.5
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "14.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '14.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|14.2.3.4/32') == {'nexthop': '30.0.0.5',
                                                                             'blackhole': 'false',
                                                                             'distance': '0',
                                                                             'ifname': '',
                                                                             'nexthop-vrf': 'default'}

        # config route add prefix 14.2.3.4/32 nexthop 30.0.0.6
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "14.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '14.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|14.2.3.4/32') == {'nexthop': '30.0.0.5,30.0.0.6',
                                                                             'nexthop-vrf': 'default,default',
                                                                             'ifname': ',',
                                                                             'blackhole': 'false,false',
                                                                             'distance': '0,0'}

        # config route del prefix 14.2.3.4/32
        result = runner.invoke(config.config.commands["route"].commands["del"], ["prefix", "14.2.3.4/32"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '14.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_static_route_nexthop_subinterface(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 2.2.3.5/32 nexthop dev Ethernet0.10
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "2.2.3.5/32", "nexthop", "dev", "Ethernet0.10"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|2.2.3.5/32') == {'nexthop': '',
                                                                            'blackhole': 'false',
                                                                            'distance': '0',
                                                                            'ifname': 'Ethernet0.10',
                                                                            'nexthop-vrf': 'default'}

        # config route del prefix 2.2.3.5/32 nexthop dev Ethernet0.10
        result = runner.invoke(config.config.commands["route"].commands["del"], \
        ["prefix", "2.2.3.5/32", "nexthop", "dev", "Ethernet0.10"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')

        # config route add prefix 2.2.3.5/32 nexthop dev Eth36.10
        result = runner.invoke(config.config.commands["route"].commands["add"],
        ["prefix", "2.2.3.5/32", "nexthop", "dev", "Eth36.10"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|2.2.3.5/32') == {'nexthop': '',
                                                                            'blackhole': 'false',
                                                                            'distance': '0',
                                                                            'ifname': 'Eth36.10',
                                                                            'nexthop-vrf': 'default'}

        # config route del prefix 2.2.3.5/32 nexthop dev Eth36.10
        result = runner.invoke(config.config.commands["route"].commands["del"], \
        ["prefix", "2.2.3.5/32", "nexthop", "dev", "Eth36.10"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('default', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')

    def test_static_route_both_nexthop_ip_and_dev(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}
        # config route add prefix 1.2.3.4/32 nexthop 30.0.0.5 dev Ethernet0
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.5", "dev", "Ethernet0"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '1.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|1.2.3.4/32') ==\
            {'nexthop': '30.0.0.5', 'blackhole': 'false',
             'distance': '0', 'ifname': 'Ethernet0', 'nexthop-vrf': 'default'}

        # config route del prefix 1.2.3.4/32 nexthop 30.0.0.5 dev Ethernet0
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.5", "dev", "Ethernet0"], obj=obj)
        print(result.exit_code, result.output)
        assert '1.2.3.4/32' not in db.cfgdb.get_table('STATIC_ROUTE')

        # config route add prefix 1.2.3.4/32 nexthop 30.0.0.5 dev Ethernet1000
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.5", "dev", "Ethernet1000"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '1.2.3.4/32') not in db.cfgdb.get_table('STATIC_ROUTE')
        assert ERROR_STR_INVALID_DEV.format("Ethernet1000") in result.output

    def test_out_of_pattern_static_route(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix vrf Vrf1 2.2.3.5/32 nexthop vrf Vrf2 10.0.0.1 dev Ethernet0.10 xxx
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf1", "2.2.3.5/32", "nexthop", "vrf",
                                "Vrf2", "10.0.0.1", "dev", "Ethernet0.10", "xxx"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('Vrf1', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert ERROR_STR in result.output

        # config route add prefix vrf Vrf1 2.2.3.5/32 nexthop 10.0.0.1 dev
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf1", "2.2.3.5/32", "nexthop", "10.0.0.1", "dev"], obj=obj)
        print(result.exit_code, result.output)
        assert not ('Vrf1', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert ERROR_STR_INVALID_NEXTHOP_PATTERN in result.output

    def test_static_route_blackhole(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # config route add prefix 2.2.3.5/32 nexthop dev Ethernet0,null
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "2.2.3.5/32", "nexthop", "dev", "Ethernet0,null"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '2.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert db.cfgdb.get_entry('STATIC_ROUTE', 'default|2.2.3.5/32') == \
            {'nexthop': ',', 'blackhole': 'false,true', 'distance': '0,0',
             'ifname': 'Ethernet0,null', 'nexthop-vrf': 'default,default'}

    # The YANG model for nexthop-vrf does not allow for empty elements, but 'config route add' used to add them anyway.
    # This test makes sure that 'config route del' correctly handles routes with empty nexthop-vrfs.
    def test_handle_missing_vrf_name(self):
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # add nexthops with a mix of valid and invalid nexthop-vrf values
        db.cfgdb.set_entry('STATIC_ROUTE', 'default|1.2.3.4/32', {'nexthop': '30.0.0.5',
                                                                  'blackhole': 'false',
                                                                  'distance': '0',
                                                                  'ifname': '',
                                                                  'nexthop-vrf': ''})
        db.cfgdb.set_entry('STATIC_ROUTE', 'default|1.2.3.4/32', {'nexthop': '30.0.0.6',
                                                                  'blackhole': 'false',
                                                                  'distance': '0',
                                                                  'ifname': '',
                                                                  'nexthop-vrf': 'default'})
        db.cfgdb.set_entry('STATIC_ROUTE', 'default|1.2.3.5/32', {'nexthop': '30.0.0.5',
                                                                  'blackhole': 'false',
                                                                  'distance': '0',
                                                                  'ifname': '',
                                                                  'nexthop-vrf': 'default'})
        db.cfgdb.set_entry('STATIC_ROUTE', 'default|1.2.3.5/32', {'nexthop': '30.0.0.6',
                                                                  'blackhole': 'false',
                                                                  'distance': '0',
                                                                  'ifname': '',
                                                                  'nexthop-vrf': ''})

        # delete nexthop with missing nexthop-vrf
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=obj)
        print(result.exit_code, result.output)
        assert ('default', '1.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        assert ('default', '1.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')

        # delete nexthop with valid nexthop-vrf
        result = runner.invoke(config.config.commands["route"].commands["del"],
                               ["prefix", "1.2.3.4/32", "nexthop", "30.0.0.6"], obj=obj)
        print(result.exit_code, result.output)
        assert '1.2.3.4/32' not in db.cfgdb.get_table('STATIC_ROUTE')
        assert ('default', '1.2.3.5/32') in db.cfgdb.get_table('STATIC_ROUTE')

        # delete all nexthops at once (both with and without nexthop-vrf)
        result = runner.invoke(config.config.commands["route"].commands["del"], obj=obj)
        print(result.exit_code, result.output)
        assert '1.2.3.5/32' not in db.cfgdb.get_table('STATIC_ROUTE')

    def test_route_callback_with_default_namespace(self):
        db = Db()
        runner = CliRunner()
        result = runner.invoke(config.config.commands["route"],
                               ["add", "prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=db)
        assert result.exit_code == 0
        assert ('default', '1.2.3.4/32') in db.cfgdb.get_table('STATIC_ROUTE')
        result = runner.invoke(config.config.commands["route"],
                               ["del", "prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=db)
        assert result.exit_code == 0

    @patch('config.main.ConfigDBConnector')
    def test_route_callback_without_cfgdb_clients(self, mock_config_db_connector):
        db = Db()
        cfgdb = db.cfgdb
        db.cfgdb_clients = {}
        mock_config_db_connector.return_value = cfgdb
        runner = CliRunner()
        result = runner.invoke(config.config.commands["route"],
                               ["add", "prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=db)
        assert result.exit_code == 0
        mock_config_db_connector.assert_called_once_with(use_unix_socket_path=True, namespace='', authenticate=True)
        assert ('default', '1.2.3.4/32') in cfgdb.get_table('STATIC_ROUTE')

    def test_add_duplicate_nexthop_static_route(self):
        """Adding the same nexthop twice for the same prefix must be rejected (default and named VRF)."""
        db = Db()
        runner = CliRunner()
        obj = {'config_db': db.cfgdb}

        # --- default VRF ---
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "20.0.0.0/24", "nexthop", "10.10.10.2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('default', '20.0.0.0/24') in db.cfgdb.get_table('STATIC_ROUTE')

        # Add with identical nexthop - must be rejected
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "20.0.0.0/24", "nexthop", "10.10.10.2"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_DUPLICATE_NEXTHOP in result.output

        # DB must still contain exactly one nexthop entry
        entry = db.cfgdb.get_entry('STATIC_ROUTE', 'default|20.0.0.0/24')
        assert entry['nexthop'] == '10.10.10.2'
        assert entry['blackhole'] == 'false'
        assert entry['nexthop-vrf'] == 'default'

        # --- VRF ---
        result = runner.invoke(config.config.commands["vrf"].commands["add"], ["Vrf-RED"], obj=obj)
        print(result.exit_code, result.output)

        # First add
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf-RED", "30.30.30.0/24", "nexthop", "10.10.10.2"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('Vrf-RED', '30.30.30.0/24') in db.cfgdb.get_table('STATIC_ROUTE')

        # Second add with the same nexthop - must be rejected
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "vrf", "Vrf-RED", "30.30.30.0/24", "nexthop", "10.10.10.2"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_DUPLICATE_NEXTHOP in result.output

        # DB must still contain exactly one nexthop entry in the VRF
        entry = db.cfgdb.get_entry('STATIC_ROUTE', 'Vrf-RED|30.30.30.0/24')
        assert entry['nexthop'] == '10.10.10.2'
        assert ',' not in entry['nexthop']
        assert ',' not in entry['blackhole']

        # --- IPv6 ---
        # First add — should succeed
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "2001:db8::/32", "nexthop", "fc00::1"], obj=obj)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('default', '2001:db8::/32') in db.cfgdb.get_table('STATIC_ROUTE')

        # Second add with identical IPv6 nexthop - must be rejected
        result = runner.invoke(config.config.commands["route"].commands["add"],
                               ["prefix", "2001:db8::/32", "nexthop", "fc00::1"], obj=obj)
        print(result.exit_code, result.output)
        assert ERROR_STR_DUPLICATE_NEXTHOP in result.output

        # DB must still contain exactly one nexthop entry
        entry = db.cfgdb.get_entry('STATIC_ROUTE', 'default|2001:db8::/32')
        assert entry['nexthop'] == 'fc00::1'
        assert ',' not in entry['nexthop']
        assert ',' not in entry['blackhole']

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class TestStaticRoutesMultiAsic(object):
    @classmethod
    def setup_class(cls):
        os.environ['UTILITIES_UNIT_TESTING'] = "2"
        os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
        print("SETUP")
        from .mock_tables import mock_multi_asic
        importlib.reload(mock_multi_asic)
        from .mock_tables import dbconnector
        dbconnector.load_namespace_config()

        import utilities_common.multi_asic
        importlib.reload(utilities_common.multi_asic)
        # Reload config.main to pick up the reloaded multi_asic module
        importlib.reload(config)

    def test_static_route_with_namespace(self):
        import config.main as config
        runner = CliRunner()
        db = Db()
        cfgdb0 = db.cfgdb_clients['asic0']

        result = runner.invoke(config.config.commands["route"],
                               ["-n", "asic0", "add", "prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=db)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('default', '1.2.3.4/32') in cfgdb0.get_table('STATIC_ROUTE')

        result = runner.invoke(config.config.commands["route"],
                               ["-n", "asic0", "del", "prefix", "1.2.3.4/32", "nexthop", "30.0.0.5"], obj=db)
        print(result.exit_code, result.output)
        assert result.exit_code == 0
        assert ('default', '1.2.3.4/32') not in cfgdb0.get_table('STATIC_ROUTE')

    def test_namespace_isolation(self):
        import config.main as config
        runner = CliRunner()
        db = Db()
        cfgdb0 = db.cfgdb_clients['asic0']
        cfgdb1 = db.cfgdb_clients['asic1']

        result = runner.invoke(config.config.commands["route"],
                               ["-n", "asic0", "add", "prefix", "10.1.1.0/24", "nexthop", "192.168.1.1"], obj=db)
        assert result.exit_code == 0

        result = runner.invoke(config.config.commands["route"],
                               ["-n", "asic1", "add", "prefix", "10.2.2.0/24", "nexthop", "192.168.2.1"], obj=db)
        assert result.exit_code == 0

        assert ('default', '10.1.1.0/24') in cfgdb0.get_table('STATIC_ROUTE')
        assert ('default', '10.2.2.0/24') not in cfgdb0.get_table('STATIC_ROUTE')
        assert ('default', '10.2.2.0/24') in cfgdb1.get_table('STATIC_ROUTE')
        assert ('default', '10.1.1.0/24') not in cfgdb1.get_table('STATIC_ROUTE')

        result = runner.invoke(config.config.commands["route"],
                               ["-n", "asic0", "del", "prefix", "10.1.1.0/24", "nexthop", "192.168.1.1"], obj=db)
        assert result.exit_code == 0
        result = runner.invoke(config.config.commands["route"],
                               ["-n", "asic1", "del", "prefix", "10.2.2.0/24", "nexthop", "192.168.2.1"], obj=db)
        assert result.exit_code == 0

    @classmethod
    def teardown_class(cls):

        from .mock_tables import mock_single_asic
        importlib.reload(mock_single_asic)
        from .mock_tables import dbconnector
        dbconnector.load_database_config()

        import utilities_common.multi_asic
        importlib.reload(utilities_common.multi_asic)
        importlib.reload(config)

        print("TEARDOWN")
