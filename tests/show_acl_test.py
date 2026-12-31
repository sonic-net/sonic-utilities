import os
import pytest
from unittest import mock
from click.testing import CliRunner

import acl_loader.main as acl_loader_show
from acl_loader import *
from acl_loader.main import AclLoader
from importlib import reload
from unittest.mock import Mock
from utilities_common import redis_protection

root_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(root_path)
scripts_path = os.path.join(modules_path, "scripts")

MASIC_SHOW_ACL_OUTPUT = """Name       Type    Binding      Description    Stage    Status
---------  ------  -----------  -------------  -------  --------------------------------------
DATAACL_5  L3      Ethernet20   DATAACL_5      ingress  {'asic0': 'Active', 'asic2': 'Active'}
                   Ethernet124
"""

APPL_DB_ACL_SHOW_TABLE = """\
Name    Type          Binding         Description                                   Stage    Status
------  ------------  --------------  --------------------------------------------  -------  --------
ENI     ENI_REDIRECT  Ethernet104     Contains Mock Rules for ENI Based Forwarding  ingress  Active
                      PortChannel108
"""

APPL_DB_ACL_SHOW_RULE = """\
Table    Rule                      Priority    Action               Match                             Status
-------  ------------------------  ----------  -------------------  --------------------------------  --------
ENI      Vnet100_F4939FEFC47E_OUT  9997        REDIRECT: 10.0.0.75  DST_IP: 10.2.0.1/32               Active
                                                                    INNER_SRC_MAC: f4:93:9f:ef:c4:7e
                                                                    TUNNEL_VNI: 4321
ENI      Vnet100_F4939FEFC47E_IN   9996        REDIRECT: 10.0.0.75  DST_IP: 10.2.0.1/32               N/A
                                                                    INNER_DST_MAC: f4:93:9f:ef:c4:7e
"""

@pytest.fixture()
def setup_teardown_single_asic():
    os.environ["PATH"] += os.pathsep + scripts_path
    os.environ["UTILITIES_UNIT_TESTING"] = "2"
    os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
    yield
    os.environ["UTILITIES_UNIT_TESTING"] = "0"


@pytest.fixture(scope="class")
def setup_teardown_multi_asic():
    os.environ["PATH"] += os.pathsep + scripts_path
    os.environ["UTILITIES_UNIT_TESTING"] = "2"
    os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = "multi_asic"
    from .mock_tables import mock_multi_asic_3_asics
    reload(mock_multi_asic_3_asics)
    from .mock_tables import dbconnector
    dbconnector.load_namespace_config()
    yield
    os.environ["UTILITIES_UNIT_TESTING"] = "0"
    os.environ["UTILITIES_UNIT_TESTING_TOPOLOGY"] = ""
    from .mock_tables import mock_single_asic
    reload(mock_single_asic)


@pytest.mark.parametrize('display,names', [
    ('table', ['EDGE ACL']),
    ('rule', ['EDGE ACL', 'ALLOW SSH']),
])
def test_acl_loader_show_accepts_spaces_and_rejects_extra_arguments(display, names):
    runner = CliRunner()
    loader = Mock(spec=AclLoader)
    command = acl_loader_show.cli.commands['show']
    arguments = [display, '--', *names]
    context = {'acl_loader': loader}
    display_acl = getattr(loader, f'show_{display}')

    result = runner.invoke(command, arguments, obj=context)
    assert result.exit_code == 0, result.output
    display_acl.assert_called_once_with(*names)

    result = runner.invoke(command, [*arguments, 'extra'], obj=context)
    assert result.exit_code == 2, result.output
    assert 'unexpected extra argument' in result.output
    display_acl.assert_called_once_with(*names)


@pytest.mark.parametrize('arguments,authenticate', [
    (['show', 'table'], False),
    (['show', 'rule'], False),
    (['show', 'session'], False),
    (['show', 'policer'], False),
    (['update', '--help'], True),
    (['delete', '--help'], True),
])
def test_acl_loader_dispatch_selects_credentials(monkeypatch, arguments, authenticate):
    loader = Mock()
    factory = Mock(return_value=loader)
    monkeypatch.setattr(acl_loader_show, 'AclLoader', factory)
    result = CliRunner().invoke(acl_loader_show.cli, arguments)
    assert result.exit_code == 0, result.output
    factory.assert_called_once_with(authenticate=authenticate)


