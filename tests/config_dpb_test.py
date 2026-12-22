import json
import os
import re
import sys
from pathlib import Path
from unittest import mock

import pytest
import click
from click.testing import CliRunner
from utilities_common.db import Db
from utilities_common.general import load_module_from_source

import config.main as config

from .utils import worker_tmp_path

# Load sonic-cfggen from source since /usr/local/bin/sonic-cfggen does not have .py extension.
sonic_cfggen = load_module_from_source('sonic_cfggen', '/usr/local/bin/sonic-cfggen')

# Import config_mgmt.py
config_mgmt_py_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'config_mgmt.py')
config_mgmt = load_module_from_source('config_mgmt', config_mgmt_py_path)


# Sample platform.json for Test
BRKOUT_CFG_FILE_JSON = {
    "interfaces": {
        "Ethernet0": {
            "index": "1,1,1,1",
            "lanes": "65,66,67,68",
            "breakout_modes": {
                "1x100G[40G]": ["Eth1"],
                "2x50G": ["Eth1/1", "Eth1/3"],
                "4x25G[10G]": ["Eth1/1", "Eth1/2", "Eth1/3", "Eth1/4"]
            }
        },
        "Ethernet4": {
            "index": "2,2,2,2",
            "lanes": "69,70,71,72",
            "breakout_modes": {
                "1x100G[40G]": ["Eth2"],
                "2x50G": ["Eth2/1", "Eth2/3"],
                "4x25G[10G]": ["Eth2/1", "Eth2/2", "Eth2/3", "Eth2/4"],
                "1x50G(2)+2x25G(2)": ["Eth2/1", "Eth2/3", "Eth2/4"]
            }
        },
        "Ethernet8": {
            "index": "3,3,3,3",
            "lanes": "73,74,75,76",
            "breakout_modes": {
                "1x100G[40G]": ["Eth3"],
                "2x50G": ["Eth3/1", "Eth3/3"],
                "4x25G[10G]": ["Eth3/1", "Eth3/2", "Eth3/3", "Eth3/4"],
                "1x50G(2)+2x25G(2)": ["Eth3/1", "Eth3/3", "Eth3/4"]
            }
        },
        "Ethernet12": {
            "index": "4,4,4,4",
            "lanes": "77,78,79,80",
            "breakout_modes": {
                "1x100G[40G]": ["Eth4"],
                "2x50G": ["Eth4/1", "Eth4/3"],
                "4x25G[10G]": ["Eth4/1", "Eth4/2", "Eth4/3", "Eth4/4"]
            }
        }
    }
}

# Default Parameter
PREFIX = "Ethernet"
SPEED_LANE_MAP = {
    "4x25G[10G]": [1,1,1,1],
    "2x50G": [2,2],
    "1x100G[40G]": [4],
    "1x50G(2)+2x25G(2)": [2,1,1],
    "2x25G(2)+1x50G(2)": [1,1,2]
}
LANE_SPEED = 25000

@pytest.fixture(scope='module')
def breakout_cfg_file():
    '''
    Create a function to create a file as platform.json
    '''
    file = '/tmp/breakout_cfg_file.json'
    print("File is:{}",file)
    with open(file, 'w') as f:
        json.dump(BRKOUT_CFG_FILE_JSON, f, indent=4)
    yield file

    os.system("rm /tmp/breakout_cfg_file.json")
    return

@pytest.fixture(scope='module')
def sonic_db(scope='module'):
    '''
    Read config Db, And Update it with starting config for DPB.
    @return: db
    '''
    db = Db()
    tables = db.cfgdb.get_config()
    # delete all tables
    for table in tables:
        db.cfgdb.delete_table(table)
    # load new config
    write_config_db(db.cfgdb, configDbJson)
    return db

mock_funcs = [None]*4
@pytest.fixture(scope='function')
def mock_func(breakout_cfg_file, sonic_db):
    '''
    Mock functions in config/main.py, then unmocked them after test funtion.
    Note: Always remember to unmock the function if done in a file after
    importing.

    @Param: breakout_cfg_file [PyFixture], Equivalent to platform.json
    @Param: sonic_db [PyFixture], db.cfgdb -> Config DB.
    '''
    # stored mock funcs
    print("We are mocking")
    mock_funcs[0] = config.device_info.get_path_to_port_config_file
    mock_funcs[1] = config.load_ConfigMgmt
    mock_funcs[2] = config.breakout_warnUser_extraTables
    mock_funcs[3] = config.asic_type

    config.asic_type = mock.MagicMock(return_value = "broadcom")
    config.device_info.get_path_to_port_config_file = \
        mock.MagicMock(return_value = breakout_cfg_file)
    config.load_ConfigMgmt = \
        mock.MagicMock(return_value = config_mgmt_dpb(sonic_db.cfgdb))
    config.breakout_warnUser_extraTables = \
        mock.MagicMock(return_value = True)
    yield

    config.device_info.get_path_to_port_config_file = mock_funcs[0]
    config.load_ConfigMgmt = mock_funcs[1]
    config.breakout_warnUser_extraTables = mock_funcs[2]
    config.asic_type = mock_funcs[3]

    return

def write_config_db(cfgdb, config):
    data = dict()
    sonic_cfggen.deep_update(data, sonic_cfggen.FormatConverter.to_deserialized(config))
    cfgdb.mod_config(sonic_cfggen.FormatConverter.output_to_db(data))
    return

def read_config_db(cfgdb):
    data = dict()
    sonic_cfggen.deep_update(data, sonic_cfggen.FormatConverter.db_to_output(cfgdb.get_config()))
    return sonic_cfggen.FormatConverter.to_serialized(data)

def writeJson(d, file):
    with open(file, 'w') as f:
        json.dump(d, f, indent=4)
    return

