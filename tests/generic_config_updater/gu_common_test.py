import copy
import json
import jsonpatch
import sonic_yang
import unittest
import mock

from unittest.mock import MagicMock, Mock
from mock import patch
from .gutest_helpers import create_side_effect_dict, Files
import generic_config_updater.gu_common as gu_common

class TestDryRunConfigWrapper(unittest.TestCase):
    @patch('generic_config_updater.gu_common.subprocess.Popen')
    def test_get_config_db_as_json(self, mock_popen):
        config_wrapper = gu_common.DryRunConfigWrapper()
        mock_proc = MagicMock()
        mock_proc.communicate = MagicMock(
            return_value=('{"PORT": {}, "bgpraw": ""}', None))
        mock_proc.returncode = 0
        mock_popen.return_value = mock_proc
        actual = config_wrapper.get_config_db_as_json()
        expected = {"PORT": {}}
        self.assertDictEqual(actual, expected)

    def test_get_config_db_as_json__returns_imitated_config_db(self):
        # Arrange
        config_wrapper = gu_common.DryRunConfigWrapper(Files.CONFIG_DB_AS_JSON)
        expected = Files.CONFIG_DB_AS_JSON

        # Act
        actual = config_wrapper.get_config_db_as_json()

        # Assert
        self.assertDictEqual(expected, actual)

    def test_get_sonic_yang_as_json__returns_imitated_config_db_as_yang(self):
        # Arrange
        config_wrapper = gu_common.DryRunConfigWrapper(Files.CONFIG_DB_AS_JSON)
        expected = Files.SONIC_YANG_AS_JSON

        # Act
        actual = config_wrapper.get_sonic_yang_as_json()

        # Assert
        self.assertDictEqual(expected, actual)

    def test_apply_change_to_config_db__multiple_calls__changes_imitated_config_db(self):
        # Arrange
        imitated_config_db = Files.CONFIG_DB_AS_JSON
        config_wrapper = gu_common.DryRunConfigWrapper(imitated_config_db)

        changes = [gu_common.JsonChange(jsonpatch.JsonPatch([{'op':'remove', 'path':'/VLAN'}])),
                   gu_common.JsonChange(jsonpatch.JsonPatch([{'op':'remove', 'path':'/ACL_TABLE'}])),
                   gu_common.JsonChange(jsonpatch.JsonPatch([{'op':'remove', 'path':'/PORT'}]))
                  ]

        expected = imitated_config_db
        actual = config_wrapper.get_config_db_as_json()
        for change in changes:
            # Act
            actual = config_wrapper.apply_change_to_config_db(actual, change)
            expected = change.apply(expected)

            # Assert
            self.assertDictEqual(expected, actual)

