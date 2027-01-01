from collections import OrderedDict
import copy
import io
import jsonpatch
import sys
import unittest
from unittest import mock
from unittest.mock import MagicMock, Mock
import generic_config_updater.patch_sorter as ps
from .gutest_helpers import Files, create_side_effect_dict, create_side_effect_jsonmovegroup_dict, \
                            create_side_effect_skiplastarg_dict
from generic_config_updater.gu_common import ConfigWrapper, PatchWrapper, OperationWrapper, \
                                             GenericConfigUpdaterError, OperationType, JsonChange, PathAddressing
from generic_config_updater.patch_sorter import JsonMoveGroup

class TestDiff(unittest.TestCase):
    def test_apply_move__updates_current_config(self):
        # Arrange
        diff = ps.Diff(current_config=Files.CROPPED_CONFIG_DB_AS_JSON, target_config=Files.ANY_CONFIG_DB)
        move = ps.JsonMove.from_patch(Files.SINGLE_OPERATION_CONFIG_DB_PATCH)

        expected = ps.Diff(current_config=Files.CONFIG_DB_AFTER_SINGLE_OPERATION, target_config=Files.ANY_CONFIG_DB)

        # Act
        actual = diff.apply_move(move)

        # Assert
        self.assertEqual(expected.current_config, actual.current_config)
        self.assertEqual(expected.target_config, actual.target_config)

    def test_has_no_diff__diff_exists__returns_false(self):
        # Arrange
        diff = ps.Diff(current_config=Files.CROPPED_CONFIG_DB_AS_JSON,
                       target_config=Files.CONFIG_DB_AFTER_SINGLE_OPERATION)

        # Act and Assert
        self.assertFalse(diff.has_no_diff())

    def test_has_no_diff__no_diff__returns_true(self):
        # Arrange
        diff = ps.Diff(current_config=Files.CROPPED_CONFIG_DB_AS_JSON,
                       target_config=Files.CROPPED_CONFIG_DB_AS_JSON)

        # Act and Assert
        self.assertTrue(diff.has_no_diff())

    def test_hash__different_current_config__different_hashes(self):
        # Arrange
        diff1 = ps.Diff(current_config=Files.CROPPED_CONFIG_DB_AS_JSON, target_config=Files.ANY_CONFIG_DB)
        diff2 = ps.Diff(current_config=Files.CROPPED_CONFIG_DB_AS_JSON, target_config=Files.ANY_CONFIG_DB)
        diff3 = ps.Diff(current_config=Files.CONFIG_DB_AFTER_SINGLE_OPERATION, target_config=Files.ANY_CONFIG_DB)

        # Act
        hash1 = hash(diff1)
        hash2 = hash(diff2)
        hash3 = hash(diff3)

        # Assert
        self.assertEqual(hash1, hash2) # same current config
        self.assertNotEqual(hash1, hash3)

    def test_hash__different_target_config__different_hashes(self):
        # Arrange
        diff1 = ps.Diff(current_config=Files.ANY_CONFIG_DB, target_config=Files.CROPPED_CONFIG_DB_AS_JSON)
        diff2 = ps.Diff(current_config=Files.ANY_CONFIG_DB, target_config=Files.CROPPED_CONFIG_DB_AS_JSON)
        diff3 = ps.Diff(current_config=Files.ANY_CONFIG_DB, target_config=Files.CONFIG_DB_AFTER_SINGLE_OPERATION)

        # Act
        hash1 = hash(diff1)
        hash2 = hash(diff2)
        hash3 = hash(diff3)

        # Assert
        self.assertEqual(hash1, hash2) # same target config
        self.assertNotEqual(hash1, hash3)

    def test_hash__swapped_current_and_target_configs__different_hashes(self):
        # Arrange
        diff1 = ps.Diff(current_config=Files.ANY_CONFIG_DB, target_config=Files.ANY_OTHER_CONFIG_DB)
        diff2 = ps.Diff(current_config=Files.ANY_OTHER_CONFIG_DB, target_config=Files.ANY_CONFIG_DB)

        # Act
        hash1 = hash(diff1)
        hash2 = hash(diff2)

        # Assert
        self.assertNotEqual(hash1, hash2)

    def test_eq__different_current_config__returns_false(self):
        # Arrange
        diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_CONFIG_DB)
        other_diff = ps.Diff(Files.ANY_OTHER_CONFIG_DB, Files.ANY_CONFIG_DB)

        # Act and assert
        self.assertNotEqual(diff, other_diff)
        self.assertFalse(diff == other_diff)

    def test_eq__different_target_config__returns_false(self):
        # Arrange
        diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_CONFIG_DB)
        other_diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_OTHER_CONFIG_DB)

        # Act and assert
        self.assertNotEqual(diff, other_diff)
        self.assertFalse(diff == other_diff)

    def test_eq__different_target_config__returns_true(self):
        # Arrange
        diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_CONFIG_DB)
        other_diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_CONFIG_DB)

        # Act and assert
        self.assertEqual(diff, other_diff)
        self.assertTrue(diff == other_diff)

class TestJsonMove(unittest.TestCase):
    def setUp(self):
        self.operation_wrapper = OperationWrapper()
        self.any_op_type = OperationType.REPLACE
        self.any_tokens = ["table1", "key11"]
        self.any_path = "/table1/key11"
        self.any_config = {
            "table1": {
                "key11": "value11"
            }
        }
        self.any_value = "value11"
        self.any_operation = self.operation_wrapper.create(self.any_op_type, self.any_path, self.any_value)
        self.any_diff = ps.Diff(self.any_config, self.any_config)

    def test_ctor__delete_op_whole_config__none_value_and_empty_path(self):
        # Arrange
        path = ""
        diff = ps.Diff(current_config={}, target_config=self.any_config)

        # Act
        jsonmove = ps.JsonMove(diff, OperationType.REMOVE, [])

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(OperationType.REMOVE, path),
                             OperationType.REMOVE,
                             [],
                             None,
                             jsonmove)
    def test_ctor__remove_op__operation_created_directly(self):
        # Arrange and Act
        jsonmove = ps.JsonMove(self.any_diff, OperationType.REMOVE, self.any_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(OperationType.REMOVE, self.any_path),
                             OperationType.REMOVE,
                             self.any_tokens,
                             None,
                             jsonmove)

    def test_ctor__replace_op_whole_config__whole_config_value_and_empty_path(self):
        # Arrange
        path = ""
        diff = ps.Diff(current_config={}, target_config=self.any_config)

        # Act
        jsonmove = ps.JsonMove(diff, OperationType.REPLACE, [], [])

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(OperationType.REPLACE, path, self.any_config),
                             OperationType.REPLACE,
                             [],
                             [],
                             jsonmove)

    def test_ctor__replace_op__operation_created_directly(self):
        # Arrange and Act
        jsonmove = ps.JsonMove(self.any_diff, OperationType.REPLACE, self.any_tokens, self.any_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(OperationType.REPLACE, self.any_path, self.any_value),
                             OperationType.REPLACE,
                             self.any_tokens,
                             self.any_tokens,
                             jsonmove)

    def test_ctor__add_op_whole_config__whole_config_value_and_empty_path(self):
        # Arrange
        path = ""
        diff = ps.Diff(current_config={}, target_config=self.any_config)

        # Act
        jsonmove = ps.JsonMove(diff, OperationType.ADD, [], [])

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(OperationType.ADD, path, self.any_config),
                             OperationType.ADD,
                             [],
                             [],
                             jsonmove)

    def test_ctor__add_op_path_exist__same_value_and_path(self):
        # Arrange and Act
        jsonmove = ps.JsonMove(self.any_diff, OperationType.ADD, self.any_tokens, self.any_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(OperationType.ADD, self.any_path, self.any_value),
                             OperationType.ADD,
                             self.any_tokens,
                             self.any_tokens,
                             jsonmove)

    def test_ctor__add_op_path_exist_include_list__same_value_and_path(self):
        # Arrange
        current_config = {
            "table1": {
                "list1": ["value11", "value13"]
            }
        }
        target_config = {
            "table1": {
                "list1": ["value11", "value12", "value13", "value14"]
            }
        }
        diff = ps.Diff(current_config, target_config)
        op_type = OperationType.ADD
        current_config_tokens = ["table1", "list1", 1] # Index is 1 which does not exist in target
        target_config_tokens = ["table1", "list1", 1]
        expected_jsonpatch_path = "/table1/list1/1"
        expected_jsonpatch_value = "value12"
        # NOTE: the target config can contain more diff than the given move.

        # Act
        jsonmove = ps.JsonMove(diff, op_type, current_config_tokens, target_config_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(op_type, expected_jsonpatch_path, expected_jsonpatch_value),
                             op_type,
                             current_config_tokens,
                             target_config_tokens,
                             jsonmove)

    def test_ctor__add_op_path_exist_list_index_doesnot_exist_in_target___same_value_and_path(self):
        # Arrange
        current_config = {
            "table1": {
                "list1": ["value11"]
            }
        }
        target_config = {
            "table1": {
                "list1": ["value12"]
            }
        }
        diff = ps.Diff(current_config, target_config)
        op_type = OperationType.ADD
        current_config_tokens = ["table1", "list1", 1] # Index is 1 which does not exist in target
        target_config_tokens = ["table1", "list1", 0]
        expected_jsonpatch_path = "/table1/list1/1"
        expected_jsonpatch_value = "value12"
        # NOTE: the target config can contain more diff than the given move.

        # Act
        jsonmove = ps.JsonMove(diff, op_type, current_config_tokens, target_config_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(op_type, expected_jsonpatch_path, expected_jsonpatch_value),
                             op_type,
                             current_config_tokens,
                             target_config_tokens,
                             jsonmove)

    def test_ctor__add_op_path_doesnot_exist__value_and_path_of_parent(self):
        # Arrange
        current_config = {
        }
        target_config = {
            "table1": {
                "key11": {
                    "key111": "value111"
                }
            }
        }
        diff = ps.Diff(current_config, target_config)
        op_type = OperationType.ADD
        current_config_tokens = ["table1", "key11", "key111"]
        target_config_tokens = ["table1", "key11", "key111"]
        expected_jsonpatch_path = "/table1"
        expected_jsonpatch_value = {
            "key11": {
                "key111": "value111"
            }
        }
        # NOTE: the target config can contain more diff than the given move.

        # Act
        jsonmove = ps.JsonMove(diff, op_type, current_config_tokens, target_config_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(op_type, expected_jsonpatch_path, expected_jsonpatch_value),
                             op_type,
                             current_config_tokens,
                             target_config_tokens,
                             jsonmove)

    def test_ctor__add_op_path_doesnot_exist_include_list__value_and_path_of_parent(self):
        # Arrange
        current_config = {
        }
        target_config = {
            "table1": {
                "list1": ["value11", "value12", "value13", "value14"]
            }
        }
        diff = ps.Diff(current_config, target_config)
        op_type = OperationType.ADD
        current_config_tokens = ["table1", "list1", 0]
        target_config_tokens = ["table1", "list1", 1]
        expected_jsonpatch_path = "/table1"
        expected_jsonpatch_value = {
            "list1": ["value12"]
        }
        # NOTE: the target config can contain more diff than the given move.

        # Act
        jsonmove = ps.JsonMove(diff, op_type, current_config_tokens, target_config_tokens)

        # Assert
        self.verify_jsonmove(self.operation_wrapper.create(op_type, expected_jsonpatch_path, expected_jsonpatch_value),
                             op_type,
                             current_config_tokens,
                             target_config_tokens,
                             jsonmove)

    def test_from_patch__more_than_1_op__failure(self):
        # Arrange
        patch = jsonpatch.JsonPatch([self.any_operation, self.any_operation])

        # Act and Assert
        self.assertRaises(GenericConfigUpdaterError, ps.JsonMove.from_patch, patch)

    def test_from_patch__delete_op__delete_jsonmove(self):
        # Arrange
        operation = self.operation_wrapper.create(OperationType.REMOVE, self.any_path)
        patch = jsonpatch.JsonPatch([operation])

        # Act
        jsonmove = ps.JsonMove.from_patch(patch)

        # Assert
        self.verify_jsonmove(operation,
                             OperationType.REMOVE,
                             self.any_tokens,
                             None,
                             jsonmove)

    def test_from_patch__replace_op__replace_jsonmove(self):
        # Arrange
        operation = self.operation_wrapper.create(OperationType.REPLACE, self.any_path, self.any_value)
        patch = jsonpatch.JsonPatch([operation])

        # Act
        jsonmove = ps.JsonMove.from_patch(patch)

        # Assert
        self.verify_jsonmove(operation,
                             OperationType.REPLACE,
                             self.any_tokens,
                             self.any_tokens,
                             jsonmove)

    def test_from_patch__add_op__add_jsonmove(self):
        # Arrange
        operation = self.operation_wrapper.create(OperationType.ADD, self.any_path, self.any_value)
        patch = jsonpatch.JsonPatch([operation])

        # Act
        jsonmove = ps.JsonMove.from_patch(patch)

        # Assert
        self.verify_jsonmove(operation,
                             OperationType.ADD,
                             self.any_tokens,
                             self.any_tokens,
                             jsonmove)

    def test_from_patch__add_op_with_list_indexes__add_jsonmove(self):
        # Arrange
        path = "/table1/key11/list1111/3"
        value = "value11111"
         # From a JsonPatch it is not possible to figure out if the '3' is an item in a list or a dictionary,
         # will assume by default a dictionary for simplicity.
        tokens = ["table1", "key11", "list1111", "3"]
        operation = self.operation_wrapper.create(OperationType.ADD, path, value)
        patch = jsonpatch.JsonPatch([operation])

        # Act
        jsonmove = ps.JsonMove.from_patch(patch)

        # Assert
        self.verify_jsonmove(operation,
                             OperationType.ADD,
                             tokens,
                             tokens,
                             jsonmove)

    def test_from_patch__replace_whole_config__whole_config_jsonmove(self):
        # Arrange
        tokens = []
        path = ""
        value = {"table1": {"key1": "value1"} }
        operation = self.operation_wrapper.create(OperationType.REPLACE, path, value)
        patch = jsonpatch.JsonPatch([operation])

        # Act
        jsonmove = ps.JsonMove.from_patch(patch)

        # Assert
        self.verify_jsonmove(operation,
                             OperationType.REPLACE,
                             tokens,
                             tokens,
                             jsonmove)

    def verify_jsonmove(self,
                        expected_operation,
                        expected_op_type,
                        expected_current_config_tokens,
                        expected_target_config_tokens,
                        jsonmove):
        expected_patch = jsonpatch.JsonPatch([expected_operation])
        self.assertEqual(expected_patch, jsonmove.patch)
        self.assertEqual(expected_op_type, jsonmove.op_type)
        self.assertListEqual(expected_current_config_tokens, jsonmove.current_config_tokens)
        self.assertEqual(expected_target_config_tokens, jsonmove.target_config_tokens)