def config_mgmt_dpb(cfgdb):
    '''
    config_mgmt. ConfigMgmtDPB class instance with mocked functions. Not using
    pytest fixture, because it is used in mocked funcs.
    @param: cfgdb -> configDb.
    @return:
    cmdpb (ConfigMgmtDPB): Class instance of ConfigMgmtDPB with mocked funcs.
    '''
    curConfig = read_config_db(cfgdb)
    # create object
    config_mgmt.CONFIG_DB_JSON_FILE = worker_tmp_path('startConfigDb.json')
    config_mgmt.DEFAULT_CONFIG_DB_JSON_FILE = worker_tmp_path(
        'portBreakOutConfigDb.json')
    # write in temp file
    writeJson(curConfig, config_mgmt.CONFIG_DB_JSON_FILE)
    writeJson(portBreakOutConfigDbJson, config_mgmt.DEFAULT_CONFIG_DB_JSON_FILE)
    cmdpb = config_mgmt.ConfigMgmtDPB(source=config_mgmt.CONFIG_DB_JSON_FILE)
    # mock funcs
    cmdpb.writeConfigDB = mock.MagicMock(return_value=True)
    cmdpb._verifyAsicDB = mock.MagicMock(return_value=True)
    return cmdpb

def _generate_args(portIdx, laneIdx, mode):
        '''
        Generate port to deleted, added and {lanes, speed} setting based on
        current and new mode.

        Parameters:
            portIdx (int): Port Index.
            laneIdx (int): Lane Index.
            mode (str): can be current breakout mode or target breakout mode of Port.

            Example ->
                For generate_args(0, 65, '4x25G', '2x25G(2)+1x50G(2)'):
        Return:
            childPorts, pJson (tuple)[list, dict]
            Example ->
            childPorts: ['Ethernet0', 'Ethernet1', 'Ethernet2', 'Ethernet3']
            pJson:  {
                        'PORT': {
                            'Ethernet0': {'speed': '25000', 'lanes': '65'},
                            'Ethernet1': {'speed': '25000', 'lanes': '66'},
                            'Ethernet2': {'speed': '50000', 'lanes': '67,68'}
                        }
                    }
        '''

        # Generate child Ports
        l = list(SPEED_LANE_MAP[mode])
        l.insert(0, 0)
        id = portIdx
        childPorts = list()

        for i in l[:-1]:
            id = id + i
            portName = portName = "{}{}".format(PREFIX, id)
            childPorts.append(portName)

        # Generate port Json for child ports
        l = SPEED_LANE_MAP[mode]
        pJson = {"PORT": {}}
        li = laneIdx
        pi = 0

        for i in l:
            speed = int(LANE_SPEED)*int(i)
            lanes = [str(int(li)+int(j)) for j in range(i)]; lanes = ','.join(lanes)
            pJson['PORT'][childPorts[pi]] = {"speed": str(speed), "lanes": str(lanes)}
            li = int(li)+int(i); pi = pi + 1

        return childPorts, pJson

def get_child_ports_mock(interface, mode):
    '''
    get_child_ports function. portconfig class instance with mocked functions.

    Parameters:
            interface (str): Interface Name.
            mode (str): can be current breakout mode or target breakout mode of Port.

    Return:
            childPorts, pJson (tuple)[list, dict]
            Example-> Input sample: interface = 'Ethernet0'
                                    mode = "2x25G(2)+1x50G(2)"

            childPorts: ['Ethernet0', 'Ethernet1', 'Ethernet2']
            pJson:  {
                        'PORT': {
                            'Ethernet0': {'speed': '25000', 'lanes': '65'},
                            'Ethernet1': {'speed': '25000', 'lanes': '66'},
                            'Ethernet2': {'speed': '50000', 'lanes': '67,68'}
                        }
                    }
    '''

    interface_portmap = dict()
    if interface in BRKOUT_CFG_FILE_JSON["interfaces"].keys():
        fv = BRKOUT_CFG_FILE_JSON["interfaces"][interface]
        portIdx_reg = re.search("{}(\d+)".format(PREFIX), interface)
        if portIdx_reg is not None:
            portIdx = int(portIdx_reg.group(1))
            laneIdx = fv["lanes"].split(",")[0]
            interface_portmap[interface] = { "portIdx": portIdx, "laneIdx": laneIdx }

            _, pJson  = _generate_args(portIdx, laneIdx, mode)
            return pJson['PORT']
        else:
            return {}
    else:
        return {}


@pytest.fixture
def breakout_reporting_setup(monkeypatch, tmp_path):
    """Exercise CLI/backend error propagation without Redis or YANG writes."""
    monkeypatch.chdir(tmp_path)
    platform_file = tmp_path / 'platform.json'
    platform_file.write_text(json.dumps(BRKOUT_CFG_FILE_JSON))
    old_ports = get_child_ports_mock('Ethernet0', '1x100G[40G]')
    new_ports = get_child_ports_mock('Ethernet0', '2x50G')
    db = mock.MagicMock()
    db.get_table.side_effect = lambda table: {
        'BREAKOUT_CFG': {'Ethernet0': {'brkout_mode': '1x100G[40G]'}},
        'PORT': old_ports,
    }.get(table, {})
    db.get_keys.return_value = ['Ethernet0']
    monkeypatch.setattr(config, 'ValidatedConfigDBConnector', lambda connector: connector)
    monkeypatch.setattr(config.device_info, 'get_path_to_port_config_file', lambda: str(platform_file))
    monkeypatch.setattr(config, 'interface_name_is_valid', lambda *_: True)
    monkeypatch.setattr(config, 'get_child_ports',
                        lambda interface, mode, _: get_child_ports_mock(interface, mode))

    backend = object.__new__(config.ConfigMgmtDPB)
    backend.DEBUG = False
    backend.SYSLOG_IDENTIFIER = 'ConfigMgmt'
    backend.oidKey = 'ASIC_STATE:SAI_OBJECT_TYPE_PORT:oid:0x'
    delete_config = {'PORT': {'Ethernet0': None}}
    add_config = {'PORT': new_ports}
    backend._deletePorts = mock.Mock(return_value=(delete_config, None, True))
    backend._addPorts = mock.Mock(return_value=(add_config, True))
    backend.writeConfigDB = mock.Mock()
    backend.tablesWithOutYang = mock.Mock(return_value={})
    monkeypatch.setattr(config, 'load_ConfigMgmt', mock.Mock(return_value=backend))

    backend_module = sys.modules[config.ConfigMgmtDPB.__module__]
    asic_db = mock.MagicMock()
    asic_db.exists.return_value = False
    monkeypatch.setattr(backend_module, 'SonicV2Connector', mock.Mock(return_value=asic_db))
    monkeypatch.setattr(backend_module.port_util, 'get_interface_oid_map',
                        mock.Mock(return_value=({'Ethernet0': '1'}, {})))
    monkeypatch.setattr(backend_module, 'tsleep', mock.Mock())
    for function in ('openlog', 'syslog', 'closelog'):
        monkeypatch.setattr(backend_module.syslog, function, mock.Mock())

    def invoke(mode='2x50G', yes=True, input=None):
        args = ['Ethernet0', mode]
        if yes:
            args.append('-y')
        return CliRunner().invoke(config.breakout, args, obj={'config_db': db}, input=input)

    return invoke, backend, db, asic_db, delete_config, add_config