def test_acl_loader_show_reports_invalid_policy_on_one_line(tmp_path, monkeypatch):
    policy = tmp_path / 'local.json'
    policy.write_text('[{}]')
    monkeypatch.setattr(redis_protection, 'REDIS_ENDPOINT_POLICY', policy)
    connect = Mock()
    monkeypatch.setattr(acl_loader_show, 'ConfigDBConnector', connect)

    result = CliRunner().invoke(acl_loader_show.cli, ['show', 'table'])

    assert result.exit_code == 1
    assert result.output == f'Error: Invalid Redis endpoint policy in {policy}\n'
    connect.assert_not_called()


@pytest.mark.parametrize('protected_namespaces', [(), ('', 'asic1')])
def test_acl_read_opens_default_account_on_each_local_transport(monkeypatch, protected_namespaces):
    config = Mock()
    state = Mock()
    monkeypatch.setattr(acl_loader_show, 'ConfigDBConnector', config)
    monkeypatch.setattr(acl_loader_show, 'SonicV2Connector', state)
    monkeypatch.setattr(acl_loader_show, 'load_db_config', Mock())
    monkeypatch.setattr(acl_loader_show, 'redis_socket_is_protected',
                        lambda db_name, ns: ns in protected_namespaces)
    monkeypatch.setattr(acl_loader_show.multi_asic, 'get_current_namespace', lambda: '')
    monkeypatch.setattr(acl_loader_show, 'redis_front_end_namespaces', lambda: ['asic0', 'asic1'])
    for method in ('read_tables_info', 'read_rules_info', 'read_sessions_info',
                   'read_policers_info', 'read_acl_object_status_info'):
        monkeypatch.setattr(AclLoader, method, Mock())

    AclLoader(authenticate=False)

    assert [args.kwargs for args in config.call_args_list] == [
        {'use_unix_socket_path': ns in protected_namespaces, 'authenticate': False, 'namespace': ns}
        for ns in ('', 'asic0', 'asic1')
    ]
    assert [args.kwargs.get('use_unix_socket_path') for args in state.call_args_list] == [
        ns in protected_namespaces for ns in ('', '', 'asic0', 'asic1')
    ]
    assert all('authenticate' not in args.kwargs for args in state.call_args_list)


class TestShowACLSingleASIC(object):
    def test_show_acl_table(self, setup_teardown_single_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['table'], ['DATAACL_5'], obj=context)
        assert result.exit_code == 0
        # We only care about the third line, which contains the 'Active'
        result_top = result.output.split('\n')[2]
        expected_output = "DATAACL_5  L3      Ethernet124  DATAACL_5      ingress  Active"
        assert result_top == expected_output

    def test_show_acl_rule(self, setup_teardown_single_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['rule'], ['DATAACL_5'], obj=context)
        assert result.exit_code == 0
        # We only care about the third line, which contains the 'Active'
        result_top = result.output.split('\n')[2]
        expected_output = "DATAACL_5  RULE_1        9999  FORWARD   IP_PROTOCOL: 126  Active"
        assert result_top == expected_output

    def test_show_acl_rule_ecn(self, setup_teardown_single_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        # Inject an ECN-marking rule directly (isolated from the shared mock
        # tables) so the assertion is deterministic and cannot perturb other
        # tests' tabulate column widths.
        aclloader.get_rules_db_info = mock.MagicMock(return_value={
            ("DATAACL", "RULE_ECN"): {
                "PRIORITY": "9990",
                "L4_SRC_PORT": "5000",
                "ECN_ACTION": "3",
            }
        })
        aclloader.acl_rule_status = {("DATAACL", "RULE_ECN"): {"status": "Active"}}
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['rule'],
                               ['DATAACL', 'RULE_ECN'], obj=context)
        assert result.exit_code == 0
        # ECN_ACTION must be rendered under the Action column as "ECN: <value>";
        # before the fix it leaked into the Match column as the raw "ECN_ACTION" key.
        assert "ECN: 3" in result.output
        assert "ECN_ACTION" not in result.output
        # The non-action fields are still shown as matches.
        assert "L4_SRC_PORT: 5000" in result.output


class TestShowACLMultiASIC(object):
    def test_show_acl_table(self, setup_teardown_multi_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['table'], ['DATAACL_5'], obj=context)
        assert result.exit_code == 0
        assert result.output == MASIC_SHOW_ACL_OUTPUT

    def test_show_acl_rule(self, setup_teardown_multi_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['rule'], ['DATAACL_5'], obj=context)
        assert result.exit_code == 0
        # We only care about the third line, which contains the 'Active'
        result_top = result.output.split('\n')[2]
        expected_output = "DATAACL_5  RULE_1        9999  FORWARD   IP_PROTOCOL: 126  {'asic0': 'Active', 'asic2': 'Active'}"
        assert result_top == expected_output


