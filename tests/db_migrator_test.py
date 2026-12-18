import os
import pytest
import sys
import argparse
from unittest import mock
from deepdiff import DeepDiff
import json

from swsscommon.swsscommon import SonicV2Connector, SonicDBConfig
from sonic_py_common import device_info

from .mock_tables import dbconnector

import config.main as config
from utilities_common.constants import CONFIG_DB_SCHEMA_VERSION
from utilities_common.db import Db

test_path = os.path.dirname(os.path.abspath(__file__))
mock_db_path = os.path.join(test_path, "db_migrator_input")
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")
sys.path.insert(0, test_path)
sys.path.insert(0, modules_path)
sys.path.insert(0, scripts_path)



def get_sonic_version_info_mlnx():
    return {'asic_type': 'mellanox'}

def version_greater_than(v1, v2):
    # Return True when v1 is later than v2. Otherwise return False.
    if 'master' in v1:
        if 'master' in v2:
            # both are master versions, directly compare.
            return v1 > v2

        # v1 is master verson and v2 is not, v1 is higher
        return True

    if 'master' in v2:
        # v2 is master version and v1 is not.
        return False

    s1 = v1.split('_')
    s2 = v2.split('_')
    if len(s1) == 3:
        # new format version_<barnch>_<ver>
        if len(s2) == 3:
            # Both are new format version string
            return v1 > v2
        return True

    if len(s2) == 3:
        # v2 is new format and v1 is old format.
        return False

    # Both are old format version_a_b_c
    return v1 > v2


def advance_version_for_expected_database(migrated_db, expected_db, last_interested_version):
    # In case there are new db versions greater than the latest one that mellanox buffer migrator is interested,
    # we just advance the database version in the expected database to make the test pass
    expected_dbversion = expected_db.get_entry('VERSIONS', 'DATABASE')
    dbmgtr_dbversion = migrated_db.get_entry('VERSIONS', 'DATABASE')
    if expected_dbversion and dbmgtr_dbversion:
        if expected_dbversion['VERSION'] == last_interested_version and version_greater_than(dbmgtr_dbversion['VERSION'], expected_dbversion['VERSION']):
            expected_dbversion['VERSION'] = dbmgtr_dbversion['VERSION']
            expected_db.set_entry('VERSIONS', 'DATABASE', expected_dbversion)


class TestVersionComparison(object):
    @classmethod
    def setup_class(cls):
        cls.version_comp_list = [
                                  # Old format v.s old format
                                  {'v1': 'version_1_0_1', 'v2': 'version_1_0_2', 'result': False},
                                  {'v1': 'version_1_0_2', 'v2': 'version_1_0_1', 'result': True},
                                  {'v1': 'version_1_0_1', 'v2': 'version_2_0_1', 'result': False},
                                  {'v1': 'version_2_0_1', 'v2': 'version_1_0_1', 'result': True},
                                  # New format v.s old format
                                  {'v1': 'version_1_0_1', 'v2': 'version_202311_01', 'result': False},
                                  {'v1': 'version_202311_01', 'v2': 'version_1_0_1', 'result': True},
                                  {'v1': 'version_1_0_1', 'v2': 'version_master_01', 'result': False},
                                  {'v1': 'version_master_01', 'v2': 'version_1_0_1', 'result': True},
                                  # New format v.s new format
                                  {'v1': 'version_202311_01', 'v2': 'version_202311_02', 'result': False},
                                  {'v1': 'version_202311_02', 'v2': 'version_202311_01', 'result': True},
                                  {'v1': 'version_202305_01', 'v2': 'version_202311_01', 'result': False},
                                  {'v1': 'version_202311_01', 'v2': 'version_202305_01', 'result': True},
                                  {'v1': 'version_202405_01', 'v2': 'version_202411_02', 'result': False},
                                  {'v1': 'version_202411_02', 'v2': 'version_202405_01', 'result': True},
                                  {'v1': 'version_202411_02', 'v2': 'version_202505_01', 'result': False},
                                  {'v1': 'version_202505_01', 'v2': 'version_202411_02', 'result': True},
                                  {'v1': 'version_202505_01', 'v2': 'version_202511_01', 'result': False},
                                  {'v1': 'version_202511_01', 'v2': 'version_202505_01', 'result': True},
                                  {'v1': 'version_202511_01', 'v2': 'version_master_01', 'result': False},
                                  {'v1': 'version_202411_02', 'v2': 'version_master_01', 'result': False},
                                  {'v1': 'version_202311_01', 'v2': 'version_master_01', 'result': False},
                                  {'v1': 'version_master_01', 'v2': 'version_202311_01', 'result': True},
                                  {'v1': 'version_master_01', 'v2': 'version_master_02', 'result': False},
                                  {'v1': 'version_master_02', 'v2': 'version_master_01', 'result': True},
                                ]

    def test_version_comparison(self):
        for rec in self.version_comp_list:
            assert version_greater_than(rec['v1'], rec['v2']) == rec['result'], 'test failed: {}'.format(rec)


