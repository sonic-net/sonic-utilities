import copy
import os
import mock
import jsonpatch
from click.testing import CliRunner
from .utils import load_source


load_source('validated_config_db_connector',
            os.path.join(os.path.dirname(__file__), '..', 'config', 'validated_config_db_connector.py'),
            cache_module=True)
import validated_config_db_connector

from unittest import TestCase
from mock import patch
from generic_config_updater.gu_common import EmptyTableError
from validated_config_db_connector import ValidatedConfigDBConnector
from swsscommon.swsscommon import ConfigDBConnector

from utilities_common.db import Db

SAMPLE_TABLE = 'VLAN'
SAMPLE_KEY = 'Vlan1000'
SAMPLE_VALUE_EMPTY = None
SAMPLE_VALUE = 'test'
SAMPLE_VALUE_DICT = {'sample_field_key': 'sample_field_value'}
SAMPLE_PATCH = [{"op": "add", "path": "/VLAN", "value": "sample value"}]


class TestValidatedConfigDBConnector(TestCase):
    '''

        Test Class for validated_config_db_connector.py

    '''
    def test_validated_set_entry_remove_key(self):
        connector = ValidatedConfigDBConnector(ConfigDBConnector())
        with mock.patch('validated_config_db_connector.GenericUpdater') as mock_generic_updater:
            connector.validated_set_entry(SAMPLE_TABLE, SAMPLE_KEY, SAMPLE_VALUE_EMPTY)

        mock_generic_updater.return_value.apply_patch.assert_called_once()
        _, kwargs = mock_generic_updater.return_value.apply_patch.call_args
        assert list(kwargs['patch']) == [{"op": "remove", "path": "/VLAN/Vlan1000"}]
        assert kwargs['sort'] is False

    def test_validated_mod_entry(self):
        mock_generic_updater = mock.Mock()
        with mock.patch('validated_config_db_connector.GenericUpdater', return_value=mock_generic_updater):
            try:
                successful_application = validated_config_db_connector.ValidatedConfigDBConnector.validated_mod_entry(mock.Mock(), SAMPLE_TABLE, SAMPLE_KEY, SAMPLE_VALUE_DICT)
            except Exception as ex:
                assert False, "Exception {} thrown unexpectedly".format(ex)

    def test_validated_delete_table_invalid_delete(self):
        mock_generic_updater = mock.Mock()
        mock_generic_updater.apply_patch = mock.Mock(side_effect=ValueError)
        with mock.patch('validated_config_db_connector.GenericUpdater', return_value=mock_generic_updater):
            try:
                delete_table_success = validated_config_db_connector.ValidatedConfigDBConnector.validated_delete_table(mock.Mock(), SAMPLE_TABLE)
            except Exception as ex:
                assert False, "Exception {} thrown unexpectedly".format(ex)

    def test_create_gcu_patch_set_entry(self):
        mock_validated_config_db_connector = ValidatedConfigDBConnector(ConfigDBConnector())
        mock_validated_config_db_connector.get_entry = mock.Mock(return_value=False)
        mock_validated_config_db_connector.get_table = mock.Mock(return_value=False)
        expected_gcu_patch = jsonpatch.JsonPatch([{"op": "add", "path": "/PORTCHANNEL", "value": {}}, {"op": "add", "path": "/PORTCHANNEL/PortChannel01", "value": {}}, {"op": "add", "path": "/PORTCHANNEL/PortChannel01", "value": "test"}])
        created_gcu_patch = validated_config_db_connector.ValidatedConfigDBConnector.create_gcu_patch(mock_validated_config_db_connector, "add", "PORTCHANNEL", "PortChannel01", SAMPLE_VALUE)
        assert expected_gcu_patch == created_gcu_patch

    def test_create_gcu_patch_mod_entry(self):
        mock_validated_config_db_connector = ValidatedConfigDBConnector(ConfigDBConnector())
        mock_validated_config_db_connector.get_entry = mock.Mock(return_value=True)
        mock_validated_config_db_connector.get_table = mock.Mock(return_value=True)
        expected_gcu_patch = jsonpatch.JsonPatch([{"op": "add", "path": "/PORTCHANNEL/PortChannel01/test_key", "value": "test_value"}])
        created_gcu_patch = validated_config_db_connector.ValidatedConfigDBConnector.create_gcu_patch(mock_validated_config_db_connector, "add", "PORTCHANNEL", "PortChannel01", {"test_key": "test_value"}, mod_entry=True)
        assert expected_gcu_patch == created_gcu_patch

    def test_apply_patch(self):
        mock_generic_updater = mock.Mock()
        connector = mock.Mock()
        with mock.patch('validated_config_db_connector.GenericUpdater', return_value=mock_generic_updater):
            ValidatedConfigDBConnector.apply_patch(connector, SAMPLE_PATCH, SAMPLE_TABLE)

        mock_generic_updater.apply_patch.assert_called_once()
        connector.validated_delete_table.assert_not_called()

    def test_apply_patch_propagates_empty_table_error(self):
        # The emptying-table rewrite happens inside GenericUpdater.apply_patch; there is no
        # second table-delete attempt here.
        mock_generic_updater = mock.Mock()
        mock_generic_updater.apply_patch = mock.Mock(side_effect=EmptyTableError)
        connector = mock.Mock()
        with mock.patch('validated_config_db_connector.GenericUpdater', return_value=mock_generic_updater):
            with self.assertRaises(EmptyTableError):
                ValidatedConfigDBConnector.apply_patch(connector, SAMPLE_PATCH, SAMPLE_TABLE)

        connector.validated_delete_table.assert_not_called()

    def test_patch_goes_to_the_connector_namespace(self):
        # GenericUpdater defaults to the host; a connector for asic0 must validate and write there.
        for namespace, scope in (('asic0', 'asic0'), ('', ''), (None, '')):
            connector = mock.Mock()
            connector.namespace = namespace
            with mock.patch('validated_config_db_connector.device_info.is_yang_config_validation_enabled',
                            return_value=True), \
                    mock.patch('validated_config_db_connector.GenericUpdater') as mock_generic_updater:
                validated_connector = ValidatedConfigDBConnector(connector)
                validated_connector.apply_patch(jsonpatch.JsonPatch(SAMPLE_PATCH), SAMPLE_TABLE)
                validated_connector.validated_delete_table(SAMPLE_TABLE)

            assert mock_generic_updater.call_args_list == [mock.call(scope=scope)] * 2, namespace


