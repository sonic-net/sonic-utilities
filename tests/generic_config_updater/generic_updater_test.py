import copy
import json
import jsonpatch
import os
import shutil
import unittest

from datetime import datetime, timezone
from unittest.mock import MagicMock, Mock, call, patch
from .gutest_helpers import create_side_effect_dict, create_side_effect_skipfirstarg_dict, Files

import generic_config_updater.generic_updater as gu
import generic_config_updater.patch_sorter as ps
import generic_config_updater.change_applier as ca
from generic_config_updater.gu_common import EmptyTableError, IllegalPatchOperationError, JsonChange, PatchWrapper

# import sys
# sys.path.insert(0,'../../generic_config_updater')
# import generic_updater as gu

class TestPatchApplier(unittest.TestCase):
    def test_atomic_sampling_mode_switch_validates_final_target(self):
        old_config = {'SFLOW': {'global': {'admin_state': 'down'}}}
        new_config = {'PORT_MIRROR_SAMPLE': {'Ethernet0|rx': {'admin_state': 'up'}}}
        sampling_patch = gu.jsonpatch.JsonPatch([
            {'op': 'remove', 'path': '/SFLOW'},
            {'op': 'add', 'path': '/PORT_MIRROR_SAMPLE', 'value': new_config['PORT_MIRROR_SAMPLE']},
        ])
        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = [old_config, new_config]
        config_wrapper.get_empty_tables.return_value = []
        sorter = Mock()
        sorter.sort.return_value = []
        patch_applier = gu.PatchApplier(
            patchsorter=sorter, changeapplier=Mock(), config_wrapper=config_wrapper,
            patch_wrapper=gu.PatchWrapper(config_wrapper)
        )

        with patch.object(gu.port_mirror, 'validate_sampling_config',
                          wraps=gu.port_mirror.validate_sampling_config) as validate:
            patch_applier.apply(sampling_patch)

        validate.assert_called_once_with(new_config)

    def test_sampling_conflict_rejected_before_sorting_or_writing(self):
        patch_applier = self.__create_patch_applier()
        patch_applier.patch_wrapper.simulate_config_db_patch.side_effect = None
        patch_applier.patch_wrapper.simulate_config_db_patch.return_value = {
            'SFLOW': {'global': {'admin_state': 'down'}},
            'PORT_MIRROR_SAMPLE': {'Ethernet0|rx': {'admin_state': 'down'}},
        }

        with self.assertRaisesRegex(ValueError, 'cannot coexist'):
            patch_applier.apply(Files.MULTI_OPERATION_CONFIG_DB_PATCH)

        patch_applier.patchsorter.sort.assert_not_called()
        patch_applier.changeapplier.apply.assert_not_called()

    def test_apply__invalid_patch_producing_empty_tables__failure(self):
        # Arrange
        patch_applier = self.__create_patch_applier(valid_patch_does_not_produce_empty_tables=False)

        # Act and assert
        self.assertRaises(ValueError, patch_applier.apply, Files.MULTI_OPERATION_CONFIG_DB_PATCH)

    def test_apply__json_not_fully_updated__failure(self):
        # Arrange
        patch_applier = self.__create_patch_applier(verified_same_config=False)

        # Act and assert
        self.assertRaises(gu.GenericConfigUpdaterError, patch_applier.apply, Files.MULTI_OPERATION_CONFIG_DB_PATCH)

    def test_apply__no_errors__update_successful(self):
        # Arrange
        changes = [Mock(), Mock()]
        patch_applier = self.__create_patch_applier(changes)

        # Act
        patch_applier.apply(Files.MULTI_OPERATION_CONFIG_DB_PATCH)

        # Assert
        patch_applier.config_wrapper.get_config_db_as_json.assert_has_calls([call(), call()])
        patch_applier.patch_wrapper.simulate_config_db_patch.assert_has_calls(
            [call(Files.MULTI_OPERATION_CONFIG_DB_PATCH, Files.CONFIG_DB_AS_JSON)])
        patch_applier.patchsorter.sort.assert_has_calls([call(Files.MULTI_OPERATION_CONFIG_DB_PATCH, trace_io=None)])
        patch_applier.changeapplier.apply.assert_called()
        patch_applier.patch_wrapper.verify_same_json.assert_has_calls(
            [call(Files.CONFIG_DB_AFTER_MULTI_PATCH, Files.CONFIG_DB_AFTER_MULTI_PATCH)])

    def test_apply__key_removes_emptying_table__rewrites_to_table_remove(self):
        # Per-key VLAN deletes that empty the table must be rewritten to a
        # table-level remove so an automation script does not have to inspect running config.
        old_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        emptying_ops = [
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/VLAN/Vlan20"},
        ]
        emptying_patch = jsonpatch.JsonPatch(emptying_ops)
        rewritten_ops = [{"op": "remove", "path": "/VLAN"}]
        target_with_empty_vlan = {
            "VLAN": {},
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        target_without_vlan = {
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = [
            old_config, old_config, target_without_vlan]
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["VLAN"] if cfg.get("VLAN") == {} else []
        )

        patch_wrapper = Mock()

        def simulate(p, cfg):
            ops = [dict(op) for op in p]
            if ops == emptying_ops:
                return target_with_empty_vlan
            return target_without_vlan

        patch_wrapper.simulate_config_db_patch.side_effect = simulate
        patch_wrapper.verify_same_json.return_value = True

        # sort() can split remove /VLAN into a key remove plus a later table
        # remove. The key remove stays in sorter order, and the table remove is
        # guarded by the keys still present at that point.
        split_changes = [
            JsonChange(jsonpatch.JsonPatch(
                [{"op": "remove", "path": "/VLAN/Vlan10"}])),
            JsonChange(jsonpatch.JsonPatch(
                [{"op": "remove", "path": "/VLAN"}])),
        ]
        patchsorter = Mock()
        patchsorter.sort.return_value = split_changes
        changeapplier = Mock()
        changeapplier.apply.return_value = target_without_vlan

        patch_applier = gu.PatchApplier(patchsorter, changeapplier, config_wrapper, patch_wrapper)
        patch_applier.apply(emptying_patch, rewrite_emptying_tables=True)

        apply_calls = patch_applier.changeapplier.apply.call_args_list
        self.assertEqual(2, len(apply_calls))
        self.assertIs(split_changes[0], apply_calls[0][0][1])
        self.assertIsNone(apply_calls[0].kwargs.get("table_key_snapshot"))
        self.assertEqual(rewritten_ops, [dict(op) for op in apply_calls[1][0][1].patch])
        self.assertEqual(
            {"VLAN": ["Vlan20"]},
            apply_calls[1].kwargs.get("table_key_snapshot"))
        sorted_patch = patch_applier.patchsorter.sort.call_args[0][0]
        self.assertEqual(rewritten_ops, [dict(op) for op in sorted_patch])
        config_wrapper.validate_field_operation.assert_called_once_with(
            old_config, target_with_empty_vlan)

    def test_apply__emptying_rewrite_sequential__keeps_sorted_other_ops(self):
        old_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "PORT": {"Ethernet0": {"admin_status": "up"}},
        }
        emptying_ops = [
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/VLAN/Vlan20"},
            {"op": "replace", "path": "/PORT/Ethernet0/admin_status", "value": "down"},
        ]
        emptying_patch = jsonpatch.JsonPatch(emptying_ops)
        rewritten_ops = [
            {"op": "remove", "path": "/VLAN"},
            {"op": "replace", "path": "/PORT/Ethernet0/admin_status", "value": "down"},
        ]
        target_with_empty_vlan = {
            "VLAN": {},
            "PORT": {"Ethernet0": {"admin_status": "down"}},
        }
        target_without_vlan = {
            "PORT": {"Ethernet0": {"admin_status": "down"}},
        }

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = [
            old_config, old_config, target_without_vlan]
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["VLAN"] if cfg.get("VLAN") == {} else []
        )

        patch_wrapper = Mock()

        def simulate(p, cfg):
            ops = [dict(op) for op in p]
            if ops == emptying_ops:
                return target_with_empty_vlan
            return target_without_vlan

        patch_wrapper.simulate_config_db_patch.side_effect = simulate
        patch_wrapper.verify_same_json.return_value = True

        port_down = JsonChange(jsonpatch.JsonPatch([
            {"op": "replace", "path": "/PORT/Ethernet0/admin_status", "value": "down"},
        ]))
        vlan_key = JsonChange(jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
        ]))
        vlan_table = JsonChange(jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN"},
        ]))
        port_create = JsonChange(jsonpatch.JsonPatch([
            {"op": "replace", "path": "/PORT/Ethernet0/mtu", "value": "9100"},
        ]))
        patchsorter = Mock()
        patchsorter.sort.return_value = [port_down, vlan_key, vlan_table, port_create]
        changeapplier = Mock()
        changeapplier.apply.return_value = target_without_vlan

        patch_applier = gu.PatchApplier(patchsorter, changeapplier, config_wrapper, patch_wrapper)
        patch_applier.apply(emptying_patch, rewrite_emptying_tables=True)

        apply_calls = patch_applier.changeapplier.apply.call_args_list
        self.assertEqual(4, len(apply_calls))
        self.assertIs(port_down, apply_calls[0][0][1])
        self.assertIsNone(apply_calls[0].kwargs.get("table_key_snapshot"))
        self.assertIs(vlan_key, apply_calls[1][0][1])
        self.assertIsNone(apply_calls[1].kwargs.get("table_key_snapshot"))
        self.assertEqual(
            [{"op": "remove", "path": "/VLAN"}],
            [dict(op) for op in apply_calls[2][0][1].patch])
        self.assertEqual(
            {"VLAN": ["Vlan20"]},
            apply_calls[2].kwargs.get("table_key_snapshot"))
        self.assertIs(port_create, apply_calls[3][0][1])
        self.assertIsNone(apply_calls[3].kwargs.get("table_key_snapshot"))
        sorted_patch = patch_applier.patchsorter.sort.call_args[0][0]
        self.assertEqual(rewritten_ops, [dict(op) for op in sorted_patch])

    def test_apply__emptying_rewrite_keeps_sorter_prerequisites_before_table_remove(self):
        # Emptying PORT and BUFFER_PG: the sorter sets admin-down, removes the
        # BUFFER_PG leafrefs, then removes PORT. remove /PORT must not move ahead
        # of those steps, and the admin-down step must not be dropped.
        old_config = {
            "PORT": {"Ethernet0": {"admin_status": "up"}},
            "BUFFER_PG": {"Ethernet0|3-4": {"profile": "pg_lossless"}},
        }
        emptying_ops = [
            {"op": "remove", "path": "/PORT/Ethernet0"},
            {"op": "remove", "path": "/BUFFER_PG/Ethernet0|3-4"},
        ]
        emptying_patch = jsonpatch.JsonPatch(emptying_ops)
        target_with_empty_tables = {"PORT": {}, "BUFFER_PG": {}}
        target_without_tables = {}

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = [
            old_config, old_config, target_without_tables]
        config_wrapper.get_empty_tables.side_effect = lambda cfg: [
            table for table, value in cfg.items() if value == {}]

        patch_wrapper = Mock()

        def simulate(p, cfg):
            ops = [dict(op) for op in p]
            if ops == emptying_ops:
                return target_with_empty_tables
            return target_without_tables

        patch_wrapper.simulate_config_db_patch.side_effect = simulate
        patch_wrapper.verify_same_json.return_value = True

        port_down = JsonChange(jsonpatch.JsonPatch([
            {"op": "replace", "path": "/PORT/Ethernet0/admin_status", "value": "down"},
        ]))
        buffer_pg_table = JsonChange(jsonpatch.JsonPatch([
            {"op": "remove", "path": "/BUFFER_PG"},
        ]))
        port_table = JsonChange(jsonpatch.JsonPatch([
            {"op": "remove", "path": "/PORT"},
        ]))
        patchsorter = Mock()
        patchsorter.sort.return_value = [port_down, buffer_pg_table, port_table]
        changeapplier = Mock()
        changeapplier.apply.return_value = target_without_tables

        patch_applier = gu.PatchApplier(patchsorter, changeapplier, config_wrapper, patch_wrapper)
        patch_applier.apply(emptying_patch, rewrite_emptying_tables=True)

        apply_calls = patch_applier.changeapplier.apply.call_args_list
        self.assertEqual(3, len(apply_calls))
        self.assertIs(port_down, apply_calls[0][0][1])
        self.assertIsNone(apply_calls[0].kwargs.get("table_key_snapshot"))
        self.assertEqual(
            [{"op": "remove", "path": "/BUFFER_PG"}],
            [dict(op) for op in apply_calls[1][0][1].patch])
        self.assertEqual(
            {"BUFFER_PG": ["Ethernet0|3-4"]},
            apply_calls[1].kwargs.get("table_key_snapshot"))
        self.assertEqual(
            [{"op": "remove", "path": "/PORT"}],
            [dict(op) for op in apply_calls[2][0][1].patch])
        self.assertEqual(
            {"PORT": ["Ethernet0"]},
            apply_calls[2].kwargs.get("table_key_snapshot"))

    def test_apply__emptying_rewrite_sort_rejects_invalid_target__fails_before_write(self):
        old_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        emptying_ops = [
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/VLAN/Vlan20"},
            {"op": "replace", "path": "/PORT/Ethernet0/speed", "value": "bad"},
        ]
        emptying_patch = jsonpatch.JsonPatch(emptying_ops)
        target_with_empty_vlan = {
            "VLAN": {},
            "PORT": {"Ethernet0": {"speed": "bad"}},
        }

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = [old_config, old_config]
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["VLAN"] if cfg.get("VLAN") == {} else []
        )

        patch_wrapper = Mock()

        def simulate(p, cfg):
            ops = [dict(op) for op in p]
            if ops == emptying_ops:
                return target_with_empty_vlan
            return {"PORT": {"Ethernet0": {"speed": "bad"}}}

        patch_wrapper.simulate_config_db_patch.side_effect = simulate

        patchsorter = Mock()
        patchsorter.sort.side_effect = ValueError(
            "Given patch will produce invalid config. Error: invalid speed")
        changeapplier = Mock()

        patch_applier = gu.PatchApplier(patchsorter, changeapplier, config_wrapper, patch_wrapper)

        self.assertRaises(
            ValueError,
            patch_applier.apply,
            emptying_patch,
            rewrite_emptying_tables=True,
        )
        patch_applier.patchsorter.sort.assert_called_once()
        patch_applier.changeapplier.apply.assert_not_called()

    def test_apply__emptying_rewrite_skips_if_live_table_gained_key(self):
        # Table-level remove would delete a key added after the first snapshot.
        # Re-read ConfigDB and keep key-level removes if the table no longer empties.
        old_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        live_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
                "Vlan30": {"vlanid": "30"},
            },
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        emptying_ops = [
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/VLAN/Vlan20"},
        ]
        emptying_patch = jsonpatch.JsonPatch(emptying_ops)
        live_target = {
            "VLAN": {"Vlan30": {"vlanid": "30"}},
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = [
            old_config, live_config, live_target]
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["VLAN"] if cfg.get("VLAN") == {} else []
        )

        patch_wrapper = Mock()
        patch_wrapper.simulate_config_db_patch.side_effect = (
            lambda p, cfg: jsonpatch.JsonPatch([dict(op) for op in p]).apply(
                copy.deepcopy(cfg)))
        patch_wrapper.verify_same_json.return_value = True

        changes = [Mock()]
        patchsorter = Mock()
        patchsorter.sort.return_value = changes
        changeapplier = Mock()
        changeapplier.apply.return_value = live_target

        patch_applier = gu.PatchApplier(patchsorter, changeapplier, config_wrapper, patch_wrapper)
        patch_applier.apply(emptying_patch, rewrite_emptying_tables=True)

        sorted_patch = patch_applier.patchsorter.sort.call_args[0][0]
        self.assertEqual(emptying_ops, [dict(op) for op in sorted_patch])
        self.assertIsNone(
            patch_applier.changeapplier.apply.call_args.kwargs.get("table_key_snapshot"))

    def test_apply__emptying_protected_loopback0__validates_original_transition(self):
        # Field-operation checks must run on the original simulated target.
        # A table-level rewrite of /LOOPBACK_INTERFACE would hide
        # /LOOPBACK_INTERFACE/Loopback0 from from_diff and bypass the illegal remove.
        old_config = {
            "LOOPBACK_INTERFACE": {
                "Loopback0": {},
                "Loopback0|10.1.0.32/32": {},
            }
        }
        emptying_ops = [
            {"op": "remove", "path": "/LOOPBACK_INTERFACE/Loopback0"},
            {"op": "remove", "path": "/LOOPBACK_INTERFACE/Loopback0|10.1.0.32~132"},
        ]
        emptying_patch = jsonpatch.JsonPatch(emptying_ops)
        target_with_empty_table = {"LOOPBACK_INTERFACE": {}}

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.return_value = old_config
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["LOOPBACK_INTERFACE"] if cfg.get("LOOPBACK_INTERFACE") == {} else []
        )
        config_wrapper.validate_field_operation.side_effect = IllegalPatchOperationError(
            "Operation: remove is illegal on field: /LOOPBACK_INTERFACE/Loopback0")

        patch_wrapper = Mock()
        patch_wrapper.simulate_config_db_patch.return_value = target_with_empty_table

        patch_applier = gu.PatchApplier(Mock(), Mock(), config_wrapper, patch_wrapper)

        self.assertRaises(
            IllegalPatchOperationError,
            patch_applier.apply,
            emptying_patch,
            rewrite_emptying_tables=True,
        )
        config_wrapper.validate_field_operation.assert_called_once_with(
            old_config, target_with_empty_table)
        patch_applier.changeapplier.apply.assert_not_called()

    def test_apply__rewrite_disabled_emptying_keys__fails_before_writes(self):
        # Default is rewrite off (config replace / rollback). A target that
        # still contains "TABLE": {} fails with EmptyTableError first.
        old_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        emptying_patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/VLAN/Vlan10"},
            {"op": "remove", "path": "/VLAN/Vlan20"},
        ])
        target_with_empty_vlan = {
            "VLAN": {},
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.return_value = old_config
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["VLAN"] if cfg.get("VLAN") == {} else []
        )

        patch_wrapper = Mock()
        patch_wrapper.simulate_config_db_patch.return_value = target_with_empty_vlan

        patch_applier = gu.PatchApplier(Mock(), Mock(), config_wrapper, patch_wrapper)

        self.assertRaises(EmptyTableError, patch_applier.apply, emptying_patch)
        patch_applier.changeapplier.apply.assert_not_called()
        patch_applier.patchsorter.sort.assert_not_called()

    def __create_patch_applier(self,
                               changes=None,
                               valid_patch_does_not_produce_empty_tables=True,
                               verified_same_config=True):
        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = \
            [Files.CONFIG_DB_AS_JSON, Files.CONFIG_DB_AFTER_MULTI_PATCH]
        empty_tables = [] if valid_patch_does_not_produce_empty_tables else ["AnyTable"]
        config_wrapper.get_empty_tables.side_effect = \
            create_side_effect_dict({(str(Files.CONFIG_DB_AFTER_MULTI_PATCH),): empty_tables})

        patch_wrapper = Mock()
        patch_wrapper.simulate_config_db_patch.side_effect = \
            create_side_effect_dict(
                {(str(Files.MULTI_OPERATION_CONFIG_DB_PATCH), str(Files.CONFIG_DB_AS_JSON)):
                    Files.CONFIG_DB_AFTER_MULTI_PATCH})
        patch_wrapper.verify_same_json.side_effect = \
            create_side_effect_dict(
                {(str(Files.CONFIG_DB_AFTER_MULTI_PATCH), str(Files.CONFIG_DB_AFTER_MULTI_PATCH)):
                    verified_same_config})

        changes = [Mock(), Mock()] if not changes else changes
        patchsorter = Mock()
        patchsorter.sort.side_effect = \
            create_side_effect_dict({(str(Files.MULTI_OPERATION_CONFIG_DB_PATCH),): changes})

        changeapplier = Mock()
        changeapplier.apply.side_effect = create_side_effect_skipfirstarg_dict({
                (str(changes[0]),): Files.CONFIG_DB_AFTER_MULTI_PATCH,
                (str(changes[1]),): Files.CONFIG_DB_AFTER_MULTI_PATCH})

        return gu.PatchApplier(patchsorter, changeapplier, config_wrapper, patch_wrapper)