class TestMoveWrapper(unittest.TestCase):
    def setUp(self):
        self.any_current_config = {}
        self.any_target_config = {}
        self.any_diff = ps.Diff(self.any_current_config, self.any_target_config)
        self.any_move = Mock()
        self.any_other_move1 = Mock()
        self.any_other_move2 = Mock()
        self.any_extended_move = Mock()
        self.any_other_extended_move1 = Mock()
        self.any_other_extended_move2 = Mock()

        self.single_move_generator = Mock()
        self.single_move_generator.generate.side_effect = \
            create_side_effect_jsonmovegroup_dict({(str(self.any_diff),): [self.any_move]})

        self.another_single_move_generator = Mock()
        self.another_single_move_generator.generate.side_effect = \
            create_side_effect_jsonmovegroup_dict({(str(self.any_diff),): [self.any_other_move1]})

        self.multiple_move_generator = Mock()
        self.multiple_move_generator.generate.side_effect = create_side_effect_jsonmovegroup_dict(
            {(str(self.any_diff),): [self.any_move, self.any_other_move1, self.any_other_move2]})

        self.single_move_extender = Mock()
        self.single_move_extender.extend.side_effect = create_side_effect_dict(
            {
                (str(self.any_move), str(self.any_diff)): [self.any_extended_move],
                (str(self.any_extended_move), str(self.any_diff)): [], # As first extended move will be extended
                (str(self.any_other_extended_move1), str(self.any_diff)): [] # Needed when mixed with other extenders
            })

        self.another_single_move_extender = Mock()
        self.another_single_move_extender.extend.side_effect = create_side_effect_dict(
            {
                (str(self.any_move), str(self.any_diff)): [self.any_other_extended_move1],
                (str(self.any_other_extended_move1), str(self.any_diff)): [], # As first extended move will be extended
                (str(self.any_extended_move), str(self.any_diff)): [] # Needed when mixed with other extenders
            })

        self.multiple_move_extender = Mock()
        self.multiple_move_extender.extend.side_effect = create_side_effect_dict(
            {
                (str(self.any_move), str(self.any_diff)): \
                    [self.any_extended_move, self.any_other_extended_move1, self.any_other_extended_move2],
                # All extended moves will be extended
                (str(self.any_extended_move), str(self.any_diff)): [],
                (str(self.any_other_extended_move1), str(self.any_diff)): [],
                (str(self.any_other_extended_move2), str(self.any_diff)): [],
            })

        self.mixed_move_extender = Mock()
        self.mixed_move_extender.extend.side_effect = create_side_effect_dict(
            {
                (str(self.any_move), str(self.any_diff)): [self.any_extended_move],
                (str(self.any_other_move1), str(self.any_diff)): [self.any_other_extended_move1],
                (str(self.any_extended_move), str(self.any_diff)): \
                    [self.any_other_extended_move1, self.any_other_extended_move2],
                # All extended moves will be extended
                (str(self.any_other_extended_move1), str(self.any_diff)): [],
                (str(self.any_other_extended_move2), str(self.any_diff)): [],
            })

        self.fail_move_validator = Mock()
        self.fail_move_validator.validate.side_effect = create_side_effect_skiplastarg_dict(
            {(str(self.any_move), str(self.any_diff)): (False, None)})

        self.success_move_validator = Mock()
        self.success_move_validator.validate.side_effect = create_side_effect_skiplastarg_dict(
            {(str(self.any_move), str(self.any_diff)): (True, None)})

    def test_ctor__assigns_values_correctly(self):
        # Arrange
        move_generators = Mock()
        move_non_extendable_generators = Mock()
        move_extenders = Mock()
        move_validators = Mock()

        # Act
        move_wrapper = ps.MoveWrapper(move_generators, move_non_extendable_generators, move_extenders, move_validators)

        # Assert
        self.assertIs(move_generators, move_wrapper.move_generators)
        self.assertIs(move_non_extendable_generators, move_wrapper.move_non_extendable_generators)
        self.assertIs(move_extenders, move_wrapper.move_extenders)
        self.assertIs(move_validators, move_wrapper.move_validators)

    def test_generate__single_move_generator__single_move_returned(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_wrapper = ps.MoveWrapper(move_generators, [], [], [])
        expected = [JsonMoveGroup("", self.any_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__multiple_move_generator__multiple_move_returned(self):
        # Arrange
        move_generators = [self.multiple_move_generator]
        move_wrapper = ps.MoveWrapper(move_generators, [], [], [])
        expected = [
            JsonMoveGroup("", self.any_move),
            JsonMoveGroup("", self.any_other_move1),
            JsonMoveGroup("", self.any_other_move2),
        ]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__different_move_generators__different_moves_returned(self):
        # Arrange
        move_generators = [self.single_move_generator, self.another_single_move_generator]
        move_wrapper = ps.MoveWrapper(move_generators, [], [], [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_other_move1)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__duplicate_generated_moves__unique_moves_returned(self):
        # Arrange
        move_generators = [self.single_move_generator, self.single_move_generator]
        move_wrapper = ps.MoveWrapper(move_generators, [], [], [])
        expected = [JsonMoveGroup("", self.any_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__different_move_non_extendable_generators__different_moves_returned(self):
        # Arrange
        move_non_extendable_generators = [self.single_move_generator, self.another_single_move_generator]
        move_wrapper = ps.MoveWrapper([], move_non_extendable_generators, [], [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_other_move1)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__duplicate_generated_non_extendable_moves__unique_moves_returned(self):
        # Arrange
        move_non_extendable_generators = [self.single_move_generator, self.single_move_generator]
        move_wrapper = ps.MoveWrapper([], move_non_extendable_generators, [], [])
        expected = [JsonMoveGroup("", self.any_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__duplicate_move_between_extendable_and_non_extendable_generators__unique_move_returned(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_non_extendable_generators = [self.single_move_generator]
        move_wrapper = ps.MoveWrapper(move_generators, move_non_extendable_generators, [], [])
        expected = [JsonMoveGroup("", self.any_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__single_move_extender__one_extended_move_returned(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_extenders = [self.single_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, [], move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_extended_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__multiple_move_extender__multiple_extended_move_returned(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_extenders = [self.multiple_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, [], move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_extended_move),
                    JsonMoveGroup("", self.any_other_extended_move1), JsonMoveGroup("", self.any_other_extended_move2)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__different_move_extenders__different_extended_moves_returned(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_extenders = [self.single_move_extender, self.another_single_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, [], move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_extended_move),
                    JsonMoveGroup("", self.any_other_extended_move1)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__duplicate_extended_moves__unique_moves_returned(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_extenders = [self.single_move_extender, self.single_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, [], move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_extended_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__mixed_extended_moves__unique_moves_returned(self):
        # Arrange
        move_generators = [self.single_move_generator, self.another_single_move_generator]
        move_extenders = [self.mixed_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, [], move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move),
                    JsonMoveGroup("", self.any_other_move1),
                    JsonMoveGroup("", self.any_extended_move),
                    JsonMoveGroup("", self.any_other_extended_move1),
                    JsonMoveGroup("", self.any_other_extended_move2)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__multiple_non_extendable_moves__no_moves_extended(self):
        # Arrange
        move_non_extendable_generators = [self.single_move_generator, self.another_single_move_generator]
        move_extenders = [self.mixed_move_extender]
        move_wrapper = ps.MoveWrapper([], move_non_extendable_generators, move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move), JsonMoveGroup("", self.any_other_move1)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__mixed_extendable_non_extendable_moves__only_extendable_moves_extended(self):
        # Arrange
        move_generators = [self.another_single_move_generator] # generates: any_other_move1, extends: any_other_extended_move1
        move_non_extendable_generators = [self.single_move_generator] # generates: any_move
        move_extenders = [self.mixed_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, move_non_extendable_generators, move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move),
                    JsonMoveGroup("", self.any_other_move1),
                    JsonMoveGroup("", self.any_other_extended_move1)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_generate__move_is_extendable_and_non_extendable__move_is_extended(self):
        # Arrange
        move_generators = [self.single_move_generator]
        move_non_extendable_generators = [self.single_move_generator]
        move_extenders = [self.single_move_extender]
        move_wrapper = ps.MoveWrapper(move_generators, move_non_extendable_generators, move_extenders, [])
        expected = [JsonMoveGroup("", self.any_move),
                    JsonMoveGroup("", self.any_extended_move)]

        # Act
        actual = list(move_wrapper.generate(self.any_diff))

        # Assert
        self.assertListEqual(expected, actual)

    def test_validate__validation_fail__false_returned(self):
        # Arrange
        move_validators = [self.fail_move_validator]
        move_wrapper = ps.MoveWrapper([], [], [], move_validators)

        # Act and assert
        self.assertFalse(move_wrapper.validate(self.any_move, self.any_diff)[0])

    def test_validate__validation_succeed__true_returned(self):
        # Arrange
        move_validators = [self.success_move_validator]
        move_wrapper = ps.MoveWrapper([], [], [], move_validators)

        # Act and assert
        self.assertTrue(move_wrapper.validate(self.any_move, self.any_diff)[0])

    def test_validate__multiple_validators_last_fail___false_returned(self):
        # Arrange
        move_validators = [self.success_move_validator, self.success_move_validator, self.fail_move_validator]
        move_wrapper = ps.MoveWrapper([], [], [], move_validators)

        # Act and assert
        self.assertFalse(move_wrapper.validate(self.any_move, self.any_diff)[0])

    def test_validate__multiple_validators_succeed___true_returned(self):
        # Arrange
        move_validators = [self.success_move_validator, self.success_move_validator, self.success_move_validator]
        move_wrapper = ps.MoveWrapper([], [], [], move_validators)

        # Act and assert
        self.assertTrue(move_wrapper.validate(JsonMoveGroup("", self.any_move), self.any_diff)[0])

    def test_simulate__applies_move(self):
        # Arrange
        diff = Mock()
        diff.apply_move.side_effect = create_side_effect_skiplastarg_dict({(str(self.any_move), ): self.any_diff})
        move_wrapper = ps.MoveWrapper(None, None, None, None)

        # Act
        actual = move_wrapper.simulate(self.any_move, diff)

        # Assert
        self.assertIs(self.any_diff, actual)

class TestJsonPointerFilter(unittest.TestCase):
    def test_get_paths__common_prefix__exact_match_returned(self):
        config = {
            "BUFFER_PG": {
                "Ethernet1|0": {},
                "Ethernet12|0": {},
                "Ethernet120|0": {},  # 'Ethernet12' is a common prefix with the previous line
            },
        }

        filter = ps.JsonPointerFilter([["BUFFER_PG", "Ethernet12|*"]], PathAddressing())

        expected_paths = ["/BUFFER_PG/Ethernet12|0"]

        actual_paths = list(filter.get_paths(config))

        self.assertCountEqual(expected_paths, actual_paths)

    def test_get_paths__common_suffix__exact_match_returned(self):
        config = {
            "QUEUE": {
                "Ethernet1|0": {},
                "Ethernet1|10": {},
                "Ethernet1|110": {}, # 10 is a common suffix with the previous line
            },
        }

        filter = ps.JsonPointerFilter([["QUEUE", "*|10"]], PathAddressing())

        expected_paths = ["/QUEUE/Ethernet1|10"]

        actual_paths = list(filter.get_paths(config))

        self.assertCountEqual(expected_paths, actual_paths)

class TestRequiredValueIdentifier(unittest.TestCase):
    def test_hard_coded_required_value_data(self):
        identifier = ps.RequiredValueIdentifier(PathAddressing())
        config = {
            "BUFFER_PG": {
                "Ethernet4|0": {
                    "profile": "ingress_lossy_profile"
                },
                "Ethernet8|3-4": {
                    "profile": "pg_lossless_40000_40m_profile"
                }
            },
            "BUFFER_QUEUE": {
                "Ethernet0|5-6": {
                    "profile": "egress_lossless_profile"
                },
                "Ethernet4|1": {
                    "profile": "egress_lossy_profile"
                }
            },
            "QUEUE": {
                "Ethernet4|2": {
                    "scheduler": "scheduler.0"
                },
                "Ethernet4|7-8": {
                    "scheduler": "scheduler.0"
                }
            },
            "BUFFER_PORT_INGRESS_PROFILE_LIST": {
                "Ethernet0": {
                    "profile_list": ["ingress_lossy_profile"]
                },
                "Ethernet4": {
                    "profile_list": ["ingress_lossy_profile"]
                },
            },
            "BUFFER_PORT_EGRESS_PROFILE_LIST": {
                "Ethernet4": {
                    "profile_list": ["egress_lossless_profile", "egress_lossy_profile"]
                },
                "Ethernet8": {
                    "profile_list": ["ingress_lossy_profile"]
                },
            },
            "PORT_QOS_MAP": {
                "Ethernet4": {
                    "dscp_to_tc_map": "AZURE",
                    "pfc_enable": "3,4",
                    "pfc_to_queue_map": "AZURE",
                    "tc_to_pg_map": "AZURE",
                    "tc_to_queue_map": "AZURE"
                },
                "Ethernet12": {
                    "dscp_to_tc_map": "AZURE",
                    "pfc_enable": "3,4",
                    "pfc_to_queue_map": "AZURE",
                    "tc_to_pg_map": "AZURE",
                    "tc_to_queue_map": "AZURE"
                },
            },
            "PORT": {
                "Ethernet4": {}
            }
        }
        expected = OrderedDict([
            ('/BUFFER_PG/Ethernet4|0', [('/PORT/Ethernet4/admin_status', 'down')]),
            ('/BUFFER_PORT_EGRESS_PROFILE_LIST/Ethernet4', [('/PORT/Ethernet4/admin_status', 'down')]),
            ('/BUFFER_PORT_INGRESS_PROFILE_LIST/Ethernet4', [('/PORT/Ethernet4/admin_status', 'down')]),
            ('/BUFFER_QUEUE/Ethernet4|1', [('/PORT/Ethernet4/admin_status', 'down')]),
            ('/PORT_QOS_MAP/Ethernet4', [('/PORT/Ethernet4/admin_status', 'down')]),
            ('/QUEUE/Ethernet4|2', [('/PORT/Ethernet4/admin_status', 'down')]),
            ('/QUEUE/Ethernet4|7-8', [('/PORT/Ethernet4/admin_status', 'down')]),
        ])

        actual = identifier.get_required_value_data([config])

        self.assertEqual(expected, actual)

class TestDeleteWholeConfigMoveValidator(unittest.TestCase):
    def setUp(self):
        self.operation_wrapper = OperationWrapper()
        self.validator = ps.DeleteWholeConfigMoveValidator()
        self.any_current_config = Mock()
        self.any_target_config = Mock()
        self.any_diff = ps.Diff(self.any_current_config, self.any_target_config)
        self.any_non_whole_config_path = "/table1"
        self.whole_config_path = ""

    def test_validate__non_remove_op_non_whole_config__success(self):
        self.verify(OperationType.REPLACE, self.any_non_whole_config_path, True)
        self.verify(OperationType.ADD, self.any_non_whole_config_path, True)

    def test_validate__remove_op_non_whole_config__success(self):
        self.verify(OperationType.REMOVE, self.any_non_whole_config_path, True)

    def test_validate__non_remove_op_whole_config__success(self):
        self.verify(OperationType.REPLACE, self.whole_config_path, True)
        self.verify(OperationType.ADD, self.whole_config_path, True)

    def test_validate__remove_op_whole_config__failure(self):
        self.verify(OperationType.REMOVE, self.whole_config_path, False)

    def verify(self, operation_type, path, expected):
        # Arrange
        value = None
        if operation_type in [OperationType.ADD, OperationType.REPLACE]:
            value = Mock()

        operation = self.operation_wrapper.create(operation_type, path, value)
        move = ps.JsonMove.from_operation(operation)

        # Act
        actual, _ = self.validator.validate(JsonMoveGroup("", move), self.any_diff, self.any_target_config)

        # Assert
        self.assertEqual(expected, actual)

class TestFullConfigMoveValidator(unittest.TestCase):
    def setUp(self):
        self.any_current_config = Mock()
        self.any_target_config = Mock()
        self.any_simulated_config = Mock()
        self.any_diff = ps.Diff(self.any_current_config, self.any_target_config)
        self.any_move = Mock()
        self.any_move.apply.side_effect = \
            create_side_effect_dict({(str(self.any_current_config),): self.any_simulated_config})

    def test_validate__invalid_config_db_after_applying_move__failure(self):
        # Arrange
        config_wrapper = Mock()
        config_wrapper.validate_config_db_config.side_effect = \
            create_side_effect_dict({(str(self.any_simulated_config),): (False, None)})
        validator = ps.FullConfigMoveValidator(config_wrapper)

        # Act and assert
        self.assertFalse(
                validator.validate(JsonMoveGroup("", self.any_move), self.any_diff, self.any_simulated_config)[0])

    def test_validate__valid_config_db_after_applying_move__success(self):
        # Arrange
        config_wrapper = Mock()
        config_wrapper.validate_config_db_config.side_effect = \
            create_side_effect_dict({(str(self.any_simulated_config),): (True, None)})
        validator = ps.FullConfigMoveValidator(config_wrapper)

        # Act and assert
        self.assertTrue(
                validator.validate(JsonMoveGroup("", self.any_move), self.any_diff, self.any_simulated_config)[0])

    def test_validate__passes_quiet_true_to_config_wrapper(self):
        # Regression guard: gu_common.ConfigWrapper.validate_config_db_config
        # MUST call sonic_yang.loadData with quiet=True so the speculative
        # patch-sort search does not spam syslog with transient YANG
        # leafref LOG_ERR lines (the sorter already handles those via the
        # returned tuple). This is enforced inside ConfigWrapper itself,
        # so all callers benefit; FullConfigMoveValidator simply delegates.
        config_wrapper = Mock()
        config_wrapper.validate_config_db_config.return_value = (True, None)
        validator = ps.FullConfigMoveValidator(config_wrapper)

        validator.validate(JsonMoveGroup("", self.any_move), self.any_diff, self.any_simulated_config)

        config_wrapper.validate_config_db_config.assert_called_once_with(
            self.any_simulated_config)


class TestCreateOnlyMoveValidator(unittest.TestCase):
    def setUp(self):
        self.validator = ps.CreateOnlyMoveValidator(ps.PathAddressing())
        self.any_diff = ps.Diff({}, {})

    def test_validate__no_create_only_field__success(self):
        current_config = {"PORT": {}}
        target_config = {"PORT": {}, "ACL_TABLE": {}}
        self.verify_diff(current_config, target_config)

    def test_validate__same_create_only_field__success(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config, target_config)

    def test_validate__different_create_only_field__failure(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"66"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config, target_config, expected=False)

    def test_validate__different_create_only_field_directly_updated__failure(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"66"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT", "Ethernet0", "lanes"],
                         ["PORT", "Ethernet0", "lanes"],
                         False)

    def test_validate__different_create_only_field_updating_parent__failure(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"66"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT", "Ethernet0"],
                         ["PORT", "Ethernet0"],
                         False)

    def test_validate__different_create_only_field_updating_grandparent__failure(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"66"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT"],
                         ["PORT"],
                         False)

    def test_validate__same_create_only_field_directly_updated__success(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT", "Ethernet0", "lanes"],
                         ["PORT", "Ethernet0", "lanes"])

    def test_validate__same_create_only_field_updating_parent__success(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT", "Ethernet0"],
                         ["PORT", "Ethernet0"])

    def test_validate__same_create_only_field_updating_grandparent__success(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT"],
                         ["PORT"])

    def test_validate__added_create_only_field_parent_exist__failure(self):
        current_config = {"PORT": {"Ethernet0":{}}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT"],
                         ["PORT"],
                         expected=False)

    def test_validate__added_create_only_field_parent_doesnot_exist__success(self):
        current_config = {"PORT": {}}
        target_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT"],
                         ["PORT"])

    def test_validate__removed_create_only_field_parent_remain__failure(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        target_config = {"PORT": {"Ethernet0":{}}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT"],
                         ["PORT"],
                         expected=False)

    def test_validate__removed_create_only_field_parent_doesnot_remain__success(self):
        current_config = {"PORT": {"Ethernet0":{"lanes":"65"}}, "ACL_TABLE": {}}
        target_config = {"PORT": {}}
        self.verify_diff(current_config,
                         target_config,
                         ["PORT"],
                         ["PORT"])

    def test_validate__parent_added_with_all_create_only_field_that_target_has__success(self):
        added_parent_value = {
            "admin_status": "up",
            "asn": "64600", # <== create-only field
            "holdtime": "50", # <== create-only field
        }
        self.verify_parent_adding(added_parent_value, True)

    def test_validate__parent_added_with_create_only_field_but_target_does_not_have_the_field__failure(self):
        added_parent_value = {
            "admin_status": "up",
            "asn": "64600", # <== create-only field
            "holdtime": "50", # <== create-only field
            "rrclient": "1", # <== create-only field but not in target-config
        }
        self.verify_parent_adding(added_parent_value, False)

    def test_validate__parent_added_without_create_only_field_but_target_have_the_field__failure(self):
        added_parent_value = {
            "admin_status": "up",
            "asn": "64600", # <== create-only field
            # Not adding: "holdtime": "50"
        }
        self.verify_parent_adding(added_parent_value, False)

    def test_hard_coded_create_only_paths(self):
        config = {
            "PORT": {
                "Ethernet0":{"lanes":"65"},
                "Ethernet1":{},
                "Ethernet2":{"lanes":"66,67"}
            },
            "LOOPBACK_INTERFACE": {
                "Loopback0":{"vrf_name":"vrf0"},
                "Loopback1":{},
                "Loopback2":{"vrf_name":"vrf1"},
            },
            "BGP_NEIGHBOR": {
                "10.0.0.57": {
                    "admin_status": "up",
                    "asn": "64600",
                    "holdtime": "10",
                    "keepalive": "3",
                    "local_addr": "10.0.0.56",
                    "name": "ARISTA01T1",
                    "nhopself": "0",
                    "rrclient": "0"
                },
                "Ethernet0": {"address_family": "v4"}
            },
            "BGP_PEER_RANGE": {
                "BGPSLBPassive": {
                    "ip_range": [
                        "10.255.0.0/25"
                    ],
                    "name": "BGPSLBPassive",
                    "peer_asn": "65543",
                    "src_address": "10.1.0.32"
                }
            },
            "BGP_SENTINELS": {
                "BGPSentinelV6": {
                    "ip_range": [
                        "2603:10a0:321:82f9::/64",
                        "2603:10a1:30a:8000::/59"
                    ],
                    "name": "BGPSentinelV6",
                    "src_address": "fc00:1::32"
                },
                "BGPSentinel": {
                    "ip_range": [
                        "10.1.0.0/24"
                    ],
                    "name": "BGPSentinel",
                    "src_address": "10.1.0.32"
                }
            },
            "BGP_MONITORS": {
                "5.6.7.8": {
                    "admin_status": "up",
                    "asn": "65000",
                    "holdtime": "180",
                    "keepalive": "60",
                    "local_addr": "10.0.0.11",
                    "name": "BGPMonitor",
                    "nhopself": "0",
                    "rrclient": "0"
                }
            },
            "MIRROR_SESSION": {
                "mirror_session_dscp": {
                    "dscp": "5",
                    "dst_ip": "2.2.2.2",
                    "src_ip": "1.1.1.1",
                    "ttl": "32",
                    "type": "ERSPAN"
                }
            }
        }
        expected = [
            "/PORT/Ethernet0/lanes",
            "/PORT/Ethernet2/lanes",
            "/LOOPBACK_INTERFACE/Loopback0/vrf_name",
            "/LOOPBACK_INTERFACE/Loopback2/vrf_name",
            "/BGP_NEIGHBOR/10.0.0.57/asn",
            "/BGP_NEIGHBOR/10.0.0.57/holdtime",
            "/BGP_NEIGHBOR/10.0.0.57/keepalive",
            "/BGP_NEIGHBOR/10.0.0.57/local_addr",
            "/BGP_NEIGHBOR/10.0.0.57/name",
            "/BGP_NEIGHBOR/10.0.0.57/nhopself",
            "/BGP_NEIGHBOR/10.0.0.57/rrclient",
            "/BGP_NEIGHBOR/Ethernet0/address_family",
            "/BGP_PEER_RANGE/BGPSLBPassive/ip_range",
            "/BGP_PEER_RANGE/BGPSLBPassive/name",
            "/BGP_PEER_RANGE/BGPSLBPassive/peer_asn",
            "/BGP_PEER_RANGE/BGPSLBPassive/src_address",
            "/BGP_SENTINELS/BGPSentinelV6/ip_range",
            "/BGP_SENTINELS/BGPSentinelV6/name",
            "/BGP_SENTINELS/BGPSentinelV6/src_address",
            "/BGP_SENTINELS/BGPSentinel/ip_range",
            "/BGP_SENTINELS/BGPSentinel/name",
            "/BGP_SENTINELS/BGPSentinel/src_address",
            "/BGP_MONITORS/5.6.7.8/asn",
            "/BGP_MONITORS/5.6.7.8/holdtime",
            "/BGP_MONITORS/5.6.7.8/keepalive",
            "/BGP_MONITORS/5.6.7.8/local_addr",
            "/BGP_MONITORS/5.6.7.8/name",
            "/BGP_MONITORS/5.6.7.8/nhopself",
            "/BGP_MONITORS/5.6.7.8/rrclient",
            "/MIRROR_SESSION/mirror_session_dscp/dscp",
            "/MIRROR_SESSION/mirror_session_dscp/dst_ip",
            "/MIRROR_SESSION/mirror_session_dscp/src_ip",
            "/MIRROR_SESSION/mirror_session_dscp/ttl",
            "/MIRROR_SESSION/mirror_session_dscp/type",
        ]

        actual = self.validator._get_create_only_paths(config)

        self.assertCountEqual(expected, actual)

    def verify_parent_adding(self, added_parent_value, expected):
        current_config = {
            "BGP_NEIGHBOR": {}
        }

        target_config = {
            "BGP_NEIGHBOR": {
                "10.0.0.57": {
                    "admin_status": "up",
                    "asn": "64600",
                    "holdtime": "50",
                }
            }
        }
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove.from_operation({"op":"add", "path":"/BGP_NEIGHBOR/10.0.0.57", "value": added_parent_value})

        actual, _ = self.validator.validate(move, diff, move.apply(diff.current_config))

        self.assertEqual(expected, actual)

    def test_validate__move_touches_no_create_only_table__nothing_scanned(self):
        # Ethernet0's lanes differ from the target, but the move only adds an ACL table, so no
        # create-only field changes and none needs checking.
        current_config = {"PORT": {"Ethernet0": {"lanes": "65"}}}
        target_config = {"PORT": {"Ethernet0": {"lanes": "66"}}, "ACL_TABLE": {"t": {"type": "L3"}}}
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove(diff, OperationType.ADD, ["ACL_TABLE"], ["ACL_TABLE"])

        with mock.patch.object(self.validator, "_get_create_only_paths",
                               wraps=self.validator._get_create_only_paths) as scan:
            actual, _ = self.validator.validate(move, diff, move.apply(diff.current_config))

        self.assertTrue(actual)
        scan.assert_not_called()

    def test_validate__only_changed_row_scanned(self):
        current_config = {"PORT": {"Ethernet0": {"lanes": "65"}, "Ethernet4": {"lanes": "70", "speed": "100000"}}}
        target_config = {"PORT": {"Ethernet0": {"lanes": "66"}, "Ethernet4": {"lanes": "70", "speed": "400000"}}}
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove(diff, OperationType.REPLACE, ["PORT", "Ethernet4", "speed"],
                           ["PORT", "Ethernet4", "speed"])

        with mock.patch.object(self.validator, "_get_create_only_paths",
                               wraps=self.validator._get_create_only_paths) as scan:
            actual, _ = self.validator.validate(move, diff, move.apply(diff.current_config))

        self.assertTrue(actual)
        for call in scan.call_args_list:
            self.assertEqual({"PORT": ["Ethernet4"]}, {t: list(rows) for t, rows in call.args[0].items()})

    def test_validate__changed_row_with_create_only_change__failure(self):
        current_config = {"PORT": {"Ethernet0": {"lanes": "65"}, "Ethernet4": {"lanes": "70"}}}
        target_config = {"PORT": {"Ethernet0": {"lanes": "65"}, "Ethernet4": {"lanes": "71"}}}
        self.verify_diff(current_config, target_config,
                         ["PORT", "Ethernet4", "lanes"], ["PORT", "Ethernet4", "lanes"], False)

    def test_validate__table_not_named_literally__whole_config_checked(self):
        self.validator.create_only.patterns = [["*", "*", "lanes"]]
        current_config = {"PORT": {"Ethernet0": {"lanes": "65"}}}
        target_config = {"PORT": {"Ethernet0": {"lanes": "66"}}}

        self.assertIsNone(self.validator._changed_rows(current_config, target_config))
        self.verify_diff(current_config, target_config,
                         ["PORT", "Ethernet0", "lanes"], ["PORT", "Ethernet0", "lanes"], False)

    def verify_diff(self, current_config, target_config, current_config_tokens=None, target_config_tokens=None, expected=True):
        # Arrange
        current_config_tokens = current_config_tokens if current_config_tokens else []
        target_config_tokens = target_config_tokens if target_config_tokens else []
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove(diff, OperationType.REPLACE, current_config_tokens, target_config_tokens)

        # Act
        actual, _ = self.validator.validate(move, diff, move.apply(diff.current_config))

        # Assert
        self.assertEqual(expected, actual)

class TestNoDependencyMoveValidator(unittest.TestCase):
    def setUp(self):
        config_wrapper = ConfigWrapper()
        path_addressing = ps.PathAddressing(config_wrapper)
        self.validator = ps.NoDependencyMoveValidator(path_addressing, config_wrapper)

    def test_validate__unresolvable_ref_in_simulated_config__add_rejected(self):
        # A dangling leafref in the transient simulated intermediate config makes find_ref_paths
        # raise ValueError. For a simulated-config-facing check (ADD here), the validator must reject
        # the move (return False) so the sort backtracks, rather than letting the exception abort the
        # whole sort.
        current_config = {"PORT": {"Ethernet0": {}}}
        target_config = {
            "PORT": {"Ethernet0": {}},
            "ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"]}}
        }
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.ADD, ["ACL_TABLE"], ["ACL_TABLE"]))
        simulated_config = move.apply(diff.current_config)

        self.validator.path_addressing.find_ref_paths = Mock(
            side_effect=ValueError("'Ethernet0' is not in list"))

        # Must not raise; the move is rejected so the DFS can backtrack. Pin the exact arguments so a
        # regression swapping simulated_config <-> diff.current_config in the ADD branch is caught
        # (simulated_config is value-distinct from current_config here: it carries the added ACL_TABLE).
        self.assertFalse(self.validator.validate(move, diff, simulated_config)[0])
        self.validator.path_addressing.find_ref_paths.assert_called_once_with(
            ["/ACL_TABLE"], simulated_config)

    def test_validate__unresolvable_ref_in_simulated_config__replace_rejected(self):
        # REPLACE is the operation type for a PORT breakout (rewriting lanes while an ACL reference
        # lingers). _validate_replace validates added_paths against the simulated intermediate config,
        # so an unresolvable reference there (KeyError here, e.g. a table with no YANG model) must
        # reject the move rather than aborting the sort.
        current_config = {"PORT": {"Ethernet0": {}}}
        target_config = {
            "PORT": {"Ethernet0": {}},
            "ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"]}}
        }
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))
        simulated_config = move.apply(diff.current_config)

        self.validator.path_addressing.find_ref_paths = Mock(
            side_effect=KeyError("ACL_TABLE"))

        # Must not raise; the move is rejected so the DFS can backtrack. Pin the config argument so a
        # regression routing REPLACE added_paths through diff.current_config instead of the simulated
        # config is caught (the two configs are value-distinct: simulated carries the added ACL_TABLE).
        self.assertFalse(self.validator.validate(move, diff, simulated_config)[0])
        self.validator.path_addressing.find_ref_paths.assert_called_once_with(
            ["/ACL_TABLE"], simulated_config)

    def test_validate__value_error_on_current_config__propagates(self):
        # A check against diff.current_config (a valid committed state) is not simulated, so a
        # ValueError from find_ref_paths signals a genuine schema error and must propagate rather
        # than being silently swallowed as a move rejection.
        current_config = {
            "PORT": {"Ethernet0": {}},
            "ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"]}}
        }
        target_config = {"PORT": {"Ethernet0": {}}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REMOVE, ["ACL_TABLE"]))
        simulated_config = move.apply(diff.current_config)

        self.validator.path_addressing.find_ref_paths = Mock(
            side_effect=ValueError("Keys in configDb not matching keys in SonicYang"))

        with self.assertRaises(ValueError):
            self.validator.validate(move, diff, simulated_config)
        # Pin that the REMOVE validation ran against diff.current_config (unguarded), not
        # simulated_config: the re-raise must be the guaranteed-current-config path, not a lucky
        # raise that a config swap could mask. Configs are value-distinct (current has ACL_TABLE).
        self.validator.path_addressing.find_ref_paths.assert_called_once_with(
            ["/ACL_TABLE"], diff.current_config)

    def test_validate__add_full_config_has_dependencies__failure(self):
        # Arrange
        # CROPPED_CONFIG_DB_AS_JSON has dependencies between PORT and ACL_TABLE
        diff = ps.Diff(Files.EMPTY_CONFIG_DB, Files.CROPPED_CONFIG_DB_AS_JSON)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.ADD, [], []))
        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__add_full_config_no_dependencies__success(self):
        # Arrange
        diff = ps.Diff(Files.EMPTY_CONFIG_DB, Files.CONFIG_DB_NO_DEPENDENCIES)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.ADD, [], []))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__add_table_has_no_dependencies__success(self):
        # Arrange
        target_config = Files.CROPPED_CONFIG_DB_AS_JSON
        # prepare current config by removing ACL_TABLE from current config
        current_config = self.prepare_config(target_config, jsonpatch.JsonPatch([
            {"op": "remove", "path":"/ACL_TABLE"}
        ]))
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.ADD, ["ACL_TABLE"], ["ACL_TABLE"]))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__remove_table_has_no_dependencies__success(self):
        # Arrange
        current_config = Files.CROPPED_CONFIG_DB_AS_JSON
        target_config = self.prepare_config(current_config, jsonpatch.JsonPatch([
            {"op": "remove", "path":"/ACL_TABLE"}
        ]))
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REMOVE, ["ACL_TABLE"]))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__replace_whole_config_item_added_ref_added__failure(self):
        # Arrange
        target_config = Files.SIMPLE_CONFIG_DB_INC_DEPS
        # prepare current config by removing an item and its ref from target config
        current_config = self.prepare_config(target_config, jsonpatch.JsonPatch([
            {"op": "replace", "path":"/ACL_TABLE/EVERFLOW/ports/0", "value":""},
            {"op": "remove", "path":"/PORT/Ethernet0"}
        ]))

        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__replace_whole_config_item_removed_ref_removed__false(self):
        # Arrange
        current_config = Files.SIMPLE_CONFIG_DB_INC_DEPS
        # prepare target config by removing an item and its ref from current config
        target_config = self.prepare_config(current_config, jsonpatch.JsonPatch([
            {"op": "replace", "path":"/ACL_TABLE/EVERFLOW/ports/0", "value":""},
            {"op": "remove", "path":"/PORT/Ethernet0"}
        ]))

        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__replace_whole_config_item_same_ref_added__true(self):
        # Arrange
        target_config = Files.SIMPLE_CONFIG_DB_INC_DEPS
        # prepare current config by removing ref from target config
        current_config = self.prepare_config(target_config, jsonpatch.JsonPatch([
            {"op": "replace", "path":"/ACL_TABLE/EVERFLOW/ports/0", "value":""}
        ]))

        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__replace_whole_config_item_same_ref_removed__true(self):
        # Arrange
        current_config= Files.SIMPLE_CONFIG_DB_INC_DEPS
        # prepare target config by removing ref from current config
        target_config = self.prepare_config(current_config, jsonpatch.JsonPatch([
            {"op": "replace", "path":"/ACL_TABLE/EVERFLOW/ports/0", "value":""}
        ]))

        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__replace_whole_config_item_same_ref_same__true(self):
        # Arrange
        current_config= Files.SIMPLE_CONFIG_DB_INC_DEPS
        # prepare target config by removing ref from current config
        target_config = current_config

        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__replace_list_item_different_location_than_target_and_no_deps__true(self):
        # Arrange
        current_config = {
            "VLAN": {
                "Vlan100": {
                    "vlanid": "100",
                    "dhcp_servers": [
                        "192.0.0.1",
                        "192.0.0.2"
                    ]
                }
            },
            "VLAN_INTERFACE": {
                "Vlan100": {},
                "Vlan100|192.168.100.1/24": {}
            }
        }
        target_config = {
            "VLAN": {
                "Vlan100": {
                    "vlanid": "100",
                    "dhcp_servers": [
                        "192.0.0.3"
                    ]
                }
            },
            "VLAN_INTERFACE": {
                "Vlan100": {},
                "Vlan100|192.168.100.1/24": {}
            }
        }
        diff = ps.Diff(current_config, target_config)
        # the target tokens point to location 0 which exist in target_config
        # but the replace operation is operating on location 1 in current_config
        move = JsonMoveGroup(
            "",
            ps.JsonMove(
                diff,
                OperationType.REPLACE,
                ["VLAN", "Vlan100", "dhcp_servers", 1],
                ["VLAN", "Vlan100", "dhcp_servers", 0]
            ),
        )

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate_replace__calls_find_ref_paths_simulated_config_before_current_config(self):
        """
        _validate_replace must check added_paths/simulated_config FIRST, then deleted_paths/current_config.
        This ordering lets find_ref_paths reuse the sy singleton already loaded with simulated_config
        by FullConfigMoveValidator (via _currently_loaded_hash), saving one loadData call per REPLACE.
        """
        config_wrapper = ConfigWrapper()
        mock_pa = MagicMock(spec=PathAddressing)

        # Track which config is passed to find_ref_paths in call order
        configs_seen = []

        def track_find_ref_paths(paths, config):
            configs_seen.append(config)
            return []  # no refs → validation passes
        mock_pa.find_ref_paths = MagicMock(side_effect=track_find_ref_paths)
        mock_pa.create_path = PathAddressing.create_path

        validator = ps.NoDependencyMoveValidator(mock_pa, config_wrapper)

        # Patch _get_paths on the validator instance (not on mock_pa — _get_paths is a method
        # on NoDependencyMoveValidator, not on PathAddressing)
        deleted_paths = ["/PORT/Ethernet0"]
        added_paths = ["/PORT/Ethernet4"]
        validator._get_paths = MagicMock(return_value=(deleted_paths, added_paths))

        current_config = {"PORT": {"Ethernet0": {"lanes": "0"}}}
        simulated_config = {"PORT": {"Ethernet4": {"lanes": "4"}}}
        diff = ps.Diff(current_config, simulated_config)

        # Create a move mock with the right attributes, wrapped in a group mock
        # that is iterable (validate() does `for move in group:`)
        inner_move = MagicMock()
        inner_move.op_type = OperationType.REPLACE
        inner_move.path = ""
        group = MagicMock()
        group.__iter__ = MagicMock(return_value=iter([inner_move]))

        validator.validate(group, diff, simulated_config)

        # Assert: simulated_config must be checked first (for added_paths),
        # then current_config (for deleted_paths)
        self.assertEqual(len(configs_seen), 2, "find_ref_paths should be called exactly twice")
        self.assertIs(configs_seen[0], simulated_config,
                      "First find_ref_paths call must use simulated_config (for added_paths)")
        self.assertIs(configs_seen[1], current_config,
                      "Second find_ref_paths call must use current_config (for deleted_paths)")

    def prepare_config(self, config, patch):
        return patch.apply(config)