def _asic_transport_error(operation, code=None):
    """Match the native SWIG RuntimeError messages emitted by hiredis."""
    if operation == 'connect' and code is None:
        return RuntimeError('Unable to connect to redis - Connection refused(1): Cannot assign requested address')
    reasons = {
        1: 'Input/output error',
        2: 'Other error',
        3: 'Server closed the connection',
        4: 'Protocol error',
        5: 'Out of memory',
        6: 'Timeout',
    }
    return RuntimeError(
        'RedisError: Failed to redisGetReply with *2\r\n$6\r\nEXISTS\r\n$4\r\ntest\r\n, '
        'err={}: errstr={}'.format(code, reasons[code]))


def _four_port_reporting_baseline(backend, db):
    ports = get_child_ports_mock('Ethernet0', '4x25G[10G]')
    db.get_table.side_effect = lambda table: {
        'BREAKOUT_CFG': {'Ethernet0': {'brkout_mode': '4x25G[10G]'}},
        'PORT': ports,
    }.get(table, {})
    delete_config = {'PORT': {port: None for port in ports}}
    backend._deletePorts.return_value = (delete_config, None, True)
    port_map = {port: str(index) for index, port in enumerate(ports, 1)}
    sys.modules[config.ConfigMgmtDPB.__module__].port_util.get_interface_oid_map.return_value = (port_map, {})
    return ports, delete_config, port_map