class TestConfigReplacer(unittest.TestCase):
    def test_sampling_conflict_rejected_before_generating_patch(self):
        config_replacer = self.__create_config_replacer()
        with self.assertRaisesRegex(ValueError, 'cannot coexist'):
            config_replacer.replace({
                'SFLOW': {'global': {}},
                'PORT_MIRROR_SAMPLE': {'Ethernet0|rx': {'admin_state': 'down'}},
            })

        config_replacer.config_wrapper.get_config_db_as_json.assert_not_called()
        config_replacer.patch_applier.apply.assert_not_called()

    def test_replace__json_not_fully_updated__failure(self):
        # Arrange
        config_replacer = self.__create_config_replacer(verified_same_config=False)

        # Act and assert
        self.assertRaises(gu.GenericConfigUpdaterError, config_replacer.replace, Files.CONFIG_DB_AFTER_MULTI_PATCH)

    def test_replace__no_errors__update_successful(self):
        # Arrange
        config_replacer = self.__create_config_replacer()

        # Act
        config_replacer.replace(Files.CONFIG_DB_AFTER_MULTI_PATCH)

        # Assert
        config_replacer.config_wrapper.get_config_db_as_json.assert_has_calls([call(), call()])
        config_replacer.patch_wrapper.generate_patch.assert_has_calls(
            [call(Files.CONFIG_DB_AS_JSON, Files.CONFIG_DB_AFTER_MULTI_PATCH)])
        config_replacer.patch_applier.apply.assert_has_calls(
            [call(Files.MULTI_OPERATION_CONFIG_DB_PATCH, trace_io=None)]
        )
        config_replacer.patch_wrapper.verify_same_json.assert_has_calls(
            [call(Files.CONFIG_DB_AFTER_MULTI_PATCH, Files.CONFIG_DB_AFTER_MULTI_PATCH)])

    def test_replace__empty_table_in_target__fails_before_writes(self):
        # generate_patch() of a replacement target that still contains
        # "VLAN": {} emits per-key removes. Rewrite must stay off so this
        # fails with EmptyTableError before any ConfigDB write.
        old_config = {
            "VLAN": {
                "Vlan10": {"vlanid": "10"},
                "Vlan20": {"vlanid": "20"},
            },
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }
        target_config = {
            "VLAN": {},
            "PORT": {"Ethernet0": {"speed": "100000"}},
        }

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.return_value = old_config
        config_wrapper.get_empty_tables.side_effect = lambda cfg: (
            ["VLAN"] if cfg.get("VLAN") == {} else []
        )

        patch_wrapper = PatchWrapper(config_wrapper)
        changeapplier = Mock()
        patch_applier = gu.PatchApplier(Mock(), changeapplier, config_wrapper, patch_wrapper)
        config_replacer = gu.ConfigReplacer(patch_applier, config_wrapper, patch_wrapper)

        self.assertRaises(EmptyTableError, config_replacer.replace, target_config)
        changeapplier.apply.assert_not_called()

    def __create_config_replacer(self, changes=None, verified_same_config=True):
        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.side_effect = \
            [Files.CONFIG_DB_AS_JSON, Files.CONFIG_DB_AFTER_MULTI_PATCH]

        patch_wrapper = Mock()
        patch_wrapper.generate_patch.side_effect = \
            create_side_effect_dict(
                {(str(Files.CONFIG_DB_AS_JSON), str(Files.CONFIG_DB_AFTER_MULTI_PATCH)):
                    Files.MULTI_OPERATION_CONFIG_DB_PATCH})
        patch_wrapper.verify_same_json.side_effect = \
            create_side_effect_dict(
                {(str(Files.CONFIG_DB_AFTER_MULTI_PATCH), str(Files.CONFIG_DB_AFTER_MULTI_PATCH)): \
                    verified_same_config})

        changes = [Mock(), Mock()] if not changes else changes
        patchsorter = Mock()
        patchsorter.sort.side_effect = create_side_effect_dict({(str(Files.MULTI_OPERATION_CONFIG_DB_PATCH),): \
            changes})

        patch_applier = Mock()
        patch_applier.apply.side_effect = create_side_effect_dict({(str(Files.MULTI_OPERATION_CONFIG_DB_PATCH),): 0})

        return gu.ConfigReplacer(patch_applier, config_wrapper, patch_wrapper)