class TestNoEmptyTableMoveValidator(unittest.TestCase):
    def setUp(self):
        path_addressing = ps.PathAddressing()
        self.validator = ps.NoEmptyTableMoveValidator(path_addressing)

    def test_validate__no_changes__success(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1", "key2":"value2"}}
        target_config = {"some_table":{"key1":"value1", "key2":"value22"}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup(
            "",
            ps.JsonMove(diff, OperationType.REPLACE, ["some_table", "key1"], ["some_table", "key1"])
        )

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__change_but_no_empty_table__success(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1", "key2":"value2"}}
        target_config = {"some_table":{"key1":"value1", "key2":"value22"}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup(
            "",
            ps.JsonMove(diff, OperationType.REPLACE, ["some_table", "key2"], ["some_table", "key2"]),
        )

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__single_empty_table__failure(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1", "key2":"value2"}}
        target_config = {"some_table":{}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, ["some_table"], ["some_table"]))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__whole_config_replace_single_empty_table__failure(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1", "key2":"value2"}}
        target_config = {"some_table":{}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__whole_config_replace_mix_of_empty_and_non_empty__failure(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2"}}
        target_config = {"some_table":{"key1":"value1"}, "other_table":{}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__whole_config_multiple_empty_tables__failure(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2"}}
        target_config = {"some_table":{}, "other_table":{}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__remove_key_empties_a_table__failure(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2"}}
        target_config = {"some_table":{"key1":"value1"}, "other_table":{}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REMOVE, ["other_table", "key2"], []))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__remove_key_but_table_has_other_keys__success(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2", "key3":"value3"}}
        target_config = {"some_table":{"key1":"value1"}, "other_table":{"key3":"value3"}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REMOVE, ["other_table", "key2"], []))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__remove_whole_table__success(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2"}}
        target_config = {"some_table":{"key1":"value1"}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.REMOVE, ["other_table"], []))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__add_empty_table__failure(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2"}}
        target_config = {"new_table":{}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.ADD, ["new_table"], ["new_table"]))

        # Act and assert
        self.assertFalse(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def test_validate__add_non_empty_table__success(self):
        # Arrange
        current_config = {"some_table":{"key1":"value1"}, "other_table":{"key2":"value2"}}
        target_config = {"new_table":{"key3":"value3"}}
        diff = ps.Diff(current_config, target_config)
        move = JsonMoveGroup("", ps.JsonMove(diff, OperationType.ADD, ["new_table"], ["new_table"]))

        # Act and assert
        self.assertTrue(self.validator.validate(move, diff, move.apply(diff.current_config))[0])

class TestRequiredValueMoveValidator(unittest.TestCase):
    def setUp(self):
        self.operation_wrapper = OperationWrapper()
        path_addressing = PathAddressing()
        self.validator = ps.RequiredValueMoveValidator(path_addressing)
        self.validator.identifier.settings[0]["requiring_filter"] = ps.JsonPointerFilter([
                ["BUFFER_PG", "@|*"],
                ["PORT", "@", "mtu"]
            ],
            path_addressing)

    def test_validate__critical_port_change(self):
        # Each test format:
        #   "<test-name>": {
        #       "expected": "<True|False>",
        #       "config": <config>,
        #       "move": <move>,
        #       "target_config": <OPTIONAL> <target-config-if-different-than-applying-move-to-config>
        #   }
        # Each test is testing different flag of:
        #  - port-up: if port is up or not in current_config
        #  - status-changing: if admin_status is changing from any state to another
        #  - under-port: if the port-critical config is under port
        #  - port-exist: if the port already exist in current_config
        test_cases = self._get_critical_port_change_test_cases()
        for test_case_name in test_cases:
            with self.subTest(name=test_case_name):
                self._run_single_test(test_cases[test_case_name])

    def _run_single_test(self, test_case):
        # Arrange
        expected = test_case['expected']
        current_config = test_case['config']
        move = JsonMoveGroup("", test_case['move'])
        target_config = test_case.get('target_config', move.apply(current_config))
        diff = ps.Diff(current_config, target_config)

        # Act and Assert
        self.assertEqual(expected, self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def _get_critical_port_change_test_cases(self):
        # port-up  status-changing  under-port  port-exist  verdict
        # 1        1                1           1           0
        # 1        1                1           0           invalid - port cannot be up while it does not exist
        # 1        1                0           1           0
        # 1        1                0           0           invalid - port cannot be up while it does not exist
        # 1        0                1           1           0
        # 1        0                1           0           invalid - port cannot be up while it does not exist
        # 1        0                0           1           0
        # 1        0                0           0           invalid - port cannot be up while it does not exist
        # 0        1                1           1           0
        # 0        1                1           0           0    can be 1?
        # 0        1                0           1           0
        # 0        1                0           0           0
        # 0        0                1           1           1
        # 0        0                1           0           1
        # 0        0                0           1           1
        # 0        0                0           0           invalid - port does not exist anyway
        return {
            "PORT_UP__STATUS_CHANGING__UNDER_PORT__PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "/PORT/Ethernet4",
                    "value": { # only admin_status and mtu are different
                        "admin_status": "down", # <== status changing
                        "alias": "fortyGigE0/4",
                        "description": "Servers0:eth0",
                        "index": "1",
                        "lanes": "29,30,31,32",
                        "mtu": "9000", # <== critical config under port
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                })
            },
            # cannot test "port-up, status-changing, under-port, not port-exist"
            #   because if port does not exist, it cannot be admin up
            "PORT_UP__STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "",
                    "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                            [
                                # status-changing
                                {"op":"replace", "path":"/PORT/Ethernet4/admin_status", "value": "down"},
                                # port-critical config is not under port
                                {"op":"replace", "path":"/BUFFER_PG/Ethernet4|0/profile", "value": "egress_lossy_profile"},
                            ])
                })
            },
            # cannot test "port-up, status-changing, not under-port, not port-exist"
            #   because if port does not exist, it cannot be admin up
            "PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "/PORT/Ethernet4/mtu",
                    "value": "9000"
                })
            },
            # cannot test "port-up, not status-changing, under-port, not port-exist"
            #   because if port does not exist, it cannot be admin up
            "PORT_UP__NOT_STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op":"replace",
                    "path":"/BUFFER_PG/Ethernet4|0/profile",
                    "value": "egress_lossy_profile"
                })
            },
            # cannot test "port-up, not status-changing, not under-port, not port-exist"
            #   because if port does not exist, it cannot be admin up
            "NOT_PORT_UP__STATUS_CHANGING__UNDER_PORT__PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet12",
                    "value": {
                        "admin_status": "up", # <== status changing
                        "alias": "fortyGigE0/12",
                        "description": "Servers2:eth0",
                        "index": "3",
                        "lanes": "37,38,39,40",
                        "mtu": "9000", # <== critical config under port
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                })
            },
            "NOT_PORT_UP__STATUS_CHANGING__UNDER_PORT__NOT_PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet20",
                    "value": {
                        "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                        "alias": "fortyGigE0/20",
                        "description": "Servers4:eth0",
                        "index": "5",
                        "mtu": "9100",  # <== critical config under port
                        "lanes": "45,46,47,48",
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                })
            },
            "NOT_PORT_UP__STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "",
                    "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                        [
                            # status-changing
                            {"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value": "up"},
                            # port-critical config is not under port
                            {"op":"replace", "path":"/BUFFER_PG/Ethernet4|0/profile", "value": "egress_lossy_profile"},
                        ]
                    )
                })
            },
            "NOT_PORT_UP__STATUS_CHANGING__NOT_UNDER_PORT__NOT_PORT_EXIST": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "",
                    "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                        [
                            # status-changing
                            {
                                "op":"add",
                                "path":"/PORT/Ethernet20",
                                "value": {
                                    "admin_status": "up", # <== status-changing from not-existing i.e. "down" to "up"
                                    "alias": "fortyGigE0/20",
                                    "description": "Servers4:eth0",
                                    "index": "5",
                                    "lanes": "45,46,47,48",
                                    "pfc_asym": "off",
                                    "speed": "40000"
                                }
                            },
                            # port-critical config is not under port
                            {
                                "op":"add",
                                "path":"/BUFFER_PG/Ethernet20|0",
                                "value": {
                                    "profile": "ingress_lossy_profile"
                                }
                            },
                        ]
                    )
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__PORT_EXIST": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "/PORT/Ethernet12/mtu",
                    "value": "9000"
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__NOT_PORT_EXIST": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet20",
                    "value": {
                        "alias": "fortyGigE0/20",
                        "description": "Servers4:eth0",
                        "index": "5",
                        "mtu": "9100",  # <== critical config under port
                        "lanes": "45,46,47,48",
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op":"replace",
                    "path":"/BUFFER_PG/Ethernet12|0/profile",
                    "value": "egress_lossy_profile"
                })
            },
            # cannot test "not port-up, not status-changing, not under-port, not port-exist"
            #   because if port does not exist, it cannot be admin up

            # The following set of cases check validation failure when a move is turning a port admin up, while still
            # some critical changes not included at all in the move
            "NOT_PORT_UP__STATUS_CHANGING__UNDER_PORT__PORT_EXIST__NOT_ALL_CRITICAL_CHANGES_INCLUDED": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "target_config": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                    [
                        # The following critical change is not part of the move below.
                        {"op": "replace", "path": "/PORT/Ethernet12/mtu", "value": "9000"}
                    ]),
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value": "up"})
            },
            "NOT_PORT_UP__STATUS_CHANGING__UNDER_PORT__NOT_PORT_EXIST__NOT_ALL_CRITICAL_CHANGES_INCLUDED": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "target_config": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                    [
                        {
                            "op": "add",
                            "path": "/PORT/Ethernet20",
                            "value": {
                                "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                                "alias": "fortyGigE0/20",
                                "description": "Servers4:eth0",
                                "index": "5",
                                "mtu": "9100",  # <== critical config under port which is not part of the move below
                                "lanes": "45,46,47,48",
                                "pfc_asym": "off",
                                "speed": "40000"
                            }
                        }
                    ]),
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet20",
                    "value": {
                        "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                        "alias": "fortyGigE0/20",
                        "description": "Servers4:eth0",
                        "index": "5",
                        # "mtu": "9100", # <== critical change is left out
                        "lanes": "45,46,47,48",
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                })
            },
            "NOT_PORT_UP__STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST__NOT_ALL_CRITICAL_CHANGES_INCLUDED": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "target_config": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                    [
                        # The following critical change is not part of the move below
                        {"op":"replace", "path":"/BUFFER_PG/Ethernet12|0/profile", "value": "egress_lossy_profile"},
                    ]),
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value": "up"})
            },
            "NOT_PORT_UP__STATUS_CHANGING__NOT_UNDER_PORT__NOT_PORT_EXIST__NOT_ALL_CRITICAL_CHANGES_INCLUDED": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "target_config": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL,
                    [
                        {
                            "op":"add",
                            "path":"/BUFFER_PG/Ethernet20|0",
                            "value": {
                                "profile": "ingress_lossy_profile"
                            }
                        },
                        {
                            "op": "add",
                            "path": "/PORT/Ethernet20",
                            "value": {
                                "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                                "alias": "fortyGigE0/20",
                                "description": "Servers4:eth0",
                                "index": "5",
                                "lanes": "45,46,47,48",
                                "pfc_asym": "off",
                                "speed": "40000"
                            }
                        }
                    ]),
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet20",
                    "value": {
                        "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                        "alias": "fortyGigE0/20",
                        "description": "Servers4:eth0",
                        "index": "5",
                        # "mtu": "9100", # <== critical change is left out
                        "lanes": "45,46,47,48",
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                })
            },
            # Additional cases trying different operation to port-critical config i.e. REPLACE, REMOVE, ADD
            "PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__PORT_EXIST__REMOVE": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "remove",
                    "path": "/PORT/Ethernet4/mtu"
                })
            },
            "PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__PORT_EXIST__ADD": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet8/mtu",
                    "value": "9000"
                })
            },
            "PORT_UP__NOT_STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST__REMOVE": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op":"remove",
                    "path":"/BUFFER_PG/Ethernet4|0/profile"
                })
            },
            "PORT_UP__NOT_STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST__ADD": {
                "expected": False,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op":"add",
                    "path":"/BUFFER_PG/Ethernet8|0",
                    "value":{
                        "profile": "ingress_lossy_profile"
                    }
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__PORT_EXIST__REMOVE": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "remove",
                    "path": "/PORT/Ethernet12/mtu"
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__UNDER_PORT__PORT_EXIST__ADD": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet16/mtu",
                    "value": "9000"
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST__REMOVE": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op":"remove",
                    "path":"/BUFFER_PG/Ethernet12|0"
                })
            },
            "NOT_PORT_UP__NOT_STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST__ADD": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op":"add",
                    "path":"/BUFFER_PG/Ethernet16|0",
                    "value": {
                        "profile": "ingress_lossy_profile"
                    }
                })
            },
            # Additional cases where the full port is getting deleted
            # If port is getting deleted, there is no point in checking if there are critical changes depending on it
            "NOT_PORT_UP__STATUS_CHANGING__UNDER_PORT__PORT_EXIST__PORT_DELETION": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({ "op": "remove", "path": "/PORT/Ethernet32" })
            },
            "NOT_PORT_UP__STATUS_CHANGING__NOT_UNDER_PORT__PORT_EXIST__PORT_DELETION": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "target_config": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL, [
                    { "op": "remove", "path": "/PORT/Ethernet28" },
                    { "op": "remove", "path": "/BUFFER_PG/Ethernet28|0" },
                ]),
                "move": ps.JsonMove.from_operation({ "op": "remove", "path": "/PORT/Ethernet28" })
            },
        }

    def test_validate__no_critical_port_changes(self):
        # Each test format:
        #   "<test-name>": {
        #       "expected": "<True|False>",
        #       "config": <config>,
        #       "move": <move>,
        #       "target_config": <OPTIONAL> <target-config-if-different-than-applying-move-to-config>
        #   }
        # Each test is testing different flag of:
        #  - port-up: if port is up or not in current_config
        #  - status-changing: if admin_status is changing from any state to another
        #  - under-port: if the port-critical config is under port
        #  - port-exist: if the port already exist in current_config
        test_cases = self._get_no_critical_port_change_test_cases()
        for test_case_name in test_cases:
            with self.subTest(name=test_case_name):
                self._run_single_test(test_cases[test_case_name])

    def _get_no_critical_port_change_test_cases(self):
        return {
            "REPLACE_NON_CRITICAL_CONFIG": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "replace",
                    "path": "/PORT/Ethernet4/description",
                    "value": "desc4"
                })
            },
            "REMOVE_NON_CRITICAL_CONFIG": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "remove",
                    "path": "/PORT/Ethernet4/description"
                })
            },
            "ADD_NON_CRITICAL_CONFIG": {
                "expected": True,
                "config": Files.CONFIG_DB_WITH_PORT_CRITICAL,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet8/description",
                    "value": "desc8"
                })
            },
        }

    def _apply_operations(self, config, operations):
        return jsonpatch.JsonPatch(operations).apply(config)