class TestMellanoxBufferMigrator(object):
    @classmethod
    def setup_class(cls):
        cls.config_db_tables_to_verify = ['BUFFER_POOL', 'BUFFER_PROFILE', 'BUFFER_PG', 'DEFAULT_LOSSLESS_BUFFER_PARAMETER', 'LOSSLESS_TRAFFIC_PATTERN', 'VERSIONS', 'DEVICE_METADATA']
        cls.appl_db_tables_to_verify = ['BUFFER_POOL_TABLE:*', 'BUFFER_PROFILE_TABLE:*', 'BUFFER_PG_TABLE:*', 'BUFFER_QUEUE:*', 'BUFFER_PORT_INGRESS_PROFILE_LIST:*', 'BUFFER_PORT_EGRESS_PROFILE_LIST:*']
        cls.warm_reboot_from_version = 'version_1_0_6'
        cls.warm_reboot_to_version = 'version_3_0_3'

        cls.version_list = ['version_1_0_1', 'version_1_0_2', 'version_1_0_3', 'version_1_0_4', 'version_1_0_5', 'version_1_0_6', 'version_3_0_0', 'version_3_0_3']


    def make_db_name_by_sku_topo_version(self, sku, topo, version):
        return sku + '-' + topo + '-' + version

    def mock_dedicated_config_db(self, filename):
        jsonfile = os.path.join(mock_db_path, 'config_db', filename)
        dbconnector.dedicated_dbs['CONFIG_DB'] = jsonfile
        db = Db()
        return db

    def mock_dedicated_state_db(self):
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db')

    def mock_dedicated_appl_db(self, filename):
        jsonfile = os.path.join(mock_db_path, 'appl_db', filename)
        dbconnector.dedicated_dbs['APPL_DB'] = jsonfile
        appl_db = SonicV2Connector(host='127.0.0.1')
        appl_db.connect(appl_db.APPL_DB)
        return appl_db

    def clear_dedicated_mock_dbs(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = None
        dbconnector.dedicated_dbs['STATE_DB'] = None
        dbconnector.dedicated_dbs['APPL_DB'] = None

    def check_config_db(self, result, expected, tables_to_verify=None):
        if not tables_to_verify:
            tables_to_verify = self.config_db_tables_to_verify
        for table in tables_to_verify:
            assert result.get_table(table) == expected.get_table(table)

    def check_appl_db(self, result, expected):
        for table in self.appl_db_tables_to_verify:
            keys = expected.keys(expected.APPL_DB, table)
            assert keys == result.keys(result.APPL_DB, table)
            if keys is None:
                continue
            for key in keys:
                assert expected.get_all(expected.APPL_DB, key) == result.get_all(result.APPL_DB, key)

    @pytest.mark.parametrize('scenario',
                             ['empty-config',
                              'empty-config-with-device-info-generic',
                              'empty-config-with-device-info-traditional',
                              'empty-config-with-device-info-nvidia',
                              'non-default-config',
                              'non-default-xoff',
                              'non-default-lossless-profile-in-pg',
                              'non-default-lossy-profile-in-pg',
                              'non-default-pg',
                              # An explicit buffer_model=dynamic must survive migration on any SKU for which
                              # dynamic is not the default-traditional model, ie. non "Mellanox-" prefixed SKUs
                              # and the SKUs listed in mellanox_buffer_migrator.dynamic_model_skus.
                              'non-default-config-dynamic-acs',
                              'non-default-config-dynamic-nvidia',
                              # A "Mellanox-" prefixed SKU outside that list is still forced to traditional
                              'non-default-config-dynamic-mellanox',
                              'non-default-config-traditional-acs'
                             ])
    def test_mellanox_buffer_migrator_negative_cold_reboot(self, scenario):
        db_before_migrate = scenario + '-input'
        db_after_migrate = scenario + '-expected'
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        db = self.mock_dedicated_config_db(db_before_migrate)
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        expected_db = self.mock_dedicated_config_db(db_after_migrate)
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, self.version_list[-1])
        self.check_config_db(dbmgtr.configDB, expected_db.cfgdb)
        assert not dbmgtr.mellanox_buffer_migrator.is_buffer_config_default

    @pytest.mark.parametrize('sku_version',
                             [('ACS-MSN2700', 'version_1_0_1'),
                              ('Mellanox-SN2700', 'version_1_0_1'),
                              ('Mellanox-SN2700-Single-Pool', 'version_1_0_4'),
                              ('Mellanox-SN2700-C28D8', 'version_1_0_1'),
                              ('Mellanox-SN2700-C28D8-Single-Pool', 'version_1_0_4'),
                              ('Mellanox-SN2700-D48C8', 'version_1_0_1'),
                              ('Mellanox-SN2700-D48C8-Single-Pool', 'version_1_0_4'),
                              ('Mellanox-SN2700-D40C8S8', 'version_1_0_5'),
                              ('ACS-MSN3700', 'version_1_0_2'),
                              ('ACS-MSN3800', 'version_1_0_5'),
                              ('Mellanox-SN3800-C64', 'version_1_0_5'),
                              ('Mellanox-SN3800-D112C8', 'version_1_0_5'),
                              ('Mellanox-SN3800-D24C52', 'version_1_0_5'),
                              ('Mellanox-SN3800-D28C50', 'version_1_0_5'),
                              ('ACS-MSN4700', 'version_1_0_4')
                             ])
    @pytest.mark.parametrize('topo', ['t0', 't1'])
    def test_mellanox_buffer_migrator_for_cold_reboot(self, sku_version, topo):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        sku, start_version = sku_version
        version = start_version
        start_index = self.version_list.index(start_version)

        # start_version represents the database version from which the SKU is supported
        # For each SKU,
        # migration from any version between start_version and the current version (inclusive) to the current version will be verified
        for version in self.version_list[start_index:]:
            _ = self.mock_dedicated_config_db(self.make_db_name_by_sku_topo_version(sku, topo, version))
            import db_migrator
            dbmgtr = db_migrator.DBMigrator(None)
            dbmgtr.migrate()

            # Eventually, the config db should be migrated to the latest version
            expected_db = self.mock_dedicated_config_db(self.make_db_name_by_sku_topo_version(sku, topo, self.version_list[-1]))
            advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, self.version_list[-1])
            self.check_config_db(dbmgtr.configDB, expected_db.cfgdb)
            assert dbmgtr.mellanox_buffer_migrator.is_buffer_config_default

        self.clear_dedicated_mock_dbs()

    def mellanox_buffer_migrator_warm_reboot_runner(self, input_config_db, input_appl_db, expected_config_db, expected_appl_db, is_buffer_config_default_expected):
        expected_config_db = self.mock_dedicated_config_db(expected_config_db)
        expected_appl_db = self.mock_dedicated_appl_db(expected_appl_db)
        self.mock_dedicated_state_db()
        _ = self.mock_dedicated_config_db(input_config_db)
        _ = self.mock_dedicated_appl_db(input_appl_db)

        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        advance_version_for_expected_database(dbmgtr.configDB, expected_config_db.cfgdb, self.version_list[-1])
        assert dbmgtr.mellanox_buffer_migrator.is_buffer_config_default == is_buffer_config_default_expected
        self.check_config_db(dbmgtr.configDB, expected_config_db.cfgdb)
        self.check_appl_db(dbmgtr.appDB, expected_appl_db)

        self.clear_dedicated_mock_dbs()

    @pytest.mark.parametrize('sku',
                             ['ACS-MSN2700',
                              'Mellanox-SN2700', 'Mellanox-SN2700-Single-Pool', 'Mellanox-SN2700-C28D8', 'Mellanox-SN2700-C28D8-Single-Pool',
                              'Mellanox-SN2700-D48C8', 'Mellanox-SN2700-D48C8-Single-Pool',
                              'Mellanox-SN2700-D40C8S8',
                              'ACS-MSN3700',
                              'ACS-MSN3800',
                              'Mellanox-SN3800-C64',
                              'Mellanox-SN3800-D112C8',
                              'Mellanox-SN3800-D24C52',
                              'Mellanox-SN3800-D28C50',
                              'ACS-MSN4700'
                             ])
    @pytest.mark.parametrize('topo', ['t0', 't1'])
    def test_mellanox_buffer_migrator_for_warm_reboot(self, sku, topo):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        # Eventually, the config db should be migrated to the latest version
        expected_db_name = self.make_db_name_by_sku_topo_version(sku, topo, self.warm_reboot_to_version)
        input_db_name = self.make_db_name_by_sku_topo_version(sku, topo, self.warm_reboot_from_version)
        self.mellanox_buffer_migrator_warm_reboot_runner(input_db_name, input_db_name, expected_db_name, expected_db_name, True)

    def test_mellanox_buffer_migrator_negative_nondefault_for_warm_reboot(self):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        expected_config_db = 'non-default-config-expected'
        expected_appl_db = 'non-default-expected'
        input_config_db = 'non-default-config-input'
        input_appl_db = 'non-default-input'
        self.mellanox_buffer_migrator_warm_reboot_runner(input_config_db, input_appl_db, expected_config_db, expected_appl_db, False)

    def test_mellanox_buffer_migrator_dynamic_preserved_for_warm_reboot(self):
        """
        mlnx_flush_new_buffer_configuration is reached from the warm reboot path as well,
        verify the explicit buffer_model=dynamic is preserved there too
        """
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        expected_config_db = 'non-default-config-dynamic-acs-expected'
        expected_appl_db = 'non-default-expected'
        input_config_db = 'non-default-config-dynamic-acs-input'
        input_appl_db = 'non-default-input'
        self.mellanox_buffer_migrator_warm_reboot_runner(input_config_db,
                                                         input_appl_db,
                                                         expected_config_db,
                                                         expected_appl_db,
                                                         is_buffer_config_default_expected=False)

    @pytest.mark.parametrize('buffer_model', ['traditional', 'dynamic'])
    @pytest.mark.parametrize('ingress_pools', ['double-pools', 'single-pool'])
    def test_mellanox_buffer_reclaiming(self, buffer_model, ingress_pools):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        db_before_migrate = 'reclaiming-buffer-' + buffer_model + '-' + ingress_pools + '-input'
        db_after_migrate = 'reclaiming-buffer-' + buffer_model + '-' + ingress_pools + '-expected'

        db = self.mock_dedicated_config_db(db_before_migrate)
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        expected_db = self.mock_dedicated_config_db(db_after_migrate)
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_3_0_3')
        tables_to_verify = self.config_db_tables_to_verify
        tables_to_verify.extend(['BUFFER_QUEUE', 'BUFFER_PORT_INGRESS_PROFILE_LIST', 'BUFFER_PORT_EGRESS_PROFILE_LIST'])
        self.check_config_db(dbmgtr.configDB, expected_db.cfgdb, tables_to_verify)

    def test_mellanox_buffer_reclaiming_warm_reboot(self):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        input_db_name = 'reclaiming-buffer-warmreboot-input'
        expected_db_name = 'reclaiming-buffer-warmreboot-expected'
        self.mellanox_buffer_migrator_warm_reboot_runner(input_db_name, input_db_name, expected_db_name,expected_db_name, True)


class TestAutoNegMigrator(object):


    def test_port_autoneg_migrator(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'port-an-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()

        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'port-an-expected')
        expected_db = Db()
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_3_0_1')

        assert dbmgtr.configDB.get_table('PORT') == expected_db.cfgdb.get_table('PORT')
        assert dbmgtr.configDB.get_table('VERSIONS') == expected_db.cfgdb.get_table('VERSIONS')