@patch('generic_config_updater.generic_updater.get_config_json', MagicMock(return_value={}))
class TestFileSystemConfigRollbacker(unittest.TestCase):
    def setUp(self):
        self.checkpoints_dir = os.path.join(os.getcwd(),"checkpoints")
        self.checkpoint_ext = ".cp.json"
        self.any_checkpoint_name = "anycheckpoint"
        self.any_other_checkpoint_name = "anyothercheckpoint"
        self.any_config = {}
        self.clean_up()

    def tearDown(self):
        self.clean_up()

    def test_rollback__checkpoint_does_not_exist__failure(self):
        # Arrange
        rollbacker = self.create_rollbacker()

        # Act and assert
        self.assertRaises(ValueError, rollbacker.rollback, "NonExistingCheckpoint")

    def test_rollback__no_errors__success(self):
        # Arrange
        self.create_checkpoints_dir()
        self.add_checkpoint(self.any_checkpoint_name, self.any_config)
        rollbacker = self.create_rollbacker()

        # Act
        rollbacker.rollback(self.any_checkpoint_name)

        # Assert
        rollbacker.config_replacer.replace.assert_has_calls([call(self.any_config)])

    def test_checkpoint__checkpoints_dir_does_not_exist__checkpoint_created(self):
        # Arrange
        rollbacker = self.create_rollbacker()
        self.assertFalse(os.path.isdir(self.checkpoints_dir))

        # Act
        rollbacker.checkpoint(self.any_checkpoint_name)

        # Assert
        self.assertTrue(os.path.isdir(self.checkpoints_dir))
        self.assertEqual(self.any_config, self.get_checkpoint(self.any_checkpoint_name))

    def test_checkpoint__checkpoints_dir_exists__checkpoint_created(self):
        # Arrange
        self.create_checkpoints_dir()
        rollbacker = self.create_rollbacker()

        # Act
        rollbacker.checkpoint(self.any_checkpoint_name)

        # Assert
        self.assertEqual(self.any_config, self.get_checkpoint(self.any_checkpoint_name))

    def test_list_checkpoints__checkpoints_dir_does_not_exist__empty_list(self):
        # Arrange
        rollbacker = self.create_rollbacker()
        self.assertFalse(os.path.isdir(self.checkpoints_dir))
        expected = []

        # Act
        actual = rollbacker.list_checkpoints()

        # Assert
        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual(expected, actual)

    def test_list_checkpoints__checkpoints_dir_exist_but_no_files__empty_list(self):
        # Arrange
        self.create_checkpoints_dir()
        rollbacker = self.create_rollbacker()
        expected = []

        # Act
        actual = rollbacker.list_checkpoints()

        # Assert
        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual(expected, actual)

    def test_list_checkpoints__checkpoints_dir_has_multiple_files(self):
        # Arrange
        self.create_checkpoints_dir()
        self.add_checkpoint(self.any_checkpoint_name, self.any_config)
        self.add_checkpoint(self.any_other_checkpoint_name, self.any_config)
        rollbacker = self.create_rollbacker()
        expected = [self.any_checkpoint_name, self.any_other_checkpoint_name]

        # Act
        actual = rollbacker.list_checkpoints()

        # Assert
        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual(expected, actual)

    def test_list_checkpoints__checkpoints_dir_has_multiple_files_with_time(self):
        # Arrange
        self.create_checkpoints_dir()
        mod_time1 = self.add_checkpoint(self.any_checkpoint_name, self.any_config)
        mod_time2 = self.add_checkpoint(self.any_other_checkpoint_name, self.any_config)
        rollbacker = self.create_rollbacker()
        expected = [
            {"name": self.any_checkpoint_name, "time": mod_time1},
            {"name": self.any_other_checkpoint_name, "time": mod_time2}
        ]

        # Act
        actual = rollbacker.list_checkpoints(includes_time=True)

        # Assert
        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual(expected, actual)

    def test_list_checkpoints__checkpoints_names_have_special_characters_multiple_files(self):
        # Arrange
        self.create_checkpoints_dir()
        self.add_checkpoint("check.point1", self.any_config)
        self.add_checkpoint(".checkpoint2", self.any_config)
        self.add_checkpoint("checkpoint3.", self.any_config)
        rollbacker = self.create_rollbacker()
        expected = ["check.point1", ".checkpoint2", "checkpoint3."]

        # Act
        actual = rollbacker.list_checkpoints()

        # Assert
        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual(expected, actual)

    def test_list_checkpoints__checkpoints_names_have_special_characters_multiple_files_with_time(self):
        # Arrange
        self.create_checkpoints_dir()
        mod_time1 = self.add_checkpoint("check.point1", self.any_config)
        mod_time2 = self.add_checkpoint(".checkpoint2", self.any_config)
        mod_time3 = self.add_checkpoint("checkpoint3.", self.any_config)
        rollbacker = self.create_rollbacker()
        expected = [
            {"name": "check.point1", "time": mod_time1},
            {"name": ".checkpoint2", "time": mod_time2},
            {"name": "checkpoint3.", "time": mod_time3}
        ]

        # Act
        actual = rollbacker.list_checkpoints(includes_time=True)

        # Assert
        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual(expected, actual)

    def test_delete_checkpoint__checkpoint_does_not_exist__failure(self):
        # Arrange
        rollbacker = self.create_rollbacker()

        # Act and assert
        self.assertRaises(ValueError, rollbacker.delete_checkpoint, self.any_checkpoint_name)

    def test_delete_checkpoint__checkpoint_exist__success(self):
        # Arrange
        self.create_checkpoints_dir()
        self.add_checkpoint(self.any_checkpoint_name, self.any_config)
        rollbacker = self.create_rollbacker()

        # Act
        rollbacker.delete_checkpoint(self.any_checkpoint_name)

        # Assert
        self.assertFalse(self.check_checkpoint_exists(self.any_checkpoint_name))

    def test_multiple_operations(self):
        rollbacker = self.create_rollbacker()

        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual([], rollbacker.list_checkpoints())

        rollbacker.checkpoint(self.any_checkpoint_name)
        self.assertCountEqual([self.any_checkpoint_name], rollbacker.list_checkpoints())
        self.assertEqual(self.any_config, self.get_checkpoint(self.any_checkpoint_name))

        rollbacker.rollback(self.any_checkpoint_name)
        rollbacker.config_replacer.replace.assert_has_calls([call(self.any_config)])

        rollbacker.checkpoint(self.any_other_checkpoint_name)
        self.assertCountEqual([self.any_checkpoint_name, self.any_other_checkpoint_name], rollbacker.list_checkpoints())
        self.assertEqual(self.any_config, self.get_checkpoint(self.any_other_checkpoint_name))

        rollbacker.delete_checkpoint(self.any_checkpoint_name)
        self.assertCountEqual([self.any_other_checkpoint_name], rollbacker.list_checkpoints())

        rollbacker.delete_checkpoint(self.any_other_checkpoint_name)
        self.assertCountEqual([], rollbacker.list_checkpoints())

    def test_multiple_operations_with_time(self):
        rollbacker = self.create_rollbacker()

        # 'assertCountEqual' does check same count, same elements ignoring order
        self.assertCountEqual([], rollbacker.list_checkpoints(includes_time=True))

        rollbacker.checkpoint(self.any_checkpoint_name)
        self.assertCountEqual(
            [self.any_checkpoint_name],
            self.extract_checkpoint_names(rollbacker.list_checkpoints(includes_time=True))
        )
        self.assertEqual(self.any_config, self.get_checkpoint(self.any_checkpoint_name))

        rollbacker.rollback(self.any_checkpoint_name)
        rollbacker.config_replacer.replace.assert_has_calls([call(self.any_config)])

        rollbacker.checkpoint(self.any_other_checkpoint_name)
        self.assertCountEqual(
            [self.any_checkpoint_name, self.any_other_checkpoint_name],
            self.extract_checkpoint_names(rollbacker.list_checkpoints(includes_time=True))
        )
        self.assertEqual(self.any_config, self.get_checkpoint(self.any_other_checkpoint_name))

        rollbacker.delete_checkpoint(self.any_checkpoint_name)
        self.assertCountEqual(
            [self.any_other_checkpoint_name],
            self.extract_checkpoint_names(rollbacker.list_checkpoints(includes_time=True))
        )

        rollbacker.delete_checkpoint(self.any_other_checkpoint_name)
        self.assertCountEqual([], rollbacker.list_checkpoints(includes_time=True))

    def extract_checkpoint_names(self, checkpoint_list):
        """Extract checkpoint names from the list of dictionaries."""
        return [checkpoint["name"] for checkpoint in checkpoint_list]

    def clean_up(self):
        if os.path.isdir(self.checkpoints_dir):
            shutil.rmtree(self.checkpoints_dir)

    def create_checkpoints_dir(self):
        os.makedirs(self.checkpoints_dir)

    def add_checkpoint(self, name, json_content, mod_time=None):
        path=os.path.join(self.checkpoints_dir, f"{name}{self.checkpoint_ext}")
        with open(path, "w") as fh:
            fh.write(json.dumps(json_content))

        if mod_time is None:
            mod_time = datetime.now(timezone.utc).timestamp()
        os.utime(path, (mod_time, mod_time))

        return datetime.fromtimestamp(mod_time, tz=timezone.utc).isoformat()

    def get_checkpoint(self, name):
        path=os.path.join(self.checkpoints_dir, f"{name}{self.checkpoint_ext}")
        with open(path) as fh:
            text = fh.read()
            return json.loads(text)

    def check_checkpoint_exists(self, name):
        path=os.path.join(self.checkpoints_dir, f"{name}{self.checkpoint_ext}")
        return os.path.isfile(path)

    def create_rollbacker(self):
        replacer = Mock()
        replacer.replace.side_effect = create_side_effect_dict({(str(self.any_config),): 0})

        config_wrapper = Mock()
        config_wrapper.get_config_db_as_json.return_value = self.any_config

        return gu.FileSystemConfigRollbacker(checkpoints_dir=self.checkpoints_dir,
                                             config_replacer=replacer,
                                             config_wrapper=config_wrapper)


