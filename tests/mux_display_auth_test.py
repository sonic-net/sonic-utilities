"""Exercise actual mux Click commands without platform hardware."""

import ast
import configparser
import importlib.util
import os
from pathlib import Path
import sys
import types
from unittest.mock import MagicMock

import click
from click.testing import CliRunner
import pytest


@pytest.fixture
def mux(monkeypatch):
    root = Path(__file__).parents[1]
    # Reuse the production abbreviation classes without unrelated DB imports.
    parsed = ast.parse((root / 'utilities_common/cli.py').read_text())
    groups = ast.Module(body=[node for node in parsed.body if isinstance(node, ast.ClassDef)
                              and node.name in ('Config', 'AliasedGroup', 'AbbreviationGroup')], type_ignores=[])
    cli = types.ModuleType('utilities_common.cli')
    cli.__dict__.update(click=click, configparser=configparser, os=os,
                        __file__=str(root / 'utilities_common/cli.py'), _config=None)
    exec(compile(groups, str(root / 'utilities_common/cli.py'), 'exec'), cli.__dict__)
    cli.pass_db = click.pass_obj
    common = types.ModuleType('utilities_common')
    common.__path__ = []
    common.platform_sfputil_helper = MagicMock()
    for name, value in {
        'utilities_common': common,
        'utilities_common.cli': cli,
        'utilities_common.db': types.SimpleNamespace(Db=MagicMock()),
        'utilities_common.redis_transport': types.SimpleNamespace(
            redis_front_end_namespaces=MagicMock(return_value=['']), redis_socket_is_protected=MagicMock(),
        ),
        'utilities_common.general': types.SimpleNamespace(get_optional_value_for_key_in_config_tbl=MagicMock()),
        'sonic_py_common': types.SimpleNamespace(multi_asic=MagicMock()),
        'swsscommon': types.SimpleNamespace(swsscommon=MagicMock()),
        'swsscommon.swsscommon': types.SimpleNamespace(SonicV2Connector=MagicMock(), ConfigDBConnector=MagicMock()),
    }.items():
        monkeypatch.setitem(sys.modules, name, value)
    spec = importlib.util.spec_from_file_location('mux_display_auth', root / 'show/muxcable.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.redis_socket_is_protected.return_value = True
    module.test_db = types.SimpleNamespace(cfgdb=MagicMock())
    monkeypatch.setattr(module.os, 'geteuid', lambda: 65534)
    monkeypatch.setattr(module.os, 'execv', MagicMock())
    return module


QUERIES = [
    (['status'], ['status']),
    (['status', 'Ethernet0'], ['status', '--', 'Ethernet0']),
    (['status', '--json'], ['status', '--json']),
    (['status', 'Ethernet0', '--json'], ['status', '--json', '--', 'Ethernet0']),
    (['status', '--json', 'etp1/1'], ['status', '--json', '--', 'etp1/1']),
    (['sta', 'Ethernet0'], ['status', '--', 'Ethernet0']),
    (['status', 'all'], ['status', '--', 'all']),
    (['hwmode', 'muxdirection', 'all', '--json'], ['hwmode', 'muxdirection', '--json', '--', 'all']),
    (['firmware', 'version', '--active', 'all'],
     ['firmware', 'version', '--preserve-download-state', '--active', '--', 'all']),
    (['firmware', 'version', '--active', 'Ethernet0'],
     ['firmware', 'version', '--preserve-download-state', '--active', '--', 'Ethernet0']),
    (['hwmode', 'muxdirection'], ['hwmode', 'muxdirection']),
    (['hw', 'muxd', '--json', 'Ethernet0'], ['hwmode', 'muxdirection', '--json', '--', 'Ethernet0']),
    (['hwmode', 'switchmode'], ['hwmode', 'switchmode']),
    (['hwmode', 'switchmode', 'Ethernet0'], ['hwmode', 'switchmode', '--', 'Ethernet0']),
    (['firmware', 'version', 'Ethernet0'],
     ['firmware', 'version', '--preserve-download-state', '--', 'Ethernet0']),
    (['firm', 'ver', 'Ethernet0', '--active'],
     ['firmware', 'version', '--preserve-download-state', '--active', '--', 'Ethernet0']),
    (['queueinfo', 'Ethernet0', 'opaque [1, 2]; $(id)', '--json'], ['queueinfo', '--json', '--', 'Ethernet0']),
]
QUERIES += [([command, 'Ethernet0', target, '--json'], [command, '--json', '--', 'Ethernet0', target])
            for command in ('berinfo', 'eyeinfo', 'fecstatistics', 'pcsstatistics')
            for target in ('NIC', 'TORA', 'TORB', 'LOCAL')]
QUERIES += [([command, 'Ethernet0'], [command, '--', 'Ethernet0'])
            for command in ('alivecablestatus', 'event-log', 'get-fec-anlt-speed',
                            'health', 'resetcause', 'operationtime', 'queueinfo')]


@pytest.mark.parametrize('arguments, expected', QUERIES)
def test_ordinary_queries_use_fixed_canonical_argv(mux, arguments, expected):
    result = CliRunner().invoke(mux.muxcable, arguments, obj=mux.test_db)
    assert result.exit_code == 0, result.output
    command = ['/usr/bin/sudo', '-n', '/usr/local/bin/show', 'muxcable', *expected]
    mux.os.execv.assert_called_once_with(command[0], command)


@pytest.mark.parametrize('arguments', [
    ['berinfo', 'Ethernet0', 'OTHER'], ['berinfo', 'Ethernet0'],
    ['health', 'Ethernet0\n--help'], ['health', 'Ethernet0 other'], ['health', ''],
    ['status', '--namespace', 'asic0'], ['firmware', 'activate', 'Ethernet0'],
    ['firmware', 'download', 'Ethernet0'], ['config', 'Ethernet0', 'extra'],
])
def test_invalid_forms_never_call_sudo(mux, arguments):
    result = CliRunner().invoke(mux.muxcable, arguments, obj=mux.test_db)
    assert result.exit_code != 0
    mux.os.execv.assert_not_called()


@pytest.mark.parametrize('option', [[], ['set_mode,1'], ['reg_dump'], ['None']])
def test_vendor_debug_requires_explicit_administrator(mux, option):
    result = CliRunner().invoke(mux.muxcable, ['debugdumpregisters', 'Ethernet0', *option], obj=mux.test_db)
    assert result.exit_code != 0
    assert 'require sudo show muxcable debugdumpregisters' in result.output
    mux.os.execv.assert_not_called()


def test_option_like_port_remains_one_argument_after_delimiter(mux):
    result = CliRunner().invoke(mux.muxcable, ['health', '--', '--help'], obj=mux.test_db)
    assert result.exit_code == 0
    assert mux.os.execv.call_args.args[1][-2:] == ['--', '--help']


def test_root_executes_original_callback_and_preserves_result(mux, monkeypatch):
    monkeypatch.setattr(mux.os, 'geteuid', lambda: 0)
    callback = MagicMock(return_value=7)
    assert mux._run_query_as_root(callback)('db', port='Ethernet0') == 7
    callback.assert_called_once_with('db', port='Ethernet0')
    mux.os.execv.assert_not_called()


def test_legacy_query_runs_as_caller_without_sudo(mux):
    mux.redis_socket_is_protected.return_value = False
    callback = MagicMock(return_value=7)
    assert mux._run_query_as_root(callback)('db', port='Ethernet0') == 7
    callback.assert_called_once_with('db', port='Ethernet0')
    mux.os.execv.assert_not_called()


@pytest.mark.parametrize('protected', [False, True])
def test_show_bootstraps_only_the_local_config_db(mux, protected):
    mux.redis_socket_is_protected.return_value = protected
    mux.Db.return_value.cfgdb.get_entry.return_value = {'hwsku': 'TestHwSKU'}
    CliRunner().invoke(mux.muxcable, ['status'])
    mux.Db.assert_called_once_with(use_tcp=not protected, local_databases=())
    read_mapping = mux.platform_sfputil_helper.platform_sfputil_read_porttab_mappings
    if protected:
        read_mapping.assert_called_once_with(hwsku='TestHwSKU')
    else:
        read_mapping.assert_called_once_with()


@pytest.mark.parametrize('protected', [False, True])
def test_status_read_uses_default_account_on_selected_transport(mux, protected):
    mux.redis_socket_is_protected.return_value = protected
    db = mux.read_db('STATE_DB', 'asic2')
    mux.redis_socket_is_protected.assert_called_once_with('STATE_DB', 'asic2')
    mux.SonicV2Connector.assert_called_once_with(use_unix_socket_path=protected, namespace='asic2')
    db.connect.assert_called_once_with('STATE_DB')


@pytest.mark.parametrize('port', ['Ethernet0', 'all'])
def test_firmware_version_preserves_download_state(mux, monkeypatch, port):
    monkeypatch.setattr(mux.os, 'geteuid', lambda: 0)
    download_request = {'Ethernet4': {'download_firmware': 'firmware.bin'}}
    download_reply = {'Ethernet8': {'status': '0'}}
    tables = {
        ('asic0', 'APPL_DB', 'XCVRD_DOWN_FW_CMD'): download_request.copy(),
        ('asic1', 'STATE_DB', 'XCVRD_DOWN_FW_RSP'): download_reply.copy(),
        ('asic0', 'STATE_DB', 'XCVRD_SHOW_FW_RES'): {'Ethernet0': {'version': 'stale'}},
    }

    def table(connector, name):
        entries = tables.setdefault((*connector, name), {})
        return types.SimpleNamespace(getKeys=lambda: list(entries), _del=entries.pop)

    mux.redis_front_end_namespaces.return_value = ['asic0', 'asic1']
    mux.multi_asic.get_asic_index_from_namespace.side_effect = {'asic0': 0, 'asic1': 1}.__getitem__
    monkeypatch.setattr(mux, 'db_connect', lambda db, namespace: (namespace, db))
    mux.swsscommon.Table.side_effect = table
    platform = mux.platform_sfputil_helper
    platform.get_interface_name.return_value = port
    platform.get_logical_list.return_value = ['Ethernet0']
    platform.logical_port_name_to_physical_port_list.return_value = [0]
    platform.get_physical_to_logical.return_value = {0: ['Ethernet0']}
    platform.get_interface_alias.return_value = 'Ethernet0'
    monkeypatch.setattr(mux, 'check_port_in_mux_cable_table', lambda port: True)
    monkeypatch.setattr(mux, 'update_and_get_response_for_xcvr_cmd', MagicMock(return_value={1: 'True'}))
    versions = {'version_nic_active': '1.2'}
    monkeypatch.setattr(mux, 'get_response_for_version', MagicMock(return_value=versions))
    monkeypatch.setattr(mux, 'get_per_port_firmware', MagicMock(return_value=versions))

    result = CliRunner().invoke(
        mux.muxcable,
        ['firmware', 'version', '--preserve-download-state', '--', port],
        obj=mux.test_db,
    )
    assert result.exit_code == 0, result.exception
    assert '"version_nic_active": "1.2"' in result.output
    assert tables['asic0', 'APPL_DB', 'XCVRD_DOWN_FW_CMD'] == download_request
    assert tables['asic1', 'STATE_DB', 'XCVRD_DOWN_FW_RSP'] == download_reply
    assert tables['asic0', 'STATE_DB', 'XCVRD_SHOW_FW_RES'] == {}


def test_exec_failure_propagates_without_running_query(mux):
    mux.os.execv.side_effect = FileNotFoundError('sudo absent')
    result = CliRunner().invoke(mux.muxcable, ['health', 'Ethernet0'], obj=mux.test_db)
    assert result.exit_code != 0
    assert isinstance(result.exception, FileNotFoundError)