class TestInitConfigMigrator(object):


    def test_init_config_feature_migration(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'feature-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'feature-expected')
        expected_db = Db()

        resulting_table = dbmgtr.configDB.get_table('FEATURE')
        expected_table = expected_db.cfgdb.get_table('FEATURE')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

        assert not expected_db.cfgdb.get_table('CONTAINER_FEATURE')

class TestLacpKeyMigrator(object):


    def test_lacp_key_migrator(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'portchannel-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'portchannel-expected')
        expected_db = Db()
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_3_0_2')

        assert dbmgtr.configDB.get_table('PORTCHANNEL') == expected_db.cfgdb.get_table('PORTCHANNEL')
        assert dbmgtr.configDB.get_table('VERSIONS') == expected_db.cfgdb.get_table('VERSIONS')

class TestDnsNameserverMigrator(object):


    def test_dns_nameserver_migrator(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns-nameserver-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        # Set config_src_data to DNS_NAMESERVERS
        dbmgtr.config_src_data = {
            'DNS_NAMESERVER': {
                '1.1.1.1': {},
                '2001:1001:110:1001::1': {}
            }
        }
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns-nameserver-expected')
        expected_db = Db()
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_202411_02')
        resulting_keys = dbmgtr.configDB.keys(dbmgtr.configDB.CONFIG_DB, 'DNS_NAMESERVER*')
        expected_keys = expected_db.cfgdb.keys(expected_db.cfgdb.CONFIG_DB, 'DNS_NAMESERVER*')

        diff = DeepDiff(resulting_keys, expected_keys, ignore_order=True)
        assert not diff

class TestQosDBFieldValueReferenceRemoveMigrator(object):
    @classmethod
    def setup_class(cls):
        cls.config_db_tables_to_verify = ['QUEUE', 'PORT_QOS_MAP', 'BUFFER_PROFILE', 'BUFFER_PG', 'BUFFER_PORT_INGRESS_PROFILE_LIST', 'BUFFER_PORT_EGRESS_PROFILE_LIST', 'VERSIONS']
        cls.appl_db_tables_to_verify = ['BUFFER_PROFILE_TABLE:*', 'BUFFER_PG_TABLE:*', 'BUFFER_QUEUE_TABLE:*', 'BUFFER_PORT_INGRESS_PROFILE_LIST_TABLE:*', 'BUFFER_PORT_EGRESS_PROFILE_LIST_TABLE:*']


    def mock_dedicated_config_db(self, filename):
        jsonfile = os.path.join(mock_db_path, 'config_db', filename)
        dbconnector.dedicated_dbs['CONFIG_DB'] = jsonfile
        db = Db()
        return db

    def mock_dedicated_appl_db(self, filename):
        jsonfile = os.path.join(mock_db_path, 'appl_db', filename)
        dbconnector.dedicated_dbs['APPL_DB'] = jsonfile
        appl_db = SonicV2Connector(host='127.0.0.1')
        appl_db.connect(appl_db.APPL_DB)
        return appl_db

    def clear_dedicated_mock_dbs(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = None
        dbconnector.dedicated_dbs['APPL_DB'] = None

    def check_config_db(self, result, expected):
        for table in self.config_db_tables_to_verify:
            assert result.get_table(table) == expected.get_table(table)

    def check_appl_db(self, result, expected):
        for table in self.appl_db_tables_to_verify:
            keys = expected.keys(expected.APPL_DB, table)
            if keys is None:
                continue
            for key in keys:
                assert expected.get_all(expected.APPL_DB, key) == result.get_all(result.APPL_DB, key)

    def test_qos_buffer_migrator_for_cold_reboot(self):
        db_before_migrate = 'qos_tables_db_field_value_reference_format_3_0_1'
        db_after_migrate = 'qos_tables_db_field_value_reference_format_3_0_3'
        db = self.mock_dedicated_config_db(db_before_migrate)
        _ = self.mock_dedicated_appl_db(db_before_migrate)
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        expected_db = self.mock_dedicated_config_db(db_after_migrate)
        expected_appl_db = self.mock_dedicated_appl_db(db_after_migrate)
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_3_0_3')

        self.check_config_db(dbmgtr.configDB, expected_db.cfgdb)
        self.check_appl_db(dbmgtr.appDB, expected_appl_db)
        self.clear_dedicated_mock_dbs()


class TestPfcEnableMigrator(object):


    def test_pfc_enable_migrator(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'qos_map_table_input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'qos_map_table_expected')
        expected_db = Db()

        resulting_table = dbmgtr.configDB.get_table('PORT_QOS_MAP')
        expected_table = expected_db.cfgdb.get_table('PORT_QOS_MAP')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

class TestGlobalDscpToTcMapMigrator(object):


    def test_global_dscp_to_tc_map_migrator(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'qos_map_table_global_input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.asic_type = "broadcom"
        dbmgtr.hwsku = "vs"
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'qos_map_table_global_expected')
        expected_db = Db()

        resulting_table = dbmgtr.configDB.get_table('PORT_QOS_MAP')
        expected_table = expected_db.cfgdb.get_table('PORT_QOS_MAP')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

        # Check port_qos_map|global is not generated on mellanox asic
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'qos_map_table_global_input')
        dbmgtr_mlnx = db_migrator.DBMigrator(None)
        dbmgtr_mlnx.asic_type = "mellanox"
        dbmgtr_mlnx.hwsku = "vs"
        dbmgtr_mlnx.migrate()
        resulting_table = dbmgtr_mlnx.configDB.get_table('PORT_QOS_MAP')
        assert resulting_table == {}

class TestMoveLoggerTablesInWarmUpgrade(object):


    def mock_dedicated_loglevel_db(self, filename):
        jsonfile = os.path.join(mock_db_path, 'loglevel_db', filename)
        dbconnector.dedicated_dbs['LOGLEVEL_DB'] = jsonfile
        loglevel_db = SonicV2Connector(host='127.0.0.1')
        loglevel_db.connect(loglevel_db.LOGLEVEL_DB)
        return loglevel_db

    def test_move_logger_tables_in_warm_upgrade(self):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx

        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'logger_tables_input')
        dbconnector.dedicated_dbs['LOGLEVEL_DB'] = os.path.join(mock_db_path, 'loglevel_db', 'logger_tables_input')
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db')

        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()

        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'logger_tables_expected')
        dbconnector.dedicated_dbs['LOGLEVEL_DB'] = os.path.join(mock_db_path, 'loglevel_db', 'logger_tables_expected')

        expected_db = Db()

        resulting_table = dbmgtr.configDB.get_table('LOGGER')
        expected_table = expected_db.cfgdb.get_table('LOGGER')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

class TestFastRebootTableModification(object):


    def mock_dedicated_state_db(self):
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db')

    def test_rename_fast_reboot_table_check_enable(self):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'fast_reboot_input')
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'empty-config-input')

        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()

        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'fast_reboot_expected')
        expected_db = SonicV2Connector(host='127.0.0.1')
        expected_db.connect(expected_db.STATE_DB)

        resulting_table = dbmgtr.stateDB.get_all(dbmgtr.stateDB.STATE_DB, 'FAST_RESTART_ENABLE_TABLE|system')
        expected_table = expected_db.get_all(expected_db.STATE_DB, 'FAST_RESTART_ENABLE_TABLE|system')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

    def test_ignore_rename_fast_reboot_table(self):
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'fast_reboot_upgrade_from_202205')
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'empty-config-input')

        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()

        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'fast_reboot_upgrade_from_202205')
        expected_db = SonicV2Connector(host='127.0.0.1')
        expected_db.connect(expected_db.STATE_DB)

        resulting_table = dbmgtr.stateDB.get_all(dbmgtr.stateDB.STATE_DB, 'FAST_RESTART_ENABLE_TABLE|system')
        expected_table = expected_db.get_all(expected_db.STATE_DB, 'FAST_RESTART_ENABLE_TABLE|system')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

class TestWarmUpgrade_to_2_0_2(object):


    def test_warm_upgrade_to_2_0_2(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'cross_branch_upgrade_to_version_2_0_2_input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'cross_branch_upgrade_to_version_2_0_2_expected')
        expected_db = Db()

        new_tables = ["RESTAPI", "CONSOLE_SWITCH"]
        for table in new_tables:
            resulting_table = dbmgtr.configDB.get_table(table)
            expected_table = expected_db.cfgdb.get_table(table)
            if table == "RESTAPI":
                # for RESTAPI - just make sure if the new fields are added, and ignore values match
                # values are ignored as minigraph parser is expected to generate different
                # results for cert names based on the project specific config.
                diff = set(resulting_table.get("certs").keys()) != set(expected_table.get("certs").keys())
            else:
                diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
            assert not diff

        target_routing_mode_result = dbmgtr.configDB.get_table("DEVICE_METADATA")['localhost']['docker_routing_config_mode']
        target_routing_mode_expected = expected_db.cfgdb.get_table("DEVICE_METADATA")['localhost']['docker_routing_config_mode']
        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert target_routing_mode_result == target_routing_mode_expected,\
            "After migration: {}. Expected after migration: {}".format(
                target_routing_mode_result, target_routing_mode_expected)

    def test_warm_upgrade__without_mg_to_2_0_2(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'cross_branch_upgrade_to_version_2_0_2_input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        # set config_src_data to None to mimic the missing minigraph.xml scenario
        dbmgtr.config_src_data = None
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'cross_branch_upgrade_without_mg_2_0_2_expected.json')
        expected_db = Db()

        new_tables = ["RESTAPI", "CONSOLE_SWITCH"]
        for table in new_tables:
            resulting_table = dbmgtr.configDB.get_table(table)
            expected_table = expected_db.cfgdb.get_table(table)
            print(resulting_table)
            diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
            assert not diff

class Test_Migrate_Loopback(object):


    def test_migrate_loopback_int(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'loopback_interface_migrate_from_1_0_1_input')
        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'loopback_interface_migrate_from_1_0_1_input')

        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'loopback_interface_migrate_from_1_0_1_expected')
        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'loopback_interface_migrate_from_1_0_1_expected')
        expected_db = Db()

        # verify migrated configDB
        resulting_table = dbmgtr.configDB.get_table("LOOPBACK_INTERFACE")
        expected_table = expected_db.cfgdb.get_table("LOOPBACK_INTERFACE")
        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

        # verify migrated appDB
        expected_appl_db = SonicV2Connector(host='127.0.0.1')
        expected_appl_db.connect(expected_appl_db.APPL_DB)
        expected_keys = expected_appl_db.keys(expected_appl_db.APPL_DB, "INTF_TABLE:*")
        expected_keys.sort()
        resulting_keys = dbmgtr.appDB.keys(dbmgtr.appDB.APPL_DB, "INTF_TABLE:*")
        resulting_keys.sort()
        assert expected_keys == resulting_keys
        for key in expected_keys:
            resulting_keys = dbmgtr.appDB.get_all(dbmgtr.appDB.APPL_DB, key)
            expected_keys = expected_appl_db.get_all(expected_appl_db.APPL_DB, key)
            diff = DeepDiff(resulting_keys, expected_keys, ignore_order=True)
            assert not diff