class TestMultiASICConfigRollbacker(unittest.TestCase):
    def test_default_rollback_replaces_each_namespace_independently(self):
        host_config = {'SFLOW': {'global': {'admin_state': 'up'}}}
        asic_config = {'PORT_MIRROR_SAMPLE': {'Ethernet0|rx': {'mirror_session': 'export1'}}}
        target_config = {
            gu.HOST_NAMESPACE: host_config,
            "asic0": asic_config,
        }

        with patch.object(gu.multi_asic, 'get_namespace_list',
                          return_value=['asic0']):
            with patch.object(gu, 'ConfigReplacer') as replacer:
                rollbacker = gu.MultiASICConfigRollbacker(config_wrapper=Mock())
                replacer.reset_mock()
                rollbacker.util = Mock()
                rollbacker.util.check_checkpoint_exists.return_value = True
                rollbacker.util.get_checkpoint_content.return_value = target_config

                rollbacker.rollback('checkpoint')

        self.assertEqual(replacer.call_args_list, [
            call(scope=gu.multi_asic.DEFAULT_NAMESPACE), call(scope='asic0')
        ])
        self.assertEqual(replacer.return_value.replace.call_args_list, [
            call(host_config), call(asic_config)
        ])


class TestGenericUpdateFactory(unittest.TestCase):
    def setUp(self):
        self.any_verbose=True
        self.any_dry_run=True
        self.any_ignore_non_yang_tables=True
        self.any_ignore_paths=[""]

    def test_create_patch_applier__invalid_config_format__failure(self):
        # Arrange
        factory = gu.GenericUpdateFactory()

        # Act and assert
        self.assertRaises(ValueError,
                          factory.create_patch_applier,
                          "INVALID_FORMAT",
                          self.any_verbose,
                          self.any_dry_run,
                          self.any_ignore_non_yang_tables,
                          self.any_ignore_paths)

    def test_create_patch_applier__different_options(self):
        # Arrange
        options = [
            {"verbose": {True: None, False: None}},
            {"dry_run": {True: None, False: gu.ConfigLockDecorator}},
            {
                "config_format": {
                    gu.ConfigFormat.SONICYANG: gu.SonicYangDecorator,
                    gu.ConfigFormat.CONFIGDB: None,
                }
            },
            {"ignore_non_yang_tables": {True: None, False: None}},
            {"ignore_paths": {(): None, ("", "/ACL_TABLE"): None}},
        ]

        # Act and assert
        self.recursively_test_create_func(options, 0, {}, [], self.validate_create_patch_applier)

    def test_create_config_replacer__invalid_config_format__failure(self):
        # Arrange
        factory = gu.GenericUpdateFactory()

        # Act and assert
        self.assertRaises(ValueError,
                          factory.create_config_replacer,
                          "INVALID_FORMAT",
                          self.any_verbose,
                          self.any_dry_run,
                          self.any_ignore_non_yang_tables,
                          self.any_ignore_paths)

    def test_create_config_replacer__different_options(self):
        # Arrange
        options = [
            {"verbose": {True: None, False: None}},
            {"dry_run": {True: None, False: gu.ConfigLockDecorator}},
            {
                "config_format": {
                    gu.ConfigFormat.SONICYANG: gu.SonicYangDecorator,
                    gu.ConfigFormat.CONFIGDB: None,
                }
            },
            {"ignore_non_yang_tables": {True: None, False: None}},
            {"ignore_paths": {(): None, ("", "/ACL_TABLE"): None}},
        ]

        # Act and assert
        self.recursively_test_create_func(options, 0, {}, [], self.validate_create_config_replacer)

    def test_create_config_rollbacker__different_options(self):
        # Arrange
        options = [
            {"verbose": {True: None, False: None}},
            {"dry_run": {True: None, False: gu.ConfigLockDecorator}},
            {"ignore_non_yang_tables": {True: None, False: None}},
            {"ignore_paths": {(): None, ("", "/ACL_TABLE"): None}},
        ]

        # Act and assert
        self.recursively_test_create_func(options, 0, {}, [], self.validate_create_config_rollbacker)

    def recursively_test_create_func(self, options, cur_option, params, expected_decorators, create_func):
        if cur_option == len(options):
            create_func(params, expected_decorators)
            return

        param = list(options[cur_option].keys())[0]
        for key in options[cur_option][param]:
            params[param] = key
            decorator = options[cur_option][param][key]
            if decorator is not None:
                expected_decorators.append(decorator)
            self.recursively_test_create_func(options, cur_option+1, params, expected_decorators, create_func)
            if decorator is not None:
                expected_decorators.pop()

    def validate_create_patch_applier(self, params, expected_decorators):
        factory = gu.GenericUpdateFactory()
        patch_applier = factory.create_patch_applier(params["config_format"],
                                                     params["verbose"],
                                                     params["dry_run"],
                                                     params["ignore_non_yang_tables"],
                                                     params["ignore_paths"])
        for decorator_type in expected_decorators:
            self.assertIsInstance(patch_applier, decorator_type)

            patch_applier = patch_applier.decorated_patch_applier

        self.assertIsInstance(patch_applier, gu.PatchApplier)
        if params["dry_run"]:
            self.assertIsInstance(patch_applier.config_wrapper, gu.DryRunConfigWrapper)
            self.assertIsInstance(patch_applier.changeapplier, ca.DryRunChangeApplier)
            self.assertIsInstance(patch_applier.changeapplier.config_wrapper, gu.DryRunConfigWrapper)
        else:
            self.assertIsInstance(patch_applier.config_wrapper, gu.ConfigWrapper)
            self.assertIsInstance(patch_applier.changeapplier, ca.ChangeApplier)

        if params["ignore_non_yang_tables"] or params["ignore_paths"]:
            self.assertIsInstance(patch_applier.patchsorter, ps.NonStrictPatchSorter)
            expected_config_splitters = []
            if params["ignore_non_yang_tables"]:
                expected_config_splitters.append(ps.TablesWithoutYangConfigSplitter.__name__)
            if params["ignore_paths"]:
                expected_config_splitters.append(ps.IgnorePathsFromYangConfigSplitter.__name__)
            actual_config_splitters = [type(splitter).__name__ for splitter in patch_applier.patchsorter.config_splitter.inner_config_splitters]
            self.assertCountEqual(expected_config_splitters, actual_config_splitters)
        else:
            self.assertIsInstance(patch_applier.patchsorter, ps.StrictPatchSorter)

    def validate_create_config_replacer(self, params, expected_decorators):
        factory = gu.GenericUpdateFactory()
        config_replacer = factory.create_config_replacer(params["config_format"],
                                                         params["verbose"],
                                                         params["dry_run"],
                                                         params["ignore_non_yang_tables"],
                                                         params["ignore_paths"])
        for decorator_type in expected_decorators:
            self.assertIsInstance(config_replacer, decorator_type)

            config_replacer = config_replacer.decorated_config_replacer

        self.assertIsInstance(config_replacer, gu.ConfigReplacer)
        if params["dry_run"]:
            self.assertIsInstance(config_replacer.config_wrapper, gu.DryRunConfigWrapper)
            self.assertIsInstance(config_replacer.patch_applier.config_wrapper, gu.DryRunConfigWrapper)
            self.assertIsInstance(config_replacer.patch_applier.changeapplier, ca.DryRunChangeApplier)
            self.assertIsInstance(config_replacer.patch_applier.changeapplier.config_wrapper, gu.DryRunConfigWrapper)
        else:
            self.assertIsInstance(config_replacer.config_wrapper, gu.ConfigWrapper)
            self.assertIsInstance(config_replacer.patch_applier.config_wrapper, gu.ConfigWrapper)
            self.assertIsInstance(config_replacer.patch_applier.changeapplier, ca.ChangeApplier)

        if params["ignore_non_yang_tables"] or params["ignore_paths"]:
            self.assertIsInstance(config_replacer.patch_applier.patchsorter, ps.NonStrictPatchSorter)
            expected_config_splitters = []
            if params["ignore_non_yang_tables"]:
                expected_config_splitters.append(ps.TablesWithoutYangConfigSplitter.__name__)
            if params["ignore_paths"]:
                expected_config_splitters.append(ps.IgnorePathsFromYangConfigSplitter.__name__)
            actual_config_splitters = [type(splitter).__name__ for splitter in
                    config_replacer.patch_applier.patchsorter.config_splitter.inner_config_splitters]
            self.assertCountEqual(expected_config_splitters, actual_config_splitters)
        else:
            self.assertIsInstance(config_replacer.patch_applier.patchsorter, ps.StrictPatchSorter)

    def validate_create_config_rollbacker(self, params, expected_decorators):
        factory = gu.GenericUpdateFactory()
        config_rollbacker = factory.create_config_rollbacker(params["verbose"], params["dry_run"], params["ignore_non_yang_tables"], params["ignore_paths"])
        for decorator_type in expected_decorators:
            self.assertIsInstance(config_rollbacker, decorator_type)

            config_rollbacker = config_rollbacker.decorated_config_rollbacker

        self.assertIsInstance(config_rollbacker, gu.FileSystemConfigRollbacker)
        config_replacer = config_rollbacker.config_replacer
        if params["dry_run"]:
            self.assertIsInstance(config_rollbacker.config_wrapper, gu.DryRunConfigWrapper)
            self.assertIsInstance(config_replacer.config_wrapper, gu.DryRunConfigWrapper)
            self.assertIsInstance(
                config_replacer.patch_applier.config_wrapper, gu.DryRunConfigWrapper)
            self.assertIsInstance(config_replacer.patch_applier.changeapplier, ca.DryRunChangeApplier)
            self.assertIsInstance(
                config_replacer.patch_applier.changeapplier.config_wrapper, gu.DryRunConfigWrapper)
        else:
            self.assertIsInstance(config_rollbacker.config_wrapper, gu.ConfigWrapper)
            self.assertIsInstance(config_replacer.config_wrapper, gu.ConfigWrapper)
            self.assertIsInstance(
                config_replacer.patch_applier.config_wrapper, gu.ConfigWrapper)
            self.assertIsInstance(config_replacer.patch_applier.changeapplier, ca.ChangeApplier)

        if params["ignore_non_yang_tables"] or params["ignore_paths"]:
            self.assertIsInstance(config_replacer.patch_applier.patchsorter, ps.NonStrictPatchSorter)
            expected_config_splitters = []
            if params["ignore_non_yang_tables"]:
                expected_config_splitters.append(ps.TablesWithoutYangConfigSplitter.__name__)
            if params["ignore_paths"]:
                expected_config_splitters.append(ps.IgnorePathsFromYangConfigSplitter.__name__)
            actual_config_splitters = [
                type(splitter).__name__
                for splitter in config_replacer.patch_applier.patchsorter.config_splitter.inner_config_splitters
            ]
            self.assertCountEqual(expected_config_splitters, actual_config_splitters)
        else:
            self.assertIsInstance(config_replacer.patch_applier.patchsorter, ps.StrictPatchSorter)

