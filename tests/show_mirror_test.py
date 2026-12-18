# flake8: noqa: E501
import os
import sys
import re
from unittest import mock

import pytest
from swsscommon.swsscommon import ConfigDBConnector
import show.main as show_cli
from utilities_common import port_mirror
from .mock_tables import dbconnector
from swsscommon.swsscommon import SonicV2Connector
from click.testing import CliRunner
from utilities_common.db import Db

import acl_loader.main as acl_loader_show
from acl_loader import *
from acl_loader.main import *  # noqa: F403, F401

class TestShowMirror(object):
    def test_mirror_show(self):
        runner = CliRunner()
        aclloader = AclLoader()
        aclloader.configdb.set_entry("MIRROR_SESSION", "session1", {"direction": "BOTH", "dst_port": "Ethernet30", "src_port": "Ethernet40", "type": "SPAN", "label": "span_label"})
        aclloader.configdb.set_entry("MIRROR_SESSION", "session2", {"direction": "BOTH", "dst_port": "Ethernet7", "src_port": "Ethernet8", "type": "SPAN"})
        aclloader.configdb.set_entry("MIRROR_SESSION", "session11", {"direction": "RX", "dst_port": "Ethernet9", "src_port": "Ethernet10", "type": "SPAN"})
        aclloader.configdb.set_entry("MIRROR_SESSION", "session15", {"direction": "TX", "dst_port": "Ethernet2", "src_port": "Ethernet3", "type": "SPAN"})
        aclloader.read_sessions_info()
        aclloader.sessions_db_info["test_session_db1"]["label"] = "erspan_label"
        context = {
            "acl_loader": aclloader
        }
        expected_output = """\
ERSPAN Sessions
Name              Status    SRC IP    DST IP    GRE    DSCP    TTL    Queue    Monitor Port    SRC Port               Direction    Label         Policer
----------------  --------  --------  --------  -----  ------  -----  -------  --------------  ---------------------  -----------  ------------  ---------
test_session_db1  active                                                                        Ethernet40,Ethernet48  rx           erspan_label

SPAN Sessions
Name       Status    DST Port    SRC Port    Direction    Queue    Label       Policer
---------  --------  ----------  ----------  -----------  -------  ----------  ---------
session1   active     Ethernet30  Ethernet40  both                  span_label
session2   active     Ethernet7   Ethernet8   both
session11  active     Ethernet9   Ethernet10  rx
session15  active     Ethernet2   Ethernet3   tx
"""
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['session'], [], obj=context)
        assert result.exit_code == 0
        print (result.output)
        #The state of mirror_session depends on the state_db table entry. This case does not care about the state and is uniformly set to active.
        result_output = result.output.replace('error', 'active')
        result_output = result_output.replace('inactive', 'active')
        assert result_output == expected_output


# Valid names that tabulate would otherwise parse as floats and reprint ("2e3" -> "2000")
NAMES_LIKE_NUMBERS = ["2e3", "1E3", "1e-3", "1e10", "1_0e3", "0e0", "NaN", "INF"]


def acl_loader_with_sessions(sessions):
    """Return an AclLoader whose CONFIG_DB holds only the given mirror sessions, all of them active."""
    aclloader = AclLoader()
    for name in aclloader.configdb.get_keys("MIRROR_SESSION"):
        aclloader.configdb.set_entry("MIRROR_SESSION", name, None)
    for name, session in sessions.items():
        aclloader.configdb.set_entry("MIRROR_SESSION", name, session)
        aclloader.statedb.set(aclloader.statedb.STATE_DB, "MIRROR_SESSION_TABLE|" + name, "status", "active")
    aclloader.read_sessions_info()
    return aclloader


@pytest.mark.parametrize("name", NAMES_LIKE_NUMBERS)
def test_mirror_show_name_like_number(name):
    aclloader = acl_loader_with_sessions({name: {"type": "SPAN", "dst_port": "Ethernet8", "policer": name}})
    result = CliRunner().invoke(acl_loader_show.cli.commands['show'].commands['session'], [name],
                                obj={"acl_loader": aclloader})
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    # The ERSPAN table has no rows: its header is followed by the blank line before "SPAN Sessions"
    assert lines[3:5] == ["", "SPAN Sessions"]
    assert lines[7].split() == [name, "active", "Ethernet8", name]
    assert len(lines) == 8