class TestWarmUpgrade_T0_EdgeZoneAggregator(object):


    def test_warm_upgrade_t0_edgezone_aggregator_diff_cable_length(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'sample-t0-edgezoneagg-config-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'sample-t0-edgezoneagg-config-output')
        expected_db = Db()

        resulting_table = dbmgtr.configDB.get_table('CABLE_LENGTH')
        expected_table = expected_db.cfgdb.get_table('CABLE_LENGTH')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

    def test_warm_upgrade_t0_edgezone_aggregator_same_cable_length(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'sample-t0-edgezoneagg-config-same-cable-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'sample-t0-edgezoneagg-config-same-cable-output')
        expected_db = Db()

        resulting_table = dbmgtr.configDB.get_table('CABLE_LENGTH')
        expected_table = expected_db.cfgdb.get_table('CABLE_LENGTH')

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff


class TestFastUpgrade_to_4_0_3(object):
    @classmethod
    def setup_class(cls):
        cls.config_db_tables_to_verify = ['FLEX_COUNTER_TABLE']
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'fast_reboot_upgrade')


    def mock_dedicated_config_db(self, filename):
        jsonfile = os.path.join(mock_db_path, 'config_db', filename)
        dbconnector.dedicated_dbs['CONFIG_DB'] = jsonfile
        db = Db()
        return db

    def check_config_db(self, result, expected):
        for table in self.config_db_tables_to_verify:
            assert result.get_table(table) == expected.get_table(table)

    def test_fast_reboot_upgrade_to_4_0_3(self):
        db_before_migrate = 'cross_branch_upgrade_to_4_0_3_input'
        db_after_migrate = 'cross_branch_upgrade_to_4_0_3_expected'
        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        db = self.mock_dedicated_config_db(db_before_migrate)
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        expected_db = self.mock_dedicated_config_db(db_after_migrate)
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_4_0_3')
        assert not self.check_config_db(dbmgtr.configDB, expected_db.cfgdb)
        assert dbmgtr.CURRENT_VERSION == expected_db.cfgdb.get_entry('VERSIONS', 'DATABASE')['VERSION'], '{} {}'.format(dbmgtr.CURRENT_VERSION, dbmgtr.get_version())


class TestSflowSampleDirectionMigrator(object):


    def test_sflow_migrator(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'sflow_table_input')
        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'sflow_table_input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'sflow_table_expected')
        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'sflow_table_expected')
        expected_db = Db()

        # verify migrated config DB
        resulting_table = dbmgtr.configDB.get_table('SFLOW')
        expected_table = expected_db.cfgdb.get_table('SFLOW')
        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

        resulting_table = dbmgtr.configDB.get_table('SFLOW_SESSION')
        expected_table = expected_db.cfgdb.get_table('SFLOW_SESSION')
        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

        # verify migrated appDB
        expected_appl_db = SonicV2Connector(host='127.0.0.1')
        expected_appl_db.connect(expected_appl_db.APPL_DB)


        expected_keys = expected_appl_db.keys(expected_appl_db.APPL_DB, "SFLOW_TABLE:global")
        expected_keys.sort()
        resulting_keys = dbmgtr.appDB.keys(dbmgtr.appDB.APPL_DB, "SFLOW_TABLE:global")
        resulting_keys.sort()
        for key in expected_keys:
            resulting_keys = dbmgtr.appDB.get_all(dbmgtr.appDB.APPL_DB, key)
            expected_keys = expected_appl_db.get_all(expected_appl_db.APPL_DB, key)
            diff = DeepDiff(resulting_keys, expected_keys, ignore_order=True)
            assert not diff

        expected_keys = expected_appl_db.keys(expected_appl_db.APPL_DB, "SFLOW_SESSION_TABLE:*")
        expected_keys.sort()
        resulting_keys = dbmgtr.appDB.keys(dbmgtr.appDB.APPL_DB, "SFLOW_SESSION_TABLE:*")
        resulting_keys.sort()
        assert expected_keys == resulting_keys
        for key in expected_keys:
            resulting_keys = dbmgtr.appDB.get_all(dbmgtr.appDB.APPL_DB, key)
            expected_keys = expected_appl_db.get_all(expected_appl_db.APPL_DB, key)
            diff = DeepDiff(resulting_keys, expected_keys, ignore_order=True)
            assert not diff


class TestConfigSourceSelection(object):
    @pytest.fixture(autouse=True)
    def single_asic_environment(self, tmp_path, monkeypatch):
        import db_migrator

        monkeypatch.setattr(dbconnector, "dedicated_dbs", {})
        monkeypatch.setattr(db_migrator.device_info, "hw_info_dict", {}, raising=False)
        monkeypatch.setattr(db_migrator.device_info, "hwsku_info", None, raising=False)
        monkeypatch.setattr(db_migrator.device_info, "get_sonic_version_info", lambda: {"asic_type": "broadcom"})
        monkeypatch.setattr(db_migrator, "GOLDEN_NATIVE_MARKER", str(tmp_path / "native-marker"))
        monkeypatch.setattr(db_migrator.multi_asic, "is_multi_asic", lambda: False)

    @staticmethod
    def _write_json(filename, data):
        with open(filename, 'w') as config_file:
            json.dump(data, config_file)

    @pytest.mark.parametrize("namespace", [None, ""])
    @pytest.mark.parametrize("source,marker_enabled", [
        ("auto", True), ("golden", False), ("golden", True), ("config-db", False), ("config-db", True)
    ])
    def test_native_constructor_does_not_wait_for_config_db_init(
            self, tmp_path, monkeypatch, namespace, source, marker_enabled):
        import db_migrator

        if marker_enabled:
            (tmp_path / "native-marker").touch()
        selected = {"DEVICE_METADATA": {"localhost": {"hostname": "selected", "hwsku": "test"}}}
        golden = tmp_path / "golden.json"
        self._write_json(golden, selected)
        config_db = mock.Mock(spec=db_migrator.ConfigDBConnector)
        config_db.get_config.return_value = selected
        config_db.get_table.side_effect = lambda table: selected.get(table, {})
        config_db.get_redis_client.return_value.get.return_value = None

        with mock.patch.object(db_migrator, 'ConfigDBConnector', return_value=config_db), \
                mock.patch.object(db_migrator.device_info, 'ConfigDBConnector', return_value=config_db), \
                mock.patch.object(db_migrator, 'SonicV2Connector'), \
                mock.patch.object(db_migrator.device_info, 'get_platform', return_value="test") as platform, \
                mock.patch.object(db_migrator.device_info, 'get_sonic_version_info',
                                  return_value={"asic_type": "broadcom"}):
            migrator = db_migrator.DBMigrator(
                namespace, config_source=source,
                config_source_file=str(golden) if source == "golden" else None
            )

        config_db.connect.assert_not_called()
        platform.assert_called_once_with(config_db=None)
        assert migrator.platform == "test"
        assert config_db.get_redis_client('CONFIG_DB').get('CONFIG_DB_INITIALIZED') is None
        config_db.set.assert_not_called()
        config_db.set_entry.assert_not_called()

    @pytest.mark.parametrize("source,version", [
        ("config-db", CONFIG_DB_SCHEMA_VERSION), ("golden", "version_1_0_6"), ("config-db", "version_1_0_6"),
    ])
    @pytest.mark.parametrize("synchronous_mode", [None, "enable", "disable"])
    def test_native_current_and_historical_migration(
            self, tmp_path, monkeypatch, source, version, synchronous_mode):
        import db_migrator

        metadata = {"hostname": "selected", "hwsku": "test", "buffer_model": "dynamic"}
        if synchronous_mode is not None:
            metadata["synchronous_mode"] = synchronous_mode
        selected = {"DEVICE_METADATA": {"localhost": metadata}, "PORTCHANNEL": {"PortChannel01": {"lacp_key": "42"}}}
        selected["VERSIONS"] = {"DATABASE": {"VERSION": version}}
        reference = tmp_path / "input.json"
        init = tmp_path / "init.json"
        self._write_json(reference, {"DEVICE_METADATA": {"localhost": {
            "hostname": "reference", "synchronous_mode": "enable", "buffer_model": "traditional",
        }}})
        self._write_json(init, {
            "DEVICE_METADATA": {"localhost": {"hostname": "selected"}},
            "VERSIONS": {"DATABASE": {"VERSION": CONFIG_DB_SCHEMA_VERSION}},
        })
        db_dir = tmp_path / "MockDB"
        db_dir.mkdir()
        for table in ('CONFIG_DB', 'APPL_DB', 'STATE_DB', 'LOGLEVEL_DB'):
            monkeypatch.setitem(dbconnector.dedicated_dbs, table, str(db_dir / table))
        self._write_json(db_dir / "config_db.json", {
            f"{table}|{key}": fields for table, rows in selected.items() for key, fields in rows.items()
        })

        with mock.patch.object(db_migrator.device_info, 'get_platform_info', return_value={"platform": "test"}), \
                mock.patch.object(db_migrator.device_info, 'get_platform', return_value="test"), \
                mock.patch.object(db_migrator.device_info, 'get_sonic_version_info',
                                  return_value={"asic_type": "broadcom"}):
            migrator = db_migrator.DBMigrator(
                None, config_source=source, init_config_file=str(init),
                config_source_file=str(reference) if source == "golden" else None
            )
        assert migrator.configDB.get_entry('DEVICE_METADATA', 'localhost') == metadata
        assert migrator.get_version() == version
        migrator.migrate()

        assert migrator.get_version() == migrator.CURRENT_VERSION
        result = migrator.configDB.get_entry('DEVICE_METADATA', 'localhost')
        historical = version != CONFIG_DB_SCHEMA_VERSION
        assert result["hostname"] == "selected"
        assert result["buffer_model"] == ("traditional" if historical else "dynamic")
        channel = migrator.configDB.get_entry('PORTCHANNEL', 'PortChannel01')
        assert channel["lacp_key"] == ("auto" if historical else "42")
        if synchronous_mode is None:
            assert 'synchronous_mode' not in result
            client = migrator.configDB.get_redis_client(migrator.configDB.CONFIG_DB)
            assert client.hget('DEVICE_METADATA|localhost', 'synchronous_mode') is None
        else:
            assert result['synchronous_mode'] == synchronous_mode

    @pytest.mark.parametrize("namespace", [None, ""])
    @pytest.mark.parametrize("source,marker_enabled", [
        ("auto", True), ("config-db", True), ("config-db", False)
    ])
    def test_loaded_source_preserves_selected_config(self, tmp_path, namespace, source, marker_enabled):
        import db_migrator

        marker = tmp_path / "golden_config_native_enabled"
        if marker_enabled:
            marker.touch()
        selected = {
            "DEVICE_METADATA": {"localhost": {"hostname": "selected", "routing_config_mode": "unified"}},
            "VLAN_MEMBER": {("Vlan1000", "Ethernet0"): {"tagging_mode": "untagged"}},
            "ACL_TABLE": {"DATAACL": {"ports": ["Ethernet0"]}},
        }
        config_db = mock.Mock()

        def read_connected_config():
            config_db.db_connect.assert_called_once_with('CONFIG_DB')
            return selected

        config_db.get_config.side_effect = read_connected_config
        with mock.patch.object(db_migrator, 'GOLDEN_NATIVE_MARKER', str(marker)), \
                mock.patch.object(db_migrator.multi_asic, 'is_multi_asic', return_value=False), \
                mock.patch.object(db_migrator, 'ConfigDBConnector', side_effect=[config_db, mock.Mock()]), \
                mock.patch.object(db_migrator.device_info, 'get_sonic_version_info',
                                  return_value={"asic_type": "broadcom"}), \
                mock.patch.object(db_migrator.DBMigrator, '_load_golden_config') as load_gold, \
                mock.patch.object(db_migrator, 'parse_xml') as parse_xml:
            dbmgtr = db_migrator.DBMigrator(namespace, config_source=source)

        assert dbmgtr.config_source == 'config-db'
        assert dbmgtr.config_src_data == selected
        selected["DEVICE_METADATA"]["localhost"]["routing_config_mode"] = "split"
        selected["ACL_TABLE"]["DATAACL"]["ports"].append("Ethernet4")
        assert dbmgtr.config_src_data["DEVICE_METADATA"]["localhost"]["routing_config_mode"] == "unified"
        assert dbmgtr.config_src_data["ACL_TABLE"]["DATAACL"]["ports"] == ["Ethernet0"]
        assert ("Vlan1000", "Ethernet0") in dbmgtr.config_src_data["VLAN_MEMBER"]
        config_db.set_entry.assert_not_called()
        load_gold.assert_not_called()
        parse_xml.assert_not_called()

    @pytest.mark.parametrize("namespace,multi_asic_device", [("asic0", False), (None, True), ("", True)])
    @pytest.mark.parametrize("source,marker_enabled", [
        ("auto", True), ("golden", False), ("golden", True), ("config-db", False), ("config-db", True)
    ])
    def test_native_sources_reject_unsupported_scope_before_connecting(
            self, tmp_path, namespace, multi_asic_device, source, marker_enabled):
        import db_migrator

        marker = tmp_path / "golden_config_native_enabled"
        if marker_enabled:
            marker.touch()
        with mock.patch.object(db_migrator, 'GOLDEN_NATIVE_MARKER', str(marker)), \
                mock.patch.object(db_migrator.multi_asic, 'is_multi_asic', return_value=multi_asic_device), \
                mock.patch.object(db_migrator.device_info, 'get_platform_info', return_value={"platform": "test"}), \
                mock.patch.object(db_migrator.device_info, 'get_sonic_version_info',
                                  return_value={"asic_type": "broadcom"}), \
                mock.patch.object(db_migrator, 'ConfigDBConnector') as connector, \
                mock.patch.object(db_migrator, 'SonicV2Connector') as state_connector, \
                mock.patch.object(db_migrator.DBMigrator, 'generate_config_src') as load_source:
            with pytest.raises(RuntimeError, match="single-ASIC"):
                db_migrator.DBMigrator(namespace, config_source=source)
        connector.assert_not_called()
        state_connector.assert_not_called()
        load_source.assert_not_called()

    @pytest.mark.parametrize("namespace", [None, "", "asic0"])
    def test_marker_off_legacy_source_keeps_multi_asic_scope(self, namespace):
        import db_migrator

        with mock.patch.object(db_migrator.multi_asic, 'is_multi_asic', return_value=True), \
                mock.patch.object(db_migrator.device_info, 'get_platform_info',
                                  return_value={"platform": "test"}) as platform_info, \
                mock.patch.object(db_migrator.device_info, 'get_platform') as platform, \
                mock.patch.object(db_migrator.device_info, 'get_sonic_version_info',
                                  return_value={"asic_type": "broadcom"}), \
                mock.patch.object(db_migrator, 'ConfigDBConnector') as connector, \
                mock.patch.object(db_migrator, 'SonicV2Connector'), \
                mock.patch.object(db_migrator.DBMigrator, 'generate_config_src') as load_source:
            migrator = db_migrator.DBMigrator(namespace)
        assert migrator.config_source == 'auto'
        assert connector.call_count == 2
        platform_info.assert_called_once_with()
        platform.assert_not_called()
        load_source.assert_called_once_with(namespace)

    @pytest.mark.parametrize("namespace", [None, ""])
    def test_golden_source_ignores_existing_corrupt_minigraph(self, tmp_path, namespace):
        import db_migrator

        golden_config = {
            "DEVICE_METADATA": {
                "localhost": {
                    "hostname": "golden-only"
                }
            }
        }
        golden_path = tmp_path / "custom-golden.json"
        minigraph_path = tmp_path / "minigraph.xml"
        self._write_json(str(golden_path), golden_config)
        minigraph_path.write_text("<broken")

        with mock.patch.object(db_migrator, 'MINIGRAPH_FILE', str(minigraph_path)), \
                mock.patch.object(db_migrator, 'parse_xml') as mock_parse_xml:
            dbmgtr = db_migrator.DBMigrator(
                namespace,
                config_source='golden',
                config_source_file=str(golden_path)
            )

        assert dbmgtr.config_src_data == golden_config
        mock_parse_xml.assert_not_called()

    @pytest.mark.parametrize("gold", [{}, [], None, {"FEATURE": []}, {"FEATURE": {"bgp": False}}])
    def test_invalid_golden_source_fails_before_connecting(self, tmp_path, gold):
        import db_migrator

        golden_path = tmp_path / "empty-golden.json"
        self._write_json(str(golden_path), gold)
        with mock.patch.object(db_migrator, 'ConfigDBConnector') as connector, \
                mock.patch.object(db_migrator, 'SonicV2Connector') as state_connector, \
                pytest.raises(RuntimeError, match="non-empty|JSON object"):
            db_migrator.DBMigrator(
                None, config_source='golden',
                config_source_file=str(golden_path)
            )
        connector.assert_not_called()
        state_connector.assert_not_called()

    def test_golden_source_requires_source_file(self, tmp_path):
        import db_migrator

        missing_path = tmp_path / "missing-golden.json"
        with pytest.raises(RuntimeError, match="Required golden config file"):
            db_migrator.DBMigrator(
                None,
                config_source='golden',
                config_source_file=str(missing_path)
            )

    def test_golden_source_rejects_malformed_source_file(self, tmp_path):
        import db_migrator

        malformed_path = tmp_path / "malformed-golden.json"
        malformed_path.write_text("{")
        with pytest.raises(RuntimeError, match="Failed to load golden config"):
            db_migrator.DBMigrator(
                None,
                config_source='golden',
                config_source_file=str(malformed_path)
            )