class TestGenericUpdater(unittest.TestCase):
    def setUp(self):
        self.any_checkpoint_name = "anycheckpoint"
        self.any_other_checkpoint_name = "anyothercheckpoint"
        self.any_checkpoints_list = [self.any_checkpoint_name, self.any_other_checkpoint_name]
        self.any_checkpoints_list_with_time = [
            {"name": self.any_checkpoint_name, "time": datetime.now(timezone.utc).isoformat()},
            {"name": self.any_other_checkpoint_name, "time": datetime.now(timezone.utc).isoformat()}
        ]

        self.any_config_format = gu.ConfigFormat.SONICYANG
        self.any_verbose = True
        self.list_checkpoints_includes_time = True
        self.any_dry_run = True
        self.any_ignore_non_yang_tables = True
        self.any_ignore_paths = ["", "/ACL_TABLE"]

    def test_apply_patch__creates_applier_and_apply(self):
        # Arrange
        patch_applier = Mock()
        patch_applier.apply.side_effect = create_side_effect_dict({(str(Files.SINGLE_OPERATION_SONIC_YANG_PATCH), "True"): 0})

        factory = Mock()
        factory.create_patch_applier.side_effect = \
            create_side_effect_dict(
                {(str(self.any_config_format),
                  str(self.any_verbose),
                  str(self.any_dry_run),
                  str(self.any_ignore_non_yang_tables),
                  str(self.any_ignore_paths)): patch_applier})

        generic_updater = gu.GenericUpdater(factory)

        # Act
        generic_updater.apply_patch(Files.SINGLE_OPERATION_SONIC_YANG_PATCH,
                                    self.any_config_format,
                                    self.any_verbose,
                                    self.any_dry_run,
                                    self.any_ignore_non_yang_tables,
                                    self.any_ignore_paths)

        # Assert
        patch_applier.apply.assert_has_calls(
            [call(Files.SINGLE_OPERATION_SONIC_YANG_PATCH, True, trace_io=None,
                  rewrite_emptying_tables=True)]
        )

    def test_replace__creates_replacer_and_replace(self):
        # Arrange
        config_replacer = Mock()
        config_replacer.replace.side_effect = create_side_effect_dict({(str(Files.SONIC_YANG_AS_JSON),): 0})

        factory = Mock()
        factory.create_config_replacer.side_effect = \
            create_side_effect_dict(
                {(str(self.any_config_format),
                  str(self.any_verbose),
                  str(self.any_dry_run),
                  str(self.any_ignore_non_yang_tables),
                  str(self.any_ignore_paths)): config_replacer})

        generic_updater = gu.GenericUpdater(factory)

        # Act
        generic_updater.replace(Files.SONIC_YANG_AS_JSON,
                                self.any_config_format,
                                self.any_verbose,
                                self.any_dry_run,
                                self.any_ignore_non_yang_tables,
                                self.any_ignore_paths)

        # Assert
        config_replacer.replace.assert_has_calls([call(Files.SONIC_YANG_AS_JSON, trace_io=None)])

    def test_rollback__creates_rollbacker_and_rollback(self):
        # Arrange
        config_rollbacker = Mock()
        config_rollbacker.rollback.side_effect = create_side_effect_dict({(self.any_checkpoint_name,): 0})

        factory = Mock()
        factory.create_config_rollbacker.side_effect = \
            create_side_effect_dict({(str(self.any_verbose),
                                      str(self.any_dry_run),
                                      str(self.any_ignore_non_yang_tables),
                                      str(self.any_ignore_paths)): config_rollbacker})

        generic_updater = gu.GenericUpdater(factory)

        # Act
        generic_updater.rollback(self.any_checkpoint_name,
                                 self.any_verbose,
                                 self.any_dry_run,
                                 self.any_ignore_non_yang_tables,
                                 self.any_ignore_paths)

        # Assert
        config_rollbacker.rollback.assert_has_calls([call(self.any_checkpoint_name)])

    def test_checkpoint__creates_rollbacker_and_checkpoint(self):
        # Arrange
        config_rollbacker = Mock()
        config_rollbacker.checkpoint.side_effect = create_side_effect_dict({(self.any_checkpoint_name,): 0})

        factory = Mock()
        factory.create_config_rollbacker.side_effect = \
            create_side_effect_dict({(str(self.any_verbose),): config_rollbacker})

        generic_updater = gu.GenericUpdater(factory)

        # Act
        generic_updater.checkpoint(self.any_checkpoint_name, self.any_verbose)

        # Assert
        config_rollbacker.checkpoint.assert_has_calls([call(self.any_checkpoint_name)])

    def test_delete_checkpoint__creates_rollbacker_and_deletes_checkpoint(self):
        # Arrange
        config_rollbacker = Mock()
        config_rollbacker.delete_checkpoint.side_effect = create_side_effect_dict({(self.any_checkpoint_name,): 0})

        factory = Mock()
        factory.create_config_rollbacker.side_effect = \
            create_side_effect_dict({(str(self.any_verbose),): config_rollbacker})

        generic_updater = gu.GenericUpdater(factory)

        # Act
        generic_updater.delete_checkpoint(self.any_checkpoint_name, self.any_verbose)

        # Assert
        config_rollbacker.delete_checkpoint.assert_has_calls([call(self.any_checkpoint_name)])

    def test_list_checkpoints__creates_rollbacker_and_list_checkpoints(self):
        # Arrange
        config_rollbacker = Mock()
        config_rollbacker.list_checkpoints.return_value = self.any_checkpoints_list

        factory = Mock()
        factory.create_config_rollbacker.side_effect = \
            create_side_effect_dict({(str(self.any_verbose),): config_rollbacker})

        generic_updater = gu.GenericUpdater(factory)

        expected = self.any_checkpoints_list

        # Act
        actual = generic_updater.list_checkpoints(False, self.any_verbose)

        # Assert
        self.assertCountEqual(expected, actual)

    def test_list_checkpoints__creates_rollbacker_and_list_checkpoints_with_time(self):
        # Arrange
        config_rollbacker = Mock()
        config_rollbacker.list_checkpoints.return_value = self.any_checkpoints_list_with_time

        factory = Mock()
        factory.create_config_rollbacker.side_effect = \
            create_side_effect_dict({(str(self.any_verbose),): config_rollbacker})

        generic_updater = gu.GenericUpdater(factory)

        expected = self.any_checkpoints_list_with_time

        # Act
        actual = generic_updater.list_checkpoints(self.list_checkpoints_includes_time, self.any_verbose)

        # Assert
        self.assertCountEqual(expected, actual)