def test_mirror_show_names_and_numbers():
    # Names, labels and policers print as stored and left-aligned; numeric columns stay right-aligned
    aclloader = acl_loader_with_sessions({
        "2e3": {"type": "SPAN", "dst_port": "Ethernet8", "queue": "3", "label": "2", "policer": "INF"},
        "1E3": {"type": "SPAN", "dst_port": "Ethernet4", "src_port": "Ethernet12", "direction": "RX",
                "queue": "15", "label": "1e3", "policer": "1e-3"},
        "1e10": {"type": "ERSPAN", "src_ip": "10.1.0.32", "dst_ip": "10.0.0.1", "gre_type": "25944",
                 "dscp": "8", "ttl": "64", "queue": "0", "label": "7", "policer": "1e-3"},
        "0e0": {"type": "ERSPAN", "src_ip": "10.1.0.32", "dst_ip": "10.0.0.2", "gre_type": "35006",
                "dscp": "16", "ttl": "255", "queue": "7", "label": "1_0e3", "policer": "NaN"},
    })
    expected_output = """\
ERSPAN Sessions
Name    Status    SRC IP     DST IP      GRE    DSCP    TTL    Queue  Monitor Port    SRC Port    Direction    Label    Policer
------  --------  ---------  --------  -----  ------  -----  -------  --------------  ----------  -----------  -------  ---------
0e0     active    10.1.0.32  10.0.0.2  35006      16    255        7                                           1_0e3    NaN
1e10    active    10.1.0.32  10.0.0.1  25944       8     64        0                                           7        1e-3

SPAN Sessions
Name    Status    DST Port    SRC Port    Direction      Queue  Label    Policer
------  --------  ----------  ----------  -----------  -------  -------  ---------
1E3     active    Ethernet4   Ethernet12  rx                15  1e3      1e-3
2e3     active    Ethernet8                                  3  2        INF
"""
    result = CliRunner().invoke(acl_loader_show.cli.commands['show'].commands['session'], [],
                                obj={"acl_loader": aclloader})
    assert result.exit_code == 0, result.output
    assert result.output == expected_output


def test_mirror_show_hwsflow_names_and_numbers():
    # HWSFLOW names print as stored; its ports, sample rate and truncate size are right-aligned like DSCP and TTL
    aclloader = acl_loader_with_sessions({
        "2e3": {"type": "HWSFLOW", "src_ip": "10.1.0.32", "dst_ip": "10.0.0.3", "dscp": "8", "ttl": "64",
                "udp_src_port": "6400", "sample_rate": "1024", "truncate_size": "128"},
        "1E3": {"type": "HWSFLOW", "src_ip": "10.1.0.32", "dst_ip": "10.0.0.4", "dscp": "16", "ttl": "255",
                "sample_rate": "65536", "truncate_size": "9216"},
    })
    expected_output = """\
ERSPAN Sessions
Name    Status    SRC IP    DST IP    GRE    DSCP    TTL    Queue    Monitor Port    SRC Port    Direction    Label    Policer
------  --------  --------  --------  -----  ------  -----  -------  --------------  ----------  -----------  -------  ---------

SPAN Sessions
Name    Status    DST Port    SRC Port    Direction    Queue    Label    Policer
------  --------  ----------  ----------  -----------  -------  -------  ---------

HWSFLOW Sessions
Name    Status    SRC IP     DST IP      DSCP    TTL    UDP SRC Port    UDP DST Port    Sample Rate    Truncate Size  Monitor Port
------  --------  ---------  --------  ------  -----  --------------  --------------  -------------  ---------------  --------------
1E3     active    10.1.0.32  10.0.0.4      16    255            6343            6343          65536             9216
2e3     active    10.1.0.32  10.0.0.3       8     64            6400            6343           1024              128
"""
    result = CliRunner().invoke(acl_loader_show.cli.commands['show'].commands['session'], [],
                                obj={"acl_loader": aclloader})
    assert result.exit_code == 0, result.output
    assert result.output == expected_output


@pytest.fixture
def sampled_show_db(monkeypatch, tmp_path):
    """Use the existing mock Redis connector with a private, empty CONFIG_DB."""
    fixture = tmp_path / 'sampled_show_config_db.json'
    fixture.write_text('{}')
    monkeypatch.setitem(dbconnector.dedicated_dbs, 'CONFIG_DB', str(fixture.with_suffix('')))

    def create(entries=None):
        database = ConfigDBConnector()
        database.connect()
        for key, value in (entries or {}).items():
            database.set_entry('PORT_MIRROR_SAMPLE', key, value)
        return database

    return create


