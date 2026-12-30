import pytest
import mock
import unittest
import generic_config_updater
import generic_config_updater.field_operation_validators as fov
import generic_config_updater.gu_common as gu_common

from unittest.mock import mock_open
from mock import patch

# the end of a refusal for a timer outside the test hardware ranges below (HW_PFCWD_STATE)
HW_DETECTION_OUTSIDE = "is outside 100-1500 ms (hardware 1-1500 ms, sonic-pfcwd.yang 100-5000 ms)"
HW_RESTORATION_OUTSIDE = "is outside 100-1000 ms (hardware 100-1000 ms, sonic-pfcwd.yang 100-60000 ms)"


class TestValidateFieldOperation:

    @pytest.mark.parametrize("scope", ["", "asic0"])
    def test_read_statedb_entry_uses_local_socket(self, scope):
        state_db = mock.Mock()
        table = mock.Mock()
        table.hget.return_value = (True, "40000,100000")

        with patch.object(fov.swsscommon.SonicDBConfig, "getDbPort",
                          side_effect=RuntimeError("transport must be explicit")) as get_port, \
                patch.object(fov.swsscommon, "DBConnector",
                             return_value=state_db) as connector, \
                patch.object(fov.swsscommon, "Table",
                             return_value=table) as table_factory:
            value = fov.read_statedb_entry(
                scope, "PORT_TABLE", "Ethernet0", "supported_speeds")

        assert value == "40000,100000"
        get_port.assert_not_called()
        connector.assert_called_once_with("STATE_DB", 0, False, scope)
        table_factory.assert_called_once_with(state_db, "PORT_TABLE")
        table.hget.assert_called_once_with("Ethernet0", "supported_speeds")

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry", mock.Mock(return_value=""))
    def test_port_config_update_validator_valid_speed_no_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"speed": "234"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="40000,30000"))
    def test_port_config_update_validator_invalid_speed_existing_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"speed": "xyz"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_valid_speed_existing_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"speed": "234"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.is_chassis", mock.MagicMock(return_value=True))
    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_invalid_speed_for_chassis(self):
        # 235 is in supported speeds, but for chassis, skip speed validation
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"speed": 235}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.is_chassis", mock.MagicMock(return_value=False))
    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_valid_speed_for_nonchassis(self):
        # 234 is not in supported speeds, but for chassis, skip speed validation
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"speed": 234}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.is_chassis", mock.MagicMock(return_value=False))
    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_invalid_speed_for_nonchassis(self):
        # 235 is not in supported speeds, but for chassis, skip speed validation
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"speed": 235}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_valid_speed_existing_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3/speed", "op": "add", "value": "234"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_invalid_speed_existing_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3/speed", "op": "add", "value": "235"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_invalid_speed_existing_state_db_nested(self):
        patch_element = {
            "path": "/PORT",
            "op": "add",
            "value": {"Ethernet3": {"alias": "Eth0", "speed": "235"}}
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_valid_speed_existing_state_db_nested(self):
        patch_element = {
            "path": "/PORT",
            "op": "add",
            "value": {
                "Ethernet3": {"alias": "Eth0", "speed": "234"},
                "Ethernet4": {"alias": "Eth4", "speed": "234"}
            }
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="123,234"))
    def test_port_config_update_validator_invalid_speed_existing_state_db_nested_2(self):
        patch_element = {
            "path": "/PORT",
            "op": "add",
            "value": {
                "Ethernet3": {"alias": "Eth0", "speed": "234"},
                "Ethernet4": {"alias": "Eth4", "speed": "236"}
            }
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    def test_port_config_update_validator_remove(self):
        patch_element = {"path": "/PORT/Ethernet3", "op": "remove"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_invalid_fec_existing_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3/fec", "op": "add", "value": "asf"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_invalid_fec_existing_state_db_nested(self):
        patch_element = {
            "path": "/PORT",
            "op": "add",
            "value": {
                "Ethernet3": {"alias": "Eth0", "fec": "none"},
                "Ethernet4": {"alias": "Eth4", "fec": "fs"}
            }
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_valid_fec_existing_state_db_nested(self):
        patch_element = {
            "path": "/PORT",
            "op": "add",
            "value": {"Ethernet3": {"alias": "Eth0", "fec": "fc"}}
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_valid_fec_existing_state_db_nested_2(self):
        patch_element = {
            "path": "/PORT",
            "op": "add",
            "value": {
                "Ethernet3": {"alias": "Eth0", "fec": "rs"},
                "Ethernet4": {"alias": "Eth4", "fec": "fc"}
            }
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_valid_fec_existing_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3/fec", "op": "add", "value": "rs"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value=""))
    def test_port_config_update_validator_valid_fec_no_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"fec": "rs"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value=""))
    def test_port_config_update_validator_invalid_fec_no_state_db(self):
        patch_element = {"path": "/PORT/Ethernet3/fec", "op": "add", "value": "rsf"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("sonic_py_common.device_info.is_chassis", mock.MagicMock(return_value=True))
    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_invalid_fec_for_chassis(self):
        # "rsf" is not in supported fecs, but for chassis, skip fec validation
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"fec": "rsf"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.is_chassis", mock.MagicMock(return_value=False))
    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_valid_fec_for_nonchassis(self):
        # "rs" is in supported fecs; on non-chassis the normal validation should pass it
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"fec": "rs"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.is_chassis", mock.MagicMock(return_value=False))
    @patch("generic_config_updater.field_operation_validators.read_statedb_entry",
           mock.Mock(return_value="rs, fc"))
    def test_port_config_update_validator_invalid_fec_for_nonchassis(self):
        # "rsf" is not in supported fecs; on non-chassis the normal validation must reject it
        patch_element = {"path": "/PORT/Ethernet3", "op": "add", "value": {"fec": "rsf"}}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                port_config_update_validator(scope, patch_element) is False

    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="unknown"))
    def test_rdma_config_update_validator_unknown_asic(self):
        patch_element = {
            "path": "/PFC_WD/Ethernet4/restoration_time",
            "op": "replace",
            "value": "234234"
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is False

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="td3"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"BUFFER_POOL": {"validator_data": {
        "rdma_config_update_validator": {"Shared/headroom pool size changes": {"fields": [
            "ingress_lossless_pool/xoff", "ingress_lossless_pool/size", "egress_lossy_pool/size"
        ], "operations": ["replace"], "platforms": {"td3": "20221100"}}}}}}}'''))
    def test_rdma_config_update_validator_td3_asic_invalid_version(self):
        patch_element = {
            "path": "/BUFFER_POOL/ingress_lossless_pool/xoff",
            "op": "replace",
            "value": "234234"
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is False

    @pytest.mark.parametrize(
        "field,value,op", [
            pytest.param("xoff", "1000", "replace"),
            pytest.param("dynamic_th", "0", "replace"),
            pytest.param("packet_discard_action", "trim", "add"),
            pytest.param("packet_discard_action", "drop", "replace")
        ]
    )
    @pytest.mark.parametrize(
        "asic", [
            "spc4",
            "spc5",
            "th5"
        ]
    )
    @pytest.mark.parametrize(
        "scope", [
            "localhost",
            "asic0"
        ]
    )
    def test_buffer_profile_config_update_validator(self, scope, asic, field, value, op):
        patch_element = {
            "path": "/BUFFER_PROFILE/sample_profile/{}".format(field),
            "op": op,
            "value": value
        }

        with (
            patch(
                "generic_config_updater.field_operation_validators.get_asic_name",
                return_value=asic
            ),
            patch(
                "sonic_py_common.device_info.get_sonic_version_info",
                return_value={"build_version": "SONiC.20241200"}
            )
        ):
            assert fov.buffer_profile_config_update_validator(scope, patch_element) is True

    def test_buffer_profile_config_update_validator_object_level_remove(self):
        """Test that object-level remove operations are allowed (fixes rollback issue)"""
        patch_element = {
            "path": "/BUFFER_PROFILE/pg_lossless_40000_5m_profile",
            "op": "remove"
        }

        # Object-level remove should be allowed without ASIC/version validation
        assert fov.buffer_profile_config_update_validator("localhost", patch_element) is True

    def test_buffer_profile_config_update_validator_object_level_add(self):
        """Test that object-level add operations are allowed"""
        patch_element = {
            "path": "/BUFFER_PROFILE/new_profile",
            "op": "add",
            "value": {"size": "1024", "pool": "ingress_lossless_pool"}
        }

        # Object-level add should be allowed
        assert fov.buffer_profile_config_update_validator("localhost", patch_element) is True

    def test_buffer_profile_config_update_validator_object_level_unsupported_op(self):
        """Test that unsupported operations on object-level are denied"""
        patch_element = {
            "path": "/BUFFER_PROFILE/my_profile",
            "op": "move",  # Unsupported operation
            "from": "/BUFFER_PROFILE/old_profile"
        }

        assert fov.buffer_profile_config_update_validator("localhost", patch_element) is False

    def test_buffer_profile_config_update_validator_field_level_uses_existing_validation(self):
        """Test that field-level operations use existing validation logic"""
        patch_element = {
            "path": "/BUFFER_PROFILE/my_profile/dynamic_th",
            "op": "replace",
            "value": "2"
        }

        # Mock the existing validation to return True
        with patch("generic_config_updater.field_operation_validators.rdma_config_update_validator_common",
                   return_value=True):
            assert fov.buffer_profile_config_update_validator("localhost", patch_element) is True

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"PFC_WD": {"validator_data": {
        "rdma_config_update_validator": {"PFCWD enable/disable": {"fields": [
            "detection_time", "action"
        ], "operations": ["remove", "replace", "add"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_valid_version_remove(self):
        patch_element = {"path": "/PFC_WD/Ethernet8/detection_time", "op": "remove"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"PFC_WD": {"validator_data": {
        "rdma_config_update_validator": {"PFCWD enable/disable": {"fields": [
            "detection_time", "restoration_time", "action"
        ], "operations": ["remove", "replace", "add"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_valid_version_add_pfcwd(self):
        patch_element = {
            "path": "/PFC_WD/Ethernet8",
            "op": "add",
            "value": {
                "action": "drop",
                "detection_time": "300",
                "restoration_time": "200"
            }
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"PFC_WD": {"validator_data": {
        "rdma_config_update_validator": {"PFCWD enable/disable": {"fields": [
            "detection_time", "action", ""
        ], "operations": ["remove", "replace", "add"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_valid_version(self):
        patch_element = {"path": "/PFC_WD/Ethernet8", "op": "remove"}
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"BUFFER_POOL": {"validator_data": {
        "rdma_config_update_validator": {"Shared/headroom pool size changes": {"fields": [
            "ingress_lossless_pool/xoff", "egress_lossy_pool/size"
        ], "operations": ["replace"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_invalid_op(self):
        patch_element = {
            "path": "/BUFFER_POOL/ingress_lossless_pool/xoff",
            "op": "remove"
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is False

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"PFC_WD": {"validator_data": {
        "rdma_config_update_validator": {"PFCWD enable/disable": {"fields": [
            "detection_time", "action"
        ], "operations": ["remove", "replace", "add"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_other_field(self):
        patch_element = {
            "path": "/PFC_WD/Ethernet8/other_field",
            "op": "add",
            "value": "sample_value"
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is False

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"PFC_WD": {"validator_data": {
        "rdma_config_update_validator": {"PFCWD enable/disable": {"fields": [
            "restoration_time", "detection_time", "action", "global/poll_interval", "pfc_stat_history"
        ], "operations": ["remove", "replace", "add"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_pfc_stat_history(self):
        patch_element = {
            "path": "/PFC_WD/Ethernet8/pfc_stat_history",
            "op": "replace",
            "value": "enable"
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is True

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "SONiC.20220530"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='''{"tables": {"PFC_WD": {"validator_data": {
        "rdma_config_update_validator": {"PFCWD enable/disable": {"fields": [
            "restoration_time", "detection_time", "action", "global/poll_interval", "pfc_stat_history"
        ], "operations": ["remove", "replace", "add"], "platforms": {"spc1": "20181100"}}}}}}}'''))
    def test_rdma_config_update_validator_spc_asic_add_pfcwd_global_poll_interval(self):
        patch_element = {
            "path": "/PFC_WD/GLOBAL",
            "op": "add",
            "value": {"POLL_INTERVAL": "200"}
        }
        for scope in ["localhost", "asic0"]:
            assert generic_config_updater.field_operation_validators.\
                rdma_config_update_validator(scope, patch_element) is True

    def test_validate_field_operation_illegal__pfcwd(self):
        old_config = {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "60"}}}
        target_config = {"PFC_WD": {"GLOBAL": {}}}
        config_wrapper = gu_common.ConfigWrapper()
        pytest.raises(
            gu_common.IllegalPatchOperationError,
            config_wrapper.validate_field_operation,
            old_config,
            target_config
        )

    @pytest.mark.parametrize("old_config, target_config, refused_fields", [
        # GLOBAL row added, by a patch or by a replace/rollback to a config that has it
        ({"PFC_WD": {"Ethernet0": {"action": "drop"}}},
         {"PFC_WD": {"Ethernet0": {"action": "drop"}, "GLOBAL": {"POLL_INTERVAL": "100"}}},
         "POLL_INTERVAL"),
        # PFC_WD table added with a GLOBAL row
        ({},
         {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "100"}}},
         "POLL_INTERVAL"),
        # field changed in an existing GLOBAL row
        ({"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200"}}},
         {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "100"}}},
         "POLL_INTERVAL"),
        # field added to an existing GLOBAL row
        ({"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200"}}},
         {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200", "BIG_RED_SWITCH": "enable"}}},
         "BIG_RED_SWITCH"),
        # GLOBAL row added with two fields: both named, sorted
        ({},
         {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "100", "BIG_RED_SWITCH": "enable"}}},
         "BIG_RED_SWITCH, POLL_INTERVAL"),
    ])
    @pytest.mark.parametrize("mechanism", ["HARDWARE", "hardware"])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_global_refused(self, old_config, target_config, refused_fields,
                                                              mechanism):
        config_wrapper = gu_common.ConfigWrapper(scope="asic0")
        with patch("generic_config_updater.field_operation_validators.read_statedb_entry",
                   return_value=mechanism) as read_statedb_entry:
            with pytest.raises(gu_common.IllegalPatchOperationError) as err:
                config_wrapper.validate_field_operation(old_config, target_config)
        assert str(err.value) == \
            "PFC_WD|GLOBAL {} is not supported with hardware based PFC watchdog".format(refused_fields)
        read_statedb_entry.assert_called_once_with("asic0", "PFC_WD_STATE_TABLE", "PFC_WD", "RECOVERY_MECHANISM")

    @pytest.mark.parametrize("mechanism", ["SOFTWARE", "", None])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_sw_pfcwd_global_allowed(self, mechanism):
        old_config = {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200"}}}
        target_config = {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "100", "BIG_RED_SWITCH": "enable"}}}
        config_wrapper = gu_common.ConfigWrapper(scope="asic0")
        with patch("generic_config_updater.field_operation_validators.read_statedb_entry",
                   return_value=mechanism) as read_statedb_entry:
            config_wrapper.validate_field_operation(old_config, target_config)
        read_statedb_entry.assert_called_once_with("asic0", "PFC_WD_STATE_TABLE", "PFC_WD", "RECOVERY_MECHANISM")

    @pytest.mark.parametrize("old_config, target_config", [
        # existing GLOBAL row kept unchanged
        ({"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200"}, "Ethernet0": {"action": "drop"}}},
         {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200"}, "Ethernet0": {"action": "forward"}}}),
        # field removed from an existing GLOBAL row
        ({"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200", "BIG_RED_SWITCH": "enable"}}},
         {"PFC_WD": {"GLOBAL": {"POLL_INTERVAL": "200"}}}),
        # no PFC_WD change
        ({"PORT": {"Ethernet0": {"mtu": "9100"}}},
         {"PORT": {"Ethernet0": {"mtu": "9000"}}}),
    ])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_global_untouched(self, old_config, target_config):
        config_wrapper = gu_common.ConfigWrapper()
        with patch("generic_config_updater.field_operation_validators.read_statedb_entry",
                   return_value="HARDWARE") as read_statedb_entry:
            config_wrapper.validate_field_operation(old_config, target_config)
        read_statedb_entry.assert_not_called()

    HW_PFCWD_STATE = {"RECOVERY_MECHANISM": "HARDWARE", "DETECTION_TIME_MIN": "1", "DETECTION_TIME_MAX": "1500",
                      "RESTORATION_TIME_MIN": "100", "RESTORATION_TIME_MAX": "1000"}
    STATEDB = "generic_config_updater.field_operation_validators.read_statedb_fields"
    OLD_ROW = {"action": "drop", "detection_time": "200", "restoration_time": "200"}

    @pytest.mark.parametrize("target_row, refused", [
        ({"detection_time": "2000"}, "Ethernet0 detection_time 2000 ms " + HW_DETECTION_OUTSIDE),
        ({"detection_time": "1501"}, "Ethernet0 detection_time 1501 ms " + HW_DETECTION_OUTSIDE),
        ({"restoration_time": "1001"},
         "Ethernet0 restoration_time 1001 ms " + HW_RESTORATION_OUTSIDE),
        ({"restoration_time": "99"}, "Ethernet0 restoration_time 99 ms " + HW_RESTORATION_OUTSIDE),
        ({"detection_time": "2000", "restoration_time": "1500"},
         "Ethernet0 detection_time 2000 ms " + HW_DETECTION_OUTSIDE + "; "
         "Ethernet0 restoration_time 1500 ms " + HW_RESTORATION_OUTSIDE),
        # read as orchagent reads it: a leading 0 is octal, 0x is hex
        ({"restoration_time": "0120"},
         "Ethernet0 restoration_time 0120 (80 ms) " + HW_RESTORATION_OUTSIDE),
        ({"detection_time": "0x7d0"},
         "Ethernet0 detection_time 0x7d0 (2000 ms) " + HW_DETECTION_OUTSIDE),
        # a JSON number
        ({"detection_time": 2000}, "Ethernet0 detection_time 2000 ms " + HW_DETECTION_OUTSIDE),
        # orchagent cannot read these as numbers and refuses the row
        ({"detection_time": "abc"}, "Ethernet0 detection_time \"abc\" is not a number orchagent reads"),
        ({"detection_time": "2000ms"}, "Ethernet0 detection_time \"2000ms\" is not a number orchagent reads"),
        ({"detection_time": "08000"}, "Ethernet0 detection_time \"08000\" is not a number orchagent reads"),
        ({"detection_time": "0800"}, "Ethernet0 detection_time \"0800\" is not a number orchagent reads"),
        ({"restoration_time": "200 "}, "Ethernet0 restoration_time \"200 \" is not a number orchagent reads"),
    ])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_refused(self, target_row, refused):
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, **target_row)}}
        config_wrapper = gu_common.ConfigWrapper(scope="asic0")
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE)) as read_state:
            with pytest.raises(gu_common.IllegalPatchOperationError) as err:
                config_wrapper.validate_field_operation(old_config, target_config)
        assert str(err.value) == "PFC_WD: {}".format(refused)
        read_state.assert_called_once_with("asic0", "PFC_WD_STATE_TABLE", "PFC_WD")

    @pytest.mark.parametrize("old_config, target_config, refused", [
        # a row added by a patch, or by a replace/rollback to a config that has it
        ({"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "200"}}},
         {"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "200"},
                     "Ethernet8": {"action": "drop", "detection_time": "5000"}}},
         "Ethernet8 detection_time 5000 ms " + HW_DETECTION_OUTSIDE),
        # orchagent re-reads the whole row on any change, so a saved bad timer is checked then
        ({"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "2000"}}},
         {"PFC_WD": {"Ethernet0": {"action": "forward", "detection_time": "2000"}}},
         "Ethernet0 detection_time 2000 ms " + HW_DETECTION_OUTSIDE),
        # fixing one timer leaves the other out of range
        ({"PFC_WD": {"Ethernet0": {"detection_time": "2000", "restoration_time": "1500"}}},
         {"PFC_WD": {"Ethernet0": {"detection_time": "1000", "restoration_time": "1500"}}},
         "Ethernet0 restoration_time 1500 ms " + HW_RESTORATION_OUTSIDE),
    ])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_refused_row(self, old_config, target_config, refused):
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE)):
            with pytest.raises(gu_common.IllegalPatchOperationError) as err:
                config_wrapper.validate_field_operation(old_config, target_config)
        assert str(err.value) == "PFC_WD: {}".format(refused)

    @pytest.mark.parametrize("state, target_row", [
        # inside the range, at each bound
        (HW_PFCWD_STATE, {"detection_time": "1500", "restoration_time": "1000"}),
        (HW_PFCWD_STATE, {"detection_time": "100", "restoration_time": "100"}),
        (HW_PFCWD_STATE, {"detection_time": 1500}),
        # orchagent reads "02000" as octal 1024, which is in range
        (HW_PFCWD_STATE, {"detection_time": "02000"}),
        # software watchdog: orchagent checks its own fixed range
        (dict(HW_PFCWD_STATE, RECOVERY_MECHANISM="SOFTWARE"), {"detection_time": "2000"}),
        ({}, {"detection_time": "2000"}),
        # a range the SAI did not publish (a maximum of 0, or a limit missing) is not checked
        (dict(HW_PFCWD_STATE, DETECTION_TIME_MAX="0"), {"detection_time": "2000"}),
        ({k: v for k, v in HW_PFCWD_STATE.items() if k != "RESTORATION_TIME_MIN"}, {"restoration_time": "1500"}),
        ({"RECOVERY_MECHANISM": "HARDWARE"}, {"detection_time": "2000", "restoration_time": "1500"}),
    ])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_allowed(self, state, target_row):
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, **target_row)}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(state)):
            config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize("state, refused", [
        # orchagent refuses a value it cannot read whatever the SAI publishes
        ({"RECOVERY_MECHANISM": "HARDWARE"}, True),
        # the software watchdog is not checked
        ({"RECOVERY_MECHANISM": "SOFTWARE"}, False),
    ])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_unreadable(self, state, refused):
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, detection_time="0900")}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(state)):
            if refused:
                with pytest.raises(gu_common.IllegalPatchOperationError) as err:
                    config_wrapper.validate_field_operation(old_config, target_config)
                assert str(err.value) == \
                    'PFC_WD: Ethernet0 detection_time "0900" is not a number orchagent reads'
            else:
                config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize("value", ["2000", "1500", "0120", "0144", "02000", "0x7d0", "0x5dc", "99"])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_agrees_with_boot_fix(self, value):
        """GCU refuses a timer exactly when the boot-time range fix would rewrite it."""
        from pfcwd import hw_range
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_row = dict(self.OLD_ROW, detection_time=value)
        target_config = {"PFC_WD": {"Ethernet0": target_row}}
        limits = hw_range.parse_hw_recovery_limits(self.HW_PFCWD_STATE)
        fixed = bool(hw_range.hw_range_updates({"Ethernet0": target_row}, limits))
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE)):
            if fixed:
                with pytest.raises(gu_common.IllegalPatchOperationError):
                    config_wrapper.validate_field_operation(old_config, target_config)
            else:
                config_wrapper.validate_field_operation(old_config, target_config)

    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_back_in_range(self):
        old_config = {"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "2000"}}}
        target_config = {"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "1000"}}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE)):
            config_wrapper.validate_field_operation(old_config, target_config)

    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_statedb_error_aborts(self):
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, detection_time="400")}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, side_effect=RuntimeError("STATE_DB unreachable")):
            with pytest.raises(RuntimeError):
                config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize("old_config, target_config", [
        # a saved row already out of range, left unchanged, does not block another change
        ({"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "2000"}},
          "PORT": {"Ethernet0": {"mtu": "9100"}}},
         {"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "2000"}},
          "PORT": {"Ethernet0": {"mtu": "9000"}}}),
        ({"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "2000"},
                     "Ethernet8": {"action": "drop"}}},
         {"PFC_WD": {"Ethernet0": {"action": "drop", "detection_time": "2000"},
                     "Ethernet8": {"action": "forward"}}}),
        # a timer removed, leaving no timer in the row
        ({"PFC_WD": {"Ethernet0": {"action": "drop", "restoration_time": "1500"}}},
         {"PFC_WD": {"Ethernet0": {"action": "drop"}}}),
        # a whole row removed
        ({"PFC_WD": {"Ethernet0": {"detection_time": "2000"}, "Ethernet8": {"detection_time": "200"}}},
         {"PFC_WD": {"Ethernet8": {"detection_time": "200"}}}),
    ])
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_untouched(self, old_config, target_config):
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE)) as read_state:
            config_wrapper.validate_field_operation(old_config, target_config)
        read_state.assert_not_called()

    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_min_zero_checked(self):
        """A minimum of 0 is a published range: sonic-pfcwd.yang's minimum then applies."""
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, restoration_time="1500")}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE, RESTORATION_TIME_MIN="0")):
            with pytest.raises(gu_common.IllegalPatchOperationError) as err:
                config_wrapper.validate_field_operation(old_config, target_config)
        assert str(err.value) == \
            "PFC_WD: Ethernet0 restoration_time 1500 ms is outside 100-1000 ms (hardware 0-1000 ms, " \
            "sonic-pfcwd.yang 100-60000 ms)"

    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_no_common_value(self):
        """A hardware range outside sonic-pfcwd.yang's leaves no value to set, and the message says so."""
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, detection_time="80")}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE, DETECTION_TIME_MAX="50")):
            with pytest.raises(gu_common.IllegalPatchOperationError) as err:
                config_wrapper.validate_field_operation(old_config, target_config)
        assert str(err.value) == ("PFC_WD: Ethernet0 detection_time 80 ms: no value is in both the hardware "
                                  "range 1-50 ms and sonic-pfcwd.yang's 100-5000 ms")

    @pytest.mark.parametrize("found, fields, expected", [
        (True, (("RECOVERY_MECHANISM", "HARDWARE"), ("DETECTION_TIME_MAX", "1500")),
         {"RECOVERY_MECHANISM": "HARDWARE", "DETECTION_TIME_MAX": "1500"}),
        (False, (), {}),
    ])
    def test_read_statedb_fields(self, found, fields, expected):
        table = mock.Mock()
        table.get.return_value = (found, fields)
        with patch("generic_config_updater.field_operation_validators.swsscommon.DBConnector") as connector, \
                patch("generic_config_updater.field_operation_validators.swsscommon.Table",
                      return_value=table) as table_class:
            assert fov.read_statedb_fields("asic0", "PFC_WD_STATE_TABLE", "PFC_WD") == expected
        connector.assert_called_once_with("STATE_DB", fov.REDIS_TIMEOUT_MSECS, False, "asic0")
        table_class.assert_called_once_with(connector.return_value, "PFC_WD_STATE_TABLE")
        table.get.assert_called_once_with("PFC_WD")

    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch("builtins.open", mock_open(read_data='{"tables": {}}'))
    def test_validate_field_operation_hw_pfcwd_timer_no_hw_range_module(self):
        """The standalone sonic-gcu wheel on a host without pfcwd/hw_range.py logs and skips the check."""
        old_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW)}}
        target_config = {"PFC_WD": {"Ethernet0": dict(self.OLD_ROW, detection_time="2000")}}
        config_wrapper = gu_common.ConfigWrapper()
        with patch.dict("sys.modules", {"pfcwd": None}), \
                patch(self.STATEDB, return_value=dict(self.HW_PFCWD_STATE)) as read_state, \
                patch.object(gu_common.TitledLogger, "log_warning") as log_warning:
            config_wrapper.validate_field_operation(old_config, target_config)
        read_state.assert_not_called()
        log_warning.assert_called_once()

    @patch("sonic_py_common.device_info.get_sonic_version_info",
           mock.Mock(return_value={"build_version": "20241211.49"}))
    @patch("generic_config_updater.field_operation_validators.get_asic_name",
           mock.Mock(return_value="spc1"))
    @patch("os.path.exists", mock.Mock(return_value=True))
    @patch(
        "builtins.open",
        mock_open(
            read_data=(
                '{"tables": {"BUFFER_POOL": {'
                '"field_operation_validators": ['
                '"generic_config_updater.field_operation_validators.rdma_config_update_validator"'
                '], "validator_data": {"rdma_config_update_validator": {"Blocked ops": '
                '{"fields": ["ingress_lossless_pool/xoff", '
                '"ingress_lossless_pool/size", "egress_lossy_pool/size"], '
                '"operations": [], "platforms": {"spc1": "20181100"}}}}}}}'
            )
        )
    )
    def test_validate_field_operation_illegal__buffer_pool(self):
        old_config = {
            "BUFFER_POOL": {
                "ingress_lossless_pool": {"xoff": "1000"}
            }
        }
        target_config = {
            "BUFFER_POOL": {
                "ingress_lossless_pool": {"xoff": "2000"}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        pytest.raises(
            gu_common.IllegalPatchOperationError,
            config_wrapper.validate_field_operation,
            old_config,
            target_config
        )

    def test_validate_field_operation_legal__rm_loopback1(self):
        old_config = {
            "LOOPBACK_INTERFACE": {
                "Loopback0": {},
                "Loopback0|10.1.0.32/32": {},
                "Loopback1": {},
                "Loopback1|10.1.0.33/32": {}
            }
        }
        target_config = {
            "LOOPBACK_INTERFACE": {
                "Loopback0": {},
                "Loopback0|10.1.0.32/32": {}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_illegal__rm_loopback0(self):
        old_config = {
            "LOOPBACK_INTERFACE": {
                "Loopback0": {},
                "Loopback0|10.1.0.32/32": {},
                "Loopback1": {},
                "Loopback1|10.1.0.33/32": {}
            }
        }
        target_config = {
            "LOOPBACK_INTERFACE": {
                "Loopback1": {},
                "Loopback1|10.1.0.33/32": {}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        pytest.raises(
            gu_common.IllegalPatchOperationError,
            config_wrapper.validate_field_operation,
            old_config,
            target_config
        )

    def test_validate_field_operation_buffer_queue_replace_profile(self):
        old_config = {
            "BUFFER_QUEUE": {
                "Ethernet0|3": {"profile": "ingress_lossless_profile"}
            }
        }
        target_config = {
            "BUFFER_QUEUE": {
                "Ethernet0|3": {"profile": "ingress_lossless_profile_new"}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_buffer_queue_add_profile(self):
        old_config = {"BUFFER_QUEUE": {}}
        target_config = {
            "BUFFER_QUEUE": {
                "Ethernet0|4": {"profile": "ingress_lossless_profile"}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_buffer_queue_remove_entry(self):
        old_config = {
            "BUFFER_QUEUE": {
                "Ethernet0|5": {"profile": "ingress_lossless_profile"}
            }
        }
        target_config = {"BUFFER_QUEUE": {}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_buffer_pg_replace_profile(self):
        old_config = {
            "BUFFER_PG": {
                "Ethernet0|3-4": {"profile": "pg_lossless_40000_5m_profile"}
            }
        }
        target_config = {
            "BUFFER_PG": {
                "Ethernet0|3-4": {"profile": "pg_lossless_40000_10m_profile"}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_buffer_pg_add_profile(self):
        old_config = {"BUFFER_PG": {}}
        target_config = {
            "BUFFER_PG": {
                "Ethernet0|5-6": {"profile": "pg_lossless_40000_5m_profile"}
            }
        }
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_buffer_pg_remove_entry(self):
        old_config = {
            "BUFFER_PG": {
                "Ethernet0|7": {"profile": "pg_lossless_40000_5m_profile"}
            }
        }
        target_config = {"BUFFER_PG": {}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize(
        "field,old_value,new_value,op", [
            ("ecn", "ecn_all", "ecn_green", "replace"),
            ("green_drop_probability", "5", "6", "replace"),
            ("green_max_threshold", "136200192", "136200193", "replace"),
            ("green_min_threshold", "136200192", "136200193", "replace"),
            ("red_drop_probability", "5", "6", "replace"),
            ("red_max_threshold", "282624", "282625", "replace"),
            ("red_min_threshold", "166912", "166913", "replace"),
            ("wred_green_enable", "false", "true", "replace"),
            ("wred_red_enable", "false", "true", "replace"),
            ("wred_yellow_enable", "false", "true", "replace"),
            ("yellow_drop_probability", "5", "6", "replace"),
            ("yellow_max_threshold", "282624", "282625", "replace"),
            ("yellow_min_threshold", "166912", "166913", "replace")
        ]
    )
    def test_validate_field_operation_wred_profile_replace(self, field, old_value, new_value, op):
        old_config = {"WRED_PROFILE": {"AZURE_LOSSY": {field: old_value}}}
        target_config = {"WRED_PROFILE": {"AZURE_LOSSY": {field: new_value}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize(
        "field,value", [
            ("green_min_threshold", "1200"),
            ("yellow_max_threshold", "2400"),
            ("red_min_threshold", "3200"),
            ("green_drop_probability", "10"),
            ("wred_green_enable", "true"),
            ("wred_yellow_enable", "true"),
            ("wred_red_enable", "true")
        ]
    )
    def test_validate_field_operation_wred_profile_add(self, field, value):
        old_config = {"WRED_PROFILE": {"AZURE_LOSSY": {}}}
        target_config = {"WRED_PROFILE": {"AZURE_LOSSY": {field: value}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize(
        "table", [
            "BUFFER_PORT_EGRESS_PROFILE_LIST",
            "BUFFER_PORT_INGRESS_PROFILE_LIST"
        ]
    )
    def test_validate_field_operation_buffer_port_profile_list_add(self, table):
        old_config = {table: {"Ethernet0": {}}}
        target_config = {table: {"Ethernet0": {"profile_list": "AZURE_PROFILE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize(
        "table", [
            "BUFFER_PORT_EGRESS_PROFILE_LIST",
            "BUFFER_PORT_INGRESS_PROFILE_LIST"
        ]
    )
    def test_validate_field_operation_buffer_port_profile_list_replace(self, table):
        old_config = {table: {"Ethernet0": {"profile_list": "AZURE_PROFILE"}}}
        target_config = {table: {"Ethernet0": {"profile_list": "NEW_PROFILE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize(
        "table", [
            "BUFFER_PORT_EGRESS_PROFILE_LIST",
            "BUFFER_PORT_INGRESS_PROFILE_LIST"
        ]
    )
    def test_validate_field_operation_buffer_port_profile_list_remove(self, table):
        old_config = {table: {"Ethernet0": {"profile_list": "AZURE_PROFILE"}}}
        target_config = {table: {"Ethernet0": {}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_queue_scheduler_replace(self):
        old_config = {"QUEUE": {"Ethernet0|0": {"scheduler": "sched0"}}}
        target_config = {"QUEUE": {"Ethernet0|0": {"scheduler": "sched1"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_queue_wred_profile_add(self):
        old_config = {"QUEUE": {"Ethernet0|1": {}}}
        target_config = {"QUEUE": {"Ethernet0|1": {"wred_profile": "WRED_PROFILE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_queue_wred_profile_replace(self):
        old_config = {"QUEUE": {"Ethernet0|1": {"wred_profile": "WRED_PROFILE"}}}
        target_config = {"QUEUE": {"Ethernet0|1": {"wred_profile": "WRED_PROFILE_NEW"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    @pytest.mark.parametrize(
        "field,new_value", [
            ("dscp_to_tc_map", "AZURE"),
            ("tc_to_pg_map", "AZURE"),
            ("tc_to_queue_map", "AZURE")
        ]
    )
    def test_validate_field_operation_port_qos_map_replace(self, field, new_value):
        old_config = {"PORT_QOS_MAP": {"Ethernet0": {field: "DEFAULT"}}}
        target_config = {"PORT_QOS_MAP": {"Ethernet0": {field: new_value}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_port_qos_map_tc_to_dscp_add(self):
        old_config = {"PORT_QOS_MAP": {"Ethernet0": {}}}
        target_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_dscp_map": "AZURE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_port_qos_map_tc_to_dscp_replace(self):
        old_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_dscp_map": "DEFAULT"}}}
        target_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_dscp_map": "AZURE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_port_qos_map_dscp_to_tc_replace(self):
        old_config = {"PORT_QOS_MAP": {"Ethernet0": {"dscp_to_tc_map": "DEFAULT"}}}
        target_config = {"PORT_QOS_MAP": {"Ethernet0": {"dscp_to_tc_map": "AZURE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_port_qos_map_tc_to_pg_replace(self):
        old_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_pg_map": "DEFAULT"}}}
        target_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_pg_map": "AZURE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_port_qos_map_tc_to_queue_replace(self):
        old_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_queue_map": "DEFAULT"}}}
        target_config = {"PORT_QOS_MAP": {"Ethernet0": {"tc_to_queue_map": "AZURE"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

    def test_validate_field_operation_scheduler_weight_replace(self):
        old_config = {"SCHEDULER": {"scheduler.0": {"weight": "10", "type": "DWRR"}}}
        target_config = {"SCHEDULER": {"scheduler.0": {"weight": "20", "type": "DWRR"}}}
        config_wrapper = gu_common.ConfigWrapper()
        config_wrapper.validate_field_operation(old_config, target_config)

class TestGetAsicName(unittest.TestCase):

    def _get_asic_name_for_hwsku(self, asic_type, hwsku, returncode=0, stderr=""):
        with patch('sonic_py_common.device_info.get_sonic_version_info',
                   return_value={'asic_type': asic_type}), \
                patch('subprocess.Popen') as mock_popen:
            mock_popen.return_value.communicate.return_value = (hwsku, stderr)
            mock_popen.return_value.returncode = returncode
            return fov.get_asic_name()

    def test_get_asic_hwsku_read_failure(self):
        with self.assertRaisesRegex(gu_common.GenericConfigUpdaterError, "rc=1.*read failed"):
            self._get_asic_name_for_hwsku('mellanox', 'Mellanox-SN5640-C512S2', returncode=1, stderr='read failed')
        with self.assertRaisesRegex(gu_common.GenericConfigUpdaterError, "empty HWSKU"):
            self._get_asic_name_for_hwsku('mellanox', ' \n')

    def test_get_asic_unmapped_hwsku(self):
        self.assertEqual(self._get_asic_name_for_hwsku('mellanox', 'Unmapped-SKU'), "unknown")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc1(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Mellanox-SN2700-D48C8", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc1")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc2(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["ACS-MSN3800", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc2")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc3(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Mellanox-SN4600C-C64", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc3")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc4(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["ACS-SN5600", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc4")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc1_a1(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Mellanox-SN2700-A1", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc1")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc5(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Mellanox-SN5640-C512S2", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc5")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_spc6(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'mellanox'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Mellanox-SN6600_LD-P64O128C2", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "spc6")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_th(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Force10-S6100", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "th")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_th2(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Arista-7260CX3-D108C8", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "th2")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_th3(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Nokia-IXR7220-H3", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "th3")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_th4(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Nokia-IXR7220-H4-64D", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "th4")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_th5(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        for hwsku in ["Nokia-IXR7220-H5-64D", "NH-4010", "NH-4010-128x400G-2x25G", "NH-4010-256x200G-2x25G",
                      "NH-4020", "NH-4020-128x400G-2x25G", "NH-4020-256x200G-2x25G"]:
            mock_popen.return_value.communicate.return_value = [hwsku, 0]
            self.assertEqual(fov.get_asic_name(), "th5")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_th6(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Nokia-IXR7220-H6-64", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "th6")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_td2(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Force10-S6000", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "td2")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_td3(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Arista-7050CX3-32S-C32", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "td3")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_td4(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Nokia-IXR7220-D4-36D", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "td4")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_j2cplus(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Nokia-IXR7250E-36x100G", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "j2c+")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_jr2(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Arista-7800R3-48CQ2-C48", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "jr2")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_q2cplus(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        mock_popen.return_value.communicate.return_value = ["Nokia-IXR7250-X1B", 0]
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "q2c+")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_q3d(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'broadcom'}
        mock_popen.return_value = mock.Mock(returncode=0)
        for hwsku in ["Arista-7280R4-32QF-32DF-64O", "NH-5010-F-O64", "NH-5010-F-O32-C32"]:
            mock_popen.return_value.communicate.return_value = [hwsku, 0]
            self.assertEqual(fov.get_asic_name(), "q3d")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    @patch('subprocess.Popen')
    def test_get_asic_cisco(self, mock_popen, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'cisco-8000'}
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "cisco-8000")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    def test_get_asic_cisco_short_name(self, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'cisco'}
        self.assertEqual(fov.get_asic_name(), "cisco")

    @patch('sonic_py_common.device_info.get_sonic_version_info')
    def test_get_asic_marvell_teralynx(self, mock_get_sonic_version_info):
        mock_get_sonic_version_info.return_value = {'asic_type': 'marvell-teralynx'}
        for scope in ["localhost", "asic0"]:
            self.assertEqual(fov.get_asic_name(), "marvell-teralynx")