class TestShowACLApplDb(object):

    def test_show_acl_table(self, setup_teardown_single_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['table'], ["ENI"], obj=context)
        assert result.exit_code == 0
        print(result.output)
        assert result.output == APPL_DB_ACL_SHOW_TABLE

    def test_show_acl_rule(self, setup_teardown_single_asic):
        runner = CliRunner()
        aclloader = AclLoader()
        context = {
            "acl_loader": aclloader
        }
        result = runner.invoke(acl_loader_show.cli.commands['show'].commands['rule'], ["ENI"], obj=context)
        assert result.exit_code == 0
        print(result.output)
        assert result.output == APPL_DB_ACL_SHOW_RULE


def test_control_plane_table_in_current_namespace(monkeypatch):
    from unittest.mock import MagicMock

    host_table = {'HOST_ACL': {'type': 'CTRLPLANE'}}
    asic_table = {'SSH_TEST_1': {'type': 'CTRLPLANE'}}

    def config_connector(**kwargs):
        connector = MagicMock()
        tables = asic_table if kwargs.get('namespace') == 'asic0' else host_table
        connector.get_table.side_effect = lambda name: tables if name == 'ACL_TABLE' else {}
        return connector

    reader = MagicMock()
    reader.keys.return_value = []
    monkeypatch.setattr(acl_loader_show, 'ConfigDBConnector', config_connector)
    monkeypatch.setattr(acl_loader_show, 'SonicV2Connector', lambda **kwargs: reader)
    monkeypatch.setattr(acl_loader_show, 'load_db_config', lambda: None)
    monkeypatch.setattr(acl_loader_show.multi_asic, 'get_current_namespace', lambda: 'asic0')
    monkeypatch.setattr(acl_loader_show.multi_asic, 'get_all_namespaces', lambda: {'front_ns': ['asic0']})
    loader = AclLoader()
    assert loader.tables_db_info == asic_table


class TestShowACLNamesLikeNumbers(object):
    """Names that parse as floats, such as "2e3", must be printed as stored, not as "2000"."""

    def invoke(self, aclloader, command, args):
        result = CliRunner().invoke(acl_loader_show.cli.commands['show'].commands[command], args,
                                    obj={"acl_loader": aclloader})
        assert result.exit_code == 0, result.output
        return result.output.splitlines()

    def test_show_acl_table(self, setup_teardown_single_asic):
        aclloader = AclLoader()
        aclloader.configdb.set_entry("ACL_TABLE", "2e3", {"type": "L3", "policy_desc": "1e-3",
                                                          "ports": ["Ethernet0"], "stage": "ingress"})
        aclloader.read_tables_info()
        lines = self.invoke(aclloader, 'table', ["2e3"])
        assert lines[2].split() == ["2e3", "L3", "Ethernet0", "1e-3", "ingress", "N/A"]
        assert len(lines) == 3

    def test_show_acl_rule(self, setup_teardown_single_asic):
        aclloader = AclLoader()
        aclloader.configdb.set_entry("ACL_RULE", ("2e3", "1E3"), {"PRIORITY": "9999", "PACKET_ACTION": "DROP",
                                                                  "IP_PROTOCOL": "6"})
        aclloader.read_rules_info()
        lines = self.invoke(aclloader, 'rule', ["2e3", "1E3"])
        assert lines == [
            "Table    Rule      Priority  Action    Match           Status",
            "-------  ------  ----------  --------  --------------  --------",
            "2e3      1E3           9999  DROP      IP_PROTOCOL: 6  N/A",
        ]

    def test_show_policer(self, setup_teardown_single_asic):
        aclloader = AclLoader()
        aclloader.configdb.set_entry("POLICER", "1e-3", {"meter_type": "packets", "mode": "sr_tcm",
                                                         "cir": "100", "cbs": "100"})
        aclloader.read_policers_info()
        lines = self.invoke(aclloader, 'policer', ["1e-3"])
        assert lines[2].split() == ["1e-3", "packets", "sr_tcm", "100", "100"]
        assert len(lines) == 3

    @pytest.mark.parametrize("command", ["table", "rule", "policer"])
    def test_show_no_match(self, setup_teardown_single_asic, command):
        # An empty table prints only its header
        lines = self.invoke(AclLoader(), command, ["no_such_name"])
        assert len(lines) == 2