class InMemoryConfigDB(object):
    '''Dict-backed stand-in for ConfigDBConnector, shared by the CLI and GCU's ChangeApplier.'''
    def __init__(self, config):
        self.namespace = ''
        self.data = copy.deepcopy(config)
        self.writes = []

    @staticmethod
    def _key(key):
        return '|'.join(key) if isinstance(key, tuple) else str(key)

    def get_table(self, table):
        return copy.deepcopy(self.data.get(table, {}))

    def get_entry(self, table, key):
        return copy.deepcopy(self.data.get(table, {}).get(self._key(key), {}))

    def set_entry(self, table, key, data):
        key = self._key(key)
        self.writes.append((table, key, copy.deepcopy(data)))
        if data is None:
            self.data.get(table, {}).pop(key, None)
            if not self.data.get(table, True):
                self.data.pop(table)
        else:
            self.data.setdefault(table, {})[key] = {k: str(v) for k, v in data.items()}

    def mod_entry(self, table, key, data):
        self.data.setdefault(table, {}).setdefault(self._key(key), {}).update(data)


YANG_VALID_CONFIG = {
    'DEVICE_METADATA': {'localhost': {'hostname': 'sonic', 'yang_config_validation': 'enable'}},
    'PORT': {'Ethernet0': {'lanes': '0', 'speed': '25000', 'admin_status': 'up', 'mtu': '9100'}},
    'PORTCHANNEL': {'PortChannel0001': {'admin_status': 'up', 'mtu': '9100', 'lacp_key': 'auto',
                                        'min_links': '1'}},
}