class TestMigrationAdmission(object):
    @pytest.fixture
    def migrator(self, tmp_path):
        import db_migrator

        dbmgtr = db_migrator.DBMigrator.__new__(db_migrator.DBMigrator)
        dbmgtr.CURRENT_VERSION = 'version_202605_01'
        dbmgtr.TABLE_NAME = 'VERSIONS'
        dbmgtr.TABLE_KEY = 'DATABASE'
        dbmgtr.TABLE_FIELD = 'VERSION'
        dbmgtr.configDB = mock.Mock()
        dbmgtr.configDB.get_entry.return_value = {}
        dbmgtr.config_source = 'config-db'
        dbmgtr.config_src_data = {"DEVICE_METADATA": {"localhost": {"hostname": "selected"}}}
        dbmgtr.init_config_file = str(tmp_path / "init_cfg.json")
        dbmgtr.version_unknown = mock.Mock(return_value=None)
        dbmgtr.asic_type = "mellanox"
        dbmgtr.hwsku = "test"
        for operation in ("migrate_telemetry_to_gnmi", "update_edgezone_aggregator_config",
                          "migrate_routing_config_mode", "migrate_tacplus", "migrate_aaa"):
            setattr(dbmgtr, operation, mock.Mock())
        return dbmgtr

    @pytest.mark.parametrize("source_mode,metadata", [
        (None, {}),
        ("disable", {"synchronous_mode": "enable"}),
        ("enable", {"synchronous_mode": "disable"}),
    ])
    def test_metadata_migration_preserves_optional_and_existing_mode(self, migrator, source_mode, metadata):
        migrator.config_src_data["DEVICE_METADATA"]["localhost"]["synchronous_mode"] = source_mode
        migrator.configDB.get_entry.return_value = metadata.copy()

        migrator.migrate_device_metadata()

        migrator.configDB.set_entry.assert_not_called()
        assert migrator.configDB.get_entry.return_value == metadata

    @pytest.mark.parametrize("content,error", [
        (None, "No such file"),
        ("{", "Expecting property name"),
        ("{}", "Init configuration must be a non-empty JSON object"),
        ("[]", "Init configuration must be a JSON object"),
        ('{"FEATURE": []}', "Init configuration table 'FEATURE' must be a JSON object"),
        ('{"FEATURE": {"bgp": true}}', "Init configuration entry 'FEATURE.bgp' must be a JSON object"),
    ])
    @pytest.mark.parametrize("source", ["config-db", "golden"])
    def test_invalid_init_fails_before_migration_writes(self, migrator, content, error, source):
        migrator.config_source = source
        if content is not None:
            with open(migrator.init_config_file, 'w') as init_file:
                init_file.write(content)

        with mock.patch.object(migrator, 'common_migration_ops') as common_ops, \
                pytest.raises(Exception, match=error):
            migrator.migrate()

        migrator.version_unknown.assert_not_called()
        migrator.configDB.set_entry.assert_not_called()
        common_ops.assert_not_called()

    def test_unreadable_init_fails_before_migration_writes(self, migrator):
        with mock.patch('builtins.open', side_effect=PermissionError("init permission denied")), \
                mock.patch.object(migrator, 'common_migration_ops') as common_ops, \
                pytest.raises(Exception, match="init permission denied"):
            migrator.migrate()

        migrator.version_unknown.assert_not_called()
        migrator.configDB.set_entry.assert_not_called()
        common_ops.assert_not_called()

    def test_init_is_admitted_once_and_current_fields_win(self, migrator):
        with open(migrator.init_config_file, 'w') as init_file:
            json.dump({"FEATURE": {"bgp": {"state": "enabled", "auto_restart": "enabled"}}}, init_file)

        def migrate_version():
            with open(migrator.init_config_file, 'w') as init_file:
                init_file.write('{"FEATURE": []}')
            migrator.configDB.get_entry.return_value = {"state": "disabled"}

        migrator.configDB.get_entry.return_value = {"VERSION": "version_3_0_1"}
        migrator.version_3_0_1 = mock.Mock(side_effect=migrate_version)
        with mock.patch.object(migrator, '_load_init_config', wraps=migrator._load_init_config) as load_init:
            migrator.migrate()

        load_init.assert_called_once_with()
        migrator.version_3_0_1.assert_called_once_with()
        migrator.configDB.set_entry.assert_called_once_with(
            "FEATURE", "bgp", {"state": "disabled", "auto_restart": "enabled"}
        )

    @pytest.mark.parametrize("live,expected", [
        ({}, {"state": "disabled", "auto_restart": "disabled"}),
        ({"state": "enabled", "local_only": "keep"},
         {"state": "enabled", "auto_restart": "disabled", "local_only": "keep"}),
        ({"auto_restart": "enabled"}, {"state": "disabled", "auto_restart": "enabled"}),
        ({"state": ""}, {"state": "", "auto_restart": "disabled"}),
        ({"state": 0, "auto_restart": False}, {"state": 0, "auto_restart": False}),
    ])
    def test_golden_defaults_fill_only_missing_required_fields(self, migrator, live, expected):
        migrator.config_source = 'golden'
        reference = {
            "FEATURE": {"bgp": {"state": "disabled", "auto_restart": "disabled", "gold_only": "unused"}}
        }
        migrator.config_src_data = reference
        source_before = json.dumps(reference, sort_keys=True)
        restored = {"FEATURE": {"bgp": dict(live)}}
        migrator.configDB.get_config.return_value = restored
        with open(migrator.init_config_file, 'w') as init_file:
            json.dump({"FEATURE": {"bgp": {"state": "enabled", "auto_restart": "enabled"}}}, init_file)

        def migrate_version():
            assert migrator.config_src_data == restored
            with open(migrator.init_config_file, 'w') as init_file:
                init_file.write('{"FEATURE": []}')
            migrator.configDB.get_entry.return_value = live

        migrator.configDB.get_entry.return_value = {"VERSION": "version_3_0_1"}
        migrator.version_3_0_1 = mock.Mock(side_effect=migrate_version)
        with mock.patch.object(migrator, '_load_init_config', wraps=migrator._load_init_config) as load_init:
            migrator.migrate()

        load_init.assert_called_once_with()
        migrator.version_3_0_1.assert_called_once_with()
        if expected != live:
            migrator.configDB.set_entry.assert_called_once_with("FEATURE", "bgp", expected)
        else:
            migrator.configDB.set_entry.assert_not_called()
        assert json.dumps(reference, sort_keys=True) == source_before

    @pytest.mark.parametrize("source", ["config-db", "golden"])
    def test_native_materializes_missing_empty_rows_without_rewriting_existing_rows(self, migrator, source):
        """Create only missing required rows; a second migration must perform no writes."""
        import db_migrator

        db = db_migrator.ConfigDBConnector()
        db.db_connect("CONFIG_DB")
        table = "TEST_REQUIRED_ROWS"
        required = {table: {"Ethernet0": {}, "Ethernet0|192.0.2.1/31": {},
                            "Ethernet4|192.0.2.3/31": {}, "Ethernet8": {}}}
        db.set_entry(table, "Ethernet4|192.0.2.3/31", {})
        db.set_entry(table, "Ethernet8", {"field": "keep"})
        migrator.configDB = db
        migrator.config_source = source
        migrator.config_src_data = required
        with open(migrator.init_config_file, 'w') as init:
            json.dump(required, init)
        defaults = migrator._load_migration_defaults()
        with mock.patch.object(db, 'mod_entry', wraps=db.mod_entry) as write, \
             mock.patch.object(db, 'set_entry', wraps=db.set_entry) as replace:
            migrator._merge_required_defaults(defaults)
            assert write.call_args_list == [mock.call(table, "Ethernet0", {}),
                                            mock.call(table, "Ethernet0|192.0.2.1/31", {})]
            write.reset_mock()
            migrator._merge_required_defaults(defaults)
            write.assert_not_called()
            replace.assert_not_called()
        assert db.get_table(table) == {"Ethernet0": {}, ("Ethernet0", "192.0.2.1/31"): {},
                                       ("Ethernet4", "192.0.2.3/31"): {}, "Ethernet8": {"field": "keep"}}

    @pytest.mark.parametrize("gold", [
        {"DEVICE_METADATA": {"localhost": {"hostname": "gold"}}},
        {"FEATURE": []},
        {"FEATURE": {}},
        {"FEATURE": {"bgp": []}},
        {"FEATURE": {"bgp": {"state": "disabled"}}},
    ])
    def test_incomplete_gold_defaults_fail_before_version_writes(self, migrator, gold):
        migrator.config_source = 'golden'
        migrator.config_src_data = gold
        with open(migrator.init_config_file, 'w') as init_file:
            json.dump({"FEATURE": {"bgp": {"state": "enabled", "auto_restart": "enabled"}}}, init_file)

        with pytest.raises(ValueError, match="Golden.*FEATURE"):
            migrator.migrate()

        migrator.version_unknown.assert_not_called()
        migrator.configDB.set_entry.assert_not_called()

    def test_empty_selected_db_rejects_migration_but_allows_version_operations(self, migrator):
        migrator.config_src_data = {}
        assert migrator.get_version() == 'version_unknown'
        migrator.set_version()
        migrator.configDB.set_entry.assert_called_once()
        migrator.configDB.reset_mock()

        with pytest.raises(ValueError, match="Selected CONFIG_DB must be a non-empty object"):
            migrator.migrate()

        migrator.version_unknown.assert_not_called()
        migrator.configDB.set_entry.assert_not_called()

    @pytest.mark.parametrize("source", ["golden", "config-db"])
    @pytest.mark.parametrize("entry", [{}, {"VERSION": "version_unknown"}, {"VERSION": "set_version"}])
    def test_in_place_migration_requires_recognized_live_version(self, migrator, source, entry):
        migrator.config_source = source
        migrator.config_src_data["VERSIONS"] = {"DATABASE": {"VERSION": "version_3_0_1"}}
        migrator.configDB.get_entry.return_value = entry
        with open(migrator.init_config_file, 'w') as init_file:
            json.dump({"DEVICE_METADATA": {"localhost": {"hostname": "selected"}}}, init_file)
        with mock.patch.object(migrator, 'common_migration_ops') as common, \
                pytest.raises(ValueError, match="recognized VERSIONS.DATABASE.VERSION"):
            migrator.migrate()
        common.assert_not_called()
        migrator.version_unknown.assert_not_called()
        migrator.configDB.set_entry.assert_not_called()

    def test_legacy_empty_source_still_migrates(self, migrator):
        migrator.config_source = 'auto'
        migrator.config_src_data = {}
        with open(migrator.init_config_file, 'w') as init_file:
            init_file.write('{}')

        migrator.migrate()

        migrator.version_unknown.assert_called_once_with()
        migrator.migrate_routing_config_mode.assert_called_once_with()

    @pytest.mark.parametrize("operation", [
        "migrate_telemetry_to_gnmi", "migrate_mgmt_ports_on_s6100", "update_edgezone_aggregator_config",
        "migrate_routing_config_mode", "migrate_tacplus", "migrate_aaa",
    ])
    def test_native_complete_input_skips_legacy_common_repair(self, migrator, operation):
        migrator.asic_type, migrator.hwsku = "broadcom", "Force10-S6100"
        migrator.migrate_mgmt_ports_on_s6100 = mock.Mock()
        migrator.migrate_copp_table = mock.Mock()
        migrator.configDB.get_table.return_value = {}
        migrator.configDB.get_keys.return_value = []
        migrator.configDB.get_entry.return_value = {"state": "disabled"}
        init = {"FEATURE": {"bgp": {"state": "enabled"}}}
        migrator.common_migration_ops(init)
        getattr(migrator, operation).assert_not_called()
        migrator.configDB.set_entry.assert_not_called()
        migrator.migrate_copp_table.assert_called_once_with()
        migrator.config_source = 'auto'
        migrator.common_migration_ops(init)
        getattr(migrator, operation).assert_called_once_with()

    def test_restored_retry_does_not_run_history_twice_or_mask_gaps_with_init(self, migrator):
        with open(migrator.init_config_file, 'w') as init_file:
            json.dump({"FEATURE": {"bgp": {"state": "enabled"}}}, init_file)
        version = {"VERSION": "version_202511_01"}
        migrator.configDB.get_entry.side_effect = lambda t, k: version if t == "VERSIONS" else {}
        migrator.configDB.get_table.return_value = {}
        migrator.configDB.get_keys.return_value = []

        def transition():
            version["VERSION"] = CONFIG_DB_SCHEMA_VERSION
            return CONFIG_DB_SCHEMA_VERSION

        migrator.version_202511_01 = mock.Mock(side_effect=transition)
        migrator.migrate_restored()
        migrator.migrate_restored()
        migrator.version_202511_01.assert_called_once_with()
        migrator.configDB.set_entry.assert_not_called()