class TestDecorator(unittest.TestCase):
    def setUp(self):
        self.decorated_patch_applier = Mock()
        self.decorated_config_replacer = Mock()
        self.decorated_config_rollbacker = Mock()

        self.any_checkpoint_name = "anycheckpoint"
        self.any_other_checkpoint_name = "anyothercheckpoint"
        self.any_checkpoints_list = [self.any_checkpoint_name, self.any_other_checkpoint_name]
        self.decorated_config_rollbacker.list_checkpoints.return_value = self.any_checkpoints_list

        self.decorator = gu.Decorator(
            self.decorated_patch_applier, self.decorated_config_replacer, self.decorated_config_rollbacker)

    def test_apply__calls_decorated_applier(self):
        # Act
        self.decorator.apply(Files.SINGLE_OPERATION_SONIC_YANG_PATCH)

        # Assert
        self.decorated_patch_applier.apply.assert_has_calls(
            [call(Files.SINGLE_OPERATION_SONIC_YANG_PATCH, True, trace_io=None,
                  rewrite_emptying_tables=False)]
        )

    def test_replace__calls_decorated_replacer(self):
        # Act
        self.decorator.replace(Files.SONIC_YANG_AS_JSON)

        # Assert
        self.decorated_config_replacer.replace.assert_has_calls([call(Files.SONIC_YANG_AS_JSON, trace_io=None)])

    def test_rollback__calls_decorated_rollbacker(self):
        # Act
        self.decorator.rollback(self.any_checkpoint_name)

        # Assert
        self.decorated_config_rollbacker.rollback.assert_has_calls([call(self.any_checkpoint_name)])

    def test_checkpoint__calls_decorated_rollbacker(self):
        # Act
        self.decorator.checkpoint(self.any_checkpoint_name)

        # Assert
        self.decorated_config_rollbacker.checkpoint.assert_has_calls([call(self.any_checkpoint_name)])

    def test_delete_checkpoint__calls_decorated_rollbacker(self):
        # Act
        self.decorator.delete_checkpoint(self.any_checkpoint_name)

        # Assert
        self.decorated_config_rollbacker.delete_checkpoint.assert_has_calls([call(self.any_checkpoint_name)])

    def test_list_checkpoints__calls_decorated_rollbacker(self):
        # Arrange
        expected = self.any_checkpoints_list

        # Act
        actual = self.decorator.list_checkpoints(includes_time=False)

        # Assert
        self.decorated_config_rollbacker.list_checkpoints.assert_called_once()
        self.assertListEqual(expected, actual)