def assert_sampled_show_output(output, headers, rows):
    """Check every displayed column and row without depending on padding widths."""
    lines = output.strip().splitlines()
    assert lines[0] == 'Sampled Mirror Bindings'
    assert re.split(r'\s{2,}', lines[1].strip()) == headers
    assert re.fullmatch(r'[- ]+', lines[2])
    assert [re.split(r'\s{2,}', line.strip()) for line in lines[3:]] == rows


def test_show_sample_bindings(sampled_show_db, monkeypatch):
    database = sampled_show_db({
        ('Ethernet10', 'rx'): {'mirror_session': 'export1', 'sample_rate': '1000'},
        ('Ethernet2', 'tx'): {'mirror_session': 'export2', 'sample_rate': '2',
                              'truncate_size': '128', 'admin_state': 'up'},
        ('PortChannel10', 'rx'): {'mirror_session': 'export3', 'sample_rate': '5000',
                                  'truncate_size': '256', 'admin_state': 'down'},
    })
    before = database.get_table('PORT_MIRROR_SAMPLE')
    monkeypatch.setattr(port_mirror, 'config_databases', lambda: {'': database})
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['sample'])
    assert result.exit_code == 0, result.output
    assert_sampled_show_output(result.output,
                              ['Source Port', 'Direction', 'Mirror Session', 'Admin State',
                               'Sample Rate', 'Truncate Size'], [
                                  ['Ethernet2', 'tx', 'export2', 'up', '2', '128'],
                                  ['Ethernet10', 'rx', 'export1', 'down', '1000', 'Disabled'],
                                  ['PortChannel10', 'rx', 'export3', 'down', '5000', '256'],
                              ])
    assert database.get_table('PORT_MIRROR_SAMPLE') == before


def test_show_hwsflow_session_and_binding(sampled_show_db, monkeypatch):
    session = {'type': 'HWSFLOW', 'src_ip': '10.1.0.32', 'dst_ip': '10.0.0.3', 'dscp': '8', 'ttl': '64',
               'udp_src_port': '6400', 'sample_rate': '1024'}
    database = sampled_show_db({('Ethernet4', 'rx'): {'mirror_session': 'hws1', 'admin_state': 'up'}})
    database.set_entry('MIRROR_SESSION', 'hws1', session)
    monkeypatch.setattr(port_mirror, 'config_databases', lambda: {'': database})
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['sample'])
    assert result.exit_code == 0, result.output
    assert_sampled_show_output(result.output,
                              ['Source Port', 'Direction', 'Mirror Session', 'Admin State',
                               'Sample Rate', 'Truncate Size'],
                              [['Ethernet4', 'rx', 'hws1', 'up', '1024', '128']])

    aclloader = AclLoader()
    aclloader.sessions_db_info = {'hws1': dict(session, status='active', monitor_port='Ethernet8')}
    result = CliRunner().invoke(acl_loader_show.cli.commands['show'].commands['session'], [],
                                obj={'acl_loader': aclloader})
    assert result.exit_code == 0, result.output
    lines = result.output.strip().splitlines()
    start = lines.index('HWSFLOW Sessions')
    assert re.split(r'\s{2,}', lines[start + 1].strip()) == [
        'Name', 'Status', 'SRC IP', 'DST IP', 'DSCP', 'TTL', 'UDP SRC Port', 'UDP DST Port',
        'Sample Rate', 'Truncate Size', 'Monitor Port']
    assert re.split(r'\s{2,}', lines[start + 3].strip()) == [
        'hws1', 'active', '10.1.0.32', '10.0.0.3', '8', '64', '6400', '6343', '1024', '128', 'Ethernet8']


def test_show_empty_sample_bindings(sampled_show_db, monkeypatch):
    database = sampled_show_db()
    monkeypatch.setattr(port_mirror, 'config_databases', lambda: {'': database})
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['sample'])
    assert result.exit_code == 0, result.output
    assert_sampled_show_output(result.output,
                              ['Source Port', 'Direction', 'Mirror Session', 'Admin State',
                               'Sample Rate', 'Truncate Size'], [])