class TestGoldenConfig(object):
    @pytest.fixture(autouse=True)
    def legacy_sources(self, monkeypatch, tmp_path):
        import db_migrator

        monkeypatch.setattr(db_migrator, "GOLDEN_NATIVE_MARKER", str(tmp_path / "absent"))
        monkeypatch.setattr(db_migrator, "MINIGRAPH_FILE", os.path.join(mock_db_path, "minigraph.xml"))
        monkeypatch.setattr(db_migrator, "GOLDEN_CFG_FILE", os.path.join(mock_db_path, "golden_config_db.json.test"))

    @pytest.mark.parametrize("filename,hostname", [
        ("golden_config_db.json.test", "SONiC-Golden-Config"),
        ("golden_config_db.json.invalid", "SONiC-Dummy"),
    ])
    def test_golden_config_hostname(self, monkeypatch, filename, hostname):
        import db_migrator

        monkeypatch.setattr(db_migrator, "GOLDEN_CFG_FILE", os.path.join(mock_db_path, filename))
        dbmgtr = db_migrator.DBMigrator(None)
        assert dbmgtr.config_src_data["DEVICE_METADATA"]["localhost"]["hostname"] == hostname

    def test_golden_config_ns(self):
        import db_migrator

        dbmgtr = db_migrator.DBMigrator("asic0")
        assert "SONiC-Golden-Config" not in json.dumps(dbmgtr.config_src_data)