class TestSonicYangDecorator(unittest.TestCase):
    def test_apply__converts_to_config_db_and_calls_decorated_class(self):
        # Arrange
        sonic_yang_decorator = self.__create_sonic_yang_decorator()

        # Act
        sonic_yang_decorator.apply(Files.SINGLE_OPERATION_SONIC_YANG_PATCH)

        # Assert
        sonic_yang_decorator.patch_wrapper.convert_sonic_yang_patch_to_config_db_patch.assert_has_calls(
            [call(Files.SINGLE_OPERATION_SONIC_YANG_PATCH)]
        )
        sonic_yang_decorator.decorated_patch_applier.apply.assert_has_calls(
            [call(Files.SINGLE_OPERATION_CONFIG_DB_PATCH, True, trace_io=None,
                  rewrite_emptying_tables=False)]
        )

    def test_replace__converts_to_config_db_and_calls_decorated_class(self):
        # Arrange
        sonic_yang_decorator = self.__create_sonic_yang_decorator()

        # Act
        sonic_yang_decorator.replace(Files.SONIC_YANG_AS_JSON)

        # Assert
        sonic_yang_decorator.config_wrapper.convert_sonic_yang_to_config_db.assert_has_calls(
            [call(Files.SONIC_YANG_AS_JSON)])
        sonic_yang_decorator.decorated_config_replacer.replace.assert_has_calls(
            [call(Files.CONFIG_DB_AS_JSON, trace_io=None)]
        )

    def __create_sonic_yang_decorator(self):
        patch_applier = Mock()
        patch_applier.apply.side_effect = create_side_effect_dict(
            {(str(Files.SINGLE_OPERATION_CONFIG_DB_PATCH), 'True'): 0}
        )

        patch_wrapper = Mock()
        patch_wrapper.convert_sonic_yang_patch_to_config_db_patch.side_effect = \
            create_side_effect_dict({(str(Files.SINGLE_OPERATION_SONIC_YANG_PATCH),): \
                Files.SINGLE_OPERATION_CONFIG_DB_PATCH})

        config_replacer = Mock()
        config_replacer.replace.side_effect = create_side_effect_dict({(str(Files.CONFIG_DB_AS_JSON),): 0})

        config_wrapper = Mock()
        config_wrapper.convert_sonic_yang_to_config_db.side_effect = \
            create_side_effect_dict({(str(Files.SONIC_YANG_AS_JSON),): Files.CONFIG_DB_AS_JSON})

        return gu.SonicYangDecorator(decorated_patch_applier=patch_applier,
                                    decorated_config_replacer=config_replacer,
                                    patch_wrapper=patch_wrapper,
                                    config_wrapper=config_wrapper)