class RemoveCreateOnlyDependencyMoveValidator(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing(ConfigWrapper())
        self.validator = ps.RemoveCreateOnlyDependencyMoveValidator(path_addressing)

    def test_validate__lane_replacement_change(self):
        test_cases = self._get_lane_replacement_change_test_cases()
        for test_case_name in test_cases:
            with self.subTest(name=test_case_name):
                self._run_single_test(test_cases[test_case_name])

    def test_validate__unresolvable_ref_in_simulated_config__move_rejected(self):
        # A create-only PORT field change (breakout rewriting lanes) can transiently
        # remove the port from a multi-member leaf-list (e.g. ACL_TABLE.ports) in the simulated
        # intermediate config while a leafref to it is still present. Resolving that dangling
        # leafref raises ValueError ("'<port>' is not in list"). The validator must treat this as
        # an invalid intermediate move (return False) so the sort backtracks, rather than letting
        # the exception propagate and abort the whole sort.
        current_config = {
            "PORT": {
                "Ethernet312": {"lanes": "305,306,307,308,309,310,311,312", "admin_status": "up"}
            },
            "ACL_TABLE": {
                "DATAACL": {"type": "L3", "ports": ["Ethernet312", "Ethernet280"]}
            }
        }
        target_config = {
            "PORT": {
                "Ethernet312": {"lanes": "305", "admin_status": "up"}
            },
            "ACL_TABLE": {
                "DATAACL": {"type": "L3", "ports": ["Ethernet280"]}
            }
        }
        # The transient intermediate config the sorter is validating: Ethernet312's create-only
        # 'lanes' field has already been rewritten toward the target, but the ACL_TABLE leafref to
        # it has not been removed yet, so the reference is momentarily dangling. Resolving it raises
        # ValueError. Kept value-distinct from current_config (different lanes) so the argument
        # assertion below would catch a regression that passed current_config to find_ref_paths.
        simulated_config = {
            "PORT": {
                "Ethernet312": {"lanes": "305", "admin_status": "up"}
            },
            "ACL_TABLE": {
                "DATAACL": {"type": "L3", "ports": ["Ethernet312", "Ethernet280"]}
            }
        }

        move = JsonMoveGroup("", Mock())
        diff = ps.Diff(current_config, target_config)

        self.validator.path_addressing.find_ref_paths = Mock(
            side_effect=ValueError("'Ethernet312' is not in list"))

        # Must not raise; the move is rejected so the DFS can backtrack.
        self.assertFalse(self.validator.validate(move, diff, simulated_config)[0])
        # Pin the assertion to the code path under test: the rejection must come from the guarded
        # find_ref_paths call raising, resolved against the simulated (intermediate) config. Asserting
        # the exact arguments also catches a regression that swapped simulated_config <-> current_config.
        self.validator.path_addressing.find_ref_paths.assert_called_once_with(
            "/PORT/Ethernet312", simulated_config)

    def test_validate__keyerror_in_simulated_config__move_rejected(self):
        # find_ref_paths also raises KeyError (not just ValueError) when a referenced path's table
        # has no YANG model in the simulated intermediate config. The guard must treat that the same
        # way as an unresolvable reference: reject the move so the sort backtracks, not abort it.
        current_config = {
            "PORT": {
                "Ethernet312": {"lanes": "305,306,307,308,309,310,311,312", "admin_status": "up"}
            }
        }
        target_config = {
            "PORT": {
                "Ethernet312": {"lanes": "305", "admin_status": "up"}
            }
        }
        # Value-distinct from current_config (lanes already rewritten toward the target) so the
        # argument assertion below catches a regression that passed current_config instead.
        simulated_config = {
            "PORT": {
                "Ethernet312": {"lanes": "305", "admin_status": "up"}
            }
        }

        move = JsonMoveGroup("", Mock())
        diff = ps.Diff(current_config, target_config)

        self.validator.path_addressing.find_ref_paths = Mock(
            side_effect=KeyError("ACL_TABLE"))

        # Must not raise; the move is rejected so the DFS can backtrack.
        self.assertFalse(self.validator.validate(move, diff, simulated_config)[0])
        self.validator.path_addressing.find_ref_paths.assert_called_once_with(
            "/PORT/Ethernet312", simulated_config)

    def _run_single_test(self, test_case):
        # Arrange
        expected = test_case['expected']
        current_config = test_case['config']
        move = JsonMoveGroup("", test_case['move'])
        target_config = test_case.get('target_config', move.apply(current_config))
        diff = ps.Diff(current_config, target_config)

        # Act and Assert
        self.assertEqual(expected, self.validator.validate(move, diff, move.apply(diff.current_config))[0])

    def _apply_operations(self, config, operations):
        return jsonpatch.JsonPatch(operations).apply(config)

    def _get_lane_replacement_change_test_cases(self):
        return {
            "PORT_NOT_IN_CURRENT_CONFIG": {
                "expected": True,
                "config": {},
                "move": Mock(),
                "target_config": Files.DPB_1_SPLIT_FULL_CONFIG
            },
            "PORT_NOT_IN_TARGET_CONFIG": {
                "expected": True,
                "config": Files.DPB_1_SPLIT_FULL_CONFIG,
                "move": Mock(),
                "target_config": {}
            },
            "PORT_EMPTY_IN_CURRENT_CONFIG": {
                "expected": True,
                "config": {"PORT": {}},
                "move": Mock(),
                "target_config": Files.DPB_1_SPLIT_FULL_CONFIG
            },
            "PORT_EMPTY_IN_TARGET_CONFIG": {
                "expected": True,
                "config": Files.DPB_1_SPLIT_FULL_CONFIG,
                "move": Mock(),
                "target_config": {"PORT": {}}
            },
            "SAME_LANE_IN_BOTH_CONFIG": {
                "expected": True,
                "config": Files.DPB_1_SPLIT_FULL_CONFIG,
                "move": ps.JsonMove.from_operation({
                    "op": "remove",
                    "path": "/ACL_TABLE"
                })
            },
            "LANE_DIFF__CURRENT_DOWN__SIMULATED_UP": {
                "expected": False,
                "config": Files.DPB_1_SPLIT_FULL_CONFIG,
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/PORT/Ethernet0/admin_status",
                    "value": "up"
                }),
                "target_config":Files.DPB_4_SPLITS_FULL_CONFIG,
            },
            "LANE_DIFF__STATUS_SAME__SIMULATED_EXTRA_DEPDENDENCY": {
                "expected": False,
                "config": self._apply_operations(Files.DPB_1_SPLIT_FULL_CONFIG, [
                    {"op": "remove", "path": "/ACL_TABLE"},
                ]),
                "move": ps.JsonMove.from_operation({
                    "op": "add",
                    "path": "/ACL_TABLE",
                    "value": {
                        "NO-NSW-PACL-V4": {
                            "type": "L3",
                            "policy_desc": "NO-NSW-PACL-V4",
                            "ports": [
                                "Ethernet0"
                            ]
                        }
                    }
                }),
                "target_config": Files.DPB_4_SPLITS_FULL_CONFIG
            },
            "LANE_DIFF__STATUS_SAME__SIMULATED_LESS_DEPDENDENCY": {
                "expected": True,
                "config": Files.DPB_1_SPLIT_FULL_CONFIG,
                "move": ps.JsonMove.from_operation({
                    "op": "remove",
                    "path": "/ACL_TABLE"
                }),
                "target_config": Files.DPB_4_SPLITS_FULL_CONFIG
            }
        }