MCLAG_DOMAIN_1 = {'source_ip': '12.1.1.1', 'peer_ip': '12.1.1.2', 'peer_link': 'PortChannel0001'}


class TestValidatedConfigDBConnectorYangValidation(TestCase):
    '''Runs the real GenericUpdater, ConfigWrapper and sonic_yang; only ConfigDB is in memory.'''

    def run_mclag_add(self, args, with_domain=True):
        import config.mclag as mclag
        config = copy.deepcopy(YANG_VALID_CONFIG)
        if with_domain:
            config['MCLAG_DOMAIN'] = {'1': dict(MCLAG_DOMAIN_1)}
        config_db = InMemoryConfigDB(config)
        with mock.patch('generic_config_updater.gu_common.get_config_db_as_json',
                        side_effect=lambda scope=None: copy.deepcopy(config_db.data)), \
                mock.patch('generic_config_updater.change_applier.get_config_db', return_value=config_db), \
                mock.patch('generic_config_updater.change_applier.time.sleep'), \
                mock.patch.object(mclag, 'ADHOC_VALIDATION', False):
            # Other test modules set mclag.ADHOC_VALIDATION to True and leave it set; pin the master
            # default so that only the YANG validation can reject the command.
            result = CliRunner().invoke(mclag.mclag.commands['add'], args, obj={'db': config_db})
        return result, config_db

    def test_cli_update_violating_yang_is_rejected(self):
        # config/mclag.py relies on YANG only (ADHOC_VALIDATION = False); source_ip must be an IPv4 address.
        result, config_db = self.run_mclag_add(['1', '12.1.1.300', '12.1.1.2', 'PortChannel0001'])

        assert result.exit_code != 0, result.output
        assert 'Given patch will produce invalid config' in result.output
        assert config_db.data['MCLAG_DOMAIN'] == {'1': MCLAG_DOMAIN_1}

    def test_cli_update_satisfying_yang_is_applied(self):
        result, config_db = self.run_mclag_add(['1', '12.1.1.3', '12.1.1.2', 'PortChannel0001'])

        assert result.exit_code == 0, result.output
        assert config_db.data['MCLAG_DOMAIN'] == {'1': dict(MCLAG_DOMAIN_1, source_ip='12.1.1.3')}

    def test_cli_new_entry_violating_yang_is_rejected(self):
        # MCLAG_DOMAIN domain_id range is 1..4095.
        result, config_db = self.run_mclag_add(['5000', '12.1.1.1', '12.1.1.2', 'PortChannel0001'],
                                               with_domain=False)

        assert result.exit_code != 0, result.output
        assert 'Given patch will produce invalid config' in result.output
        assert 'MCLAG_DOMAIN' not in config_db.data

    def test_cli_new_entry_in_new_table_is_applied(self):
        # The patch is add /MCLAG_DOMAIN {}, add /MCLAG_DOMAIN/100 {}, add /MCLAG_DOMAIN/100 {...}.
        # Applied op by op, it fails with JsonPointerException on jsonpatch >= 1.34; on 1.32/1.33,
        # which keep the op values by reference, it writes the entry three times (full, empty, full).
        result, config_db = self.run_mclag_add(['100', '12.1.1.1', '12.1.1.2', 'PortChannel0001'],
                                               with_domain=False)

        assert result.exit_code == 0, result.output
        assert config_db.data['MCLAG_DOMAIN'] == {'100': MCLAG_DOMAIN_1}
        assert config_db.writes == [('MCLAG_DOMAIN', '100', MCLAG_DOMAIN_1)]