class TestConfigLockDecorator(unittest.TestCase):
    def setUp(self):
        self.any_checkpoint_name = "anycheckpoint"

    def test_apply__lock_config(self):
        # Arrange
        config_lock_decorator = self.__create_config_lock_decorator()

        # Act
        config_lock_decorator.apply(Files.SINGLE_OPERATION_SONIC_YANG_PATCH)

        # Assert
        config_lock_decorator.config_lock.acquire_lock.assert_called_once()
        config_lock_decorator.decorated_patch_applier.apply.assert_has_calls(
            [call(Files.SINGLE_OPERATION_SONIC_YANG_PATCH, True, trace_io=None,
                  rewrite_emptying_tables=False)]
        )
        config_lock_decorator.config_lock.release_lock.assert_called_once()

    def test_replace__lock_config(self):
        # Arrange
        config_lock_decorator = self.__create_config_lock_decorator()

        # Act
        config_lock_decorator.replace(Files.SONIC_YANG_AS_JSON)

        # Assert
        config_lock_decorator.config_lock.acquire_lock.assert_called_once()
        config_lock_decorator.decorated_config_replacer.replace.assert_has_calls(
            [call(Files.SONIC_YANG_AS_JSON, trace_io=None)]
        )
        config_lock_decorator.config_lock.release_lock.assert_called_once()

    def test_rollback__lock_config(self):
        # Arrange
        config_lock_decorator = self.__create_config_lock_decorator()

        # Act
        config_lock_decorator.rollback(self.any_checkpoint_name)

        # Assert
        config_lock_decorator.config_lock.acquire_lock.assert_called_once()
        config_lock_decorator.decorated_config_rollbacker.rollback.assert_has_calls([call(self.any_checkpoint_name)])
        config_lock_decorator.config_lock.release_lock.assert_called_once()

    def test_checkpoint__lock_config(self):
        # Arrange
        config_lock_decorator = self.__create_config_lock_decorator()

        # Act
        config_lock_decorator.checkpoint(self.any_checkpoint_name)

        # Assert
        config_lock_decorator.config_lock.acquire_lock.assert_called_once()
        config_lock_decorator.decorated_config_rollbacker.checkpoint.assert_has_calls([call(self.any_checkpoint_name)])
        config_lock_decorator.config_lock.release_lock.assert_called_once()

    def test_replace__failure_releases_config_lock(self):
        config_lock_decorator = self.__create_config_lock_decorator()
        config_lock_decorator.decorated_config_replacer.replace.side_effect = ValueError

        with self.assertRaises(ValueError):
            config_lock_decorator.replace(Files.SONIC_YANG_AS_JSON)

        config_lock_decorator.config_lock.release_lock.assert_called_once()

    def __create_config_lock_decorator(self):
        config_lock = Mock()

        patch_applier = Mock()
        patch_applier.apply.side_effect = create_side_effect_dict(
            {(str(Files.SINGLE_OPERATION_SONIC_YANG_PATCH), 'True'): 0}
        )

        config_replacer = Mock()
        config_replacer.replace.side_effect = create_side_effect_dict({(str(Files.SONIC_YANG_AS_JSON),): 0})

        config_rollbacker = Mock()
        config_rollbacker.rollback.side_effect = create_side_effect_dict({(self.any_checkpoint_name,): 0})
        config_rollbacker.checkpoint.side_effect = create_side_effect_dict({(self.any_checkpoint_name,): 0})

        config_rollbacker.delete_checkpoint.side_effect = create_side_effect_dict({(self.any_checkpoint_name,): 0})

        return gu.ConfigLockDecorator(config_lock=config_lock,
                                      decorated_patch_applier=patch_applier,
                                      decorated_config_replacer=config_replacer,
                                      decorated_config_rollbacker=config_rollbacker)