class TestBreakoutFailureReporting:
    def test_asic_timeout_reported_once(self, breakout_reporting_setup):
        invoke, backend, db, asic_db, delete_config, add_config = breakout_reporting_setup
        asic_db.exists.return_value = True

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('Ports are present in ASIC DB after 60 secs') == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        assert 'Port breakout Failed!!!' not in result.output
        assert 'Failed to break out Port. Error:' not in result.output
        assert 'Critical Failure' not in result.output
        assert 'successfully completed' not in result.output
        assert backend.writeConfigDB.call_args_list == [
            mock.call({'PORT': {'Ethernet0': {'admin_status': 'down'}}}),
            mock.call(delete_config),
        ]
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    def test_shutdown_failure_retains_reason(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup
        backend._shutdownIntf = mock.Mock(side_effect=RuntimeError('Admin-down timed out'))

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('Admin-down timed out') == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    @pytest.mark.parametrize('operation', ['exists', 'connect'])
    def test_asic_db_read_failure_is_not_retried_as_timeout(self, breakout_reporting_setup, operation):
        invoke, backend, db, asic_db, delete_config, add_config = breakout_reporting_setup
        reason = 'ASIC DB {} failed: connection closed'.format(operation)
        getattr(asic_db, operation).side_effect = RuntimeError(reason)

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(reason) == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        assert 'Ports are present in ASIC DB after' not in result.output
        assert 'Critical Failure' not in result.output
        assert 'successfully completed' not in result.output
        asic_db.connect.assert_called_once_with(asic_db.ASIC_DB, retry_on=False)
        if operation == 'exists':
            asic_db.exists.assert_called_once()
        else:
            asic_db.exists.assert_not_called()
        sys.modules[config.ConfigMgmtDPB.__module__].tsleep.assert_not_called()
        assert backend.writeConfigDB.call_args_list == [
            mock.call({'PORT': {'Ethernet0': {'admin_status': 'down'}}}),
            mock.call(delete_config),
        ]
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    @pytest.mark.parametrize('port_map', [{}, {'Ethernet0': None}, {'Ethernet0': ''}],
                             ids=['missing', 'none', 'empty'])
    def test_missing_asic_oid_mapping_fails_without_retry(self, breakout_reporting_setup, port_map):
        invoke, backend, db, asic_db, *_ = breakout_reporting_setup
        backend_module = sys.modules[config.ConfigMgmtDPB.__module__]
        backend_module.port_util.get_interface_oid_map.return_value = (port_map, {})

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('No ASIC DB OID mapping for Ethernet0') == 1
        assert 'Ports are present in ASIC DB after' not in result.output
        asic_db.connect.assert_not_called()
        asic_db.exists.assert_not_called()
        backend_module.tsleep.assert_not_called()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    def test_all_asic_oid_mappings_are_checked_before_shutdown(self, breakout_reporting_setup):
        invoke, backend, db, asic_db, *_ = breakout_reporting_setup
        _, _, port_map = _four_port_reporting_baseline(backend, db)
        del port_map['Ethernet3']
        asic_db.exists.return_value = True

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('No ASIC DB OID mapping for Ethernet3') == 1
        asic_db.connect.assert_not_called()
        asic_db.exists.assert_not_called()
        sys.modules[config.ConfigMgmtDPB.__module__].tsleep.assert_not_called()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    @pytest.mark.parametrize('timeout', [1, 3])
    def test_deletion_on_final_asic_poll_succeeds(self, breakout_reporting_setup, timeout):
        _, backend, _, asic_db, *_ = breakout_reporting_setup
        asic_db.exists.side_effect = [True] * (timeout - 1) + [False]

        assert backend._verifyAsicDB(asic_db, ['Ethernet0'], {'Ethernet0': '1'}, timeout) is True

        assert asic_db.connect.call_count == timeout
        assert asic_db.exists.call_count == timeout
        assert sys.modules[config.ConfigMgmtDPB.__module__].tsleep.call_count == timeout - 1
        backend.writeConfigDB.assert_not_called()

    @pytest.mark.parametrize('timeout', [0, -1])
    def test_invalid_asic_poll_budget_fails_before_reading(self, breakout_reporting_setup, timeout):
        _, backend, _, asic_db, *_ = breakout_reporting_setup

        with pytest.raises(ValueError) as error:
            backend._verifyAsicDB(asic_db, ['Ethernet0'], {'Ethernet0': '1'}, timeout)

        assert str(error.value).strip()
        asic_db.connect.assert_not_called()
        asic_db.exists.assert_not_called()
        asic_db.close.assert_not_called()
        sys.modules[config.ConfigMgmtDPB.__module__].tsleep.assert_not_called()
        backend.writeConfigDB.assert_not_called()

    def test_transient_asic_read_recovers_on_final_poll(self, breakout_reporting_setup, capsys):
        _, backend, _, asic_db, *_ = breakout_reporting_setup
        error = _asic_transport_error('exists', 3)
        asic_db.exists.side_effect = [error, error, False]

        assert backend._verifyAsicDB(asic_db, ['Ethernet0'], {'Ethernet0': '1'}, 3) is True

        assert asic_db.connect.call_args_list == [mock.call(asic_db.ASIC_DB, retry_on=False)] * 3
        assert asic_db.exists.call_count == 3
        assert asic_db.close.call_args_list == [mock.call(asic_db.ASIC_DB)] * 2
        assert sys.modules[config.ConfigMgmtDPB.__module__].tsleep.call_args_list == [mock.call(1)] * 2
        assert 'Server closed the connection' not in capsys.readouterr().out
        backend.writeConfigDB.assert_not_called()

    @pytest.mark.parametrize('operation, code', [
        ('connect', None), ('connect', 1), ('connect', 3), ('connect', 6),
        ('exists', 1), ('exists', 3), ('exists', 6),
    ])
    def test_transient_asic_read_recovers_before_adding_ports(self, breakout_reporting_setup, operation, code):
        invoke, backend, db, asic_db, _, add_config = breakout_reporting_setup
        error = _asic_transport_error(operation, code)
        getattr(asic_db, operation).side_effect = [error, None if operation == 'connect' else False]

        result = invoke()

        assert result.exit_code == 0
        assert 'successfully completed' in result.output
        assert 'failed:' not in result.output
        assert ' '.join(str(error).split()) not in result.output
        assert asic_db.connect.call_args_list == [
            mock.call(asic_db.ASIC_DB, retry_on=False),
            mock.call(asic_db.ASIC_DB, retry_on=False),
        ]
        assert asic_db.exists.call_count == (1 if operation == 'connect' else 2)
        asic_db.close.assert_called_once_with(asic_db.ASIC_DB)
        sys.modules[config.ConfigMgmtDPB.__module__].tsleep.assert_called_once_with(1)
        assert backend.writeConfigDB.call_args_list[-1] == mock.call(add_config)
        db.set_entry.assert_called_once_with('BREAKOUT_CFG', 'Ethernet0', {'brkout_mode': '2x50G'})

    @pytest.mark.parametrize('operation', ['connect', 'exists'])
    def test_persistent_asic_read_error_uses_existing_poll_budget(self, breakout_reporting_setup, operation):
        invoke, backend, db, asic_db, delete_config, add_config = breakout_reporting_setup
        error = _asic_transport_error(operation, None if operation == 'connect' else 3)
        getattr(asic_db, operation).side_effect = error

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(' '.join(str(error).split())) == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        assert 'Ports are present in ASIC DB after' not in result.output
        assert 'successfully completed' not in result.output
        assert asic_db.connect.call_count == 60
        assert asic_db.close.call_args_list == [mock.call(asic_db.ASIC_DB)] * 60
        assert asic_db.exists.call_count == (0 if operation == 'connect' else 60)
        assert sys.modules[config.ConfigMgmtDPB.__module__].tsleep.call_count == 60
        assert backend.writeConfigDB.call_args_list == [
            mock.call({'PORT': {'Ethernet0': {'admin_status': 'down'}}}),
            mock.call(delete_config),
        ]
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    def test_recovered_read_error_does_not_replace_confirmed_presence_timeout(self, breakout_reporting_setup):
        invoke, backend, db, asic_db, _, add_config = breakout_reporting_setup
        error = _asic_transport_error('exists', 3)
        asic_db.exists.side_effect = [error] + [True] * 59

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('Ports are present in ASIC DB after 60 secs') == 1
        assert 'Server closed the connection' not in result.output
        assert asic_db.exists.call_count == 60
        asic_db.close.assert_called_once_with(asic_db.ASIC_DB)
        assert sys.modules[config.ConfigMgmtDPB.__module__].tsleep.call_count == 60
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    def test_final_read_errors_do_not_reuse_earlier_confirmed_presence(self, breakout_reporting_setup):
        invoke, backend, db, asic_db, _, add_config = breakout_reporting_setup
        error = _asic_transport_error('exists', 3)
        asic_db.exists.side_effect = [True] + [error] * 59

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(' '.join(str(error).split())) == 1
        assert 'Failed to read port state from ASIC DB' in result.output
        assert 'Ports are present in ASIC DB after' not in result.output
        assert asic_db.exists.call_count == 60
        assert asic_db.close.call_count == 59
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    def test_partial_multiport_read_is_not_confirmed_deletion(self, breakout_reporting_setup):
        invoke, backend, db, asic_db, *_ = breakout_reporting_setup
        ports, delete_config, port_map = _four_port_reporting_baseline(backend, db)
        first_key = backend.oidKey + port_map['Ethernet0']
        second_key = backend.oidKey + port_map['Ethernet1']
        error = _asic_transport_error('exists', 3)

        def read_port(_, key):
            if key == first_key:
                return False
            raise error

        asic_db.exists.side_effect = read_port

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(' '.join(str(error).split())) == 1
        assert 'Ports are present in ASIC DB after' not in result.output
        assert asic_db.exists.call_args_list == [
            mock.call('ASIC_DB', key) for _ in range(60) for key in (first_key, second_key)
        ]
        assert backend.writeConfigDB.call_args_list == [
            mock.call({'PORT': {port: {'admin_status': 'down'} for port in ports}}),
            mock.call(delete_config),
        ]
        db.set_entry.assert_not_called()

    @pytest.mark.parametrize('operation', ['connect', 'exists'])
    @pytest.mark.parametrize('error, reason', [
        (KeyError('invalid database name'), "'invalid database name'"),
        (RuntimeError('WRONGTYPE Operation against a key holding the wrong kind of value'), 'WRONGTYPE'),
        (_asic_transport_error('exists', 2), 'err=2: errstr=Other error'),
        (_asic_transport_error('exists', 4), 'err=4: errstr=Protocol error'),
        (_asic_transport_error('exists', 5), 'err=5: errstr=Out of memory'),
        (RuntimeError('RedisError: Failed to redisGetReply with '
                      '*2\r\n$6\r\nEXISTS\r\n$26\r\nkey, err=3: errstr=payload\r\n, '
                      'err=4: errstr=Protocol error'), 'err=4: errstr=Protocol error'),
        (RuntimeError('Unable to connect to redis - earlier(3): payload(4): Protocol error'),
         'payload(4): Protocol error'),
        (RuntimeError(), 'RuntimeError'),
    ])
    def test_nontransient_asic_read_error_is_not_retried(self, breakout_reporting_setup, operation, error, reason):
        invoke, backend, db, asic_db, _, add_config = breakout_reporting_setup
        getattr(asic_db, operation).side_effect = error

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(reason) == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        asic_db.connect.assert_called_once_with(asic_db.ASIC_DB, retry_on=False)
        if operation == 'exists':
            asic_db.exists.assert_called_once()
        else:
            asic_db.exists.assert_not_called()
        asic_db.close.assert_not_called()
        sys.modules[config.ConfigMgmtDPB.__module__].tsleep.assert_not_called()
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    def test_failed_read_connection_eviction_aborts_with_original_reason(self, breakout_reporting_setup):
        invoke, backend, db, asic_db, _, add_config = breakout_reporting_setup
        error = _asic_transport_error('exists', 3)
        asic_db.exists.side_effect = error
        asic_db.close.side_effect = RuntimeError('ASIC DB close failed')

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(' '.join(str(error).split())) == 1
        assert result.output.count('ASIC DB close failed') == 1
        asic_db.connect.assert_called_once_with(asic_db.ASIC_DB, retry_on=False)
        asic_db.exists.assert_called_once()
        asic_db.close.assert_called_once_with(asic_db.ASIC_DB)
        sys.modules[config.ConfigMgmtDPB.__module__].tsleep.assert_not_called()
        assert mock.call(add_config) not in backend.writeConfigDB.call_args_list
        db.set_entry.assert_not_called()

    def test_port_addition_planning_failure_preserves_reason(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup
        del backend._addPorts
        backend.configdbJsonOut = None
        backend.sy = mock.Mock()
        backend.sy.getData.side_effect = RuntimeError('YANG port data read failed')

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('YANG port data read failed') == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        assert 'without an error reason' not in result.output
        assert 'Port Addition Failed' not in result.output
        assert 'successfully completed' not in result.output
        backend.sy.getData.assert_called_once_with()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    def test_port_deletion_planning_failure_preserves_reason(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup
        del backend._deletePorts
        backend.sy = mock.Mock()
        backend.sy.findXpathPortLeaf.side_effect = RuntimeError('YANG dependency lookup failed')

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('YANG dependency lookup failed') == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        assert 'without an error reason' not in result.output
        assert 'Port Deletion Failed' not in result.output
        assert 'successfully completed' not in result.output
        backend._addPorts.assert_not_called()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    def test_mode_update_valueerror_is_operational_failure(self, breakout_reporting_setup):
        invoke, backend, db, _, delete_config, add_config = breakout_reporting_setup
        db.set_entry.side_effect = ValueError('Saved mode update rejected')

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('Saved mode update rejected') == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed:' in result.output
        assert 'BREAKOUT_CFG' in result.output
        assert 'Usage:' not in result.output
        assert 'successfully completed' not in result.output
        assert 'rolled back' not in result.output.lower()
        assert backend.writeConfigDB.call_args_list == [
            mock.call({'PORT': {'Ethernet0': {'admin_status': 'down'}}}),
            mock.call(delete_config),
            mock.call(add_config),
        ]
        db.set_entry.assert_called_once_with('BREAKOUT_CFG', 'Ethernet0', {'brkout_mode': '2x50G'})

    @pytest.mark.parametrize('error, reason', [
        (RuntimeError('Redis write failed'), 'Redis write failed'),
        (RuntimeError(), 'RuntimeError'),
        (RuntimeError('   '), 'RuntimeError'),
    ])
    def test_backend_exception_has_nonempty_reason(self, breakout_reporting_setup, error, reason):
        invoke, backend, db, *_ = breakout_reporting_setup
        backend.breakOutPort = mock.Mock(side_effect=error)

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count(reason) == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed: {}'.format(reason) in result.output
        db.set_entry.assert_not_called()

    def test_backend_false_has_reason(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup
        backend.breakOutPort = mock.Mock(return_value=(None, False))

        result = invoke()

        assert result.exit_code == 1
        assert 'Error: Breakout Ethernet0 to 2x50G failed: Port breakout failed' in result.output
        assert 'without an error reason' not in result.output
        assert 'Failed to break out Port. Error:' not in result.output
        db.set_entry.assert_not_called()

    def test_dependencies_still_prevent_writes(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup
        dependency = '/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST'
        backend._deletePorts.return_value = (None, [dependency], False)

        result = invoke()

        assert result.exit_code == 1
        assert 'Dependencies Exist.' in result.output
        assert result.output.count(dependency) == 1
        backend._addPorts.assert_not_called()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    def test_success_still_updates_mode(self, breakout_reporting_setup):
        invoke, backend, db, _, _, add_config = breakout_reporting_setup

        result = invoke()

        assert result.exit_code == 0
        assert 'Breakout process got successfully completed.' in result.output
        assert backend.writeConfigDB.call_args_list[-1] == mock.call(add_config)
        db.set_entry.assert_called_once_with('BREAKOUT_CFG', 'Ethernet0', {'brkout_mode': '2x50G'})

    def test_same_mode_is_still_successful_noop(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup

        result = invoke(mode='1x100G[40G]')

        assert result.exit_code == 0
        assert 'current and desired Breakout Mode are same' in result.output
        backend._deletePorts.assert_not_called()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    @pytest.mark.parametrize('extra_table', [False, True])
    def test_confirmation_cancellation_is_not_reported_as_failure(self, breakout_reporting_setup, extra_table):
        invoke, backend, db, *_ = breakout_reporting_setup
        if extra_table:
            backend.tablesWithOutYang.return_value = {'UNKNOWN_TABLE': {}}
            backend.configWithKeys = mock.Mock(return_value={'UNKNOWN_TABLE': {'Ethernet0': {}}})

        result = invoke(yes=extra_table, input='n\n')

        assert result.exit_code == 1
        assert 'Aborted!' in result.output
        assert 'Breakout Ethernet0 to' not in result.output
        assert 'Failed to break out Port. Error:' not in result.output
        backend._deletePorts.assert_not_called()
        backend.writeConfigDB.assert_not_called()
        db.set_entry.assert_not_called()

    def test_click_exception_is_not_rewrapped(self, breakout_reporting_setup):
        invoke, backend, db, *_ = breakout_reporting_setup
        backend.breakOutPort = mock.Mock(side_effect=click.ClickException('Invalid breakout configuration'))

        result = invoke()

        assert result.exit_code == 1
        assert result.output.count('Error: Invalid breakout configuration') == 1
        assert 'Breakout Ethernet0 to' not in result.output
        db.set_entry.assert_not_called()


class TestConfigDPB(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")
        os.environ["UTILITIES_UNIT_TESTING"] = "1"
        return

    @pytest.mark.usefixtures('mock_func')
    @pytest.mark.xfail(reason="Test failure on trixie, needs to be updated to use new API")
    def test_get_breakout_options(self):
        '''
        Test mode options, which are generated from platform.json,
        when TAB is pressed while DPB command.
        Such as: sudo config interface breakout Ethernet4 2x<TAB><TAB>
        '''

        ctx = None
        args = ['config', 'interface', 'breakout', 'Ethernet4']
        ##############
        incomplete = '1'
        output = config._get_breakout_options(ctx, args, incomplete)
        assert output == ['1x100G[40G]', '4x25G[10G]', '1x50G(2)+2x25G(2)']
        ##############
        incomplete = '2'
        output = config._get_breakout_options(ctx, args, incomplete)
        assert output == ['2x50G', '4x25G[10G]', '1x50G(2)+2x25G(2)']
        ##############
        incomplete = '1x'
        output = config._get_breakout_options(ctx, args, incomplete)
        assert output == ['1x100G[40G]', '1x50G(2)+2x25G(2)']
        ##############
        incomplete = '2x'
        output = config._get_breakout_options(ctx, args, incomplete)
        assert output == ['2x50G', '1x50G(2)+2x25G(2)']
        ##############
        incomplete = '4x'
        output = config._get_breakout_options(ctx, args, incomplete)
        assert output == ['4x25G[10G]']
        ##############
        #Negattive case, Wrong Interface
        args = ['config', 'interface', 'breakout', 'Etherne']
        output = config._get_breakout_options(ctx, args, incomplete)
        #TODO: Uncomment it after Dev Fix, Right now Python BT for this.
        #assert output == []
        return

    def test_config_breakout_extra_table_warning(self, breakout_cfg_file, sonic_db):
        '''
        Test breakout_extra_table_warning for breakout port.
        Warning and ask User confirmation from user for the tablesWithOutYang.

        @Param: breakout_cfg_file [PyFixture], Equivalent to platform.json
        @Param: sonic_db [PyFixture], db.cfgdb -> Config DB.
        '''

        db = sonic_db
        # add unknown table in config
        unknown =  {
            "UNKNOWN_TABLE": {
                "Ethernet0": {
                    "pkey": "pvalue"
                }
            }
        }
        write_config_db(db.cfgdb, unknown)
        print(db.cfgdb.get_table('UNKNOWN_TABLE'))

        # Input Data
        interface = 'Ethernet0'
        curMode = '4x25G[10G]'
        newMode = '2x50G'

        # Mock functions except breakout_warnUser_extraTables
        mock_funcs[0] = config.device_info.get_path_to_port_config_file
        mock_funcs[1] = config.load_ConfigMgmt
        config.device_info.get_path_to_port_config_file = \
            mock.MagicMock(return_value = breakout_cfg_file)
        config.load_ConfigMgmt = \
            mock.MagicMock(return_value = config_mgmt_dpb(db.cfgdb))
        config.get_child_ports = mock.MagicMock(
            side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        result = runner.invoke(config.config.commands["interface"].\
            commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v', '-y'], obj=obj)

        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert 'Below Config can not be verified' in result.output
        assert 'UNKNOWN_TABLE' in result.output
        assert 'Do you wish to Continue?' in result.output

        brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
        assert brk_cfg_table["Ethernet0"]["brkout_mode"] == '{}'.format(curMode)

        # remove unknown table in config
        unknown =  {
            "UNKNOWN_TABLE": None
        }
        write_config_db(db.cfgdb, unknown)
        assert db.cfgdb.get_table('UNKNOWN_TABLE') == {}
        # revert mocking
        config.device_info.get_path_to_port_config_file = mock_funcs[0]
        config.load_ConfigMgmt = mock_funcs[1]

        return

    @pytest.mark.usefixtures('mock_func')
    def test_config_breakout_verbose(self, sonic_db):
        '''
        Test verbose option for breakout port. Verbose option must be passed
        to ConfigMgmtDPB Class.
        @Param: sonic_db [PyFixture], db.cfgdb -> Config DB.
        '''

        db = sonic_db
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # Input Data
        interface = 'Ethernet0'
        curMode = '4x25G[10G]'
        newMode = '2x50G'

        print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

        config.get_child_ports = mock.MagicMock(
            side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

        result = runner.invoke(config.config.commands["interface"].\
            commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v', '-y'], obj=obj)

        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert 'Dependencies Exist.' in result.output

        # verbose must be set while creating instance of ConfigMgmt class
        calls = [mock.call(True)]
        assert config.load_ConfigMgmt.call_count == 1
        config.load_ConfigMgmt.assert_has_calls(calls, any_order=False)

        return

    @pytest.mark.usefixtures('mock_func')
    def test_config_breakout_negative_cases(self, sonic_db):
        '''
        Test negative case of breakout port. Such as:
        Wrong Interface, wrong option and Wrong breakout Mode.
        @Param: sonic_db [PyFixture], db.cfgdb -> Config DB.
        '''

        db = sonic_db
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        # Input Data
        interface = 'Ethern'
        curMode = '4x25G[10G]'
        newMode = '2x50G'


        # Wrong interface name
        result = runner.invoke(config.config.commands["interface"].\
            commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v', '-y'], obj=obj)

        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert "Ethern interface is NOT present" in result.output

        # Input Data
        interface = 'Ethernet0'
        curMode = '4x25G[10G]'
        newMode = '1x50G'

        # Wrong mode
        result = runner.invoke(config.config.commands["interface"].\
            commands["breakout"], ['Ethernet0', '1x50G', '-v', '-y'], obj=obj)

        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert "Target mode 1x50G is not available for the port Ethernet0" in result.output

        brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
        assert brk_cfg_table["Ethernet0"]["brkout_mode"] == '4x25G[10G]'

        # Input Data
        interface = 'Ethernet0'
        curMode = '4x25G[10G]'
        newMode = '2x50G'

        # Wrong option
        result = runner.invoke(config.config.commands["interface"].\
            commands["breakout"], ['Ethernet0', '2x50G', '-v', '-p' '-y'], obj=obj)

        print(result.exit_code, result.output)
        assert result.exit_code == 2
        assert "No such option: -p" in result.output

        brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
        assert brk_cfg_table["Ethernet0"]["brkout_mode"] == '4x25G[10G]'

        return

    @pytest.mark.parametrize('port_config_file', ['port_config.ini', None])
    def test_config_breakout_no_platform_json(self, sonic_db, tmp_path, port_config_file):
        '''
        Breakout on a platform without platform.json. device_info returns port_config.ini, or
        None when it finds no port config file (on the host of a multi-ASIC platform).
        '''
        if port_config_file:
            port_config_file = str(tmp_path / port_config_file)
            Path(port_config_file).write_text("# name lanes alias index\nEthernet0 65,66,67,68 etp1 1\n")

        runner = CliRunner()
        obj = {'config_db': sonic_db.cfgdb}
        with mock.patch.object(config.device_info, 'get_path_to_port_config_file',
                               return_value=port_config_file):
            result = runner.invoke(config.config.commands["interface"].commands["breakout"],
                                   ['Ethernet0', '2x50G', '-y'], obj=obj)

        print(result.exit_code, result.output)
        assert result.exit_code == 1
        assert "Breakout feature is not available without platform.json file" in result.output
        brk_cfg_table = sonic_db.cfgdb.get_table('BREAKOUT_CFG')
        assert brk_cfg_table["Ethernet0"]["brkout_mode"] == '4x25G[10G]'

        # TAB completion of the mode offers nothing
        ctx = mock.Mock(params={"interface_name": "Ethernet0"})
        with mock.patch.object(config.device_info, 'get_path_to_port_config_file',
                               return_value=port_config_file):
            assert config._get_breakout_options(ctx, None, "2x") == []

    @pytest.mark.usefixtures('mock_func')
    @pytest.mark.skip(reason="not stable")
    def test_config_breakout_various_modes(self, sonic_db):
        '''
        Test different combination of breakout port.
        @Param: sonic_db [PyFixture], db.cfgdb -> Config DB.

        How this function works:
        mock_func creates a mock for load_ConfigMgmt, which inturn create one
        mocked object of ConfigMgmtDPB, each time when config breakout command
        is executed, same object of ConfigMgmtDPB will be returned.
        The object will also have data tree loaded and updated with each breakout
        command, so we can run breakout command in continution assuming
        config changes are happening to DB.

        writeConfigDB in ConfigMgmtDPB writes in new object of DB, so those
        changes will be lost, i.e. not reflected in db.cfgdb. So we mock
        writeConfigDB() or not, does not matter.

        config/main.py part will use db (sonic_db) while configDb update,
        so brk_cfg_table updates will be seen in db.
        '''

        db = sonic_db
        runner = CliRunner()
        obj = {'config_db':db.cfgdb}

        '''
            INNER FUNCTIONS
        '''
        # Ethernet8: start from 4x25G-->2x50G with -f -l
        def config_dpb_port8_4x25G_2x50G_f_l():

            # Input Data
            interface = 'Ethernet8'
            curMode = '4x25G[10G]'
            newMode = '2x50G'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v', '-f',\
                 '-l', '-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert 'Breakout process got successfully completed.' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '{}'.format(newMode)
            return

        # Ethernet8: move from 2x50G-->1x100G without force, list deps
        def config_dpb_port8_2x50G_1x100G():

            # Input Data
            interface = 'Ethernet8'
            curMode = '2x50G'
            newMode = '1x100G[40G]'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v','-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 1
            assert 'Dependencies Exist.' in result.output
            assert 'Printing dependencies' in result.output
            assert 'NO-NSW-PACL-V4' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '{}'.format(curMode)
            return

        # Ethernet8: move from 2x50G-->1x100G with force, where deps exists
        def config_dpb_port8_2x50G_1x100G_f():

            # Input Data
            interface = 'Ethernet8'
            curMode = '2x50G'
            newMode = '1x100G[40G]'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v', '-f',\
                 '-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert 'Breakout process got successfully completed.' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '{}'.format(newMode)
            return

        # Ethernet8: move from 1x100G-->4x25G without force, no deps
        def config_dpb_port8_1x100G_4x25G():

            # Input Data
            interface = 'Ethernet8'
            curMode = '1x100G[40G]'
            newMode = '4x25G[10G]'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])


            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v',\
                 '-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert 'Breakout process got successfully completed.' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '{}'.format(newMode)
            return

        # Ethernet8: move from 4x25G-->1x100G with force, no deps
        def config_dpb_port8_4x25G_1x100G_f():

            # Input Data
            interface = 'Ethernet8'
            curMode = '4x25G[10G]'
            newMode = '1x100G[40G]'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v', '-f',\
                 '-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert 'Breakout process got successfully completed.' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '{}'.format(newMode)
            return

        # Ethernet8: move from 1x100G-->1x50G(2)+2x25G(2) with -f -l,
        def config_dpb_port8_1x100G_1x50G_2x25G_f_l():

            # Input Data
            interface = 'Ethernet8'
            curMode = '1x100G[40G]'
            newMode = '1x50G(2)+2x25G(2)'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v',\
                '-f', '-l', '-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert 'Breakout process got successfully completed.' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '{}'.format(newMode)
            return

        # Ethernet4: breakout from 4x25G to 2x50G with -f -l
        def config_dpb_port4_4x25G_2x50G_f_l():

            # Input Data
            interface = 'Ethernet4'
            curMode = '4x25G[10G]'
            newMode = '2x50G'

            print("Mocked Child ports data-> {}".format([get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)]))

            config.get_child_ports = mock.MagicMock(
                side_effect = [get_child_ports_mock(interface, curMode), get_child_ports_mock(interface, newMode)])

            result = runner.invoke(config.config.commands["interface"].\
                commands["breakout"], ['{}'.format(interface), '{}'.format(newMode), '-v',\
                '-f', '-l', '-y'], obj=obj)

            print(result.exit_code, result.output)
            assert result.exit_code == 0
            assert 'Breakout process got successfully completed.' in result.output

            brk_cfg_table = db.cfgdb.get_table('BREAKOUT_CFG')
            assert brk_cfg_table["Ethernet4"]["brkout_mode"] == '{}'.format(newMode)
            assert brk_cfg_table["Ethernet8"]["brkout_mode"] == '1x50G(2)+2x25G(2)'
            return
        '''
            END OF INNER FUNCTIONS
        '''

        # Ethernet8: start from 4x25G-->2x50G with -f -l
        config_dpb_port8_4x25G_2x50G_f_l()

        # Ethernet8: move from 2x50G-->1x100G without force, list deps
        config_dpb_port8_2x50G_1x100G()

        # Ethernet8: move from 2x50G-->1x100G with force, where deps exists
        config_dpb_port8_2x50G_1x100G_f()

        # Ethernet8: move from 1x100G-->4x25G without force, no deps
        config_dpb_port8_1x100G_4x25G()

        # Ethernet8: move from 4x25G-->1x100G with force, no deps
        config_dpb_port8_4x25G_1x100G_f()

        # Ethernet8: move from 1x100G-->1x50G(2)+2x25G(2) with -f -l,
        config_dpb_port8_1x100G_1x50G_2x25G_f_l()

        # Ethernet4: breakout from 4x25G to 2x50G with -f -l
        config_dpb_port4_4x25G_2x50G_f_l()

        return

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")
        Path(worker_tmp_path('startConfigDb.json')).unlink(missing_ok=True)
        Path(worker_tmp_path('portBreakOutConfigDb.json')).unlink(missing_ok=True)

###########GLOBAL Configs#####################################
'''
Below Config will used as starting config for Dynamic Port Breakout
'''
configDbJson =  {
    "BREAKOUT_CFG": {
        "Ethernet0": {
            "brkout_mode": "4x25G[10G]"
        },
        "Ethernet4": {
            "brkout_mode": "4x25G[10G]"
        },
        "Ethernet8": {
            "brkout_mode": "4x25G[10G]"
        },
    },
    "ACL_TABLE": {
        "NO-NSW-PACL-TEST": {
            "policy_desc": "NO-NSW-PACL-TEST",
            "type": "L3",
            "stage": "INGRESS",
            "ports": [
                "Ethernet9",
                "Ethernet11",
                ]
        },
        "NO-NSW-PACL-V4": {
            "policy_desc": "NO-NSW-PACL-V4",
            "type": "L3",
            "stage": "INGRESS",
            "ports": [
                "Ethernet0",
                "Ethernet4",
                "Ethernet8",
                "Ethernet10"
                ]
        }
    },
    "VLAN": {
        "Vlan100": {
            "admin_status": "up",
            "description": "server_vlan"
        },
    },
    "VLAN_MEMBER": {
        "Vlan100|Ethernet0": {
            "tagging_mode": "untagged"
        },
        "Vlan100|Ethernet2": {
            "tagging_mode": "untagged"
        },
        "Vlan100|Ethernet8": {
            "tagging_mode": "untagged"
        },
        "Vlan100|Ethernet11": {
            "tagging_mode": "untagged"
        },
    },
    "INTERFACE": {
        "Ethernet10": {},
        "Ethernet10|2a04:0000:40:a709::1/126": {
            "scope": "global",
            "family": "IPv6"
        }
    },
    "PORT": {
        "Ethernet0": {
            "alias": "Eth1/1",
            "lanes": "65",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet1": {
            "alias": "Eth1/2",
            "lanes": "66",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet2": {
            "alias": "Eth1/3",
            "lanes": "67",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet3": {
            "alias": "Eth1/4",
            "lanes": "68",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet4": {
            "alias": "Eth2/1",
            "lanes": "69",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet5": {
            "alias": "Eth2/2",
            "lanes": "70",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet6": {
            "alias": "Eth2/3",
            "lanes": "71",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet7": {
            "alias": "Eth2/4",
            "lanes": "72",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet8": {
            "alias": "Eth3/1",
            "lanes": "73",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet9": {
            "alias": "Eth3/2",
            "lanes": "74",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet10": {
            "alias": "Eth3/3",
            "lanes": "75",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        },
        "Ethernet11": {
            "alias": "Eth3/4",
            "lanes": "76",
            "description": "",
            "speed": "25000",
            "admin_status": "up"
        }
    }
}

portBreakOutConfigDbJson = {
    "ACL_TABLE": {
        "NO-NSW-PACL-TEST": {
            "ports": [
                "Ethernet9",
                "Ethernet11",
                ]
        },
        "NO-NSW-PACL-V4": {
            "policy_desc": "NO-NSW-PACL-V4",
            "ports": [
                "Ethernet0",
                "Ethernet4",
                "Ethernet8",
                "Ethernet10"
                ]
        }
    },
    "VLAN": {
        "Vlan100": {
            "admin_status": "up",
            "description": "server_vlan"
        }
    },
    "VLAN_MEMBER": {
        "Vlan100|Ethernet8": {
            "tagging_mode": "untagged"
        },
        "Vlan100|Ethernet11": {
            "tagging_mode": "untagged"
       }
    },
    "INTERFACE": {
        "Ethernet11": {},
        "Ethernet11|2a04:1111:40:a709::1/126": {
            "scope": "global",
            "family": "IPv6"
        }
    }
}