class TestMain(object):

    @mock.patch('argparse.ArgumentParser.parse_args')
    def test_init(self, mock_args):
        mock_args.return_value=argparse.Namespace(namespace=None, operation='get_version', socket=None)
        import db_migrator
        db_migrator.main()

    @mock.patch('argparse.ArgumentParser.parse_args')
    @mock.patch('swsscommon.swsscommon.SonicDBConfig.isInit', mock.MagicMock(return_value=False))
    @mock.patch('swsscommon.swsscommon.SonicDBConfig.initialize', mock.MagicMock())
    def test_init_no_namespace(self, mock_args):
        mock_args.return_value = argparse.Namespace(namespace=None, operation='version_202411_02', socket=None)
        import db_migrator
        db_migrator.main()

    @mock.patch('argparse.ArgumentParser.parse_args')
    @mock.patch('swsscommon.swsscommon.SonicDBConfig.isGlobalInit', mock.MagicMock(return_value=False))
    @mock.patch('swsscommon.swsscommon.SonicDBConfig.initializeGlobalConfig', mock.MagicMock())
    def test_init_namespace(self, mock_args):
        mock_args.return_value = argparse.Namespace(namespace="asic0", operation='version_202411_02', socket=None)
        import db_migrator
        db_migrator.main()

    def test_golden_source_arguments_are_forwarded(self):
        import db_migrator

        args = argparse.Namespace(
            namespace=None,
            operation='migrate',
            socket=None,
            config_source='golden',
            config_source_file='/tmp/custom-golden.json',
            init_config_file='/tmp/custom-init.json'
        )
        with mock.patch('argparse.ArgumentParser.parse_args', return_value=args), \
                mock.patch.object(db_migrator, 'DBMigrator') as mock_db_migrator:
            db_migrator.main()

        mock_db_migrator.assert_called_once_with(
            None,
            config_source='golden',
            config_source_file='/tmp/custom-golden.json',
            init_config_file='/tmp/custom-init.json'
        )
        mock_db_migrator.return_value.migrate.assert_called_once_with()


class TestGNMIMigrator(object):


    def test_dns_nameserver_migrator_minigraph(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'gnmi-input')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        # Set config_src_data
        dbmgtr.config_src_data = {
            'GNMI': {
                'gnmi': {
                    "client_auth": "true", 
                    "log_level": "2", 
                    "port": "50052"
                }, 
                'certs': {
                    "server_key": "/etc/sonic/telemetry/streamingtelemetryserver.key", 
                    "ca_crt": "/etc/sonic/telemetry/dsmsroot.cer", 
                    "server_crt": "/etc/sonic/telemetry/streamingtelemetryserver.cer"
                }
            }
        }
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'gnmi-minigraph-expected')
        expected_db = Db()
        advance_version_for_expected_database(dbmgtr.configDB, expected_db.cfgdb, 'version_202411_02')
        resulting_table = dbmgtr.configDB.get_table("GNMI")
        expected_table = expected_db.cfgdb.get_table("GNMI")

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff

    @pytest.mark.parametrize('input_db, expected_db_name', [
        ('gnmi-input', 'gnmi-configdb-expected'),
        ('gnmi-existing-input', 'gnmi-existing-expected'),
        ('gnmi-empty-input', 'gnmi-empty-expected'),
        ('gnmi-partial-input', 'gnmi-partial-expected'),
        ('gnmi-conflict-input', 'gnmi-conflict-expected'),
        ('gnmi-certs-present-input', 'gnmi-certs-present-expected'),
    ])
    def test_telemetry_to_gnmi_migrator(self, input_db, expected_db_name):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', input_db)
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.config_src_data = {}
        dbmgtr.migrate()
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', expected_db_name)
        expected_db = Db()
        resulting_table = dbmgtr.configDB.get_table("GNMI")
        expected_table = expected_db.cfgdb.get_table("GNMI")

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff
        assert not dbmgtr.configDB.get_table("TELEMETRY")
        assert not dbmgtr.configDB.get_entry("FEATURE", "telemetry")

    @pytest.mark.parametrize("source", ["auto", "config-db"])
    def test_telemetry_kept_when_image_has_telemetry(self, source, monkeypatch):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'gnmi-input')
        import db_migrator
        init_cfg = os.path.join(mock_db_path, 'init_cfg_telemetry.json')
        monkeypatch.setattr(db_migrator.multi_asic, 'is_multi_asic', lambda: False)
        with mock.patch.object(db_migrator, 'INIT_CFG_FILE', init_cfg):
            dbmgtr = db_migrator.DBMigrator(None, config_source=source)
            if source == "auto":
                dbmgtr.config_src_data = {}
            telemetry_before = dbmgtr.configDB.get_table("TELEMETRY")
            dbmgtr.migrate()

        assert telemetry_before
        assert dbmgtr.configDB.get_table("TELEMETRY") == telemetry_before
        assert dbmgtr.configDB.get_entry("FEATURE", "telemetry").get("state") == "enabled"
        assert not dbmgtr.configDB.get_table("GNMI")

    @pytest.mark.parametrize("operation", ["migrate_restored", "migrate"], ids=["restored", "saved"])
    def test_native_converts_restored_telemetry_before_defaults(self, monkeypatch, tmp_path, operation):
        import db_migrator

        monkeypatch.setattr(db_migrator.multi_asic, 'is_multi_asic', lambda: False)
        monkeypatch.setattr(db_migrator.device_info, 'get_platform', lambda **kwargs: 'test')
        monkeypatch.setattr(db_migrator.device_info, 'get_sonic_version_info', lambda: {'asic_type': 'broadcom'})
        monkeypatch.setitem(dbconnector.dedicated_dbs, 'CONFIG_DB',
                            os.path.join(mock_db_path, 'config_db', 'gnmi-input'))
        init = tmp_path / 'init.json'
        init.write_text(json.dumps({"GNMI": {"gnmi": {"client_auth": "false"}}}))
        migrator = db_migrator.DBMigrator(None, config_source="config-db", init_config_file=str(init))
        telemetry = migrator.configDB.get_table('TELEMETRY')
        assert telemetry['gnmi']['client_auth'] == 'true' and telemetry['certs']
        getattr(migrator, operation)()
        assert migrator.configDB.get_entry('GNMI', 'gnmi') == telemetry['gnmi']
        assert migrator.configDB.get_entry('GNMI', 'certs') == telemetry['certs']
        assert not migrator.configDB.get_table('TELEMETRY')
        assert 'telemetry' not in migrator.configDB.get_keys('FEATURE')

    @pytest.mark.parametrize('keep_telemetry', [True, False])
    def test_explicit_init_config_controls_telemetry_migration(self, keep_telemetry):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'gnmi-input')
        import db_migrator
        init_name, default_name = 'init_cfg_telemetry.json', 'init_cfg.json'
        if not keep_telemetry:
            init_name, default_name = default_name, init_name
        with mock.patch.object(db_migrator, 'INIT_CFG_FILE', os.path.join(mock_db_path, default_name)):
            dbmgtr = db_migrator.DBMigrator(
                None, init_config_file=os.path.join(mock_db_path, init_name)
            )
            dbmgtr.config_src_data = {}
            telemetry_before = dbmgtr.configDB.get_table("TELEMETRY")
            dbmgtr.migrate()

        assert telemetry_before
        if keep_telemetry:
            assert dbmgtr.configDB.get_table("TELEMETRY") == telemetry_before
            assert dbmgtr.configDB.get_entry("FEATURE", "telemetry").get("state") == "enabled"
            assert not dbmgtr.configDB.get_table("GNMI")
        else:
            dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(
                mock_db_path, 'config_db', 'gnmi-configdb-expected'
            )
            expected_db = Db()
            assert dbmgtr.configDB.get_table("GNMI") == expected_db.cfgdb.get_table("GNMI")
            assert not dbmgtr.configDB.get_table("TELEMETRY")
            assert not dbmgtr.configDB.get_entry("FEATURE", "telemetry")


class TestAAAMigrator(object):

    def test_tacplus_migration_does_not_log_credentials(self):
        import db_migrator

        global_config = {"passkey": "[REDACTED]", "auth_type": "pap"}
        dbmgtr = db_migrator.DBMigrator.__new__(db_migrator.DBMigrator)
        dbmgtr.config_src_data = {"TACPLUS": {"global": global_config}}
        dbmgtr.configDB = mock.Mock()
        dbmgtr.configDB.get_entry.return_value = {}
        with mock.patch.object(db_migrator, "log") as logger:
            dbmgtr.migrate_tacplus()

        dbmgtr.configDB.set_entry.assert_called_once_with("TACPLUS", "global", global_config)
        assert "[REDACTED]" not in str(logger.mock_calls)


    def load_golden_config(self, dbmgtr, test_json):
        dbmgtr.config_src_data = {}

        json_path = os.path.join(mock_db_path, 'config_db', test_json + ".json")
        if os.path.exists(json_path):
            with open(json_path) as f:
                dbmgtr.config_src_data = json.load(f)
                print("test_per_command_aaa load golden config success, config_src_data: {}".format(dbmgtr.config_src_data))
        else:
            print("test_per_command_aaa load golden config failed, file {} does not exist.".format(test_json))


    @pytest.mark.parametrize('test_json', ['per_command_aaa_enable',
                                           'per_command_aaa_no_passkey',
                                           'per_command_aaa_disable',
                                           'per_command_aaa_no_change',
                                           'per_command_aaa_no_tacplus',
                                           'per_command_aaa_no_authentication'])
    def test_per_command_aaa(self, test_json):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', test_json)
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        self.load_golden_config(dbmgtr, test_json + '_golden')
        dbmgtr.migrate_tacplus()
        dbmgtr.migrate_aaa()
        resulting_table = dbmgtr.configDB.get_table("AAA")

        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', test_json + '_expected')
        expected_db = Db()
        expected_table = expected_db.cfgdb.get_table("AAA")

        print("test_per_command_aaa: {}".format(test_json))
        print("test_per_command_aaa, resulting_table: {}".format(resulting_table))
        print("test_per_command_aaa, expected_table: {}".format(expected_table))

        diff = DeepDiff(resulting_table, expected_table, ignore_order=True)
        assert not diff