class TestConfigWrapper(unittest.TestCase):
    def setUp(self):
        self.config_wrapper_mock = gu_common.ConfigWrapper()
        self.config_wrapper_mock.get_config_db_as_json=MagicMock(return_value=Files.CONFIG_DB_AS_JSON)

    def test_ctor__default_values_set(self):
        config_wrapper = gu_common.ConfigWrapper()

        self.assertEqual("/usr/local/yang-models", gu_common.YANG_DIR)

    @patch('generic_config_updater.gu_common.subprocess.Popen')
    def test_get_config_db_as_text(self, mock_popen):
        config_wrapper = gu_common.ConfigWrapper()
        mock_proc = MagicMock()
        mock_proc.communicate = MagicMock(
            return_value=("[]", None))
        mock_proc.returncode = 0
        mock_popen.return_value = mock_proc
        actual = config_wrapper._get_config_db_as_text()
        expected = "[]"
        self.assertEqual(actual, expected)

        config_wrapper = gu_common.ConfigWrapper(scope="asic0")
        mock_proc = MagicMock()
        mock_proc.communicate = MagicMock(
            return_value=("[]", None))
        mock_proc.returncode = 0
        mock_popen.return_value = mock_proc
        actual = config_wrapper._get_config_db_as_text()
        expected = "[]"
        self.assertEqual(actual, expected)

    def test_get_sonic_yang_as_json__returns_sonic_yang_as_json(self):
        # Arrange
        config_wrapper = self.config_wrapper_mock
        expected = Files.SONIC_YANG_AS_JSON

        # Act
        actual = config_wrapper.get_sonic_yang_as_json()

        # Assert
        self.assertDictEqual(expected, actual)

    def test_convert_config_db_to_sonic_yang__empty_config_db__returns_empty_sonic_yang(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = {}

        # Act
        actual = config_wrapper.convert_config_db_to_sonic_yang({})

        # Assert
        self.assertDictEqual(expected, actual)

    def test_convert_config_db_to_sonic_yang__non_empty_config_db__returns_sonic_yang_as_json(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = Files.SONIC_YANG_AS_JSON

        # Act
        actual = config_wrapper.convert_config_db_to_sonic_yang(Files.CONFIG_DB_AS_JSON)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_convert_sonic_yang_to_config_db__empty_sonic_yang__returns_empty_config_db(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = {}

        # Act
        actual = config_wrapper.convert_sonic_yang_to_config_db({})

        # Assert
        self.assertDictEqual(expected, actual)

    def test_convert_sonic_yang_to_config_db__non_empty_sonic_yang__returns_config_db_as_json(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = Files.CROPPED_CONFIG_DB_AS_JSON

        # Act
        actual = config_wrapper.convert_sonic_yang_to_config_db(Files.SONIC_YANG_AS_JSON)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_convert_sonic_yang_to_config_db__table_name_without_colons__returns_config_db_as_json(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = Files.CROPPED_CONFIG_DB_AS_JSON

        # Act
        actual = config_wrapper.convert_sonic_yang_to_config_db(Files.SONIC_YANG_AS_JSON_WITHOUT_COLONS)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_convert_sonic_yang_to_config_db__table_name_with_unexpected_colons__returns_config_db_as_json(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = Files.CROPPED_CONFIG_DB_AS_JSON

        # Act and assert
        self.assertRaises(ValueError,
                          config_wrapper.convert_sonic_yang_to_config_db,
                          Files.SONIC_YANG_AS_JSON_WITH_UNEXPECTED_COLONS)

    def test_validate_sonic_yang_config__valid_config__returns_true(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = True

        # Act
        actual, error = config_wrapper.validate_sonic_yang_config(Files.SONIC_YANG_AS_JSON)

        # Assert
        self.assertEqual(expected, actual)
        self.assertIsNone(error)

    def test_validate_sonic_yang_config__invvalid_config__returns_false(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = False

        # Act
        actual, error = config_wrapper.validate_sonic_yang_config(Files.SONIC_YANG_AS_JSON_INVALID)

        # Assert
        self.assertEqual(expected, actual)
        self.assertIsNotNone(error)

    def test_validate_config_db_config__valid_config__returns_true(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = True

        # Act
        actual, error = config_wrapper.validate_config_db_config(Files.CONFIG_DB_AS_JSON)

        # Assert
        self.assertEqual(expected, actual)
        self.assertIsNone(error)

    def test_validate_config_db_config__invalid_config__returns_false(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = False

        # Act
        actual, error = config_wrapper.validate_config_db_config(Files.CONFIG_DB_AS_JSON_INVALID)

        # Assert
        self.assertEqual(expected, actual)
        self.assertIsNotNone(error)

    def test_validate_config_db_config__same_config_called_twice__loadData_called_once(self):
        """Cache hit: second call with same config must not call loadData again."""
        config_wrapper = gu_common.ConfigWrapper()
        mock_sy = MagicMock()
        mock_sy.loadData = MagicMock()
        mock_sy.loadYangModel = MagicMock()
        config_wrapper.sonic_yang_with_loaded_models = mock_sy

        config = {"ACL_TABLE": {}}

        config_wrapper.validate_config_db_config(config)
        config_wrapper.validate_config_db_config(config)

        # loadData should only be called once — second call hits the result cache
        mock_sy.loadData.assert_called_once()

    def test_validate_config_db_config__different_configs__loadData_called_each_time(self):
        """Cache miss: different configs must each call loadData."""
        config_wrapper = gu_common.ConfigWrapper()
        mock_sy = MagicMock()
        mock_sy.loadData = MagicMock()
        config_wrapper.sonic_yang_with_loaded_models = mock_sy

        config_a = {"ACL_TABLE": {"rule1": {}}}
        config_b = {"ACL_TABLE": {"rule2": {}}}

        config_wrapper.validate_config_db_config(config_a)
        config_wrapper.validate_config_db_config(config_b)

        self.assertEqual(2, mock_sy.loadData.call_count)

    def test_find_ref_paths__after_validate_same_config__loadData_skipped(self):
        """
        Core optimization: if validate_config_db_config already loaded config into sy,
        find_ref_paths with the same config must skip loadData entirely.
        """
        config_wrapper = gu_common.ConfigWrapper()
        mock_sy = MagicMock()
        mock_sy.loadData = MagicMock()
        mock_sy.root = MagicMock()
        mock_sy.root.find_path = MagicMock(return_value=MagicMock(data=MagicMock(return_value=[])))
        config_wrapper.sonic_yang_with_loaded_models = mock_sy

        path_addressing = gu_common.PathAddressing(config_wrapper)
        config = {"ACL_TABLE": {}}

        # First: validate loads the config into sy and sets _currently_loaded_hash
        config_wrapper.validate_config_db_config(config)
        self.assertIsNotNone(config_wrapper._currently_loaded_hash,
                             "validate_config_db_config should have set _currently_loaded_hash")
        load_count_after_validate = mock_sy.loadData.call_count

        # Second: find_ref_paths with same config should NOT call loadData again
        path_addressing.find_ref_paths("/ACL_TABLE", config)
        load_count_after_find = mock_sy.loadData.call_count

        self.assertEqual(load_count_after_validate, load_count_after_find,
                         "find_ref_paths should skip loadData when validate already loaded same config")

    def test_find_ref_paths__tree_destroyed_by_failed_load__reloads_anyway(self):
        """
        sonic_yang.loadData() sets root=None when a load fails, which the patch
        sorter's DFS triggers routinely while backtracking over invalid intermediate
        configs. find_ref_paths must notice that the shared tree was destroyed and
        reload it, even though the cached hash still matches the requested config.
        """
        config_wrapper = gu_common.ConfigWrapper()
        mock_sy = MagicMock()
        mock_sy.root = MagicMock()
        mock_sy.root.find_path = MagicMock(return_value=MagicMock(data=MagicMock(return_value=[])))
        config_wrapper.sonic_yang_with_loaded_models = mock_sy

        path_addressing = gu_common.PathAddressing(config_wrapper)
        config = {"ACL_TABLE": {}}

        # Load the config so the hash is recorded and the tree is live
        path_addressing.find_ref_paths("/ACL_TABLE", config)
        self.assertIsNotNone(config_wrapper._currently_loaded_hash)
        load_count = mock_sy.loadData.call_count

        # Something else fails to load and destroys the shared tree
        mock_sy.root = None

        # The cached hash still matches this config, but the tree backing it is gone
        path_addressing.find_ref_paths("/ACL_TABLE", config)

        self.assertEqual(load_count + 1, mock_sy.loadData.call_count,
                         "find_ref_paths must reload when sy.root is None")

    def test_find_ref_paths__failed_load__clears_cached_hash(self):
        """
        A loadData that raises leaves root=None. If the hash it was about to set
        survived, a later caller could match it and skip the reload it needs.
        """
        config_wrapper = gu_common.ConfigWrapper()
        mock_sy = MagicMock()
        mock_sy.root = MagicMock()
        mock_sy.root.find_path = MagicMock(return_value=MagicMock(data=MagicMock(return_value=[])))
        config_wrapper.sonic_yang_with_loaded_models = mock_sy

        path_addressing = gu_common.PathAddressing(config_wrapper)
        config = {"ACL_TABLE": {}}

        # Record the hash for this config the way a real caller would
        path_addressing.find_ref_paths("/ACL_TABLE", config)
        self.assertIsNotNone(config_wrapper._currently_loaded_hash)

        # A load of some other config raises, which destroys the tree holding this one
        mock_sy.loadData = MagicMock(side_effect=sonic_yang.SonicYangException("Data Loading Failed"))
        with self.assertRaises(sonic_yang.SonicYangException):
            path_addressing.find_ref_paths("/PORT", {"PORT": {}})

        self.assertIsNone(config_wrapper._currently_loaded_hash,
                          "a failed load must clear the cached hash")

        # The consequence the clear exists for: the next caller for the original config
        # must load again. root is left live here so this pins the hash clear on its own,
        # independently of the sy.root check.
        mock_sy.loadData = MagicMock()
        path_addressing.find_ref_paths("/ACL_TABLE", config)
        self.assertEqual(1, mock_sy.loadData.call_count,
                         "a caller after a failed load must not match the cleared hash")

    def test_find_ref_paths__after_validate_different_config__loadData_called(self):
        """
        Cache miss in find_ref_paths: if validate loaded config_A, calling find_ref_paths
        with config_B must still call loadData.
        """
        config_wrapper = gu_common.ConfigWrapper()
        mock_sy = MagicMock()
        mock_sy.loadData = MagicMock()
        mock_sy.root = MagicMock()
        mock_sy.root.find_path = MagicMock(return_value=MagicMock(data=MagicMock(return_value=[])))
        config_wrapper.sonic_yang_with_loaded_models = mock_sy

        path_addressing = gu_common.PathAddressing(config_wrapper)
        config_a = {"ACL_TABLE": {"rule1": {}}}
        config_b = {"ACL_TABLE": {"rule2": {}}}

        config_wrapper.validate_config_db_config(config_a)
        self.assertIsNotNone(config_wrapper._currently_loaded_hash,
                             "validate_config_db_config should have set _currently_loaded_hash")
        load_count_after_validate = mock_sy.loadData.call_count

        path_addressing.find_ref_paths("/ACL_TABLE", config_b)
        load_count_after_find = mock_sy.loadData.call_count

        self.assertEqual(load_count_after_find, load_count_after_validate + 1,
                         "find_ref_paths should call loadData exactly once when config differs")

    def test_validate_bgp_peer_group__valid_non_intersecting_ip_ranges__returns_true(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {
            "BGP_PEER_RANGE":
            {
                "BGPSLBPassive": {
                    "ip_range": ["1.1.1.1/31", "10.10.10.10/16", "100.100.100.100/24"]
                },
                "BgpVac": {
                    "ip_range": ["2.2.2.2/31", "20.20.20.20/16", "200.200.200.200/24"]
                }
            }
        }

        # Act
        actual, error = config_wrapper.validate_bgp_peer_group(config)

        # Assert
        self.assertTrue(actual)
        self.assertIsNone(error)

    def test_validate_bgp_peer_group__valid_intersecting_ip_ranges_in_different_vrfs__returns_true(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {
            "BGP_PEER_RANGE":
            {
                "VnetA|WLPARTNER_PASSIVE_V4": {
                    "ip_range": ["1.1.1.1/31", "10.10.10.10/16", "100.100.100.100/24"]
                },
                "VnetB|WLPARTNER_PASSIVE_V4": {
                    "ip_range": ["1.1.1.1/31", "10.10.10.10/16", "100.100.100.100/24"]
                },
                "WLPARTNER_PASSIVE_V4": {
                    "ip_range": ["1.1.1.1/31", "10.10.10.10/16", "100.100.100.100/24"]
                }
            }
        }

        # Act
        actual, error = config_wrapper.validate_bgp_peer_group(config)

        # Assert
        self.assertTrue(actual)
        self.assertIsNone(error)

    def test_validate_bgp_peer_group__same_ip_prefix__return_false(self):
        # duplicate v4 within same ip_range
        self.check_validate_bgp_peer_group(
            ["1.1.1.1/16", "1.1.1.1/16"],
            duplicated_ip="1.1.1.1/16")
        # duplicate v4 within different ip_ranges
        self.check_validate_bgp_peer_group(
            ["1.1.1.1/16"],
            ["1.1.1.1/16"],
            duplicated_ip="1.1.1.1/16")
        # duplicate v4 within different ip_ranges, but many ips
        self.check_validate_bgp_peer_group(
            ["1.1.1.1/16", "1.1.1.1/31", "10.10.10.10/16", "100.100.100.100/24"],
            ["2.2.2.2/31", "20.20.20.20/16", "200.200.200.200/24", "1.1.1.1/16"],
            duplicated_ip="1.1.1.1/16")
        # duplicate v6 within same ip_range
        self.check_validate_bgp_peer_group(
            ["fc00:1::32/16", "fc00:1::32/16"],
            duplicated_ip="fc00:1::32/16")
        # duplicate v6 within different ip_ranges
        self.check_validate_bgp_peer_group(
            ["fc00:1::32/16"],
            ["fc00:1::32/16"],
            duplicated_ip="fc00:1::32/16")
        # duplicate v6 within different ip_ranges, but many ips
        self.check_validate_bgp_peer_group(
            ["fc00:1::32/16", "fc00:1::32/31", "10:1::1/16", "100:1::1/24"],
            ["2:1::1/31", "20:1::1/16", "200:1::1/24", "fc00:1::32/16"],
            duplicated_ip="fc00:1::32/16")

    def check_validate_bgp_peer_group(self, ip_range, other_ip_range=[], duplicated_ip=None):
        # Check both default vrf and same vrf name in non-default vrf
        self._check_validate_bgp_peer_group(ip_range, other_ip_range, duplicated_ip, is_default_vrf=False)
        self._check_validate_bgp_peer_group(ip_range, other_ip_range, duplicated_ip, is_default_vrf=True)

    def _check_validate_bgp_peer_group(self, ip_range, other_ip_range=[], duplicated_ip=None, is_default_vrf=False):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        if is_default_vrf:
            peer_group_name_1 = "BGPSLBPassive"
            peer_group_name_2 = "BgpVac"
        else:
            peer_group_name_1 = "VnetA|WLPARTNER_PASSIVE_V4"
            peer_group_name_2 = "VnetA|WLPARTNER_PASSIVE_V4_2"
        config = {
            "BGP_PEER_RANGE":
            {
                peer_group_name_1: {
                    "ip_range": ip_range
                },
                peer_group_name_2: {
                    "ip_range": other_ip_range
                },
            }
        }

        # Act
        actual, error = config_wrapper.validate_bgp_peer_group(config)

        # Assert
        self.assertFalse(actual)
        self.assertTrue(duplicated_ip in error)

    def test_validate_lanes__no_port_table__success(self):
        config = {"ACL_TABLE": {}}
        self.validate_lanes(config)

    def test_validate_lanes__empty_port_table__success(self):
        config = {"PORT": {}}
        self.validate_lanes(config)

    def test_validate_lanes__empty_lane__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": "", "speed":"10000"}}}
        self.validate_lanes(config, 'has an empty lane')

    def test_validate_lanes__whitespace_lane__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": " ", "speed":"10000"}}}
        self.validate_lanes(config, 'has an empty lane')

    def test_validate_lanes__non_digits_lane__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": "10g", "speed":"10000"}}}
        self.validate_lanes(config, "has an invalid lane '10g'")

    def test_validate_lanes__space_between_digits_lane__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": " 1 0  ", "speed":"10000"}}}
        self.validate_lanes(config, "has an invalid lane '1 0'")

    def test_validate_lanes__single_valid_lane__success(self):
        config = {"PORT": {"Ethernet0": {"lanes": "66", "speed":"10000"}}}
        self.validate_lanes(config)

    def test_validate_lanes__different_valid_lanes_single_port__success(self):
        config = {"PORT": {"Ethernet0": {"lanes": "66, 67, 68", "speed":"10000"}}}
        self.validate_lanes(config)

    def test_validate_lanes__different_valid_and_invalid_empty_lanes_single_port__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": "66, , 68", "speed":"10000"}}}
        self.validate_lanes(config, 'has an empty lane')

    def test_validate_lanes__different_valid_and_invalid_non_digit_lanes_single_port__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": "66, 67, 10g", "speed":"10000"}}}
        self.validate_lanes(config, "has an invalid lane '10g'")

    def test_validate_lanes__different_valid_lanes_multi_ports__success(self):
        config = {"PORT": {
            "Ethernet0": {"lanes": " 64 , 65 \t", "speed":"10000"},
            "Ethernet1": {"lanes": " 66 , 67 \r\t\n, 68 ", "speed":"10000"},
            }}
        self.validate_lanes(config)

    def test_validate_lanes__same_valid_lanes_single_port__failure(self):
        config = {"PORT": {"Ethernet0": {"lanes": "65 \r\t\n, 65", "speed":"10000"}}}
        self.validate_lanes(config, '65')

    def test_validate_lanes__same_valid_lanes_multi_ports__failure(self):
        config = {"PORT": {
            "Ethernet0": {"lanes": "64, 65, 67", "speed":"10000"},
            "Ethernet1": {"lanes": "66, 67, 68", "speed":"10000"},
            }}
        self.validate_lanes(config, '67')

    def test_validate_lanes__same_valid_lanes_multi_ports_no_spaces__failure(self):
        config = {"PORT": {
            "Ethernet0": {"lanes": "64,65,67", "speed":"10000"},
            "Ethernet1": {"lanes": "66,67,68", "speed":"10000"},
            }}
        self.validate_lanes(config, '67')

    def validate_lanes(self, config_db, expected_error=None):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = expected_error is None # if expected_error is None, then the input is valid

        # Act
        actual, error = config_wrapper.validate_lanes(config_db)

        # Assert
        self.assertEqual(expected, actual)
        if expected_error:
            self.assertTrue(expected_error in error)

    def pfc_to_queue_map_config(self, port_qos_map, port=None):
        identity = {str(prio): str(prio) for prio in range(8)}
        return {
            "PORT": {"Ethernet0": port or {}},
            "PORT_QOS_MAP": {"Ethernet0": port_qos_map},
            "MAP_PFC_PRIORITY_TO_QUEUE": {
                "AZURE": identity,
                "SHARED_1": {**identity, "3": "1"},
                "SHARED_3": {**identity, "4": "3"},
            },
        }

    def validate_pfc_to_queue_map(self, config_db, asic="q3d", expected_error=None, running_config_db=None):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.get_config_db_as_json = MagicMock(return_value=running_config_db or {})
        expected = expected_error is None

        # Act
        with patch("generic_config_updater.field_operation_validators.get_asic_name", return_value=asic):
            actual, error = config_wrapper.validate_pfc_to_queue_map(config_db)

        # Assert
        self.assertEqual(expected, actual)
        if expected_error:
            self.assertIn(expected_error, error)

    def test_validate_pfc_to_queue_map__enabled_priorities_share_queue__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(
            config, expected_error="PORT_QOS_MAP 'Ethernet0': PFC priorities 3 and 4 map to the same queue 3")

    def test_validate_pfc_to_queue_map__q4d_enabled_priorities_share_queue__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(config, asic="q4d", expected_error="map to the same queue 3")

    def test_validate_pfc_to_queue_map__non_dnx_asic__success(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(config, asic="th5")

    def test_validate_pfc_to_queue_map__shared_queue_with_disabled_priority__success(self):
        # PFC 1 and 3 share queue 1, but PFC 1 is not enabled
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_1"})
        self.validate_pfc_to_queue_map(config)

    def test_validate_pfc_to_queue_map__pfc_enable_adds_priority_on_shared_queue__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "1,3,4", "pfc_to_queue_map": "SHARED_1"})
        self.validate_pfc_to_queue_map(config, expected_error="PFC priorities 1 and 3 map to the same queue 1")

    def test_validate_pfc_to_queue_map__no_pfc_enable_checks_all_priorities__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_to_queue_map": "SHARED_1"})
        self.validate_pfc_to_queue_map(config, expected_error="PFC priorities 1 and 3 map to the same queue 1")

    def test_validate_pfc_to_queue_map__pfc_asym_checks_all_priorities__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_1"},
                                              port={"pfc_asym": "on"})
        self.validate_pfc_to_queue_map(config, expected_error="PFC priorities 1 and 3 map to the same queue 1")

    def test_validate_pfc_to_queue_map__empty_pfc_enable_checks_all_priorities__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(config, expected_error="PFC priorities 3 and 4 map to the same queue 3")

    def test_validate_pfc_to_queue_map__one_to_one_map__success(self):
        config = self.pfc_to_queue_map_config({"pfc_to_queue_map": "AZURE"})
        self.validate_pfc_to_queue_map(config)

    def test_validate_pfc_to_queue_map__no_pfc_to_queue_map__success(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4"})
        self.validate_pfc_to_queue_map(config)

    def test_validate_pfc_to_queue_map__conflict_already_running__success(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        config["PORT"]["Ethernet0"]["admin_status"] = "down"
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(config, running_config_db=running)

    def test_validate_pfc_to_queue_map__new_conflict_beside_running_one__failure(self):
        # The running config already has PFC 3 and 4 on queue 3; the target adds PFC 1 and 2 on queue 1
        config = self.pfc_to_queue_map_config({"pfc_enable": "1,2,3,4", "pfc_to_queue_map": "SHARED_3"})
        config["MAP_PFC_PRIORITY_TO_QUEUE"]["SHARED_3"]["2"] = "1"
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(config, running_config_db=running,
                                       expected_error="PFC priorities 1 and 2 map to the same queue 1")

    def test_validate_pfc_to_queue_map__running_conflict_gains_priority__failure(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4,5", "pfc_to_queue_map": "SHARED_3"})
        config["MAP_PFC_PRIORITY_TO_QUEUE"]["SHARED_3"]["5"] = "3"
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        self.validate_pfc_to_queue_map(config, running_config_db=running,
                                       expected_error="PFC priorities 3 and 4 and 5 map to the same queue 3")

    def test_validate_pfc_to_queue_map__running_conflict_loses_priority__success(self):
        # The running config has PFC 3, 4 and 5 on queue 3; the target leaves only 3 and 4 there
        config = self.pfc_to_queue_map_config({"pfc_enable": "3,4,5", "pfc_to_queue_map": "SHARED_3"})
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4,5", "pfc_to_queue_map": "SHARED_3"})
        running["MAP_PFC_PRIORITY_TO_QUEUE"]["SHARED_3"]["5"] = "3"
        self.validate_pfc_to_queue_map(config, running_config_db=running)

    def test_validate_pfc_to_queue_map__pfc_enable_removed__success(self):
        # PFC 1 and 3 share queue 1, but the port keeps PFC 3,4 until orchagent turns PFC off
        config = self.pfc_to_queue_map_config({"pfc_to_queue_map": "SHARED_1"})
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_1"})
        self.validate_pfc_to_queue_map(config, running_config_db=running)

    def test_validate_pfc_to_queue_map__pfc_enable_emptied__success(self):
        config = self.pfc_to_queue_map_config({"pfc_enable": "", "pfc_to_queue_map": "SHARED_1"})
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_1"})
        self.validate_pfc_to_queue_map(config, running_config_db=running)

    def test_validate_pfc_to_queue_map__pfc_enable_removed_with_shared_bind__failure(self):
        # Conservative: the port is taken to keep its running PFC 3,4 for the whole patch
        config = self.pfc_to_queue_map_config({"pfc_to_queue_map": "SHARED_3"})
        running = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "AZURE"})
        self.validate_pfc_to_queue_map(config, running_config_db=running,
                                       expected_error="PFC priorities 3 and 4 map to the same queue 3")

    def test_validate_pfc_to_queue_map__running_config_read_only_on_conflict(self):
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.get_config_db_as_json = MagicMock(return_value={})
        clean = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "AZURE"})
        conflict = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        with patch("generic_config_updater.field_operation_validators.get_asic_name", return_value="q3d"):
            config_wrapper.validate_pfc_to_queue_map(clean)
            config_wrapper.get_config_db_as_json.assert_not_called()
            config_wrapper.validate_pfc_to_queue_map(conflict)
            config_wrapper.validate_pfc_to_queue_map(conflict)
        config_wrapper.get_config_db_as_json.assert_called_once()

    def test_validate_pfc_to_queue_map__asic_name_read_once_on_conflict(self):
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.get_config_db_as_json = MagicMock(return_value={})
        clean = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "AZURE"})
        conflict = self.pfc_to_queue_map_config({"pfc_enable": "3,4", "pfc_to_queue_map": "SHARED_3"})
        with patch("generic_config_updater.field_operation_validators.get_asic_name",
                   return_value="th5") as mock_get_asic_name:
            config_wrapper.validate_pfc_to_queue_map(clean)
            mock_get_asic_name.assert_not_called()
            config_wrapper.validate_pfc_to_queue_map(conflict)
            config_wrapper.validate_pfc_to_queue_map(conflict)
        mock_get_asic_name.assert_called_once()

    def test_crop_tables_without_yang__returns_cropped_config_db_as_json(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        expected = Files.CROPPED_CONFIG_DB_AS_JSON

        # Act
        actual = config_wrapper.crop_tables_without_yang(Files.CONFIG_DB_AS_JSON)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_get_empty_tables__no_empty_tables__returns_no_tables(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {"any_table": {"key": "value"}}

        # Act
        empty_tables = config_wrapper.get_empty_tables(config)

        # Assert
        self.assertCountEqual([], empty_tables)

    def test_get_empty_tables__single_empty_table__returns_one_table(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {"any_table": {"key": "value"}, "another_table":{}}

        # Act
        empty_tables = config_wrapper.get_empty_tables(config)

        # Assert
        self.assertCountEqual(["another_table"], empty_tables)

    def test_get_empty_tables__multiple_empty_tables__returns_multiple_tables(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {"any_table": {"key": "value"}, "another_table":{}, "yet_another_table":{}}

        # Act
        empty_tables = config_wrapper.get_empty_tables(config)

        # Assert
        self.assertCountEqual(["another_table", "yet_another_table"], empty_tables)

    def test_remove_empty_tables__no_empty_tables__returns_whole_config(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {"any_table": {"key": "value"}}

        # Act
        actual = config_wrapper.remove_empty_tables(config)

        # Assert
        self.assertDictEqual({"any_table": {"key": "value"}}, actual)

    def test_remove_empty_tables__single_empty_tables__returns_config_without_empty_table(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {"any_table": {"key": "value"}, "another_table":{}}

        # Act
        actual = config_wrapper.remove_empty_tables(config)

        # Assert
        self.assertDictEqual({"any_table": {"key": "value"}}, actual)

    def test_remove_empty_tables__multiple_empty_tables__returns_config_without_empty_tables(self):
        # Arrange
        config_wrapper = gu_common.ConfigWrapper()
        config = {"any_table": {"key": "value"}, "another_table":{}, "yet_another_table":{}}

        # Act
        actual = config_wrapper.remove_empty_tables(config)

        # Assert
        self.assertDictEqual({"any_table": {"key": "value"}}, actual)


class TestPatchWrapper(unittest.TestCase):
    def setUp(self):
        self.config_wrapper_mock = gu_common.ConfigWrapper()
        self.config_wrapper_mock.get_config_db_as_json=MagicMock(return_value=Files.CONFIG_DB_AS_JSON)

    def test_validate_config_db_patch_has_yang_models__table_without_yang_model__returns_false(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        patch = [ { 'op': 'remove', 'path': '/TABLE_WITHOUT_YANG' } ]
        expected = False

        # Act
        actual = patch_wrapper.validate_config_db_patch_has_yang_models(patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_validate_config_db_patch_has_yang_models__table_with_yang_model__returns_true(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        patch = [ { 'op': 'remove', 'path': '/ACL_TABLE' } ]
        expected = True

        # Act
        actual = patch_wrapper.validate_config_db_patch_has_yang_models(patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_convert_config_db_patch_to_sonic_yang_patch__invalid_config_db_patch__failure(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        patch = [ { 'op': 'remove', 'path': '/TABLE_WITHOUT_YANG' } ]

        # Act and Assert
        self.assertRaises(ValueError, patch_wrapper.convert_config_db_patch_to_sonic_yang_patch, patch)

    def test_same_patch__no_diff__returns_true(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()

        # Act and Assert
        self.assertTrue(patch_wrapper.verify_same_json(Files.CONFIG_DB_AS_JSON, Files.CONFIG_DB_AS_JSON))

    def test_same_patch__diff__returns_false(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()

        # Act and Assert
        self.assertFalse(patch_wrapper.verify_same_json(Files.CONFIG_DB_AS_JSON, Files.CROPPED_CONFIG_DB_AS_JSON))

    def test_generate_patch__no_diff__empty_patch(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()

        # Act
        patch = patch_wrapper.generate_patch(Files.CONFIG_DB_AS_JSON, Files.CONFIG_DB_AS_JSON)

        # Assert
        self.assertFalse(patch)

    def test_simulate_patch__empty_patch__no_changes(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        patch = jsonpatch.JsonPatch([])
        expected = Files.CONFIG_DB_AS_JSON

        # Act
        actual = patch_wrapper.simulate_patch(patch, Files.CONFIG_DB_AS_JSON)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_simulate_patch__non_empty_patch__changes_applied(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        patch = Files.SINGLE_OPERATION_CONFIG_DB_PATCH
        expected = Files.SINGLE_OPERATION_CONFIG_DB_PATCH.apply(Files.CONFIG_DB_AS_JSON)

        # Act
        actual = patch_wrapper.simulate_patch(patch, Files.CONFIG_DB_AS_JSON)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_simulate_config_db_patch__empties_leaf_list__field_is_dropped(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        config = {
            "BGP_ALLOWED_PREFIXES": {
                "DEPLOYMENT_ID|0": {
                    "prefixes_v4": ["10.20.0.0/16"],
                    "prefixes_v6": ["fc01:20::/64"],
                }
            }
        }
        patch = jsonpatch.JsonPatch(
            [{"op": "remove", "path": "/BGP_ALLOWED_PREFIXES/DEPLOYMENT_ID|0/prefixes_v4/0"}])
        # ConfigDB cannot store an empty leaf-list, the field has to be absent
        expected = {"BGP_ALLOWED_PREFIXES": {"DEPLOYMENT_ID|0": {"prefixes_v6": ["fc01:20::/64"]}}}

        # Act
        actual = patch_wrapper.simulate_config_db_patch(patch, config)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_simulate_config_db_patch__leaf_list_still_has_items__field_is_kept(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        config = {
            "BGP_ALLOWED_PREFIXES": {
                "DEPLOYMENT_ID|0": {
                    "prefixes_v4": ["10.20.0.0/16", "10.30.0.0/16"],
                }
            }
        }
        patch = jsonpatch.JsonPatch(
            [{"op": "remove", "path": "/BGP_ALLOWED_PREFIXES/DEPLOYMENT_ID|0/prefixes_v4/0"}])
        expected = {"BGP_ALLOWED_PREFIXES": {"DEPLOYMENT_ID|0": {"prefixes_v4": ["10.30.0.0/16"]}}}

        # Act
        actual = patch_wrapper.simulate_config_db_patch(patch, config)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_simulate_patch__sonic_yang_config__empty_yang_list_is_kept(self):
        # Arrange
        # simulate_patch must stay shape agnostic. In SonicYang json a list holds yang list
        # entries, not leaf-list items, so it must not be treated as an empty leaf-list.
        patch_wrapper = gu_common.PatchWrapper()
        config = {"sonic-vlan:sonic-vlan": {"VLAN": {"VLAN_LIST": [{"name": "Vlan1000"}]}}}
        patch = jsonpatch.JsonPatch(
            [{"op": "remove", "path": "/sonic-vlan:sonic-vlan/VLAN/VLAN_LIST/0"}])
        expected = {"sonic-vlan:sonic-vlan": {"VLAN": {"VLAN_LIST": []}}}

        # Act
        actual = patch_wrapper.simulate_patch(patch, config)

        # Assert
        self.assertDictEqual(expected, actual)

    def test_generate_patch__diff__non_empty_patch(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper()
        after_update_json = Files.SINGLE_OPERATION_CONFIG_DB_PATCH.apply(Files.CONFIG_DB_AS_JSON)
        expected = Files.SINGLE_OPERATION_CONFIG_DB_PATCH

        # Act
        actual = patch_wrapper.generate_patch(Files.CONFIG_DB_AS_JSON, after_update_json)

        # Assert
        self.assertTrue(actual)
        self.assertEqual(expected, actual)

    def test_convert_config_db_patch_to_sonic_yang_patch__empty_patch__returns_empty_patch(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper(config_wrapper = self.config_wrapper_mock)
        patch = jsonpatch.JsonPatch([])
        expected = jsonpatch.JsonPatch([])

        # Act
        actual = patch_wrapper.convert_config_db_patch_to_sonic_yang_patch(patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_convert_config_db_patch_to_sonic_yang_patch__single_operation_patch__returns_sonic_yang_patch(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper(config_wrapper = self.config_wrapper_mock)
        patch = Files.SINGLE_OPERATION_CONFIG_DB_PATCH
        expected = Files.SINGLE_OPERATION_SONIC_YANG_PATCH

        # Act
        actual = patch_wrapper.convert_config_db_patch_to_sonic_yang_patch(patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_convert_config_db_patch_to_sonic_yang_patch__multiple_operations_patch__returns_sonic_yang_patch(self):
        # Arrange
        config_wrapper = self.config_wrapper_mock
        patch_wrapper = gu_common.PatchWrapper(config_wrapper = config_wrapper)
        config_db_patch = Files.MULTI_OPERATION_CONFIG_DB_PATCH

        # Act
        sonic_yang_patch = patch_wrapper.convert_config_db_patch_to_sonic_yang_patch(config_db_patch)

        # Assert
        self.__assert_same_patch(config_db_patch, sonic_yang_patch, config_wrapper, patch_wrapper)

    def test_convert_sonic_yang_patch_to_config_db_patch__empty_patch__returns_empty_patch(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper(config_wrapper = self.config_wrapper_mock)
        patch = jsonpatch.JsonPatch([])
        expected = jsonpatch.JsonPatch([])

        # Act
        actual = patch_wrapper.convert_sonic_yang_patch_to_config_db_patch(patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_convert_sonic_yang_patch_to_config_db_patch__single_operation_patch__returns_config_db_patch(self):
        # Arrange
        patch_wrapper = gu_common.PatchWrapper(config_wrapper = self.config_wrapper_mock)
        patch = Files.SINGLE_OPERATION_SONIC_YANG_PATCH
        expected = Files.SINGLE_OPERATION_CONFIG_DB_PATCH

        # Act
        actual = patch_wrapper.convert_sonic_yang_patch_to_config_db_patch(patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_convert_sonic_yang_patch_to_config_db_patch__multiple_operations_patch__returns_config_db_patch(self):
        # Arrange
        config_wrapper = self.config_wrapper_mock
        patch_wrapper = gu_common.PatchWrapper(config_wrapper = config_wrapper)
        sonic_yang_patch = Files.MULTI_OPERATION_SONIC_YANG_PATCH

        # Act
        config_db_patch = patch_wrapper.convert_sonic_yang_patch_to_config_db_patch(sonic_yang_patch)

        # Assert
        self.__assert_same_patch(config_db_patch, sonic_yang_patch, config_wrapper, patch_wrapper)

    def __assert_same_patch(self, config_db_patch, sonic_yang_patch, config_wrapper, patch_wrapper):
        sonic_yang = config_wrapper.get_sonic_yang_as_json()
        config_db = config_wrapper.get_config_db_as_json()

        after_update_sonic_yang = patch_wrapper.simulate_patch(sonic_yang_patch, sonic_yang)
        after_update_config_db = patch_wrapper.simulate_patch(config_db_patch, config_db)
        after_update_config_db_cropped = config_wrapper.crop_tables_without_yang(after_update_config_db)

        after_update_sonic_yang_as_config_db = \
            config_wrapper.convert_sonic_yang_to_config_db(after_update_sonic_yang)

        self.assertTrue(patch_wrapper.verify_same_json(after_update_config_db_cropped, after_update_sonic_yang_as_config_db))


class TestRewritePatchEmptyingTables(unittest.TestCase):
    def _ops(self, patch):
        return [dict(op) for op in patch]

    def test_rewrite__no_empty_tables__returns_original_patch(self):
        patch = jsonpatch.JsonPatch(
            [{"op": "remove", "path": "/VLAN/Vlan10"}])
        current = {"VLAN": {"Vlan10": {}, "Vlan20": {}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, [])

        self.assertIs(actual, patch)

    def test_rewrite__per_key_removes_empty_vlan_table__becomes_table_remove(self):
        # An automation script only knows the VLAN set to delete, not whether the table empties.
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/VLAN/Vlan20"},
            {"op": "remove", "path": "/VLAN/Vlan52"},
        ])
        current = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
                "Vlan52": {"vlanid": "52"},
            }
        }

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertEqual([{"op": "remove", "path": "/VLAN"}], self._ops(actual))

    def test_rewrite__mixed_patch__only_emptied_table_is_rewritten(self):
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "replace", "path": "/PORT/Ethernet0/description", "value": "uplink"},
        ])
        current = {
            "VLAN": {"Vlan10": {"vlanid": "10"}},
            "PORT": {"Ethernet0": {"description": "old"}},
        }

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        # Table-level remove is emitted at the first rewritten key's position;
        # unrelated operations keep their original relative order.
        self.assertEqual(
            [
                {"op": "remove", "path": "/VLAN"},
                {"op": "replace", "path": "/PORT/Ethernet0/description", "value": "uplink"},
            ],
            self._ops(actual),
        )

    def test_rewrite__already_table_level_remove__unchanged(self):
        patch = jsonpatch.JsonPatch([{"op": "remove", "path": "/VLAN"}])
        current = {"VLAN": {"Vlan10": {"vlanid": "10"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__add_empty_table__unchanged(self):
        patch = jsonpatch.JsonPatch(
            [{"op": "add", "path": "/VLAN", "value": {}}])
        current = {"PORT": {"Ethernet0": {}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__replace_table_with_empty_object__unchanged(self):
        patch = jsonpatch.JsonPatch(
            [{"op": "replace", "path": "/VLAN", "value": {}}])
        current = {"VLAN": {"Vlan10": {"vlanid": "10"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__multiple_emptied_tables__rewrites_each(self):
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/ACL_TABLE/EVERFLOW"},
        ])
        current = {
            "VLAN": {"Vlan10": {"vlanid": "10"}},
            "ACL_TABLE": {"EVERFLOW": {"type": "MIRROR"}},
        }

        actual = gu_common.rewrite_patch_emptying_tables(
            patch, current, ["VLAN", "ACL_TABLE"])

        self.assertEqual(
            [
                {"op": "remove", "path": "/VLAN"},
                {"op": "remove", "path": "/ACL_TABLE"},
            ],
            self._ops(actual),
        )

    def test_rewrite__whole_config_replace_with_empty_table__unchanged(self):
        patch = jsonpatch.JsonPatch(
            [{"op": "replace", "path": "", "value": {"VLAN": {}}}])
        current = {"VLAN": {"Vlan10": {"vlanid": "10"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__field_level_remove__unchanged(self):
        patch = jsonpatch.JsonPatch(
            [{"op": "remove", "path": "/VLAN/Vlan10/description"}])
        current = {"VLAN": {"Vlan10": {"description": "old"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__key_remove_mixed_with_replace_on_same_table__unchanged(self):
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "replace", "path": "/VLAN", "value": {}},
        ])
        current = {"VLAN": {"Vlan10": {"vlanid": "10"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__copy_from_emptied_table__unchanged(self):
        # RFC 6902 copy names the source in "from". Rewriting key-removes to
        # remove /VLAN would delete that source before the copy runs.
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan20"},
            {"op": "copy", "from": "/VLAN/Vlan10", "path": "/OTHER/Y"},
            {"op": "remove", "path": "/VLAN/Vlan10"},
        ])
        current = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "OTHER": {},
        }

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__move_from_emptied_table__unchanged(self):
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan20"},
            {"op": "move", "from": "/VLAN/Vlan10", "path": "/OTHER/Y"},
        ])
        current = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "OTHER": {},
        }

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertIs(actual, patch)

    def test_rewrite__copy_from_other_table__still_rewrites_emptied_table(self):
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "copy", "from": "/PORT/Ethernet0", "path": "/OTHER/Y"},
        ])
        current = {
            "VLAN": {"Vlan10": {"vlanid": "10"}},
            "PORT": {"Ethernet0": {"speed": "100000"}},
            "OTHER": {},
        }

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertEqual(
            [
                {"op": "remove", "path": "/VLAN"},
                {"op": "copy", "from": "/PORT/Ethernet0", "path": "/OTHER/Y"},
            ],
            self._ops(actual),
        )

    def test_rewrite__ignored_from_on_remove__still_rewrites(self):
        # JSON Patch ignores extra members on remove. A leftover from must not
        # skip the key-remove rewrite or raise while parsing.
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10", "from": "/VLAN/Vlan10"},
        ])
        current = {"VLAN": {"Vlan10": {"vlanid": "10"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertEqual([{"op": "remove", "path": "/VLAN"}], self._ops(actual))

    def test_rewrite__ignored_malformed_from_on_remove__still_rewrites(self):
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10", "from": "not a pointer"},
        ])
        current = {"VLAN": {"Vlan10": {"vlanid": "10"}}}

        actual = gu_common.rewrite_patch_emptying_tables(patch, current, ["VLAN"])

        self.assertEqual([{"op": "remove", "path": "/VLAN"}], self._ops(actual))


class TestPathAddressing(unittest.TestCase):
    def setUp(self):
        self.path_addressing = gu_common.PathAddressing(gu_common.ConfigWrapper())
        self.sy_only_models = sonic_yang.SonicYang(gu_common.YANG_DIR)
        self.sy_only_models.loadYangModel()

    def test_get_path_tokens(self):
        def check(path, tokens):
            expected=tokens
            actual=self.path_addressing.get_path_tokens(path)
            self.assertEqual(expected, actual)

        check("", [])
        check("/", [])
        check("/token", ["token"])
        check("/more/than/one/token", ["more", "than", "one", "token"])
        check("/has/numbers/0/and/symbols/^", ["has", "numbers", "0", "and", "symbols", "^"])
        check("/~0/this/is/telda", ["~", "this", "is", "telda"])
        check("/~1/this/is/forward-slash", ["/", "this", "is", "forward-slash"])
        check("/\\\\/no-escaping", ["\\\\", "no-escaping"])
        check("////empty/tokens/are/ok", ["", "", "", "empty", "tokens", "are", "ok"])

    def test_create_path(self):
        def check(tokens, path):
            expected=path
            actual=self.path_addressing.create_path(tokens)
            self.assertEqual(expected, actual)

        check([], "",)
        check([""], "/",)
        check(["token"], "/token")
        check(["more", "than", "one", "token"], "/more/than/one/token")
        check(["has", "numbers", "0", "and", "symbols", "^"], "/has/numbers/0/and/symbols/^")
        check(["~", "this", "is", "telda"], "/~0/this/is/telda")
        check(["/", "this", "is", "forward-slash"], "/~1/this/is/forward-slash")
        check(["\\\\", "no-escaping"], "/\\\\/no-escaping")
        check(["", "", "", "empty", "tokens", "are", "ok"], "////empty/tokens/are/ok")
        check(["~token", "telda-not-followed-by-0-or-1"], "/~0token/telda-not-followed-by-0-or-1")

    def test_get_xpath_tokens(self):
        def check(path, tokens):
            expected=tokens
            actual=self.path_addressing.get_xpath_tokens(path)
            self.assertEqual(expected, actual)

        self.assertRaises(ValueError, check, "", [])
        check("/", [])
        check("/token", ["token"])
        check("/more/than/one/token", ["more", "than", "one", "token"])
        check("/multi/tokens/with/empty/last/token/", ["multi", "tokens", "with", "empty", "last", "token", ""])
        check("/has/numbers/0/and/symbols/^", ["has", "numbers", "0", "and", "symbols", "^"])
        check("/has[a='predicate']/in/the/beginning", ["has[a='predicate']", "in", "the", "beginning"])
        check("/ha/s[a='predicate']/in/the/middle", ["ha", "s[a='predicate']", "in", "the", "middle"])
        check("/ha/s[a='predicate-in-the-end']", ["ha", "s[a='predicate-in-the-end']"])
        check("/it/has[more='than'][one='predicate']/somewhere", ["it", "has[more='than'][one='predicate']", "somewhere"])
        check("/ha/s[a='predicate\"with']/double-quotes/inside", ["ha", "s[a='predicate\"with']", "double-quotes", "inside"])
        check('/a/predicate[with="double"]/quotes', ["a", 'predicate[with="double"]', "quotes"])
        check('/multiple["predicate"][with="double"]/quotes', ['multiple["predicate"][with="double"]', "quotes"])
        check('/multiple["predicate"][with="double"]/quotes', ['multiple["predicate"][with="double"]', "quotes"])
        check('/ha/s[a="predicate\'with"]/single-quote/inside', ["ha", 's[a="predicate\'with"]', "single-quote", "inside"])
        # XPATH 1.0 does not support single-quote within single-quoted string. str literal can be '[^']*'
        # Not validating no single-quote within single-quoted string
        check("/a/mix['of''quotes\"does']/not/work/well", ["a", "mix['of''quotes\"does']", "not", "work", "well"])
        # XPATH 1.0 does not support double-quotes within double-quoted string. str literal can be "[^"]*"
        # Not validating no double-quotes within double-quoted string
        check('/a/mix["of""quotes\'does"]/not/work/well', ["a", 'mix["of""quotes\'does"]', "not", "work", "well"])

    def test_find_ref_paths__ref_is_the_whole_key__returns_ref_paths(self):
        # Arrange
        path = "/PORT/Ethernet0"
        expected = [
            "/ACL_TABLE/NO-NSW-PACL-V4/ports/0",
            "/VLAN_MEMBER/Vlan1000|Ethernet0",
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CROPPED_CONFIG_DB_AS_JSON)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__ref_is_a_part_of_key__returns_ref_paths(self):
        # Arrange
        path = "/VLAN/Vlan1000"
        expected = [
            "/VLAN_INTERFACE/Vlan1000",
            "/VLAN_INTERFACE/Vlan1000|192.168.0.1~121",
            "/VLAN_MEMBER/Vlan1000|Ethernet0",
            "/VLAN_MEMBER/Vlan1000|Ethernet4",
            "/VLAN_MEMBER/Vlan1000|Ethernet8",
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CROPPED_CONFIG_DB_AS_JSON)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__ref_is_in_multilist__returns_ref_paths(self):
        # Arrange
        path = "/PORT/Ethernet8"
        expected = [
            "/INTERFACE/Ethernet8",
            "/INTERFACE/Ethernet8|10.0.0.1~130",
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CONFIG_DB_WITH_INTERFACE)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__ref_is_in_leafref_union__returns_ref_paths(self):
        # Arrange
        path = "/PORTCHANNEL/PortChannel0001"
        expected = [
            "/ACL_TABLE/NO-NSW-PACL-V4/ports/1",
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CONFIG_DB_WITH_PORTCHANNEL_AND_ACL)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__path_is_table__returns_ref_paths(self):
        # Arrange
        path = "/PORT"
        expected = [
            "/ACL_TABLE/DATAACL/ports/0",
            "/ACL_TABLE/EVERFLOW/ports/0",
            "/ACL_TABLE/EVERFLOWV6/ports/0",
            "/ACL_TABLE/EVERFLOWV6/ports/1",
            "/ACL_TABLE/NO-NSW-PACL-V4/ports/0",
            "/VLAN_MEMBER/Vlan1000|Ethernet0",
            "/VLAN_MEMBER/Vlan1000|Ethernet4",
            "/VLAN_MEMBER/Vlan1000|Ethernet8"
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CROPPED_CONFIG_DB_AS_JSON)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__whole_config_path__returns_all_refs(self):
        # Arrange
        path = ""
        expected = [
            "/ACL_TABLE/DATAACL/ports/0",
            "/ACL_TABLE/EVERFLOW/ports/0",
            "/ACL_TABLE/EVERFLOWV6/ports/0",
            "/ACL_TABLE/EVERFLOWV6/ports/1",
            "/ACL_TABLE/NO-NSW-PACL-V4/ports/0",
            "/VLAN_INTERFACE/Vlan1000",
            "/VLAN_INTERFACE/Vlan1000|192.168.0.1~121",
            "/VLAN_MEMBER/Vlan1000|Ethernet0",
            "/VLAN_MEMBER/Vlan1000|Ethernet4",
            "/VLAN_MEMBER/Vlan1000|Ethernet8",
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CROPPED_CONFIG_DB_AS_JSON)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__path_and_ref_paths_are_under_same_yang_container__returns_ref_paths(self):
        # Arrange
        path = "/LOOPBACK_INTERFACE/Loopback0"
        expected = [
            self.path_addressing.create_path(["LOOPBACK_INTERFACE", "Loopback0|10.1.0.32/32"]),
            self.path_addressing.create_path(["LOOPBACK_INTERFACE", "Loopback0|1100:1::32/128"]),
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CONFIG_DB_WITH_LOOPBACK_INTERFACES)

        # Assert
        self.assertEqual(expected, actual)

    def test_find_ref_paths__does_not_remove_tables_without_yang(self):
        # Arrange
        config = Files.CONFIG_DB_AS_JSON # This has a table without yang named 'TABLE_WITHOUT_YANG'
        any_path = ""
        expected_config = copy.deepcopy(config)

        # Act
        self.path_addressing.find_ref_paths(any_path, config)

        # Assert
        self.assertEqual(expected_config, config)

    def test_find_ref_paths__ref_path_is_leaflist_in_yang_but_string_in_config_db__path_to_string_returned(self):
        # Arrange
        path = "/BUFFER_PROFILE/egress_lossless_profile"
        expected = [
            "/BUFFER_PORT_EGRESS_PROFILE_LIST/Ethernet9/profile_list",
        ]

        # Act
        actual = self.path_addressing.find_ref_paths(path, Files.CONFIG_DB_WITH_PROFILE_LIST)

        # Assert
        self.assertEqual(expected, actual)

    def test_convert_path_to_xpath(self):
        def check(path, xpath, config=None):
            if not config:
                config = Files.CROPPED_CONFIG_DB_AS_JSON

            expected=xpath
            actual=self.path_addressing.convert_path_to_xpath(path, config, self.sy_only_models)
            self.assertEqual(expected, actual)

        check(path="", xpath="/")
        check(path="/VLAN_MEMBER", xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER")
        check(path="/VLAN/Vlan1000/dhcp_servers",
              xpath="/sonic-vlan:sonic-vlan/VLAN/VLAN_LIST[name='Vlan1000']/dhcp_servers")
        check(path="/VLAN/Vlan1000/dhcp_servers/0",
              xpath="/sonic-vlan:sonic-vlan/VLAN/VLAN_LIST[name='Vlan1000']/dhcp_servers[.='192.0.0.1']")
        check(path="/PORT/Ethernet0/lanes", xpath="/sonic-port:sonic-port/PORT/PORT_LIST[name='Ethernet0']/lanes")
        check(path="/ACL_TABLE/NO-NSW-PACL-V4/ports/0",
              xpath="/sonic-acl:sonic-acl/ACL_TABLE/ACL_TABLE_LIST[ACL_TABLE_NAME='NO-NSW-PACL-V4']/ports[.='Ethernet0']")
        check(path="/ACL_TABLE/NO-NSW-PACL-V4/ports/0",
              xpath="/sonic-acl:sonic-acl/ACL_TABLE/ACL_TABLE_LIST[ACL_TABLE_NAME='NO-NSW-PACL-V4']/ports[.='Ethernet0']")
        check(path="/VLAN_MEMBER/Vlan1000|Ethernet8/tagging_mode",
             xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']/tagging_mode")
        check(path="/VLAN_MEMBER/Vlan1000|Ethernet8",
              xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']")
        check(path="/DEVICE_METADATA/localhost/hwsku",
              xpath="/sonic-device_metadata:sonic-device_metadata/DEVICE_METADATA/localhost/hwsku",
              config=Files.CONFIG_DB_WITH_DEVICE_METADATA)
        check(path="/FLEX_COUNTER_TABLE/BUFFER_POOL_WATERMARK/FLEX_COUNTER_STATUS",
              xpath="/sonic-flex_counter:sonic-flex_counter/FLEX_COUNTER_TABLE/BUFFER_POOL_WATERMARK/FLEX_COUNTER_STATUS",
              config=Files.CONTRAINER_WITH_CONTAINER_CONFIG_DB)
        check(path="/ACL_RULE/SSH_ONLY|RULE1/L4_SRC_PORT",
              xpath="/sonic-acl:sonic-acl/ACL_RULE/ACL_RULE_LIST[ACL_TABLE_NAME='SSH_ONLY'][RULE_NAME='RULE1']/L4_SRC_PORT",
              config=Files.CONFIG_DB_CHOICE)
        check(path="/INTERFACE/Ethernet8",
              xpath="/sonic-interface:sonic-interface/INTERFACE/INTERFACE_LIST[name='Ethernet8']",
              config=Files.CONFIG_DB_WITH_INTERFACE)
        check(path="/INTERFACE/Ethernet8|10.0.0.1~130",
              xpath="/sonic-interface:sonic-interface/INTERFACE/INTERFACE_IPPREFIX_LIST[name='Ethernet8'][ip-prefix='10.0.0.1/30']",
              config=Files.CONFIG_DB_WITH_INTERFACE)
        check(path="/INTERFACE/Ethernet8|10.0.0.1~130/scope",
              xpath="/sonic-interface:sonic-interface/INTERFACE/INTERFACE_IPPREFIX_LIST[name='Ethernet8'][ip-prefix='10.0.0.1/30']/scope",
              config=Files.CONFIG_DB_WITH_INTERFACE)
        check(path="/PORTCHANNEL_INTERFACE",
              xpath="/sonic-portchannel:sonic-portchannel/PORTCHANNEL_INTERFACE",
              config=Files.CONFIG_DB_WITH_PORTCHANNEL_INTERFACE)
        check(path="/PORTCHANNEL_INTERFACE/PortChannel0001|1.1.1.1~124",
              xpath="/sonic-portchannel:sonic-portchannel/PORTCHANNEL_INTERFACE/PORTCHANNEL_INTERFACE_IPPREFIX_LIST[name='PortChannel0001'][ip_prefix='1.1.1.1/24']",
              config=Files.CONFIG_DB_WITH_PORTCHANNEL_INTERFACE)
        check(path="/BGP_NEIGHBOR/1.2.3.4/holdtime",
              xpath="/sonic-bgp-neighbor:sonic-bgp-neighbor/BGP_NEIGHBOR/BGP_NEIGHBOR_TEMPLATE_LIST[neighbor='1.2.3.4']/holdtime",
              config=Files.CONFIG_DB_WITH_BGP_NEIGHBOR)
        check(path="/BGP_NEIGHBOR/default|1.2.3.4/asn",
              xpath="/sonic-bgp-neighbor:sonic-bgp-neighbor/BGP_NEIGHBOR/BGP_NEIGHBOR_LIST[vrf_name='default'][neighbor='1.2.3.4']/asn",
              config=Files.CONFIG_DB_WITH_BGP_NEIGHBOR)
        check(path="/BGP_MONITORS/5.6.7.8/name",
              xpath="/sonic-bgp-monitor:sonic-bgp-monitor/BGP_MONITORS/BGP_MONITORS_LIST[addr='5.6.7.8']/name",
              config=Files.CONFIG_DB_WITH_BGP_NEIGHBOR)
        check(path="/LLDP/GLOBAL/mode",
              xpath="/sonic-lldp:sonic-lldp/LLDP/GLOBAL/mode",
              config=Files.CONFIG_DB_WITH_LLDP)
        check(path="/BUFFER_PORT_EGRESS_PROFILE_LIST/Ethernet9/profile_list",
              xpath="/sonic-buffer-port-egress-profile-list:sonic-buffer-port-egress-profile-list/BUFFER_PORT_EGRESS_PROFILE_LIST/BUFFER_PORT_EGRESS_PROFILE_LIST_LIST[port='Ethernet9']/profile_list",
              config=Files.CONFIG_DB_WITH_PROFILE_LIST)
        check(path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1",
              xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1/2",
              xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']/DOT1P_TO_TC_MAP[dot1p='2']",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(path="/EXP_TO_FC_MAP/Exp_to_fc_map2/4",
              xpath="/sonic-exp-fc-map:sonic-exp-fc-map/EXP_TO_FC_MAP/EXP_TO_FC_MAP_LIST[name='Exp_to_fc_map2']/EXP_TO_FC_MAP[exp='4']",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)

    def test_convert_xpath_to_path(self):
        def check(xpath, path, config=None):
            if not config:
                config = Files.CROPPED_CONFIG_DB_AS_JSON

            expected=path
            actual=self.path_addressing.convert_xpath_to_path(xpath, config, self.sy_only_models)
            self.assertEqual(expected, actual)

        check(xpath="/",path="")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER", path="/VLAN_MEMBER")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST",path="/VLAN_MEMBER")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']",
              path="/VLAN_MEMBER/Vlan1000|Ethernet8")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']/name",
              path="/VLAN_MEMBER/Vlan1000|Ethernet8")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']/port",
              path="/VLAN_MEMBER/Vlan1000|Ethernet8")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']/tagging_mode",
              path="/VLAN_MEMBER/Vlan1000|Ethernet8/tagging_mode")
        check(xpath="/sonic-vlan:sonic-acl/ACL_RULE", path="/ACL_RULE")
        check(xpath="/sonic-vlan:sonic-acl/ACL_RULE/ACL_RULE_LIST[ACL_TABLE_NAME='SSH_ONLY'][RULE_NAME='RULE1']",
              path="/ACL_RULE/SSH_ONLY|RULE1",
              config=Files.CONFIG_DB_CHOICE)
        check(xpath="/sonic-acl:sonic-acl/ACL_RULE/ACL_RULE_LIST[ACL_TABLE_NAME='SSH_ONLY'][RULE_NAME='RULE1']/L4_SRC_PORT",
              path="/ACL_RULE/SSH_ONLY|RULE1/L4_SRC_PORT",
              config=Files.CONFIG_DB_CHOICE)
        check(xpath="/sonic-vlan:sonic-vlan/VLAN/VLAN_LIST[name='Vlan1000']/dhcp_servers",
              path="/VLAN/Vlan1000/dhcp_servers")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN/VLAN_LIST[name='Vlan1000']/dhcp_servers[.='192.0.0.1']",
              path="/VLAN/Vlan1000/dhcp_servers/0")
        check(xpath="/sonic-port:sonic-port/PORT/PORT_LIST[name='Ethernet0']/lanes", path="/PORT/Ethernet0/lanes")
        check(xpath="/sonic-acl:sonic-acl/ACL_TABLE/ACL_TABLE_LIST[ACL_TABLE_NAME='NO-NSW-PACL-V4']/ports[.='Ethernet0']",
              path="/ACL_TABLE/NO-NSW-PACL-V4/ports/0")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']/tagging_mode",
              path="/VLAN_MEMBER/Vlan1000|Ethernet8/tagging_mode")
        check(xpath="/sonic-vlan:sonic-vlan/VLAN_MEMBER/VLAN_MEMBER_LIST[name='Vlan1000'][port='Ethernet8']",
              path="/VLAN_MEMBER/Vlan1000|Ethernet8")
        check(xpath="/sonic-device_metadata:sonic-device_metadata/DEVICE_METADATA/localhost/hwsku",
              path="/DEVICE_METADATA/localhost/hwsku",
              config=Files.CONFIG_DB_WITH_DEVICE_METADATA)
        check(xpath="/sonic-flex_counter:sonic-flex_counter/FLEX_COUNTER_TABLE/BUFFER_POOL_WATERMARK",
              path="/FLEX_COUNTER_TABLE/BUFFER_POOL_WATERMARK",
              config=Files.CONTRAINER_WITH_CONTAINER_CONFIG_DB)
        check(xpath="/sonic-flex_counter:sonic-flex_counter/FLEX_COUNTER_TABLE/BUFFER_POOL_WATERMARK/FLEX_COUNTER_STATUS",
              path="/FLEX_COUNTER_TABLE/BUFFER_POOL_WATERMARK/FLEX_COUNTER_STATUS",
              config=Files.CONTRAINER_WITH_CONTAINER_CONFIG_DB)
        check(xpath="/sonic-interface:sonic-interface/INTERFACE/INTERFACE_LIST[name='Ethernet8']",
              path="/INTERFACE/Ethernet8",
              config=Files.CONFIG_DB_WITH_INTERFACE)
        check(xpath="/sonic-interface:sonic-interface/INTERFACE/INTERFACE_IPPREFIX_LIST[name='Ethernet8'][ip-prefix='10.0.0.1/30']",
              path="/INTERFACE/Ethernet8|10.0.0.1~130",
              config=Files.CONFIG_DB_WITH_INTERFACE)
        check(xpath="/sonic-interface:sonic-interface/INTERFACE/INTERFACE_IPPREFIX_LIST[name='Ethernet8'][ip-prefix='10.0.0.1/30']/scope",
              path="/INTERFACE/Ethernet8|10.0.0.1~130/scope",
              config=Files.CONFIG_DB_WITH_INTERFACE)
        check(xpath="/sonic-portchannel:sonic-portchannel/PORTCHANNEL_INTERFACE",
              path="/PORTCHANNEL_INTERFACE",
              config=Files.CONFIG_DB_WITH_PORTCHANNEL_INTERFACE)
        check(xpath="/sonic-portchannel:sonic-portchannel/PORTCHANNEL_INTERFACE/PORTCHANNEL_INTERFACE_IPPREFIX_LIST[name='PortChannel0001'][ip_prefix='1.1.1.1/24']",
              path="/PORTCHANNEL_INTERFACE/PortChannel0001|1.1.1.1~124",
              config=Files.CONFIG_DB_WITH_PORTCHANNEL_INTERFACE)
        check(xpath="/sonic-bgp-neighbor:sonic-bgp-neighbor/BGP_NEIGHBOR/BGP_NEIGHBOR_TEMPLATE_LIST[neighbor='1.2.3.4']/holdtime",
              path="/BGP_NEIGHBOR/1.2.3.4/holdtime",
              config=Files.CONFIG_DB_WITH_BGP_NEIGHBOR)
        check(xpath="/sonic-bgp-neighbor:sonic-bgp-neighbor/BGP_NEIGHBOR/BGP_NEIGHBOR_LIST[vrf_name='default'][neighbor='1.2.3.4']/asn",
              path="/BGP_NEIGHBOR/default|1.2.3.4/asn",
              config=Files.CONFIG_DB_WITH_BGP_NEIGHBOR)
        check(xpath="/sonic-bgp-monitor:sonic-bgp-monitor/BGP_MONITORS/BGP_MONITORS_LIST[addr='5.6.7.8']/name",
              path="/BGP_MONITORS/5.6.7.8/name",
              config=Files.CONFIG_DB_WITH_BGP_NEIGHBOR)
        check(xpath="/sonic-lldp:sonic-lldp/LLDP/GLOBAL/mode",
              path="/LLDP/GLOBAL/mode",
              config=Files.CONFIG_DB_WITH_LLDP)
        check(xpath="/sonic-buffer-port-egress-profile-list:sonic-buffer-port-egress-profile-list/BUFFER_PORT_EGRESS_PROFILE_LIST/BUFFER_PORT_EGRESS_PROFILE_LIST_LIST[port='Ethernet9']/profile_list",
              path="/BUFFER_PORT_EGRESS_PROFILE_LIST/Ethernet9/profile_list",
              config=Files.CONFIG_DB_WITH_PROFILE_LIST)
        check(xpath="/sonic-buffer-port-egress-profile-list:sonic-buffer-port-egress-profile-list/BUFFER_PORT_EGRESS_PROFILE_LIST/BUFFER_PORT_EGRESS_PROFILE_LIST_LIST[port='Ethernet9']/profile_list[.='egress_lossy_profile']",
              path="/BUFFER_PORT_EGRESS_PROFILE_LIST/Ethernet9/profile_list",
              config=Files.CONFIG_DB_WITH_PROFILE_LIST)
        check(xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']",
              path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']/DOT1P_TO_TC_MAP",
              path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']/DOT1P_TO_TC_MAP[dot1p='2']",
              path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1/2",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']/DOT1P_TO_TC_MAP[dot1p='2']/dot1p",
              path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1/2",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(xpath="/sonic-dot1p-tc-map:sonic-dot1p-tc-map/DOT1P_TO_TC_MAP/DOT1P_TO_TC_MAP_LIST[name='Dot1p_to_tc_map1']/DOT1P_TO_TC_MAP[dot1p='2']/tc",
              path="/DOT1P_TO_TC_MAP/Dot1p_to_tc_map1/2",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)
        check(xpath="/sonic-exp-fc-map:sonic-exp-fc-map/EXP_TO_FC_MAP/EXP_TO_FC_MAP_LIST[name='Exp_to_fc_map2']/EXP_TO_FC_MAP[exp='4']",
              path="/EXP_TO_FC_MAP/Exp_to_fc_map2/4",
              config=Files.CONFIG_DB_WITH_TYPE1_TABLES)

    def test_has_path(self):
        def check(config, path, expected):
            actual=self.path_addressing.has_path(config, path)
            self.assertEqual(expected, actual)

        check(config={},
              path="",
              expected=True)
        check(config={"TABLE":{}},
              path="",
              expected=True)
        check(config={},
              path="/TABLE",
              expected=False)
        check(config={"TABLE":{}},
              path="/ANOTHER_TABLE",
              expected=False)
        check(config={"TABLE":{}},
              path="/ANOTHER_TABLE",
              expected=False)
        check(config={"TABLE":{"key1":{"key11":{"key111":"value111"}}}},
              path="/TABLE/key1/key11/key111",
              expected=True)
        check(config={"TABLE":{"key1":{"key11":{"key111":"value111"}}}},
              path="/TABLE/key1",
              expected=True)
        check(config={"TABLE":{"key1":{"key11":{"key111":"value111"}}}},
              path="/TABLE/key1/key1",
              expected=False)
        check(config={"ANOTHER_TABLE": {}, "TABLE":{"key1":{"key11":{"key111":"value111"}}}},
              path="/TABLE/key1/key11",
              expected=True)
        check(config={"ANOTHER_TABLE": {}, "TABLE":{"key1":{"key11":{"key111":[1,2,3,4,5]}}}},
              path="/TABLE/key1/key11/key111/4",
              expected=True)
        check(config={"ANOTHER_TABLE": {}, "TABLE":{"key1":{"key11":{"key111":[1,2,3,4,5]}}}},
              path="/TABLE/key1/key11/key111/5",
              expected=False)