class TestTableLevelMoveGenerator(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing()
        self.generator = ps.TableLevelMoveGenerator(path_addressing)

    def test_generate__tables_in_current_but_not_target__tables_deleted_moves(self):
        self.verify(current = {"ExistingTable": {}, "NonExistingTable1": {}, "NonExistingTable2": {}},
                    target = {"ExistingTable": {}},
                    ex_ops = [{"op": "remove", 'path': '/NonExistingTable1'},
                              {"op": "remove", 'path': '/NonExistingTable2'}])

    def test_generate__tables_in_target_but_not_current__tables_added_moves(self):
        self.verify(current = {"ExistingTable": {}},
                    target = {"ExistingTable": {}, "NonExistingTable1": {}, "NonExistingTable2": {}},
                    ex_ops = [{"op": "add", 'path': '/NonExistingTable1', 'value': {}},
                              {"op": "add", 'path': '/NonExistingTable2', 'value': {}}])

    def test_generate__all_tables_exist__no_moves(self):
        self.verify(current = {"ExistingTable1": { "Key1": "Value1" }, "ExistingTable2": {}},
                    target = {"ExistingTable1": {}, "ExistingTable2": { "Key2": "Value2" }},
                    ex_ops = [])
    
    def test_generate__multiple_cases__deletion_precedes_addition(self):
        self.verify(current = {"CommonTable": { "Key1": "Value1" }, "CurrentTable": {}},
                    target = {"CommonTable": {}, "TargetTable": { "Key2": "Value2" }},
                    ex_ops = [{"op": "remove", 'path': '/CurrentTable'},
                              {"op": "add", 'path': '/TargetTable', 'value': { "Key2": "Value2" }}])

    def verify(self, current, target, ex_ops):
        # Arrange
        diff = ps.Diff(current, target)

        # Act
        moves = self.generator.generate(diff)

        # Assert
        self.verify_moves(ex_ops,
                          moves)

    def verify_moves(self, ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.get_jsonpatch())
        self.assertCountEqual(ops, moves_ops)

class TestKeyLevelMoveGenerator(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing()
        self.generator = ps.KeyLevelMoveGenerator(path_addressing)

    def test_generate__keys_in_current_but_not_target__keys_deleted_moves(self):
        self.verify(current = {
                            "ExistingTable1": {
                                "ExistingKey11": "Value11",
                                "NonExistingKey12" : "Value12",
                                "NonExistingKey13" : "Value13"
                            },
                            "NonExistingTable2":
                            {
                                "NonExistingKey21" : "Value21",
                                "NonExistingKey22" : "Value22"
                            }
                        },
                    target = {
                            "ExistingTable1": {
                                "ExistingKey11": "Value11"
                            }
                        },
                    ex_ops = [{"op": "remove", 'path': '/ExistingTable1/NonExistingKey12'},
                              {"op": "remove", 'path': '/ExistingTable1/NonExistingKey13'},
                              {"op": "remove", 'path': '/NonExistingTable2/NonExistingKey21'},
                              {"op": "remove", 'path': '/NonExistingTable2/NonExistingKey22'}])


    def test_generate__single_key_in_current_but_not_target__whole_table_deleted(self):
        self.verify(current = { "ExistingTable1": { "NonExistingKey11" : "Value11" }},
                    target = {},
                    ex_ops = [{"op": "remove", 'path': '/ExistingTable1'}])

    def test_generate__keys_in_target_but_not_current__keys_added_moves(self):
        self.verify(current = {
                            "ExistingTable1": {
                                "ExistingKey11": "Value11"
                            }
                        },
                    target = {
                            "ExistingTable1": {
                                "ExistingKey11": "Value11",
                                "NonExistingKey12" : "Value12",
                                "NonExistingKey13" : "Value13"
                            },
                            "NonExistingTable2":
                            {
                                "NonExistingKey21" : "Value21",
                                "NonExistingKey22" : "Value22"
                            }
                        },
                    ex_ops = [{"op": "add", 'path': '/ExistingTable1/NonExistingKey12', "value": "Value12"},
                              {"op": "add", 'path': '/ExistingTable1/NonExistingKey13', "value": "Value13"},
                              {"op": "add", 'path': '/NonExistingTable2', "value": { "NonExistingKey21": "Value21" }},
                              {"op": "add", 'path': '/NonExistingTable2', "value": { "NonExistingKey22": "Value22" }}])

    def test_generate__all_keys_exist__no_moves(self):
        self.verify(current = {"ExistingTable1": { "Key1": "Value1Current" }, "ExistingTable2": { "Key2": "Value2" }},
                    target = {"ExistingTable1": { "Key1": "Value1Target" }, "ExistingTable2": { "Key2": {} } },
                    ex_ops = [])

    def test_generate__multiple_cases__deletion_precedes_addition(self):
        self.verify(current = {"AnyTable": { "CommonKey": "CurrentValue1", "CurrentKey": "CurrentValue2" }},
                    target = {"AnyTable": { "CommonKey": "TargetValue1", "TargetKey": "TargetValue2" }},
                    ex_ops = [{"op": "remove", 'path': '/AnyTable/CurrentKey'},
                              {"op": "add", 'path': '/AnyTable/TargetKey', 'value': "TargetValue2"}])

    def verify(self, current, target, ex_ops):
        # Arrange
        diff = ps.Diff(current, target)

        # Act
        moves = self.generator.generate(diff)

        # Assert
        self.verify_moves(ex_ops,
                          moves)

    def verify_moves(self, ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.get_jsonpatch())
        self.assertCountEqual(ops, moves_ops)


class TestBulkLeafListMoveGenerator(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing()
        self.generator = ps.BulkLeafListMoveGenerator(path_addressing)

    def test_generate__leaf_list_items_removed__single_replace_move(self):
        """Removing items from a leaf-list should produce one REPLACE move."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0", "Ethernet4", "Ethernet8"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet8"], "type": "MIRROR"}}},
            ex_ops=[{"op": "replace", "path": "/ACL_TABLE/EVERFLOW/ports",
                     "value": ["Ethernet8"]}])

    def test_generate__leaf_list_items_added__single_replace_move(self):
        """Adding items to a leaf-list should produce one REPLACE move."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0", "Ethernet4", "Ethernet8"], "type": "MIRROR"}}},
            ex_ops=[{"op": "replace", "path": "/ACL_TABLE/EVERFLOW/ports",
                     "value": ["Ethernet0", "Ethernet4", "Ethernet8"]}])

    def test_generate__leaf_list_unchanged__no_moves(self):
        """Identical leaf-lists should produce no moves."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0", "Ethernet4"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0", "Ethernet4"], "type": "MIRROR"}}},
            ex_ops=[])

    def test_generate__non_list_fields_differ__no_moves(self):
        """Non-list field changes should not produce moves from this generator."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"], "type": "L3"}}},
            ex_ops=[])

    def test_generate__list_of_dicts__no_moves(self):
        """Lists of dicts (not leaf-lists) should be skipped."""
        self.verify(
            current={"TABLE": {"KEY": {"items": [{"a": 1}, {"b": 2}]}}},
            target={"TABLE": {"KEY": {"items": [{"a": 1}]}}},
            ex_ops=[])

    def test_generate__list_only_in_current__no_moves(self):
        """List exists in current but not target — not a REPLACE, skip."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"type": "MIRROR"}}},
            ex_ops=[])

    def test_generate__list_only_in_target__no_moves(self):
        """List exists in target but not current — handled by other generators, skip."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"type": "MIRROR", "ports": ["Ethernet0"]}}},
            ex_ops=[])

    def test_generate__leaf_list_all_items_removed__no_bulk_replace_move(self):
        """Removing all items from a leaf-list should not bulk-replace with an empty list."""
        self.verify(
            current={"ACL_TABLE": {"EVERFLOW": {"ports": ["Ethernet0", "Ethernet4"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {"EVERFLOW": {"ports": [], "type": "MIRROR"}}},
            ex_ops=[])

    def test_generate__multiple_tables_with_leaf_lists__multiple_moves(self):
        """Multiple differing leaf-lists should each get a REPLACE move."""
        self.verify(
            current={"ACL_TABLE": {
                "T1": {"ports": ["Ethernet0", "Ethernet4"], "type": "L3"},
                "T2": {"ports": ["Ethernet8", "Ethernet12"], "type": "MIRROR"}}},
            target={"ACL_TABLE": {
                "T1": {"ports": ["Ethernet0"], "type": "L3"},
                "T2": {"ports": ["Ethernet12"], "type": "MIRROR"}}},
            ex_ops=[{"op": "replace", "path": "/ACL_TABLE/T1/ports", "value": ["Ethernet0"]},
                    {"op": "replace", "path": "/ACL_TABLE/T2/ports", "value": ["Ethernet12"]}])

    def verify(self, current, target, ex_ops):
        diff = ps.Diff(current, target)
        moves = list(self.generator.generate(diff))
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.get_jsonpatch())
        self.assertCountEqual(ex_ops, moves_ops)


class TestBulkLowLevelMoveGeneratorRegression(unittest.TestCase):
    def test_interleaved_generators_keep_original_diff(self):
        from unittest.mock import patch

        class FakePathAddressing:
            def create_path(self, tokens):
                return "/" + "/".join(tokens)

            def configdb_sorted_keys_by_backlinks(self, path, config, **kwargs):
                return list(config.keys())

        class FakeMove:
            def __init__(self, diff, *args, **kwargs):
                self.diff = diff

        generator = ps.BulkLowLevelMoveGenerator(FakePathAddressing())

        diff_a = ps.Diff(
            {"A": {"x": "old", "y": "old"},
             "B": {"x": "old", "y": "old"}},
            {"A": {"x": "new", "y": "new"},
             "B": {"x": "new", "y": "new"}},
        )

        diff_b = ps.Diff(
            {"C": {"x": "old", "y": "old"}},
            {"C": {"x": "new", "y": "new"}},
        )

        with patch.object(ps, "JsonMove", FakeMove):
            first_run = generator.generate_replace(diff_a)
            first_group = next(first_run)
            self.assertIs(first_group.patches[0].diff, diff_a)

            list(generator.generate_replace(diff_b))

            second_group = next(first_run)
            self.assertIs(second_group.patches[0].diff, diff_a)


class TestBulkKeyLevelMoveGenerator(unittest.TestCase):
    def setUp(self):
        self.generator = ps.BulkKeyLevelMoveGenerator(PathAddressing())

    @staticmethod
    def port(lanes, admin_status=None):
        return dict({"lanes": lanes}, **({"admin_status": admin_status} if admin_status else {}))

    def test_generate__ports_created_admin_up_with_bindings__added_admin_down_in_one_group(self):
        current = {"PORT": {"Ethernet0": self.port("0", "up")}}
        target = {"PORT": {"Ethernet0": self.port("0", "up"),
                           "Ethernet4": self.port("4", "up"), "Ethernet8": self.port("8", "up")},
                  "BUFFER_PG": {"Ethernet4|3": {"profile": "p"}, "Ethernet8|3": {"profile": "p"}}}

        groups = list(self.generator.generate(ps.Diff(current, target)))

        self.assertIn([{"op": "add", "path": "/PORT/Ethernet4", "value": self.port("4", "down")},
                       {"op": "add", "path": "/PORT/Ethernet8", "value": self.port("8", "down")}],
                      [sorted(group.get_jsonpatch(), key=lambda op: op["path"]) for group in groups])
        self.assertEqual("up", target["PORT"]["Ethernet4"]["admin_status"])

    def test_generate__port_table_created_admin_up_with_bindings__table_added_with_ports_admin_down(self):
        target = {"PORT": {"Ethernet0": self.port("0", "up"), "Ethernet4": self.port("4", "up")},
                  "BUFFER_PG": {"Ethernet0|3": {"profile": "p"}, "Ethernet4|3": {"profile": "p"}}}

        groups = list(self.generator.generate(ps.Diff({}, target)))

        self.assertIn([{"op": "add", "path": "/PORT",
                        "value": {"Ethernet0": self.port("0", "down"), "Ethernet4": self.port("4", "down")}}],
                      [list(group.get_jsonpatch()) for group in groups])

    def test_generate__only_ports_with_a_pending_binding_are_added_admin_down(self):
        # Ethernet4 gets a binding; Ethernet8 gets none; Ethernet12 is created admin down anyway;
        # Ethernet16 has no admin_status, which defaults to down.
        current = {"PORT": {"Ethernet0": self.port("0", "up")}}
        target = {"PORT": {"Ethernet0": self.port("0", "up"), "Ethernet4": self.port("4", "up"),
                           "Ethernet8": self.port("8", "up"), "Ethernet12": self.port("12", "down"),
                           "Ethernet16": self.port("16")},
                  "BUFFER_PG": {"Ethernet4|3": {"profile": "p"}, "Ethernet12|3": {"profile": "p"},
                                "Ethernet16|3": {"profile": "p"}}}

        groups = list(self.generator.generate(ps.Diff(current, target)))

        added = {op["path"]: op["value"] for group in groups for op in group.get_jsonpatch()
                 if op["path"].startswith("/PORT/")}
        self.assertEqual({"/PORT/Ethernet4": self.port("4", "down"), "/PORT/Ethernet8": self.port("8", "up"),
                          "/PORT/Ethernet12": self.port("12", "down"), "/PORT/Ethernet16": self.port("16")},
                         added)

    def test_generate__binding_of_new_port_already_in_place__port_added_as_in_target(self):
        # Nothing that needs the port down is left to change, so it is created as the target has it.
        current = {"PORT": {"Ethernet0": self.port("0", "up")},
                   "BUFFER_PG": {"Ethernet0|3": {"profile": "p"}}}
        target = {"PORT": {"Ethernet0": self.port("0", "up"), "Ethernet4": self.port("4", "up")},
                  "BUFFER_PG": {"Ethernet0|3": {"profile": "p"}}}

        groups = list(self.generator.generate(ps.Diff(current, target)))

        self.assertEqual([[{"op": "add", "path": "/PORT/Ethernet4", "value": self.port("4", "up")}]],
                         [list(group.get_jsonpatch()) for group in groups])

    def test_generate__no_key_added_to_a_required_table__required_values_not_looked_up(self):
        current = {"PORT": {"Ethernet0": self.port("0", "up")}}
        target = {"PORT": {"Ethernet0": self.port("0", "up")},
                  "BUFFER_PG": {"Ethernet0|3": {"profile": "p"}}}
        self.generator.identifier = Mock()

        list(self.generator.generate(ps.Diff(current, target)))

        self.generator.identifier.get_required_values_of_added_parents.assert_not_called()

    def test_generate__keys_in_new_table__one_add_of_the_table_with_all_keys(self):
        current = {"ExistingTable": {"Key1": {"f": "1"}}}
        target = {"ExistingTable": {"Key1": {"f": "1"}},
                  "NewTable": {"KeyA": {"f": "a"}, "KeyB": {"f": "b"}, "KeyC": {"f": "c"}}}

        groups = list(self.generator.generate(ps.Diff(current, target)))

        self.assertEqual(1, len(groups))
        self.assertEqual([{"op": "add", "path": "/NewTable", "value": target["NewTable"]}],
                         list(groups[0].get_jsonpatch()))
        self.assertEqual(target, groups[0].apply(current))

    def test_generate__new_table_keys_with_different_separators__each_group_creates_the_table(self):
        current = {"ExistingTable": {"Key1": {"f": "1"}}}
        target = {"ExistingTable": {"Key1": {"f": "1"}},
                  "NewTable": {"KeyA": {}, "KeyB": {}, "KeyA|10.0.0.1/31": {}, "KeyB|10.0.0.3/31": {}}}

        groups = list(self.generator.generate(ps.Diff(current, target)))

        self.assertEqual(2, len(groups))
        values = []
        for group in groups:
            ops = list(group.get_jsonpatch())
            self.assertEqual(1, len(ops))
            self.assertEqual("/NewTable", ops[0]["path"])
            values.append(set(ops[0]["value"]))
        self.assertCountEqual([{"KeyA", "KeyB"}, {"KeyA|10.0.0.1/31", "KeyB|10.0.0.3/31"}], values)

    def test_generate__new_table__move_value_is_not_the_target_config(self):
        target = {"NewTable": {"KeyA": {"f": "a"}, "KeyB": {"f": "b"}}}

        group = list(self.generator.generate(ps.Diff({}, target)))[0]
        group.apply({})["NewTable"]["KeyA"]["f"] = "changed"

        self.assertEqual("a", target["NewTable"]["KeyA"]["f"])

    def test_generate__keys_in_existing_table__added_by_path(self):
        current = {"ExistingTable": {"Key1": {"f": "1"}}}
        target = {"ExistingTable": {"Key1": {"f": "1"}, "Key2": {"f": "2"}, "Key3": {"f": "3"}}}

        groups = list(self.generator.generate(ps.Diff(current, target)))

        self.assertEqual(1, len(groups))
        self.assertCountEqual([{"op": "add", "path": "/ExistingTable/Key2", "value": {"f": "2"}},
                               {"op": "add", "path": "/ExistingTable/Key3", "value": {"f": "3"}}],
                              list(groups[0].get_jsonpatch()))


class TestBulkRequiredValueMoveGenerator(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing()
        self.generator = ps.BulkRequiredValueMoveGenerator(path_addressing)

    @staticmethod
    def ports(admin_status):
        return {port: dict({"lanes": lanes}, **({"admin_status": admin_status[port]} if port in admin_status else {}))
                for port, lanes in (("Ethernet0", "0"), ("Ethernet4", "4"), ("Ethernet8", "8"))}

    def generate(self, current, target):
        return [list(group.get_jsonpatch()) for group in self.generator.generate(ps.Diff(current, target))]

    def test_generate__bindings_added_on_admin_up_ports__one_group_takes_them_all_down(self):
        current = {"PORT": self.ports({"Ethernet0": "up", "Ethernet4": "up", "Ethernet8": "up"})}
        target = copy.deepcopy(current)
        target["BUFFER_PG"] = {"Ethernet0|3": {"profile": "p"}, "Ethernet4|3": {"profile": "p"}}

        self.assertEqual([[{"op": "replace", "path": "/PORT/Ethernet0/admin_status", "value": "down"},
                           {"op": "replace", "path": "/PORT/Ethernet4/admin_status", "value": "down"}]],
                         self.generate(current, target))

    def test_generate__ports_down_or_without_admin_status__nothing_generated(self):
        current = {"PORT": self.ports({"Ethernet0": "down"})}
        target = copy.deepcopy(current)
        target["BUFFER_PG"] = {"Ethernet0|3": {"profile": "p"}, "Ethernet4|3": {"profile": "p"}}

        self.assertEqual([], self.generate(current, target))

    def test_generate__bindings_replaced_or_removed__left_to_the_extender(self):
        current = {"PORT": self.ports({"Ethernet0": "up", "Ethernet4": "up"}),
                   "QUEUE": {"Ethernet0|0": {"scheduler": "s0"}, "Ethernet4|0": {"scheduler": "s0"}}}
        target = copy.deepcopy(current)
        target["QUEUE"]["Ethernet0|0"]["scheduler"] = "s1"
        del target["QUEUE"]["Ethernet4|0"]

        self.assertEqual([], self.generate(current, target))

    def test_generate__port_created_by_the_patch__nothing_generated(self):
        current = {}
        target = {"PORT": self.ports({"Ethernet0": "up"}), "BUFFER_PG": {"Ethernet0|3": {"profile": "p"}}}

        self.assertEqual([], self.generate(current, target))

    def test_generate__no_binding_change__nothing_generated(self):
        current = {"PORT": self.ports({"Ethernet0": "up"}), "BUFFER_PG": {"Ethernet0|3": {"profile": "p"}}}
        target = copy.deepcopy(current)
        target["PORT"]["Ethernet0"]["mtu"] = "9100"

        self.assertEqual([], self.generate(current, target))


class TestLowLevelMoveGenerator(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing()
        self.generator = ps.LowLevelMoveGenerator(path_addressing)

    def test_generate_interleaved_calls_keep_original_diff(self):
        from unittest.mock import patch

        diff_a = ps.Diff({}, {"A": {"first": "one", "second": "two"}})
        diff_b = ps.Diff({}, {"B": {"other": "three"}})

        class FakeMove:
            def __init__(self, diff, *args, **kwargs):
                self.diff = diff

        with patch.object(ps, "JsonMove", FakeMove):
            first_run = self.generator.generate(diff_a)
            first_move = next(first_run)

            self.assertIs(first_move.patches[0].diff, diff_a)

            list(self.generator.generate(diff_b))

            second_move = next(first_run)
            self.assertIs(second_move.patches[0].diff, diff_a)

    def test_interleaved_real_add_keeps_original_diff(self):
        diff_a = ps.Diff(
            {},
            {
                "A": {"first": "one"},
                "B": {"second": "two"},
            },
        )
        diff_b = ps.Diff(
            {"B": {"existing": "old"}},
            {"B": {"existing": "old", "other": "new"}},
        )

        first_run = self.generator.generate(diff_a)
        first_move = next(first_run)
        self.assertEqual(first_move.patches[0].path, "/A")

        # Simulate a recursive DFS call using the same generator.
        list(self.generator.generate(diff_b))

        second_move = next(first_run)
        second_patch = second_move.patches[0]

        self.assertEqual(second_patch.path, "/B")
        self.assertEqual(second_patch.value, {"second": "two"})
        self.assertEqual(
            second_patch.patch.apply({}),
            {"B": {"second": "two"}},
        )

    def test_generate__no_diff__no_moves(self):
        self.verify()

    def test_generate__replace_key__replace_move(self):
        self.verify(tc_ops=[{"op": "replace", 'path': '/PORT/Ethernet0/description', 'value':'any-desc'}])

    def test_generate__leaf_key_missing__add_move(self):
        self.verify(
            cc_ops=[{"op": "remove", 'path': '/ACL_TABLE/EVERFLOW/policy_desc'}],
            ex_ops=[{"op": "add", 'path': '/ACL_TABLE/EVERFLOW/policy_desc', 'value':'EVERFLOW'}]
            )

    def test_generate__leaf_key_additional__remove_move(self):
        self.verify(
            tc_ops=[{"op": "remove", 'path': '/ACL_TABLE/EVERFLOW/policy_desc'}]
            )

    def test_generate__table_missing__add_leafs_moves(self):
        self.verify(
            cc_ops=[{"op": "remove", 'path': '/VLAN'}],
            ex_ops=[{'op': 'add', 'path': '/VLAN', 'value': {'Vlan1000': {'vlanid': '1000'}}},
                    {'op': 'add', 'path': '/VLAN', 'value': {'Vlan1000': {'dhcp_servers': ['192.0.0.1']}}},
                    {'op': 'add', 'path': '/VLAN', 'value': {'Vlan1000': {'dhcp_servers': ['192.0.0.2']}}},
                    {'op': 'add', 'path': '/VLAN', 'value': {'Vlan1000': {'dhcp_servers': ['192.0.0.3']}}},
                    {'op': 'add', 'path': '/VLAN', 'value': {'Vlan1000': {'dhcp_servers': ['192.0.0.4']}}}]
            )

    def test_generate__table_additional__remove_leafs_moves(self):
        self.verify(
            tc_ops=[{"op": "remove", 'path': '/VLAN'}],
            ex_ops=[{'op': 'remove', 'path': '/VLAN/Vlan1000/vlanid'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/0'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/1'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/2'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/3'}]
            )

    def test_generate__leaf_table_missing__add_table(self):
        self.verify(
            tc_ops=[{"op": "add", 'path': '/NEW_TABLE', 'value':{}}]
            )

    def test_generate__leaf_table_additional__remove_table(self):
        self.verify(
            cc_ops=[{"op": "add", 'path': '/NEW_TABLE', 'value':{}}],
            ex_ops=[{"op": "remove", 'path': '/NEW_TABLE'}]
            )

    def test_generate__replace_list_item__remove_add_replace_moves(self):
        self.verify(
            tc_ops=[{"op": "replace", 'path': '/ACL_TABLE/EVERFLOW/ports/0', 'value':'Ethernet0'}],
            ex_ops=[
                {"op": "remove", 'path': '/ACL_TABLE/EVERFLOW/ports/0'},
                {"op": "add", 'path': '/ACL_TABLE/EVERFLOW/ports/0', 'value':'Ethernet0'},
                {"op": "replace", 'path': '/ACL_TABLE/EVERFLOW/ports/0', 'value':'Ethernet0'},
            ])

    def test_generate__remove_list_item__remove_move(self):
        self.verify(
            tc_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/0'}])

    def test_generate__remove_multiple_list_items__multiple_remove_moves(self):
        self.verify(
            tc_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/0'},
                    {"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/0'}],
            ex_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/0'},
                    {"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/1'}]
            )

    def test_generate__remove_all_list_items__multiple_remove_moves(self):
        self.verify(
            tc_ops=[{"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers', 'value':[]}],
            ex_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/0'},
                    {"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/2'},
                    {"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/3'},
                    {"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/1'}]
            )

    def test_generate__add_list_items__add_move(self):
        self.verify(
            tc_ops=[{"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.168.1.5'}]
            )

    def test_generate__add_multiple_list_items__multiple_add_moves(self):
        self.verify(
            tc_ops=[{"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.168.1.5'},
                    {"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/3', 'value':'192.168.1.6'}]
            )

    def test_generate__add_all_list_items__multiple_add_moves(self):
        self.verify(
            cc_ops=[{"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers', 'value':[]}],
            ex_ops=[{"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.0.0.1'},
                    {"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.0.0.2'},
                    {"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.0.0.3'},
                    {"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.0.0.4'}]
            )

    def test_generate__replace_multiple_list_items__multiple_remove_add_replace_moves(self):
        self.verify(
            tc_ops=[{"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.168.1.5'},
                    {"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers/3', 'value':'192.168.1.6'}],
            ex_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/0'},
                    {"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers/3'},
                    {"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.168.1.5'},
                    {"op": "add", 'path': '/VLAN/Vlan1000/dhcp_servers/3', 'value':'192.168.1.6'},
                    {"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.168.1.5'},
                    {"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers/3', 'value':'192.168.1.6'},
                    {"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers/3', 'value':'192.168.1.5'},
                    {"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers/0', 'value':'192.168.1.6'}]
            )

    def test_generate__different_order_list_items__whole_list_replace_move(self):
        self.verify(
            tc_ops=[{"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers', 'value':[
                "192.0.0.4",
                "192.0.0.3",
                "192.0.0.2",
                "192.0.0.1"
            ]}])

    def test_generate__whole_list_missing__add_items_moves(self):
        self.verify(
            cc_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers'}],
            ex_ops=[{'op': 'add', 'path': '/VLAN/Vlan1000/dhcp_servers', 'value': ['192.0.0.1']},
                    {'op': 'add', 'path': '/VLAN/Vlan1000/dhcp_servers', 'value': ['192.0.0.2']},
                    {'op': 'add', 'path': '/VLAN/Vlan1000/dhcp_servers', 'value': ['192.0.0.3']},
                    {'op': 'add', 'path': '/VLAN/Vlan1000/dhcp_servers', 'value': ['192.0.0.4']}])

    def test_generate__whole_list_additional__remove_items_moves(self):
        self.verify(
            tc_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers'}],
            ex_ops=[{'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/0'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/1'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/2'},
                    {'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers/3'}])

    def test_generate__empty_list_missing__add_whole_list(self):
        self.verify(
            tc_ops=[{"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers', 'value':[]}],
            cc_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers'}],
            ex_ops=[{'op': 'add', 'path': '/VLAN/Vlan1000/dhcp_servers', 'value':[]}])

    def test_generate__empty_list_additional__remove_whole_list(self):
        self.verify(
            tc_ops=[{"op": "remove", 'path': '/VLAN/Vlan1000/dhcp_servers'}],
            cc_ops=[{"op": "replace", 'path': '/VLAN/Vlan1000/dhcp_servers', 'value':[]}],
            ex_ops=[{'op': 'remove', 'path': '/VLAN/Vlan1000/dhcp_servers'}])

    def test_generate__dpb_1_to_4_example(self):
        # Arrange
        diff = ps.Diff(Files.DPB_1_SPLIT_FULL_CONFIG, Files.DPB_4_SPLITS_FULL_CONFIG)

        # Act
        moves = list(self.generator.generate(diff))

        # Assert
        self.verify_moves([{'op': 'replace', 'path': '/PORT/Ethernet0/alias', 'value': 'Eth1/1'},
                           {'op': 'replace', 'path': '/PORT/Ethernet0/lanes', 'value': '65'},
                           {'op': 'replace', 'path': '/PORT/Ethernet0/description', 'value': ''},
                           {'op': 'replace', 'path': '/PORT/Ethernet0/speed', 'value': '10000'},
                           {'op': 'add', 'path': '/PORT/Ethernet1', 'value': {'alias': 'Eth1/2'}},
                           {'op': 'add', 'path': '/PORT/Ethernet1', 'value': {'lanes': '66'}},
                           {'op': 'add', 'path': '/PORT/Ethernet1', 'value': {'description': ''}},
                           {'op': 'add', 'path': '/PORT/Ethernet1', 'value': {'speed': '10000'}},
                           {'op': 'add', 'path': '/PORT/Ethernet2', 'value': {'alias': 'Eth1/3'}},
                           {'op': 'add', 'path': '/PORT/Ethernet2', 'value': {'lanes': '67'}},
                           {'op': 'add', 'path': '/PORT/Ethernet2', 'value': {'description': ''}},
                           {'op': 'add', 'path': '/PORT/Ethernet2', 'value': {'speed': '10000'}},
                           {'op': 'add', 'path': '/PORT/Ethernet3', 'value': {'alias': 'Eth1/4'}},
                           {'op': 'add', 'path': '/PORT/Ethernet3', 'value': {'lanes': '68'}},
                           {'op': 'add', 'path': '/PORT/Ethernet3', 'value': {'description': ''}},
                           {'op': 'add', 'path': '/PORT/Ethernet3', 'value': {'speed': '10000'}},
                           {'op': 'add', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/1', 'value': 'Ethernet1'},
                           {'op': 'add', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/1', 'value': 'Ethernet2'},
                           {'op': 'add', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/1', 'value': 'Ethernet3'},
                           {'op': 'add', 'path': '/VLAN_MEMBER/Vlan100|Ethernet1', 'value': {'tagging_mode': 'untagged'}},
                           {'op': 'add', 'path': '/VLAN_MEMBER/Vlan100|Ethernet2', 'value': {'tagging_mode': 'untagged'}},
                           {'op': 'add', 'path': '/VLAN_MEMBER/Vlan100|Ethernet3', 'value': {'tagging_mode': 'untagged'}}],
                          moves)

    def test_generate__dpb_4_to_1_example(self):
        # Arrange
        diff = ps.Diff(Files.DPB_4_SPLITs_FULL_CONFIG, Files.DPB_1_SPLIT_FULL_CONFIG)

        # Act
        moves = list(self.generator.generate(diff))

        # Assert
        self.verify_moves([{'op': 'replace', 'path': '/PORT/Ethernet0/alias', 'value': 'Eth1'},
                           {'op': 'replace', 'path': '/PORT/Ethernet0/lanes', 'value': '65, 66, 67, 68'},
                           {'op': 'replace', 'path': '/PORT/Ethernet0/description', 'value': 'Ethernet0 100G link'},
                           {'op': 'replace', 'path': '/PORT/Ethernet0/speed', 'value': '100000'},
                           {'op': 'remove', 'path': '/PORT/Ethernet1/alias'},
                           {'op': 'remove', 'path': '/PORT/Ethernet1/lanes'},
                           {'op': 'remove', 'path': '/PORT/Ethernet1/description'},
                           {'op': 'remove', 'path': '/PORT/Ethernet1/speed'},
                           {'op': 'remove', 'path': '/PORT/Ethernet2/alias'},
                           {'op': 'remove', 'path': '/PORT/Ethernet2/lanes'},
                           {'op': 'remove', 'path': '/PORT/Ethernet2/description'},
                           {'op': 'remove', 'path': '/PORT/Ethernet2/speed'},
                           {'op': 'remove', 'path': '/PORT/Ethernet3/alias'},
                           {'op': 'remove', 'path': '/PORT/Ethernet3/lanes'},
                           {'op': 'remove', 'path': '/PORT/Ethernet3/description'},
                           {'op': 'remove', 'path': '/PORT/Ethernet3/speed'},
                           {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/1'},
                           {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/2'},
                           {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/3'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER/Vlan100|Ethernet1/tagging_mode'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER/Vlan100|Ethernet2/tagging_mode'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER/Vlan100|Ethernet3/tagging_mode'}],
                          moves)

    def verify(self, tc_ops=None, cc_ops=None, ex_ops=None):
        """
        Generate a diff where target config is modified using the given tc_ops.
        The expected low level moves should ex_ops if it is not None, otherwise tc_ops
        """
        # Arrange
        diff = self.get_diff(target_config_ops=tc_ops, current_config_ops=cc_ops)
        expected = ex_ops if ex_ops is not None else \
                   tc_ops if tc_ops is not None else \
                   []

        # Act
        actual = self.generator.generate(diff)

        # Assert
        self.verify_moves(expected, actual)

    def verify_moves(self, ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.get_jsonpatch())
        self.assertCountEqual(ops, moves_ops)

    def get_diff(self, target_config_ops = None, current_config_ops = None):
        current_config = Files.CROPPED_CONFIG_DB_AS_JSON
        if current_config_ops:
            cc_patch = jsonpatch.JsonPatch(current_config_ops)
            current_config = cc_patch.apply(current_config)

        target_config = Files.CROPPED_CONFIG_DB_AS_JSON
        if target_config_ops:
            tc_patch = jsonpatch.JsonPatch(target_config_ops)
            target_config = tc_patch.apply(target_config)

        return ps.Diff(current_config, target_config)

class RemoveCreateOnlyDependencyMoveGenerator(unittest.TestCase):
    def setUp(self):
        config_wrapper = ConfigWrapper()
        path_addressing = PathAddressing(config_wrapper)
        self.generator = ps.RemoveCreateOnlyDependencyMoveGenerator(path_addressing)

    def test_generate__no_port_table__no_moves(self):
        current_config = {}
        target_config = {"PORT": {"Ethernet0": {}}}

        # No PORT table in current_config
        diff = ps.Diff(current_config, target_config)
        moves = list(self.generator.generate(diff))
        self.verify_moves([], moves)

        # No PORT table in target_config
        diff = ps.Diff(target_config, current_config)
        moves = list(self.generator.generate(diff))
        self.verify_moves([], moves)

    def test_generate__empty_port_content__no_moves(self):
        current_config = {"PORT": {}}
        target_config = {"PORT": {"Ethernet0": {}}}

        # Empty PORT content in current_config
        diff = ps.Diff(current_config, target_config)
        moves = list(self.generator.generate(diff))
        self.verify_moves([], moves)

        # Empty PORT content in target_config
        diff = ps.Diff(target_config, current_config)
        moves = list(self.generator.generate(diff))
        self.verify_moves([], moves)

    def test_generate__same_lanes__no_moves(self):
        current_config = Files.CROPPED_CONFIG_DB_AS_JSON
        patch = jsonpatch.JsonPatch([
            {'op': 'remove', 'path': '/VLAN_MEMBER'}
        ])
        target_config = patch.apply(Files.CROPPED_CONFIG_DB_AS_JSON)

        # Remove VLAN_MEMBER in target_config, lanes are same
        diff = ps.Diff(current_config, target_config)
        moves = list(self.generator.generate(diff))
        self.verify_moves([], moves)

        # Add VLAN_MEMBER in current_config, lanes are same
        diff = ps.Diff(target_config, current_config)
        moves = list(self.generator.generate(diff))
        self.verify_moves([], moves)

    def test_generate__dpb_4_to_1_example(self):
        # Arrange
        diff = ps.Diff(Files.DPB_4_SPLITs_FULL_CONFIG, Files.DPB_1_SPLIT_FULL_CONFIG)

        # Act
        moves = list(self.generator.generate(diff))

        # Assert

        # This is a proper output even though it looks wrong.
        # Due to logic in the generator to ensure it removes the exact referenced
        # leaves for dependents, then the CreateOnly path, followed by the parents
        # of the dependent paths.  Since this is a generator called by DFS it will
        # be called recursively so the parent may not ever be removed in practice.
        # Also since it is recursive and starts over, in practice if it did need
        # to delete the parent path, it would emit another delete of the
        # create-only attribute parent.
        self.verify_moves([{'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/0'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER/Vlan100|Ethernet0'},
                           {'op': 'remove', 'path': '/PORT/Ethernet0'},
                           {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER'}],
                          moves)

    def test_generate__dpb_1_to_4_example(self):
        # Arrange
        diff = ps.Diff(Files.DPB_1_SPLIT_FULL_CONFIG, Files.DPB_4_SPLITS_FULL_CONFIG)

        # Act
        moves = list(self.generator.generate(diff))

        # Assert

        # This is a proper output even though it looks wrong on a couple of fronts.
        # Due to logic in the generator to ensure it doesn't create empty tables, it
        # will remove the parent if it removed the last entry in the table.  In this
        # case in each of the tables we are removing the only entry.  Then the repetition
        # is due to logic to remove the parent of a dependent if the prior generator
        # failed to validate, which ends up resolving to the same path as the original
        # due to the no-empty-table logic.  Since no validators are run we see the same
        # output twice.
        self.verify_moves([{'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER'},
                           {'op': 'remove', 'path': '/PORT'},
                           {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports'},
                           {'op': 'remove', 'path': '/VLAN_MEMBER'}],
                          moves)

    def test_generate__create_only_field_added__removes_dependents_and_parent(self):
        current_config = self.__mirror_config()
        target_config = jsonpatch.JsonPatch([
            {'op': 'add', 'path': '/MIRROR_SESSION/EVERFLOW_TUNNEL/gre_type', 'value': '0x8949'}
        ]).apply(current_config)

        moves = list(self.generator.generate(ps.Diff(current_config, target_config)))

        # Same teardown a value change of an existing field gets. The last move is the fallback
        # that removes the parent of the dependent, the DFS only reaches it when the others fail.
        self.verify_moves([{'op': 'remove', 'path': '/ACL_RULE/EVERFLOW|RULE_1/MIRROR_INGRESS_ACTION'},
                           {'op': 'remove', 'path': '/MIRROR_SESSION'},
                           {'op': 'remove', 'path': '/ACL_RULE/EVERFLOW|RULE_1'}],
                          moves)

    def test_generate__create_only_field_added__only_changed_object_is_removed(self):
        current_config = self.__mirror_config()
        current_config['MIRROR_SESSION']['OTHER'] = dict(current_config['MIRROR_SESSION']['EVERFLOW_TUNNEL'])
        current_config['ACL_RULE']['EVERFLOW|RULE_2'] = {'PRIORITY': '999', 'IP_TYPE': 'IP',
                                                         'MIRROR_INGRESS_ACTION': 'OTHER'}
        target_config = jsonpatch.JsonPatch([
            {'op': 'add', 'path': '/MIRROR_SESSION/EVERFLOW_TUNNEL/gre_type', 'value': '0x8949'}
        ]).apply(current_config)

        moves = list(self.generator.generate(ps.Diff(current_config, target_config)))

        self.verify_moves([{'op': 'remove', 'path': '/ACL_RULE/EVERFLOW|RULE_1/MIRROR_INGRESS_ACTION'},
                           {'op': 'remove', 'path': '/MIRROR_SESSION/EVERFLOW_TUNNEL'},
                           {'op': 'remove', 'path': '/ACL_RULE/EVERFLOW|RULE_1'}],
                          moves)

    def test_generate__create_only_field_added_with_its_parent__no_moves(self):
        current_config = self.__mirror_config()
        target_config = jsonpatch.JsonPatch([
            {'op': 'add', 'path': '/MIRROR_SESSION/NEW_SESSION',
             'value': {'dscp': '8', 'dst_ip': '200.1.1.201', 'src_ip': '100.1.1.1', 'ttl': '255', 'type': 'ERSPAN'}}
        ]).apply(current_config)

        # The new session is created along with its fields, nothing has to be torn down
        moves = list(self.generator.generate(ps.Diff(current_config, target_config)))
        self.verify_moves([], moves)

    def test_generate__create_only_field_deleted__no_moves(self):
        current_config = self.__mirror_config()
        target_config = jsonpatch.JsonPatch([
            {'op': 'remove', 'path': '/MIRROR_SESSION/EVERFLOW_TUNNEL/dscp'}
        ]).apply(current_config)

        # Deleting a create-only field is left to the rest of the sorter
        moves = list(self.generator.generate(ps.Diff(current_config, target_config)))
        self.verify_moves([], moves)

    def __mirror_config(self):
        test_case = Files.PATCH_SORTER_TEST_SUCCESS['CREATE_ONLY_PATH_TEST_MIRROR_SESSION__SUCCESS']
        return copy.deepcopy(test_case['current_config'])

    def verify_moves(self, ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.get_jsonpatch())
        self.assertCountEqual(ops, moves_ops)

class TestRequiredValueMoveExtender(unittest.TestCase):
    def setUp(self):
        path_addressing = PathAddressing()
        self.extender = ps.RequiredValueMoveExtender(path_addressing, OperationWrapper())
        self.extender.identifier.settings[0]["requiring_filter"] = ps.JsonPointerFilter([
                ["BUFFER_PG", "@|*"],
                ["PORT", "@", "mtu"]
            ],
            path_addressing)

    def test_extend__remove_whole_config__no_extended_moves(self):
        # Arrange
        move = ps.JsonMove.from_operation({"op":"remove", "path":""})
        diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_OTHER_CONFIG_DB)
        expected = []

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__port_up_and_no_critical_move__no_extended_moves(self):
        # Arrange
        move = ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet4/description", "value":"desc4"})
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = move.apply(current_config)
        diff = ps.Diff(current_config, target_config)
        expected = []

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__port_up_and_critical_move__turn_admin_status_down(self):
        # Arrange
        move = ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet4/mtu", "value":"9000"})
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = move.apply(current_config)
        diff = ps.Diff(current_config, target_config)
        expected = [{"op":"replace", "path":"/PORT/Ethernet4/admin_status", "value":"down"}]

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__port_turn_up_and_no_critical_move__no_extended_moves(self):
        # Arrange
        move = ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value":"up"})
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = move.apply(current_config)
        diff = ps.Diff(current_config, target_config)
        expected = []

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__port_turn_up_and_critical_move__flip_to_turn_down(self):
        # Arrange
        move = ps.JsonMove.from_operation({
            "op":"replace",
            "path":"/PORT/Ethernet12",
            "value":{
                "admin_status": "up", # <== Turn admin_status up
                "alias": "fortyGigE0/12",
                "description": "Servers2:eth0",
                "index": "3",
                "lanes": "37,38,39,40",
                "mtu": "9000", # <== Critical move
                "pfc_asym": "off",
                "speed": "40000"
            },
        })
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = move.apply(current_config)
        diff = ps.Diff(current_config, target_config)
        expected = [{
            "op":"replace",
            "path":"/PORT/Ethernet12",
            "value":{
                "admin_status": "down", # <== Leave admin_status as down
                "alias": "fortyGigE0/12",
                "description": "Servers2:eth0",
                "index": "3",
                "lanes": "37,38,39,40",
                "mtu": "9000", # <== Critical move
                "pfc_asym": "off",
                "speed": "40000"
            },
        }]

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__multi_port_turn_up_and_critical_move__multi_flip_to_turn_down(self):
        # Arrange
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL, [
            {"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value":"up"},
            {"op":"add", "path":"/PORT/Ethernet16/admin_status", "value":"up"},
            {"op":"add", "path":"/PORT/Ethernet12/mtu", "value":"9000"},
            # Will not be part of the move, only in the final target config
            {"op":"add", "path":"/PORT/Ethernet16/mtu", "value":"9000"}, 
        ])
        move = ps.JsonMove.from_operation({
            "op":"replace",
            "path":"/PORT",
            # Following value is for the PORT part of the config
            "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL["PORT"], [
                {"op":"replace", "path":"/Ethernet12/admin_status", "value":"up"},
                {"op":"add", "path":"/Ethernet16/admin_status", "value":"up"},
                {"op":"add", "path":"/Ethernet12/mtu", "value":"9000"},
            ])
        })
        diff = ps.Diff(current_config, target_config)
        expected = [{
            "op":"replace",
            "path":"/PORT",
            # Following value is for the PORT part of the config
            "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL["PORT"], [
                {"op":"replace", "path":"/Ethernet12/admin_status", "value":"down"},
                {"op":"add", "path":"/Ethernet16/admin_status", "value":"down"},
                {"op":"add", "path":"/Ethernet12/mtu", "value":"9000"},
            ])
        }]

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__multiple_changes__multiple_extend_moves(self):
        # Arrange
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL, [
            {"op":"replace", "path":"/BUFFER_PG/Ethernet4|0/profile", "value": "egress_lossy_profile"},
            {"op": "add", "path": "/PORT/Ethernet8/mtu", "value": "9000"},
            {
                "op": "add",
                "path": "/PORT/Ethernet20", # <== adding a non-existing port
                "value": {
                    "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                    "alias": "fortyGigE0/20",
                    "description": "Servers4:eth0",
                    "index": "5",
                    "mtu": "9100",  # <== critical config under port
                    "lanes": "45,46,47,48",
                    "pfc_asym": "off",
                    "speed": "40000"
                }
            },
            {"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value":"up"},
            {"op":"add", "path":"/PORT/Ethernet16/admin_status", "value":"up"},
            {"op":"add", "path":"/PORT/Ethernet12/mtu", "value":"9000"},
            # Will not be part of the move, only in the final target config
            {"op":"add", "path":"/PORT/Ethernet16/mtu", "value":"9000"}, 
        ])
        move = ps.JsonMove.from_operation({
            "op":"replace",
            "path":"",
            "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL, [
                {"op":"replace", "path":"/BUFFER_PG/Ethernet4|0/profile", "value": "egress_lossy_profile"},
                {"op": "add", "path": "/PORT/Ethernet8/mtu", "value": "9000"},
                {
                    "op": "add",
                    "path": "/PORT/Ethernet20", # <== adding a non-existing port
                    "value": {
                        "admin_status": "up", # <== status-changing from not-existing i.e "down" to "up"
                        "alias": "fortyGigE0/20",
                        "description": "Servers4:eth0",
                        "index": "5",
                        "mtu": "9100",  # <== critical config under port
                        "lanes": "45,46,47,48",
                        "pfc_asym": "off",
                        "speed": "40000"
                    }
                },
                {"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value":"up"},
                {"op":"add", "path":"/PORT/Ethernet16/admin_status", "value":"up"},
                {"op":"add", "path":"/PORT/Ethernet12/mtu", "value":"9000"},
            ])
        })
        diff = ps.Diff(current_config, target_config)
        expected = [
            {"op":"replace", "path":"/PORT/Ethernet4/admin_status", "value":"down"},
            {"op":"replace", "path":"/PORT/Ethernet8/admin_status", "value":"down"},
            {
                "op":"replace",
                "path":"",
                "value": self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL, [
                    {"op":"replace", "path":"/BUFFER_PG/Ethernet4|0/profile", "value": "egress_lossy_profile"},
                    {"op": "add", "path": "/PORT/Ethernet8/mtu", "value": "9000"},
                    {
                        "op": "add",
                        "path": "/PORT/Ethernet20", # <== adding a non-existing port
                        "value": {
                            "admin_status": "down", # <== flipping to down admin_status
                            "alias": "fortyGigE0/20",
                            "description": "Servers4:eth0",
                            "index": "5",
                            "mtu": "9100",  # <== critical config under port
                            "lanes": "45,46,47,48",
                            "pfc_asym": "off",
                            "speed": "40000"
                        }
                    },
                    {"op":"replace", "path":"/PORT/Ethernet12/admin_status", "value":"down"},
                    {"op":"add", "path":"/PORT/Ethernet16/admin_status", "value":"down"},
                    {"op":"add", "path":"/PORT/Ethernet12/mtu", "value":"9000"},
                ])
            }
        ]

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def test_extend__port_deletion__no_extension(self):
        # Arrange
        move = ps.JsonMove.from_operation({
            "op":"remove",
            "path":"/PORT/Ethernet28"
        })
        current_config = Files.CONFIG_DB_WITH_PORT_CRITICAL
        target_config = self._apply_operations(Files.CONFIG_DB_WITH_PORT_CRITICAL, [
            { "op": "remove", "path": "/PORT/Ethernet28" },
            { "op": "remove", "path": "/BUFFER_PG/Ethernet28|0" }
        ])
        diff = ps.Diff(current_config, target_config)
        expected = []

        # Act
        actual = self.extender.extend(move, diff)

        # Assert
        self._verify_moves(expected, actual)

    def _verify_moves(self, ex_ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.patch)
        self.assertCountEqual(ex_ops, moves_ops)

    def _apply_operations(self, config, operations):
        return jsonpatch.JsonPatch(operations).apply(config)

    def test_flip(self):
        test_cases = {
            "ADD_ADMIN_STATUS": {
                "move": ps.JsonMove.from_operation({"op":"add", "path":"/PORT/Ethernet200/admin_status", "value": "up"}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"add", "path":"/PORT/Ethernet200/admin_status", "value": "down"})
            },
            "ADD_ETHERNET": {
                "move": ps.JsonMove.from_operation({"op":"add", "path":"/PORT/Ethernet200", "value": {
                    "admin_status": "up",
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"add", "path":"/PORT/Ethernet200", "value": {
                    "admin_status": "down",
                }})
            },
            "ADD_ETHERNET_NO_ADMIN_STATUS": {
                "move": ps.JsonMove.from_operation({"op":"add", "path":"/PORT/Ethernet200", "value": {
                    "admin_status": "up",
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"add", "path":"/PORT/Ethernet200", "value": {
                    "admin_status": "down",
                }})
            },
            "ADD_PORT": {
                "move": ps.JsonMove.from_operation({"op":"add", "path":"/PORT", "value": {
                    "Ethernet200":{
                        "admin_status": "up",
                    }
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"add", "path":"/PORT", "value": {
                    "Ethernet200":{
                        "admin_status": "down",
                    }
                }})
            },
            "ADD_WHOLE_CONFIG": {
                "move": ps.JsonMove.from_operation({"op":"add", "path":"", "value": {
                    "PORT": {
                        "Ethernet200": {
                            "admin_status": "up",
                        }
                    }
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"add", "path":"", "value": {
                    "PORT": {
                        "Ethernet200":{
                            "admin_status": "down",
                        }
                    }
                }}),
            },
            "ADD_WHOLE_CONFIG_NO_ADMIN_STATUS": {
                "move": ps.JsonMove.from_operation({"op":"add", "path":"", "value": {
                    "PORT": {
                        "Ethernet200": {
                        }
                    }
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"add", "path":"", "value": {
                    "PORT": {
                        "Ethernet200":{
                            "admin_status": "down",
                        }
                    }
                }}),
            },
            "REPLACE_ADMIN_STATUS": {
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet200/admin_status", "value": "up"}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet200/admin_status", "value": "down"})
            },
            "REPLACE_ETHERNET": {
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet200", "value": {
                    "admin_status": "up",
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT/Ethernet200", "value": {
                    "admin_status": "down",
                }})
            },
            "REPLACE_PORT": {
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT", "value": {
                    "Ethernet200":{
                        "admin_status": "up",
                    }
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"replace", "path":"/PORT", "value": {
                    "Ethernet200":{
                        "admin_status": "down",
                    }
                }})
            },
            "REPLACE_WHOLE_CONFIG": {
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"", "value": {
                    "PORT": {
                        "Ethernet200": {
                            "admin_status": "up",
                        }
                    }
                }}),
                "port_names": ["Ethernet200"],
                "expected": ps.JsonMove.from_operation({"op":"replace", "path":"", "value": {
                    "PORT": {
                        "Ethernet200":{
                            "admin_status": "down",
                        }
                    }
                }}),
            },
            "MULTIPLE_PORTS" :{
                "move": ps.JsonMove.from_operation({"op":"replace", "path":"", "value": {
                    "PORT": {
                        "Ethernet200": {
                            "admin_status": "up",
                        },
                        "Ethernet300": {
                            "admin_status": "down",
                        },
                        "Ethernet400": {
                            "admin_status": "up",
                        },
                        "Ethernet500": {
                        },
                    }
                }}),
                "port_names": ["Ethernet200", "Ethernet300", "Ethernet400", "Ethernet500"],
                "expected": ps.JsonMove.from_operation({"op":"replace", "path":"", "value": {
                    "PORT": {
                        "Ethernet200": {
                            "admin_status": "down",
                        },
                        "Ethernet300": {
                            "admin_status": "down",
                        },
                        "Ethernet400": {
                            "admin_status": "down",
                        },
                        "Ethernet500": {
                            "admin_status": "down",
                        },
                    }
                }}),
            },
        }

        for test_case_name, test_case in test_cases.items():
            with self.subTest(name=test_case_name):
                move = test_case["move"]
                port_names = test_case["port_names"]
                expected = test_case["expected"]

                path_value_tuples = [(f"/PORT/{port_name}/admin_status", "down") for port_name in port_names]

                actual = self.extender._flip(move, path_value_tuples)
                self.assertEqual(expected, actual)

class TestUpperLevelMoveExtender(unittest.TestCase):
    def setUp(self):
        self.extender = ps.UpperLevelMoveExtender()
        self.any_diff = ps.Diff(Files.ANY_CONFIG_DB, Files.ANY_CONFIG_DB)

    def test_extend__root_level_move__no_extended_moves(self):
        self.verify(OperationType.REMOVE, [])
        self.verify(OperationType.ADD, [], [])
        self.verify(OperationType.REPLACE, [], [])

    def test_extend__remove_key_upper_level_does_not_exist__remove_upper_level(self):
        self.verify(OperationType.REMOVE,
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    tc_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW'}],
                    ex_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW'}])

    def test_extend__remove_key_upper_level_does_exist__replace_upper_level(self):
        self.verify(OperationType.REMOVE,
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    tc_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW/policy_desc'}],
                    ex_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW', 'value':{
                        "ports": [
                            "Ethernet8"
                        ],
                        "stage": "ingress",
                        "type": "MIRROR"
                    }}])

    def test_extend__remove_list_item_upper_level_does_not_exist__remove_upper_level(self):
        self.verify(OperationType.REMOVE,
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    tc_ops=[{'op':'remove', 'path':'/VLAN/Vlan1000/dhcp_servers'}],
                    ex_ops=[{'op':'remove', 'path':'/VLAN/Vlan1000/dhcp_servers'}])

    def test_extend__remove_list_item_upper_level_does_exist__replace_upper_level(self):
        self.verify(OperationType.REMOVE,
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    tc_ops=[{'op':'remove', 'path':'/VLAN/Vlan1000/dhcp_servers/1'}],
                    ex_ops=[{'op':'replace', 'path':'/VLAN/Vlan1000/dhcp_servers', 'value':[
                        "192.0.0.1",
                        "192.0.0.3",
                        "192.0.0.4"
                    ]}])

    def test_extend__add_key_upper_level_missing__add_upper_level(self):
        self.verify(OperationType.ADD,
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    cc_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW'}],
                    ex_ops=[{'op':'add', 'path':'/ACL_TABLE/EVERFLOW', 'value':{
                        "policy_desc": "EVERFLOW",
                        "ports": [
                            "Ethernet8"
                        ],
                        "stage": "ingress",
                        "type": "MIRROR"
                    }}])

    def test_extend__add_key_upper_level_exist__replace_upper_level(self):
        self.verify(OperationType.ADD,
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    cc_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW/policy_desc'}],
                    ex_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW', 'value':{
                        "policy_desc": "EVERFLOW",
                        "ports": [
                            "Ethernet8"
                        ],
                        "stage": "ingress",
                        "type": "MIRROR"
                    }}])

    def test_extend__add_list_item_upper_level_missing__add_upper_level(self):
        self.verify(OperationType.ADD,
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    cc_ops=[{'op':'remove', 'path':'/VLAN/Vlan1000/dhcp_servers'}],
                    ex_ops=[{'op':'add', 'path':'/VLAN/Vlan1000/dhcp_servers', 'value':[
                        "192.0.0.1",
                        "192.0.0.2",
                        "192.0.0.3",
                        "192.0.0.4"
                    ]}])

    def test_extend__add_list_item_upper_level_exist__replace_upper_level(self):
        self.verify(OperationType.ADD,
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    cc_ops=[{'op':'remove', 'path':'/VLAN/Vlan1000/dhcp_servers/1'}],
                    ex_ops=[{'op':'replace', 'path':'/VLAN/Vlan1000/dhcp_servers', 'value':[
                        "192.0.0.1",
                        "192.0.0.2",
                        "192.0.0.3",
                        "192.0.0.4"
                    ]}])

    def test_extend__add_table__replace_whole_config(self):
        self.verify(OperationType.ADD,
                    ["ACL_TABLE"],
                    ["ACL_TABLE"],
                    cc_ops=[{'op':'remove', 'path':'/ACL_TABLE'}],
                    ex_ops=[{'op':'replace', 'path':'', 'value':Files.CROPPED_CONFIG_DB_AS_JSON}])

    def test_extend__replace_key__replace_upper_level(self):
        self.verify(OperationType.REPLACE,
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    cc_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW/policy_desc', 'value':'old_desc'}],
                    ex_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW', 'value':{
                        "policy_desc": "EVERFLOW",
                        "ports": [
                            "Ethernet8"
                        ],
                        "stage": "ingress",
                        "type": "MIRROR"
                    }}])

    def test_extend__replace_list_item__replace_upper_level(self):
        self.verify(OperationType.REPLACE,
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    cc_ops=[{'op':'replace', 'path':'/VLAN/Vlan1000/dhcp_servers/1', 'value':'192.0.0.7'}],
                    ex_ops=[{'op':'replace', 'path':'/VLAN/Vlan1000/dhcp_servers', 'value':[
                        "192.0.0.1",
                        "192.0.0.2",
                        "192.0.0.3",
                        "192.0.0.4"
                    ]}])

    def test_extend__replace_table__replace_whole_config(self):
        self.verify(OperationType.REPLACE,
                    ["VLAN"],
                    ["VLAN"],
                    cc_ops=[{'op':'replace', 'path':'/VLAN/Vlan1000/dhcp_servers/1', 'value':'192.0.0.7'}],
                    ex_ops=[{'op':'replace', 'path':'', 'value':Files.CROPPED_CONFIG_DB_AS_JSON}])

    def test_extend__remove_table_while_config_has_only_that_table__replace_whole_config_with_empty_config(self):
        self.verify(OperationType.REMOVE,
                    ["VLAN"],
                    ["VLAN"],
                    cc_ops=[{'op':'replace', 'path':'', 'value':{'VLAN':{}}}],
                    tc_ops=[{'op':'replace', 'path':'', 'value':{}}],
                    ex_ops=[{'op':'replace', 'path':'', 'value':{}}])

    def verify(self, op_type, ctokens, ttokens=None, cc_ops=[], tc_ops=[], ex_ops=[]):
        """
        cc_ops, tc_ops are used to build the diff object.
        diff, op_type, ctokens, ttokens  are used to build the move.
        move is extended and the result should match ex_ops.
        """
        # Arrange
        current_config=jsonpatch.JsonPatch(cc_ops).apply(Files.CROPPED_CONFIG_DB_AS_JSON)
        target_config=jsonpatch.JsonPatch(tc_ops).apply(Files.CROPPED_CONFIG_DB_AS_JSON)
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove(diff, op_type, ctokens, ttokens)

        # Act
        moves = self.extender.extend(move, diff)

        # Assert
        self.verify_moves(ex_ops, moves)

    def verify_moves(self, ex_ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.patch)
        self.assertCountEqual(ex_ops, moves_ops)

class TestDeleteInsteadOfReplaceMoveExtender(unittest.TestCase):
    def setUp(self):
        self.extender = ps.DeleteInsteadOfReplaceMoveExtender()

    def test_extend__non_replace__no_extended_moves(self):
        self.verify(OperationType.REMOVE,
                    ["ACL_TABLE"],
                    tc_ops=[{'op':'remove', 'path':'/ACL_TABLE'}],
                    ex_ops=[])
        self.verify(OperationType.ADD,
                    ["ACL_TABLE"],
                    ["ACL_TABLE"],
                    cc_ops=[{'op':'remove', 'path':'/ACL_TABLE'}],
                    ex_ops=[])

    def test_extend__replace_key__delete_key(self):
        self.verify(OperationType.REPLACE,
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    ["ACL_TABLE", "EVERFLOW", "policy_desc"],
                    cc_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW/policy_desc', 'value':'old_desc'}],
                    ex_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW/policy_desc'}])

    def test_extend__replace_list_item__delete_list_item(self):
        self.verify(OperationType.REPLACE,
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    ["VLAN", "Vlan1000", "dhcp_servers", 1],
                    cc_ops=[{'op':'replace', 'path':'/VLAN/Vlan1000/dhcp_servers/1', 'value':'192.0.0.7'}],
                    ex_ops=[{'op':'remove', 'path':'/VLAN/Vlan1000/dhcp_servers/1'}])

    def test_extend__replace_table__delete_table(self):
        self.verify(OperationType.REPLACE,
                    ["ACL_TABLE"],
                    ["ACL_TABLE"],
                    cc_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW/policy_desc', 'value':'old_desc'}],
                    ex_ops=[{'op':'remove', 'path':'/ACL_TABLE'}])

    def test_extend__replace_whole_config__no_moves(self):
        self.verify(OperationType.REPLACE,
                    [],
                    [],
                    cc_ops=[{'op':'replace', 'path':'/ACL_TABLE/EVERFLOW/policy_desc', 'value':'old_desc'}],
                    ex_ops=[])

    def verify(self, op_type, ctokens, ttokens=None, cc_ops=[], tc_ops=[], ex_ops=[]):
        """
        cc_ops, tc_ops are used to build the diff object.
        diff, op_type, ctokens, ttokens  are used to build the move.
        move is extended and the result should match ex_ops.
        """
        # Arrange
        current_config=jsonpatch.JsonPatch(cc_ops).apply(Files.CROPPED_CONFIG_DB_AS_JSON)
        target_config=jsonpatch.JsonPatch(tc_ops).apply(Files.CROPPED_CONFIG_DB_AS_JSON)
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove(diff, op_type, ctokens, ttokens)

        # Act
        moves = self.extender.extend(move, diff)

        # Assert
        self.verify_moves(ex_ops, moves)

    def verify_moves(self, ex_ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.patch)
        self.assertCountEqual(ex_ops, moves_ops)

class DeleteRefsMoveExtender(unittest.TestCase):
    def setUp(self):
        self.extender = ps.DeleteRefsMoveExtender(PathAddressing(ConfigWrapper()))

    def test_extend__non_delete_ops__no_extended_moves(self):
        self.verify(OperationType.ADD,
                    ["ACL_TABLE"],
                    ["ACL_TABLE"],
                    cc_ops=[{'op':'remove', 'path':'/ACL_TABLE'}],
                    ex_ops=[])
        self.verify(OperationType.REPLACE,
                    ["ACL_TABLE"],
                    ["ACL_TABLE"],
                    cc_ops=[{'op':'remove', 'path':'/ACL_TABLE/EVERFLOW'}],
                    ex_ops=[])

    def test_extend__path_with_no_refs__no_extended_moves(self):
        self.verify(OperationType.REMOVE,
                    ["ACL_TABLE"],
                    tc_ops=[{'op':'remove', 'path':'/ACL_TABLE'}],
                    ex_ops=[])

    def test_extend__path_with_direct_refs__extended_moves(self):
        self.verify(OperationType.REMOVE,
                    ["PORT", "Ethernet0"],
                    tc_ops=[{'op':'remove', 'path':'/PORT/Ethernet0'}],
                    ex_ops=[{'op': 'remove', 'path': '/VLAN_MEMBER/Vlan1000|Ethernet0'},
                            {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/0'}])

    def test_extend__path_with_refs_to_children__extended_moves(self):
        self.verify(OperationType.REMOVE,
                    ["PORT"],
                    tc_ops=[{'op':'remove', 'path':'/PORT/Ethernet0'}],
                    ex_ops=[{'op': 'remove', 'path': '/VLAN_MEMBER/Vlan1000|Ethernet0'},
                            {'op': 'remove', 'path': '/ACL_TABLE/NO-NSW-PACL-V4/ports/0'},
                            {'op': 'remove', 'path': '/VLAN_MEMBER/Vlan1000|Ethernet4'},
                            {'op': 'remove', 'path': '/ACL_TABLE/DATAACL/ports/0'},
                            {'op': 'remove', 'path': '/VLAN_MEMBER/Vlan1000|Ethernet8'},
                            {'op': 'remove', 'path': '/ACL_TABLE/EVERFLOWV6/ports/0'},
                            {'op': 'remove', 'path': '/ACL_TABLE/EVERFLOW/ports/0'},
                            {'op': 'remove', 'path': '/ACL_TABLE/EVERFLOWV6/ports/1'}])

    def verify(self, op_type, ctokens, ttokens=None, cc_ops=[], tc_ops=[], ex_ops=[]):
        """
        cc_ops, tc_ops are used to build the diff object.
        diff, op_type, ctokens, ttokens  are used to build the move.
        move is extended and the result should match ex_ops.
        """
        # Arrange
        current_config=jsonpatch.JsonPatch(cc_ops).apply(Files.CROPPED_CONFIG_DB_AS_JSON)
        target_config=jsonpatch.JsonPatch(tc_ops).apply(Files.CROPPED_CONFIG_DB_AS_JSON)
        diff = ps.Diff(current_config, target_config)
        move = ps.JsonMove(diff, op_type, ctokens, ttokens)

        # Act
        moves = self.extender.extend(move, diff)

        # Assert
        self.verify_moves(ex_ops, moves)

    def verify_moves(self, ex_ops, moves):
        moves_ops = []
        for move in moves:
            moves_ops.extend(move.patch)
        self.assertCountEqual(ex_ops, moves_ops)

class TestSortAlgorithmFactory(unittest.TestCase):
    def test_dfs_sorter(self):
        self.verify(ps.Algorithm.DFS, ps.DfsSorter)

    def test_bfs_sorter(self):
        self.verify(ps.Algorithm.BFS, ps.BfsSorter)

    def test_memoization_sorter(self):
        self.verify(ps.Algorithm.MEMOIZATION, ps.MemoizationSorter)

    def test_one_port_at_a_time__only_the_group_that_takes_ports_down_is_left_out(self):
        def non_extendable_generators(**kwargs):
            config_wrapper = ConfigWrapper()
            factory = ps.SortAlgorithmFactory(
                OperationWrapper(), config_wrapper, PathAddressing(config_wrapper), **kwargs)
            return [type(item) for item in factory.create().move_wrapper.move_non_extendable_generators]

        expected = non_extendable_generators()
        expected.remove(ps.BulkRequiredValueMoveGenerator)
        self.assertEqual(expected, non_extendable_generators(one_port_at_a_time=True))

    def verify(self, algo, algo_class):
        # Arrange
        config_wrapper = ConfigWrapper()
        factory = ps.SortAlgorithmFactory(OperationWrapper(), config_wrapper, PathAddressing(config_wrapper))
        expected_generators = [ps.LowLevelMoveGenerator]
        # In order: the DFS tries generators first to last. BulkRequiredValueMoveGenerator must run after the
        # bulk generators, whose changes don't need the ports down, and before KeyLevelMoveGenerator, which
        # would add the bindings of ports that are already down one by one.
        expected_non_extendable_generators = [ps.RemoveCreateOnlyDependencyMoveGenerator,
                                              ps.BulkLeafListMoveGenerator,
                                              ps.BulkKeyLevelMoveGenerator,
                                              ps.BulkKeyGroupLowLevelMoveGenerator,
                                              ps.BulkRequiredValueMoveGenerator,
                                              ps.KeyLevelMoveGenerator,
                                              ps.BulkLowLevelMoveGenerator]
        expected_extenders = [ps.RequiredValueMoveExtender,
                              ps.UpperLevelMoveExtender,
                              ps.DeleteInsteadOfReplaceMoveExtender,
                              ps.DeleteRefsMoveExtender]
        expected_validator = [ps.DeleteWholeConfigMoveValidator,
                              ps.FullConfigMoveValidator,
                              ps.NoDependencyMoveValidator,
                              ps.CreateOnlyMoveValidator,
                              ps.RequiredValueMoveValidator,
                              ps.RemoveCreateOnlyDependencyMoveValidator,
                              ps.NoEmptyTableMoveValidator]

        # Act
        sorter = factory.create(algo)
        actual_generators = [type(item) for item in sorter.move_wrapper.move_generators]
        actual_non_extendable_generators = [type(item) for item in sorter.move_wrapper.move_non_extendable_generators]
        actual_extenders = [type(item) for item in sorter.move_wrapper.move_extenders]
        actual_validators = [type(item) for item in sorter.move_wrapper.move_validators]

        # Assert
        self.assertIsInstance(sorter, algo_class)
        self.assertCountEqual(expected_generators, actual_generators)
        self.assertEqual(expected_non_extendable_generators, actual_non_extendable_generators)
        self.assertCountEqual(expected_extenders, actual_extenders)
        self.assertCountEqual(expected_validator, actual_validators)

class TestPatchSorter(unittest.TestCase):
    def setUp(self):
        self.config_wrapper = ConfigWrapper()

    def test_patch_sorter_success(self):
        # Format of the JSON file containing the test-cases:
        #
        # {
        #     "<unique_name_for_the_test>":{
        #         "desc":"<brief explanation of the test case>",
        #         "current_config":<the running config to be modified>,
        #         "patch":<the JsonPatch to apply>,
        #         "expected_changes":[<list of expected changes after sorting>]
        #     },
        #     .
        #     .
        #     .
        # }
        data = Files.PATCH_SORTER_TEST_SUCCESS
        for test_case_name in data:
            with self.subTest(name=test_case_name):
                self.run_single_success_case(test_case_name, data[test_case_name])

    def run_single_success_case(self, test_case_name, data):
        current_config = data["current_config"]
        patch = jsonpatch.JsonPatch(data["patch"])
        expected_changes = []
        for item in data["expected_changes"]:
            expected_changes.append(JsonChange(jsonpatch.JsonPatch(item)))

        sorter = self.create_patch_sorter(current_config)

        trace_io = io.StringIO()
        actual_changes = sorter.sort(patch, trace_io=trace_io)
        trace = trace_io.getvalue()
        trace_io.close()

        if expected_changes != actual_changes:
            print(f"{test_case_name} failed, trace: \n{trace}", file=sys.stderr)

        self.assertEqual(expected_changes, actual_changes)

    def test_patch_sorter_failure(self):
        # Format of the JSON file containing the test-cases:
        #
        # {
        #     "<unique_name_for_the_test>":{
        #         "desc":"<brief explanation of the test case>",
        #         "current_config":<the running config to be modified>,
        #         "patch":<the JsonPatch to apply>,
        #         "expected_error_substrings":[<list of expected error substrings>]
        #     },
        #     .
        #     .
        #     .
        # }
        data = Files.PATCH_SORTER_TEST_FAILURE
        for test_case_name in data:
            with self.subTest(name=test_case_name):
                self.run_single_failure_case(data[test_case_name])

    def run_single_failure_case(self, data):
        current_config = data["current_config"]
        patch = jsonpatch.JsonPatch(data["patch"])
        expected_error_substrings = data["expected_error_substrings"]

        try:
            sorter = self.create_patch_sorter(current_config)
            sorter.sort(patch)
            self.fail("An exception was supposed to be thrown")
        except Exception as ex:
            notfound_substrings = []
            error = str(ex)
            for substring in expected_error_substrings:
                if substring not in error:
                    notfound_substrings.append(substring)

            if notfound_substrings:
                self.fail(f"Did not find the substrings {notfound_substrings} in the error: '{error}'")

    def test_patch_sorter__remove_last_bgp_allowed_prefix__removes_field_instead_of_emptying_it(self):
        current_config = {
            "BGP_ALLOWED_PREFIXES": {
                "DEPLOYMENT_ID|0": {
                    "deployment": "DEPLOYMENT_ID",
                    "id": 0,
                    "prefixes_v4": ["10.20.0.0/16"],
                    "prefixes_v6": ["fc00:f0::/64"],
                }
            }
        }
        patch = jsonpatch.JsonPatch([
            {"op": "remove", "path": "/BGP_ALLOWED_PREFIXES/DEPLOYMENT_ID|0/prefixes_v4/0"}
        ])
        sorter = self.create_patch_sorter(current_config)

        actual_changes = sorter.sort(patch)
        # Removing the only item has to drop the whole field. ConfigDB cannot store an
        # empty leaf-list, it would be written as "" and read back as [""].
        expected_changes = [
            JsonChange(jsonpatch.JsonPatch([
                {"op": "remove", "path": "/BGP_ALLOWED_PREFIXES/DEPLOYMENT_ID|0/prefixes_v4"}
            ]))
        ]

        self.assertEqual(expected_changes, actual_changes)

        target_config = PatchWrapper().simulate_config_db_patch(patch, current_config)
        self.assertNotIn("prefixes_v4", target_config["BGP_ALLOWED_PREFIXES"]["DEPLOYMENT_ID|0"])
        simulated_config = current_config
        for change in actual_changes:
            simulated_config = change.apply(simulated_config)
            is_valid, error = self.config_wrapper.validate_config_db_config(simulated_config)
            self.assertTrue(is_valid, f"Change will produce invalid config. Error: {error}")
        self.assertEqual(target_config, simulated_config)

    def test_sort__does_not_remove_tables_without_yang_unintentionally_if_generated_change_replaces_whole_config(self):
        # Arrange
        current_config = Files.CONFIG_DB_AS_JSON # has a table without yang named 'TABLE_WITHOUT_YANG'
        any_patch = Files.SINGLE_OPERATION_CONFIG_DB_PATCH
        target_config = any_patch.apply(current_config)
        sort_algorithm = Mock()
        sort_algorithm.sort = lambda diff: [JsonMoveGroup("", ps.JsonMove(diff, OperationType.REPLACE, [], []))]
        sort_algorithm.path_tracker = None
        patch_sorter = self.create_patch_sorter(current_config, sort_algorithm)
        expected = [JsonChange(jsonpatch.JsonPatch([OperationWrapper().create(OperationType.REPLACE, "", target_config)]))]

        # Act
        actual = patch_sorter.sort(any_patch)

        # Assert
        self.assertEqual(expected, actual)

    def test_sort__new_port_binding_table_on_admin_up_ports__ports_go_down_in_one_step(self):
        # A table that binds to ports is added for several admin-up ports: all of them go admin down in a
        # single change, the table is created with all its keys in the next one, and they come back up.
        ports = [f"Ethernet{i}" for i in range(0, 16, 4)]
        current_config = {
            "PORT": {port: {"lanes": f"{i},{i+1},{i+2},{i+3}", "alias": f"etp{i}", "speed": "100000",
                            "admin_status": "up"} for i, port in zip(range(0, 16, 4), ports)},
            "SCHEDULER": {"scheduler.0": {"type": "DWRR", "weight": "14"}},
        }
        queues = {f"{port}|{q}": {"scheduler": "scheduler.0"} for port in ports for q in (0, 1)}
        patch = jsonpatch.JsonPatch([{"op": "add", "path": "/QUEUE", "value": queues}])

        actual = self.create_patch_sorter(current_config).sort(patch)

        changes = [list(change.patch) for change in actual]
        downs = [{"op": "replace", "path": f"/PORT/{port}/admin_status", "value": "down"} for port in ports]
        ups = [{"op": "replace", "path": f"/PORT/{port}/admin_status", "value": "up"} for port in ports]
        self.assertEqual(3, len(changes), changes)
        self.assertCountEqual(downs, changes[0])
        self.assertEqual([{"op": "add", "path": "/QUEUE", "value": queues}], changes[1])
        self.assertCountEqual(ups, changes[2])
        config = current_config
        for change in actual:
            config = change.apply(config)
        self.assertEqual(patch.apply(current_config), config)

    def test_sort__ports_created_admin_up_with_bindings__added_down_in_one_step_and_brought_up_together(self):
        # A patch creates admin-up ports together with their bindings, as a breakout change does. The ports
        # are added admin down in one change, the bindings in the next, and the ports come up together.
        new_ports = [f"Ethernet{i}" for i in range(4, 20, 4)]

        def port(i, admin_status):
            return {"lanes": f"{i},{i+1},{i+2},{i+3}", "alias": f"etp{i}", "speed": "100000",
                    "admin_status": admin_status}
        scheduler = {"SCHEDULER": {"scheduler.0": {"type": "DWRR", "weight": "14"}}}
        queues = {f"{name}|0": {"scheduler": "scheduler.0"} for name in new_ports}
        ups = [{"op": "replace", "path": f"/PORT/{name}/admin_status", "value": "up"} for name in new_ports]
        cases = {
            "port and queue tables exist": (
                dict(scheduler, PORT={"Ethernet0": port(0, "up")},
                     QUEUE={"Ethernet0|0": {"scheduler": "scheduler.0"}}),
                [{"op": "add", "path": f"/PORT/{name}", "value": port(int(name[8:]), "up")} for name in new_ports] +
                [{"op": "add", "path": f"/QUEUE/{key}", "value": value} for key, value in queues.items()],
                [{"op": "add", "path": f"/PORT/{name}", "value": port(int(name[8:]), "down")}
                 for name in new_ports],
                [{"op": "add", "path": f"/QUEUE/{key}", "value": value} for key, value in queues.items()]),
            "port and queue tables are created": (
                dict(scheduler),
                [{"op": "add", "path": "/PORT", "value": {name: port(int(name[8:]), "up") for name in new_ports}},
                 {"op": "add", "path": "/QUEUE", "value": queues}],
                [{"op": "add", "path": "/PORT",
                  "value": {name: port(int(name[8:]), "down") for name in new_ports}}],
                [{"op": "add", "path": "/QUEUE", "value": queues}]),
        }
        for name, (current_config, operations, expected_ports, expected_queues) in cases.items():
            with self.subTest(name=name):
                patch = jsonpatch.JsonPatch(operations)

                actual = self.create_patch_sorter(current_config).sort(patch)

                changes = [list(change.patch) for change in actual]
                self.assertEqual(3, len(changes), changes)
                self.assertCountEqual(expected_ports, changes[0])
                self.assertCountEqual(expected_queues, changes[1])
                self.assertCountEqual(ups, changes[2])
                config = current_config
                for change in actual:
                    config = change.apply(config)
                self.assertEqual(patch.apply(current_config), config)

    def test_sort__live_patch_adding_bindings_and_other_changes__ports_down_only_for_the_bindings(self):
        # A live apply-patch that adds port bindings next to changes that don't need the ports down: the ports
        # go down together right before the bindings, and come back up together right after them.
        ports = ["Ethernet0", "Ethernet4"]
        current_config = {
            "PORT": {port: {"lanes": f"{i},{i+1},{i+2},{i+3}", "alias": f"etp{i}", "speed": "100000",
                            "admin_status": "up", "description": "old"} for i, port in zip((0, 4), ports)},
            "SCHEDULER": {"scheduler.0": {"type": "DWRR", "weight": "14"}},
        }
        queues = {f"{port}|0": {"scheduler": "scheduler.1"} for port in ports}
        patch = jsonpatch.JsonPatch(
            [{"op": "add", "path": "/SCHEDULER/scheduler.1", "value": {"type": "DWRR", "weight": "15"}},
             {"op": "add", "path": "/QUEUE", "value": queues}] +
            [{"op": "replace", "path": f"/PORT/{port}/description", "value": f"to-{port}"} for port in ports])

        actual = self.create_patch_sorter(current_config).sort(patch)

        changes = [list(change.patch) for change in actual]
        downs = [{"op": "replace", "path": f"/PORT/{port}/admin_status", "value": "down"} for port in ports]
        ups = [{"op": "replace", "path": f"/PORT/{port}/admin_status", "value": "up"} for port in ports]
        admin = [i for i, change in enumerate(changes) if any(op["path"].endswith("/admin_status") for op in change)]
        bindings = changes.index([{"op": "add", "path": "/QUEUE", "value": queues}])
        self.assertEqual([bindings - 1, bindings + 1], admin, changes)
        self.assertCountEqual(downs, changes[bindings - 1], changes)
        self.assertCountEqual(ups, changes[bindings + 1], changes)
        config = current_config
        for change in actual:
            config = change.apply(config)
        self.assertEqual(patch.apply(current_config), config)

    def test_sort__port_bindings_replaced_on_admin_up_ports__each_port_down_in_its_own_step(self):
        # Replacing bindings that exist is left to the extender: a live box takes the ports down one at a time.
        ports = ["Ethernet0", "Ethernet4"]
        current_config = {
            "PORT": {port: {"lanes": f"{i},{i+1},{i+2},{i+3}", "alias": f"etp{i}", "speed": "100000",
                            "admin_status": "up"} for i, port in zip((0, 4), ports)},
            "SCHEDULER": {"scheduler.0": {"type": "DWRR", "weight": "14"},
                          "scheduler.1": {"type": "DWRR", "weight": "15"}},
            "QUEUE": {f"{port}|0": {"scheduler": "scheduler.0"} for port in ports},
        }
        patch = jsonpatch.JsonPatch([{"op": "replace", "path": f"/QUEUE/{port}|0/scheduler", "value": "scheduler.1"}
                                     for port in ports])

        actual = self.create_patch_sorter(current_config).sort(patch)

        config = current_config
        for change in actual:
            config = change.apply(config)
            down = [port for port in ports if config["PORT"][port]["admin_status"] == "down"]
            self.assertLessEqual(len(down), 1, list(change.patch))
        self.assertEqual(patch.apply(current_config), config)

    def test_sort__bindings_added_and_changed_on_admin_up_ports__no_port_held_down(self):
        # QUEUE|1 is added and QUEUE|0 changed on the same admin-up ports: no port may stay down through
        # steps that only change another port's bindings.
        ports = [f"Ethernet{i}" for i in range(0, 32, 4)]
        old_scheduler = {"scheduler": "scheduler.0"}
        with_wred = {"scheduler": "scheduler.0", "wred_profile": "AZURE_LOSSLESS"}
        for name, current_entry, target_entry in (
            ("field replaced", old_scheduler, {"scheduler": "scheduler.1"}),
            ("field added", old_scheduler, with_wred),
            ("field removed", with_wred, old_scheduler),
        ):
            with self.subTest(name=name):
                current_config = {
                    "PORT": {port: {"lanes": f"{i},{i+1},{i+2},{i+3}", "alias": f"etp{i}", "speed": "100000",
                                    "admin_status": "up"} for i, port in zip(range(0, 32, 4), ports)},
                    "SCHEDULER": {"scheduler.0": {"type": "DWRR", "weight": "14"},
                                  "scheduler.1": {"type": "DWRR", "weight": "15"}},
                    "WRED_PROFILE": {"AZURE_LOSSLESS": {"ecn": "ecn_all", "wred_green_enable": "true"}},
                    "QUEUE": {f"{port}|0": dict(current_entry) for port in ports},
                }
                patch = jsonpatch.JsonPatch(
                    [{"op": "replace", "path": f"/QUEUE/{port}|0", "value": dict(target_entry)} for port in ports] +
                    [{"op": "add", "path": f"/QUEUE/{port}|1", "value": {"scheduler": "scheduler.1"}}
                     for port in ports])

                actual = self.create_patch_sorter(current_config).sort(patch)

                config = current_config
                down_for = dict.fromkeys(ports, 0)
                for change in actual:
                    config = change.apply(config)
                    for port in ports:
                        down_for[port] += config["PORT"][port]["admin_status"] == "down"
                self.assertLessEqual(max(down_for.values()), 3, down_for)
                self.assertEqual(patch.apply(current_config), config)

    def test_sort__bindings_added_on_admin_up_ports__one_port_at_a_time_only_when_asked(self):
        ports = [f"Ethernet{i}" for i in range(0, 12, 4)]
        current_config = {
            "PORT": {port: {"lanes": f"{i},{i+1},{i+2},{i+3}", "alias": f"etp{i}", "speed": "100000",
                            "admin_status": "up", "description": "old"} for i, port in zip(range(0, 12, 4), ports)},
            "SCHEDULER": {"scheduler.0": {"type": "DWRR", "weight": "14"}},
        }
        new_queue_table = [{"op": "add", "path": "/QUEUE",
                            "value": {f"{port}|{q}": {"scheduler": "scheduler.0"} for port in ports for q in (0, 1)}}]
        live_patch = new_queue_table + [
            {"op": "add", "path": "/SCHEDULER/scheduler.1", "value": {"type": "DWRR", "weight": "15"}},
            {"op": "add", "path": "/DSCP_TO_TC_MAP", "value": {"AZURE": {"0": "1"}}},
            {"op": "add", "path": "/PORT_QOS_MAP", "value": {port: {"dscp_to_tc_map": "AZURE"} for port in ports}},
        ] + [{"op": "replace", "path": f"/PORT/{port}/description", "value": "new"} for port in ports]

        for name, operations in {"new table": new_queue_table, "live patch": live_patch}.items():
            for one_port_at_a_time, expected_most_down in ((False, len(ports)), (True, 1)):
                with self.subTest(name=name, one_port_at_a_time=one_port_at_a_time):
                    patch = jsonpatch.JsonPatch(operations)
                    sorter = self.create_patch_sorter(current_config, one_port_at_a_time=one_port_at_a_time)

                    actual = sorter.sort(patch)

                    config = current_config
                    most_down = 0
                    for change in actual:
                        config = change.apply(config)
                        down = [port for port in ports if config["PORT"][port]["admin_status"] == "down"]
                        most_down = max(most_down, len(down))
                    self.assertEqual(expected_most_down, most_down, [list(change.patch) for change in actual])
                    self.assertEqual(patch.apply(current_config), config)

    def create_patch_sorter(self, config=None, sort_algorithm=None, one_port_at_a_time=False):
        if config is None:
            config=Files.CROPPED_CONFIG_DB_AS_JSON
        config_wrapper = self.config_wrapper
        config_wrapper.get_config_db_as_json = MagicMock(return_value=config)
        patch_wrapper = PatchWrapper(config_wrapper)
        operation_wrapper = OperationWrapper()
        path_addressing= ps.PathAddressing(config_wrapper)
        sort_algorithm_factory = ps.SortAlgorithmFactory(operation_wrapper, config_wrapper, path_addressing,
                                                         one_port_at_a_time)
        if sort_algorithm:
            sort_algorithm_factory.create = MagicMock(return_value=sort_algorithm)

        return ps.PatchSorter(config_wrapper, patch_wrapper, sort_algorithm_factory)

class TestChangeWrapper(unittest.TestCase):
    def setUp(self):
        config_splitter = ps.ConfigSplitter(ConfigWrapper(), [])
        self.wrapper = ps.ChangeWrapper(PatchWrapper(), config_splitter)

    def test_adjust_changes(self):
        def check(changes, assumed, remaining, expected):
            actual = self.wrapper.adjust_changes(changes, assumed, remaining)
            self.assertEqual(len(expected), len(actual))

            for idx in range(len(expected)):
                self.assertCountEqual(expected[idx].patch, actual[idx].patch, f"JsonChange idx {idx} did not match")

        check([], {}, {}, [])
        # Add table to empty config
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE1", "value":{}}]))],
              assumed={},
              remaining={},
              expected=[JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE1", "value":{}}]))])
        # Add table, while tables exist in assumed and remaining
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3", "value":{}}]))],
              assumed={"TABLE1":{}},
              remaining={"TABLE2":{}},
              expected=[JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3", "value":{}}]))])
        # Add table with single field, while table has multiple fields in remaining
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3", "value":{"key3":"value3"}}]))],
              assumed={"TABLE1":{}},
              remaining={"TABLE2":{}, "TABLE3":{"key1":"value1", "key2":"value2"}},
              expected=[JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3/key3", "value":"value3"}]))])
        # Remove table to empty the config
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE1"}]))],
              assumed={"TABLE1":{}},
              remaining={},
              expected=[JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE1"}]))])
        # Remove table, while other tables exist in assumed and remaining
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3"}]))],
              assumed={"TABLE1":{}, "TABLE3":{}},
              remaining={"TABLE2":{}},
              expected=[JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3"}]))])
        # Remove table with single field, while table has multiple fields in remaining
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3"}]))],
              assumed={"TABLE1":{}, "TABLE3":{"key3":"value3"}},
              remaining={"TABLE2":{}, "TABLE3":{"key1":"value1", "key2":"value2"}},
              expected=[JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3/key3"}]))])
        # Change that does nothing
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"replace", "path":"/TABLE1", "value":{}}]))],
              assumed={"TABLE1":{}},
              remaining={},
              expected=[JsonChange(jsonpatch.JsonPatch([]))])
        # Replace table that exist in remaining
        check(changes=[JsonChange(jsonpatch.JsonPatch(
                      [{"op":"replace", "path":"/TABLE2", "value":{"key3":"value3", "key4":"value4"}}]))],
              assumed={"TABLE1":{}, "TABLE2":{}},
              remaining={"TABLE2":{"key1":"value1", "key2":"value2"}},
              expected=[JsonChange(jsonpatch.JsonPatch(
                        [{"op":"add", "path":"/TABLE2/key3", "value":"value3"},
                         {"op":"add", "path":"/TABLE2/key4", "value":"value4"}]))])
        # Multiple changes
        check(changes=[JsonChange(jsonpatch.JsonPatch([{"op":"replace", "path":"/TABLE1", "value":{}}])),
                       JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3", "value":{"key34":"value34"}}])),
                       JsonChange(jsonpatch.JsonPatch([{"op":"replace", "path":"/TABLE3", "value":{}}])),
                       JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3/key33", "value":"value33"}])),
                       JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3"}]))],
              assumed={"TABLE1":{},"TABLE3":{}},
              remaining={"TABLE3":{"key31":"value31", "key32":"value32"}},
              expected=[JsonChange(jsonpatch.JsonPatch([])),
                        JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3/key34", "value":"value34"}])),
                        JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3/key34"}])),
                        JsonChange(jsonpatch.JsonPatch([{"op":"add", "path":"/TABLE3/key33", "value":"value33"}])),
                        JsonChange(jsonpatch.JsonPatch([{"op":"remove", "path":"/TABLE3/key33"}]))])

class TestConfigSplitter(unittest.TestCase):
    def test_split_yang_non_yang_distinct_field_path(self):
        def check(config, expected_yang, expected_non_yang, ignore_paths_list=[], ignore_tables_without_yang=False):
            config_wrapper = ConfigWrapper()
            inner_config_splitters = []
            if ignore_tables_without_yang:
                inner_config_splitters.append(ps.TablesWithoutYangConfigSplitter(config_wrapper))
            if ignore_paths_list:
                inner_config_splitters.append(ps.IgnorePathsFromYangConfigSplitter(ignore_paths_list, config_wrapper))

            # ConfigWrapper() loads yang models from YANG_DIR
            splitter = ps.ConfigSplitter(ConfigWrapper(), inner_config_splitters)
            actual_yang, actual_non_yang = splitter.split_yang_non_yang_distinct_field_path(config)

            self.assertDictEqual(expected_yang, actual_yang)
            self.assertDictEqual(expected_non_yang, actual_non_yang)

        # test no flags
        check({}, {}, {})
        check(config={"ACL_TABLE":{"key1":"value1"}, "NON_YANG":{"key2":"value2"}, "VLAN":{"key31":"value31"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_yang={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}, "NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_non_yang={})

        # test ignore_tables_without_yang
        check({}, {}, {}, [], True)
        self.assertRaises(ValueError, check, {"ACL_TABLE":{}}, {"ACL_TABLE":{}}, {}, [], True) # ACL_TABLE has YANG model
        check({"ACL_TABLE":{"key1":"value1"}}, {"ACL_TABLE":{"key1":"value1"}}, {}, [], True)
        self.assertRaises(ValueError, check, {"ACL_TABLE":{}, "NON_YANG":{}}, {"ACL_TABLE":{}}, {"NON_YANG":{}},[], True)
        check(config={"ACL_TABLE":{"key1":"value1"}, "NON_YANG":{"key2":"value2"}, "VLAN":{"key31":"value31"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_yang={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}},
              expected_non_yang={"NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              ignore_tables_without_yang=True)

        # test ignore_paths_list
        check({}, {}, {}, [""])
        self.assertRaises(ValueError, check, {"ACL_TABLE":{}}, {"ACL_TABLE":{}}, {}, ["/VLAN"]) # VLAN has YANG model
        self.assertRaises(ValueError, check, {"ACL_TABLE":{}}, {}, {"ACL_TABLE":{}}, ["/ACL_TABLE"])
        check({"ACL_TABLE":{"key1":"value1"}}, {}, {"ACL_TABLE":{"key1":"value1"}}, ["/ACL_TABLE"])
        check({"ACL_TABLE":{"key1":"value1"}}, {}, {"ACL_TABLE":{"key1":"value1"}}, ["/ACL_TABLE/key1"])
        check(config={"NON_YANG":{"key1":"value1"},"ACL_TABLE":{"key2":"value2"}},
              expected_yang={"NON_YANG":{"key1":"value1"}},
              expected_non_yang={"ACL_TABLE":{"key2":"value2"}},
              ignore_paths_list= ["/ACL_TABLE"])
        check(config={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}, "NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_yang={"NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_non_yang={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}},
              ignore_paths_list=["/VLAN/key31", "/ACL_TABLE"])
        check(config={"ACL_TABLE":{"key1":"value1"}, "NON_YANG":{"key2":"value2"}, "VLAN":{"key31":"value31"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_yang={},
              expected_non_yang={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}, "NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              ignore_paths_list=["/VLAN/key31", "", "/ACL_TABLE"])

        # test ignore_paths_list and ignore_tables_without_yang
        check({}, {}, {}, [""])
        self.assertRaises(ValueError, check, {"ACL_TABLE":{}}, {"ACL_TABLE":{}}, {}, ["/VLAN"], True) # VLAN has YANG model
        self.assertRaises(ValueError, check, {"ACL_TABLE":{}}, {}, {"ACL_TABLE":{}}, ["/ACL_TABLE"], True)
        check({"ACL_TABLE":{"key1":"value1"}}, {}, {"ACL_TABLE":{"key1":"value1"}}, ["/ACL_TABLE"], True)
        check({"ACL_TABLE":{"key1":"value1"}}, {}, {"ACL_TABLE":{"key1":"value1"}}, ["/ACL_TABLE/key1"], True)
        check(config={"NON_YANG":{"key1":"value1"},"ACL_TABLE":{"key2":"value2"}},
              expected_yang={},
              expected_non_yang={"NON_YANG":{"key1":"value1"},"ACL_TABLE":{"key2":"value2"}},
              ignore_paths_list= ["/ACL_TABLE"],
              ignore_tables_without_yang=True)
        check(config={"ACL_TABLE":{"key1":"value1"}, "NON_YANG":{"key2":"value2"}, "VLAN":{"key31":"value31"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_yang={},
              expected_non_yang={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}, "NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              ignore_paths_list=["/VLAN/key31", "/ACL_TABLE"],
              ignore_tables_without_yang=True)
        check(config={"ACL_TABLE":{"key1":"value1"}, "NON_YANG":{"key2":"value2"}, "VLAN":{"key31":"value31"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              expected_yang={},
              expected_non_yang={"ACL_TABLE":{"key1":"value1"}, "VLAN":{"key31":"value31"}, "NON_YANG":{"key2":"value2"}, "ANOTHER_NON_YANG":{"key41":"value41"}},
              ignore_paths_list=["/VLAN/key31", "", "/ACL_TABLE"],
              ignore_tables_without_yang=True)

    def test_merge_configs_with_distinct_field_path(self):
        def check(config1, config2, expected=None):
            splitter = ps.ConfigSplitter(ConfigWrapper(), [])

            # merging config1 and config2
            actual = splitter.merge_configs_with_distinct_field_path(config1, config2)
            self.assertDictEqual(expected, actual)

            # merging config2 and config1 - should be the same result
            actual = splitter.merge_configs_with_distinct_field_path(config2, config1)
            self.assertDictEqual(expected, actual)

        check({}, {}, {})
        check({"TABLE1":{}}, {}, {"TABLE1":{}})
        check({"TABLE1":{}}, {"TABLE2": {}}, {"TABLE1":{}, "TABLE2":{}})
        check({"TABLE1":{"key1": "value1"}}, {}, {"TABLE1":{"key1": "value1"}})
        check({"TABLE1":{"key1": "value1"}}, {"TABLE1":{}}, {"TABLE1":{"key1": "value1"}})
        check({"TABLE1":{"key1": "value1"}},
              {"TABLE1":{"key2": "value2"}},
              {"TABLE1":{"key1": "value1", "key2": "value2"}})
        # keys the same
        self.assertRaises(ValueError, check, {"TABLE1":{"key1": "value1"}}, {"TABLE1":{"key1": "value2"}})

class TestNonStrictPatchSorter(unittest.TestCase):
    def test_sort__invalid_yang_covered_config__failure(self):
        # Arrange
        sorter = self.__create_patch_sorter(valid_yang_covered_config=False)

        # Act and assert
        self.assertRaises(ValueError, sorter.sort, Files.MULTI_OPERATION_CONFIG_DB_PATCH)

    def test_sort__invalid_yang_covered_config_patch_updating_tables_without_yang__failure(self):
        # Arrange
        sorter = self.__create_patch_sorter(valid_patch_only_tables_with_yang_models=False)

        # Act and assert
        self.assertRaises(ValueError, sorter.sort, Files.MULTI_OPERATION_CONFIG_DB_PATCH)

    def test_sort__no_errors_algorithm_specified__calls_inner_patch_sorter(self):
        # Arrange
        patch = Mock()
        algorithm = Mock()
        non_yang_changes = [Mock()]
        yang_changes = [Mock(), Mock()]
        expected = non_yang_changes + yang_changes
        sorter = self.__create_patch_sorter(patch, algorithm, non_yang_changes, yang_changes)

        # Act
        actual = sorter.sort(patch, algorithm)

        # Assert
        self.assertListEqual(expected, actual)

    def test_sort__no_errors_algorithm_not_specified__calls_inner_patch_sorter(self):
        # Arrange
        patch = Mock()
        non_yang_changes = [Mock()]
        yang_changes = [Mock(), Mock()]
        expected = non_yang_changes + yang_changes
        sorter = self.__create_patch_sorter(patch, None, non_yang_changes, yang_changes)

        # Act
        actual = sorter.sort(patch)

        # Assert
        self.assertListEqual(expected, actual)

    def __create_patch_sorter(self,
                              patch=None,
                              any_algorithm=None,
                              any_adjusted_changes_non_yang=None,
                              any_adjusted_changes_yang=None,
                              valid_yang_covered_config=True,
                              valid_patch_only_tables_with_yang_models=True):
        ignore_paths_list = Mock()
        config_wrapper = Mock()
        patch_wrapper = Mock()
        inner_patch_sorter = Mock()
        change_wrapper = Mock()
        config_splitter = Mock()

        patch = patch if patch else Mock()
        any_algorithm = any_algorithm if any_algorithm else ps.Algorithm.DFS
        any_current_config = Mock()
        any_target_config = Mock()
        any_current_config_yang = Mock()
        any_current_config_non_yang = Mock()
        any_target_config_yang = Mock()
        any_target_config_non_yang = Mock()
        any_patch_non_yang = jsonpatch.JsonPatch([{"op":"add", "path":"/NON_YANG_TABLE", "value":{}}])
        any_patch_yang = Mock()
        any_changes_yang = [Mock()]
        any_changes_non_yang = [JsonChange(any_patch_non_yang)]

        config_wrapper.get_config_db_as_json.side_effect = \
            [any_current_config]

        patch_wrapper.simulate_config_db_patch.side_effect = \
            create_side_effect_dict(
                {(str(patch), str(any_current_config)):
                    any_target_config})

        config_splitter.split_yang_non_yang_distinct_field_path.side_effect = \
            create_side_effect_dict(
                {(str(any_current_config),): (any_current_config_yang, any_current_config_non_yang),
                 (str(any_target_config),): (any_target_config_yang, any_target_config_non_yang)})

        config_wrapper.validate_config_db_config.side_effect = \
            create_side_effect_dict({(str(any_target_config_yang),): (valid_yang_covered_config, None)})

        patch_wrapper.generate_patch.side_effect = \
            create_side_effect_dict(
                {(str(any_current_config_non_yang), str(any_target_config_non_yang)): any_patch_non_yang,
                 (str(any_current_config_yang), str(any_target_config_yang)): any_patch_yang})

        patch_wrapper.validate_config_db_patch_has_yang_models.side_effect = \
            create_side_effect_dict(
                {(str(any_patch_yang),): valid_patch_only_tables_with_yang_models})

        inner_patch_sorter.sort.side_effect = \
            create_side_effect_dict(
                {(str(any_patch_yang), str(any_algorithm), str(any_current_config_yang)): any_changes_yang})

        change_wrapper.adjust_changes.side_effect = \
            create_side_effect_dict(
                {(str(any_changes_non_yang), str(any_current_config_non_yang), str(any_current_config_yang)): any_adjusted_changes_non_yang,
                 (str(any_changes_yang), str(any_current_config_yang), str(any_target_config_non_yang)): any_adjusted_changes_yang})

        return ps.NonStrictPatchSorter(config_wrapper, patch_wrapper, config_splitter, change_wrapper, inner_patch_sorter)

class TestStrictPatchSorter(unittest.TestCase):
    def test_sort__patch_updating_tables_without_yang__failure(self):
        # Arrange
        patch = Mock()
        sorter = self.__create_patch_sorter(patch, valid_patch_only_tables_with_yang_models=False)

        # Act and assert
        self.assertRaises(ValueError, sorter.sort, patch)

    def test_sort__target_config_not_valid_according_to_yang__failure(self):
        # Arrange
        patch = Mock()
        sorter = self.__create_patch_sorter(patch, valid_config_db=False)

        # Act and assert
        self.assertRaises(ValueError, sorter.sort, patch)

    def test_sort__no_errors_algorithm_specified__calls_inner_patch_sorter(self):
        # Arrange
        patch = Mock()
        algorithm = Mock()
        changes = [Mock(), Mock(), Mock()]
        sorter = self.__create_patch_sorter(patch, algorithm, changes)

        # Act
        actual = sorter.sort(patch, algorithm)

        # Assert
        self.assertListEqual(changes, actual)

    def test_sort__no_errors_algorithm_not_specified__calls_inner_patch_sorter(self):
        # Arrange
        patch = Mock()
        changes = [Mock(), Mock(), Mock()]
        sorter = self.__create_patch_sorter(patch, None, changes)

        # Act
        actual = sorter.sort(patch)

        # Assert
        self.assertListEqual(changes, actual)

    def __create_patch_sorter(self,
                              patch=None,
                              algorithm=None,
                              changes=None,
                              valid_patch_only_tables_with_yang_models=True,
                              valid_config_db=True):
        config_wrapper = Mock()
        patch_wrapper = Mock()
        inner_patch_sorter = Mock()

        any_current_config = Mock()
        any_target_config = Mock()
        patch = patch if patch else Mock()
        algorithm = algorithm if algorithm else ps.Algorithm.DFS

        config_wrapper.get_config_db_as_json.side_effect = \
            [any_current_config, any_target_config]

        patch_wrapper.simulate_config_db_patch.side_effect = \
            create_side_effect_dict(
                {(str(patch), str(any_current_config)):
                    any_target_config})

        patch_wrapper.validate_config_db_patch_has_yang_models.side_effect = \
            create_side_effect_dict(
                {(str(patch),): valid_patch_only_tables_with_yang_models})

        config_wrapper.validate_config_db_config.side_effect = \
            create_side_effect_dict(
                {(str(any_target_config),): (valid_config_db, None)})


        inner_patch_sorter.sort.side_effect = \
            create_side_effect_dict(
                {(str(patch), str(algorithm)): changes})

        return ps.StrictPatchSorter(config_wrapper, patch_wrapper, inner_patch_sorter)