def test_show_multi_asic_sample_bindings(sampled_show_db, monkeypatch):
    host = sampled_show_db()
    asic0 = sampled_show_db({
        ('Ethernet0', 'rx'): {'mirror_session': 'export1', 'sample_rate': '1000', 'admin_state': 'up'},
    })
    asic1 = sampled_show_db({
        ('Ethernet4', 'tx'): {'mirror_session': 'export2', 'sample_rate': '2000',
                              'truncate_size': '128', 'admin_state': 'down'},
    })
    monkeypatch.setattr(port_mirror, 'config_databases', lambda: {'': host, 'asic1': asic1, 'asic0': asic0})
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['sample'])
    assert result.exit_code == 0, result.output
    assert_sampled_show_output(result.output,
                              ['Namespace', 'Source Port', 'Direction', 'Mirror Session', 'Admin State',
                               'Sample Rate', 'Truncate Size'], [
                                  ['asic0', 'Ethernet0', 'rx', 'export1', 'up', '1000', 'Disabled'],
                                  ['asic1', 'Ethernet4', 'tx', 'export2', 'down', '2000', '128'],
                              ])


@pytest.mark.parametrize('name', NAMES_LIKE_NUMBERS)
def test_show_sample_binding_session_name_like_number(sampled_show_db, monkeypatch, name):
    database = sampled_show_db({
        ('Ethernet0', 'rx'): {'mirror_session': name, 'sample_rate': '1000', 'admin_state': 'up'},
    })
    monkeypatch.setattr(port_mirror, 'config_databases', lambda: {'': database})
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['sample'])
    assert result.exit_code == 0, result.output
    assert_sampled_show_output(result.output,
                              ['Source Port', 'Direction', 'Mirror Session', 'Admin State',
                               'Sample Rate', 'Truncate Size'], [
                                  ['Ethernet0', 'rx', name, 'up', '1000', 'Disabled'],
                              ])


def test_show_sample_bindings_names_and_numbers(sampled_show_db, monkeypatch):
    # Session names print as stored and left-aligned; Sample Rate and Truncate Size stay right-aligned
    database = sampled_show_db({
        ('Ethernet0', 'rx'): {'mirror_session': '2e3', 'sample_rate': '1000',
                              'truncate_size': '128', 'admin_state': 'up'},
        ('Ethernet4', 'tx'): {'mirror_session': '1e-3', 'sample_rate': '50000',
                              'truncate_size': '9216', 'admin_state': 'down'},
        # An HWSFLOW binding shows the sample rate and truncate size of its session
        ('Ethernet8', 'rx'): {'mirror_session': '1e10', 'admin_state': 'up'},
    })
    database.set_entry('MIRROR_SESSION', '1e10', {'type': 'HWSFLOW', 'src_ip': '10.1.0.32', 'dst_ip': '10.0.0.3',
                                                  'dscp': '8', 'ttl': '64', 'sample_rate': '1024',
                                                  'truncate_size': '256'})
    monkeypatch.setattr(port_mirror, 'config_databases', lambda: {'': database})
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['sample'])
    assert result.exit_code == 0, result.output
    assert result.output == """\
Sampled Mirror Bindings
Source Port    Direction    Mirror Session    Admin State      Sample Rate    Truncate Size
-------------  -----------  ----------------  -------------  -------------  ---------------
Ethernet0      rx           2e3               up                      1000              128
Ethernet4      tx           1e-3              down                   50000             9216
Ethernet8      rx           1e10              up                      1024              256
"""


def test_show_explicit_session_named_sample(monkeypatch):
    command = mock.Mock()
    monkeypatch.setattr(show_cli, 'run_command', command)
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['--session-name', 'sample'])
    assert result.exit_code == 0, result.output
    command.assert_called_once_with(['acl-loader', 'show', 'session', 'sample'], display_cmd=False)


@pytest.mark.parametrize('args,command', [
    ([], ['acl-loader', 'show', 'session']),
    (['export1'], ['acl-loader', 'show', 'session', 'export1']),
])
def test_existing_show_commands_unchanged(monkeypatch, args, command):
    run = mock.Mock()
    monkeypatch.setattr(show_cli, 'run_command', run)
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], args)
    assert result.exit_code == 0, result.output
    run.assert_called_once_with(command, display_cmd=False)


def test_show_rejects_two_session_selectors(monkeypatch):
    run = mock.Mock()
    monkeypatch.setattr(show_cli, 'run_command', run)
    result = CliRunner().invoke(show_cli.cli.commands['mirror_session'], ['export1', '--session-name', 'export2'])
    assert result.exit_code != 0
    assert 'not both' in result.output
    run.assert_not_called()