class TestIPinIPTunnelMigrator(object):


    def test_tunnel_migrator(self):
        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'tunnel_table_input')
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'tunnel_table_input')

        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate()

        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'tunnel_table_expected')
        expected_appl_db = SonicV2Connector(host='127.0.0.1')
        expected_appl_db.connect(expected_appl_db.APPL_DB)
        expected_keys = expected_appl_db.keys(expected_appl_db.APPL_DB, "*")
        resulting_keys = dbmgtr.appDB.keys(dbmgtr.appDB.APPL_DB, "*")
        expected_keys.sort()
        resulting_keys.sort()
        assert expected_keys == resulting_keys
        for key in expected_keys:
            resulting_keys = dbmgtr.appDB.get_all(dbmgtr.appDB.APPL_DB, key)
            expected_keys = expected_appl_db.get_all(expected_appl_db.APPL_DB, key)
            diff = DeepDiff(resulting_keys, expected_keys, ignore_order=True)
            assert not diff


class TestDhcpv4RelayMigrator(object):


    def test_check_has_sonic_dhcpv4_relay_flag_true(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Set the flag to True
        dbmgtr.configDB.set_entry("DEVICE_METADATA", "localhost", {
            "has_sonic_dhcpv4_relay": "True"
        })

        assert dbmgtr.check_has_sonic_dhcpv4_relay_flag() is True

    def test_check_has_sonic_dhcpv4_relay_flag_false(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Set the flag to False
        dbmgtr.configDB.set_entry("DEVICE_METADATA", "localhost", {
            "has_sonic_dhcpv4_relay": "False"
        })

        assert dbmgtr.check_has_sonic_dhcpv4_relay_flag() is False

    def test_check_has_sonic_dhcpv4_relay_flag_not_set(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Ensure flag is not set
        dbmgtr.configDB.set_entry("DEVICE_METADATA", "localhost", {})

        assert dbmgtr.check_has_sonic_dhcpv4_relay_flag() is False

    def test_migrate_dhcp_servers_to_dhcpv4_relay_success(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Setup initial VLAN with dhcp_servers
        dbmgtr.configDB.set_entry("VLAN", "Vlan100", {
            "vlanid": "100",
            "dhcp_servers": ["192.0.2.1", "192.0.2.2"]
        })

        # Run migration
        dbmgtr.migrate_dhcp_servers_to_dhcpv4_relay()

        # Verify DHCPV4_RELAY entry created
        relay_entry = dbmgtr.configDB.get_entry("DHCPV4_RELAY", "Vlan100")
        assert relay_entry.get("dhcpv4_servers") == ["192.0.2.1", "192.0.2.2"]

        # Verify dhcp_servers removed from VLAN
        vlan_entry = dbmgtr.configDB.get_entry("VLAN", "Vlan100")
        assert "dhcp_servers" not in vlan_entry
        assert vlan_entry.get("vlanid") == "100"

    def test_migrate_dhcp_servers_skip_if_no_dhcp_servers(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Setup VLAN without dhcp_servers
        dbmgtr.configDB.set_entry("VLAN", "Vlan200", {"vlanid": "200"})

        # Run migration
        dbmgtr.migrate_dhcp_servers_to_dhcpv4_relay()

        # Verify no DHCPV4_RELAY entry created
        relay_entry = dbmgtr.configDB.get_entry("DHCPV4_RELAY", "Vlan200")
        assert not relay_entry or "dhcpv4_servers" not in relay_entry

    def test_migrate_dhcp_servers_skip_if_already_migrated(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Setup VLAN with dhcp_servers
        dbmgtr.configDB.set_entry("VLAN", "Vlan300", {
            "vlanid": "300",
            "dhcp_servers": ["192.0.2.1"]
        })

        # Setup existing DHCPV4_RELAY entry
        dbmgtr.configDB.set_entry("DHCPV4_RELAY", "Vlan300", {
            "dhcpv4_servers": ["10.0.0.1"]
        })

        # Run migration
        dbmgtr.migrate_dhcp_servers_to_dhcpv4_relay()

        # Verify existing entry not overwritten
        relay_entry = dbmgtr.configDB.get_entry("DHCPV4_RELAY", "Vlan300")
        assert relay_entry.get("dhcpv4_servers") == ["10.0.0.1"]

        vlan_entry = dbmgtr.configDB.get_entry("VLAN", "Vlan300")
        assert "dhcp_servers" not in vlan_entry

    def test_migrate_dhcp_servers_multiple_vlans(self):
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Setup multiple VLANs with dhcp_servers
        dbmgtr.configDB.set_entry("VLAN", "Vlan400", {
            "vlanid": "400",
            "dhcp_servers": ["192.0.2.10"]
        })
        dbmgtr.configDB.set_entry("VLAN", "Vlan500", {
            "vlanid": "500",
            "dhcp_servers": ["192.0.2.20"]
        })

        # Run migration
        dbmgtr.migrate_dhcp_servers_to_dhcpv4_relay()

        # Verify both VLANs migrated
        relay_entry_400 = dbmgtr.configDB.get_entry("DHCPV4_RELAY", "Vlan400")
        assert relay_entry_400.get("dhcpv4_servers") == ["192.0.2.10"]

        relay_entry_500 = dbmgtr.configDB.get_entry("DHCPV4_RELAY", "Vlan500")
        assert relay_entry_500.get("dhcpv4_servers") == ["192.0.2.20"]

        # Verify dhcp_servers removed from both VLANs
        vlan_entry_400 = dbmgtr.configDB.get_entry("VLAN", "Vlan400")
        assert "dhcp_servers" not in vlan_entry_400

        vlan_entry_500 = dbmgtr.configDB.get_entry("VLAN", "Vlan500")
        assert "dhcp_servers" not in vlan_entry_500

    @pytest.mark.parametrize("version_method,vlan_id,dhcp_server", [
        ("version_202305_01", "100", "192.0.2.1"),
        ("version_202311_01", "200", "192.0.2.2"),
        ("version_202311_02", "300", "192.0.2.3"),
        ("version_202311_03", "400", "192.0.2.4"),
        ("version_202405_01", "500", "192.0.2.5"),
        ("version_202405_02", "600", "192.0.2.6"),
        ("version_202411_01", "700", "192.0.2.7"),
        ("version_202411_02", "800", "192.0.2.8"),
        ("version_202505_01", "900", "192.0.2.9"),
    ])
    def test_version_methods_with_dhcp_migration(self, version_method, vlan_id, dhcp_server):
        """Test all version methods call dhcp migration when flag is True"""
        dbconnector.dedicated_dbs['CONFIG_DB'] = os.path.join(mock_db_path, 'config_db', 'dns_nameserver_expected')
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)

        # Set flag to True and setup VLAN with dhcp_servers
        dbmgtr.configDB.set_entry("DEVICE_METADATA", "localhost", {"has_sonic_dhcpv4_relay": "True"})
        vlan_name = f"Vlan{vlan_id}"
        dbmgtr.configDB.set_entry("VLAN", vlan_name, {"vlanid": vlan_id, "dhcp_servers": [dhcp_server]})

        # Call the version method dynamically
        getattr(dbmgtr, version_method)()

        # Verify migration was executed
        relay_entry = dbmgtr.configDB.get_entry("DHCPV4_RELAY", vlan_name)
        assert relay_entry.get("dhcpv4_servers") == [dhcp_server]


class TestIPinIPTunnelEcnModeMigrator(object):


    def compare_keys(self, expected_db, resulting_db, db_name):
        expected_values = sorted(expected_db.keys(db_name, "*"))
        resulting_values = sorted(resulting_db.keys(db_name, "*"))
        assert expected_values == resulting_values
        for key in expected_values:
            expected_values = expected_db.get_all(db_name, key)
            resulting_values = resulting_db.get_all(db_name, key)
            diff = DeepDiff(resulting_values, expected_values, ignore_order=True)
            assert not diff

    def test_ipinip_tunnel_ecn_mode_migrator(self):
        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'tunnel_table_ecn_mode_input')
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'tunnel_table_ecn_mode_input')

        device_info.get_sonic_version_info = get_sonic_version_info_mlnx
        import db_migrator
        dbmgtr = db_migrator.DBMigrator(None)
        dbmgtr.migrate_ipinip_tunnel_ecn_mode_mellanox()

        dbconnector.dedicated_dbs['APPL_DB'] = os.path.join(mock_db_path, 'appl_db', 'tunnel_table_ecn_mode_expected')
        dbconnector.dedicated_dbs['STATE_DB'] = os.path.join(mock_db_path, 'state_db', 'tunnel_table_ecn_mode_expected')

        expected_appl_db = SonicV2Connector(host='127.0.0.1')
        expected_appl_db.connect(expected_appl_db.APPL_DB)
        self.compare_keys(expected_appl_db, dbmgtr.appDB, 'APPL_DB')

        expected_state_db = SonicV2Connector(host='127.0.0.1')
        expected_state_db.connect(expected_state_db.STATE_DB)
        self.compare_keys(expected_state_db, dbmgtr.stateDB, 'STATE_DB')
