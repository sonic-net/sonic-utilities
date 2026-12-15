from contextlib import contextmanager
import json
import os
import sys
from unittest import mock

import pytest
from click.testing import CliRunner

from .cpoutil_test import shared_port_mapping  # noqa: F401


test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
sys.path.insert(0, modules_path)

import cpoutil.main as cpoutil  # noqa: E402
from cpoutil.mapping import CpoMapping  # noqa: E402
from cpoutil.mapping import (  # noqa: E402
    EXTERNAL_LASER_SOURCE,
    OPTICAL_ENGINE,
    PORT,
)
from sonic_platform_base.sonic_xcvr.api.public.elsfp import ElsfpApi  # noqa: E402
from sonic_platform_base.sonic_xcvr.fields import consts, elsfp_consts  # noqa: E402
from sonic_platform_base.sonic_xcvr.optoe_eeprom_rw import OptoeEepromReadWriteMixin  # noqa: E402


@pytest.fixture
def public_els_threshold_api():
    """Exercise the public aggregate API with decoded EEPROM register values."""
    cmis_thresholds = {}
    for field, values in (
            ("TEMP", (75.0, -5.0, 70.0, 0.0)),
            ("VOLTAGE", (3.6, 3.0, 3.5, 3.1)),
            ("RX_POWER", (2.0, 0.1, 1.0, 0.2)),
            ("TX_POWER", (2.0, 0.1, 1.0, 0.2)),
            ("TX_BIAS", (10.0, 1.0, 9.0, 2.0))):
        for limit, value in zip(("HIGH_ALARM", "LOW_ALARM", "HIGH_WARNING", "LOW_WARNING"), values):
            cmis_thresholds[getattr(consts, "{}_{}_FIELD".format(field, limit))] = value
    registers = {
        consts.THRESHOLDS_FIELD: cmis_thresholds,
        consts.TX_BIAS_SCALE: 1,
        elsfp_consts.BIAS_HIGH_ALARM: 0.1,
        elsfp_consts.BIAS_LOW_ALARM: 0.01,
        elsfp_consts.BIAS_HIGH_WARN: 0.09,
        elsfp_consts.BIAS_LOW_WARN: 0.02,
        elsfp_consts.OPT_POWER_HIGH_ALARM: 10.0,
        elsfp_consts.OPT_POWER_LOW_ALARM: 0.1,
        elsfp_consts.OPT_POWER_HIGH_WARN: 9.0,
        elsfp_consts.OPT_POWER_LOW_WARN: 0.2,
    }
    eeprom = mock.Mock()
    eeprom.read.side_effect = registers.__getitem__
    return ElsfpApi(eeprom)


CPO_DATA = {
    "devices": {
        "oe0": {
            "device_type": "optical_engine",
            "max_banks": 1,
            "asic_lanes": [
                1,
                2
            ]
        },
        "els0": {
            "device_type": "external_laser_source",
            "laser_to_asic_lane_mapping": {}
        }
    },
    "interfaces": {
        "Ethernet0": {
            "index": (1, 1),
            "lanes": (1, 2),
            "associated_devices": [
                {
                    "device_id": "oe0",
                    "bank": 0
                },
                {
                    "device_id": "els0"
                }
            ]
        }
    },
    "platform_data": {
        "interfaces": {
            "Ethernet0": {
                "laser_ids": [
                    0,
                    1
                ]
            }
        }
    }
}


class FakeApi:
    NUM_CHANNELS = 2

    def __init__(self):
        self.xcvr_eeprom = mock.Mock(mem_map=mock.Mock(bank=0))

    def get_lpmode(self):
        return False

    def get_module_state(self):
        return "ModuleReady"

    def get_module_temperature(self):
        return 53.125

    def get_rx_power(self):
        return [1.5238, 1.1324]

    def get_application_advertisement(self):
        return {
            1: {
                "host_electrical_interface_id": "400GAUI-4-L C2M (Annex 120G)",
                "module_media_interface_id": "400G-FR4/400GBASE-FR4 (Cl 151)",
                "host_lane_count": 4, "media_lane_count": 4,
                "host_lane_assignment_options": 17, "media_lane_assignment_options": 17,
            },
            2: {
                "host_electrical_interface_id": "CAUI-4 C2M (Annex 83E) with RS(528,514) FEC",
                "module_media_interface_id": "100G CWDM4 MSA Spec",
                "host_lane_count": 4, "media_lane_count": 4,
                "host_lane_assignment_options": 17, "media_lane_assignment_options": 17,
            },
        }

    def get_application(self, lane):
        return lane + 1

    def get_active_apsel_hostlane(self):
        return {"ActiveAppSelLane1": 2, "ActiveAppSelLane2": 1}

    def get_datapath_state(self):
        return {
            "DP1State": "DataPathActivated",
            "DP2State": "DataPathDeactivated",
        }

    def get_tx_disable(self):
        return [False, True]

    def get_transceiver_info(self):
        return {"manufacturer": "Example OE"}

    def get_transceiver_dom_real_value(self):
        return {"temperature": 71.25}

    def get_transceiver_threshold_info(self):
        return {"temphighalarm": 90.0}

    def get_elsfp_info(self):
        return {"manufacturer": "Example ELS"}

    def get_lane_count(self):
        return 2

    def get_elsfp_status(self):
        status = {
            "module_low_power_state": False,
            "interrupt_status": True,
        }
        if getattr(self, "els_module_state", None) is not None:
            status["module_state"] = self.els_module_state
        return status

    def get_per_lane_state(self):
        return {
            "Laser0State": "Active",
            "Laser1State": "Inactive",
            "Laser2State": "Active",
            "Laser3State": "Inactive",
        }

    def get_elsfp_dom_real_value(self):
        return {"temperature": 32.5, "voltage": 3.3}

    def get_elsfp_threshold_info(self):
        return {"temperature_alarm_high": 75.0}

    def get_per_lane_opt_power_monitor(self):
        return {
            "Laser0OpticalPowerMonitor": 9.1,
            "Laser1OpticalPowerMonitor": 70.8,
        }


class FakeCpo(cpoutil.CpoBase):
    def get_tx_disable(self):
        return self.api.get_tx_disable()

    def get_lpmode(self):
        return False

    def __init__(self):
        super().__init__(None, self, self)
        self.api = FakeApi()

    def get_api(self):
        return self.api

    def get_presence(self):
        return True

    def get_transceiver_info(self):
        return {"manufacturer": "Example OE"}

    def get_transceiver_dom_real_value(self):
        return {"temperature": 71.25}

    def get_transceiver_threshold_info(self):
        return {"temphighalarm": 90.0}


def invoke(command):
    with mock.patch("cpoutil.main.initialize_platform"):
        return CliRunner().invoke(cpoutil.cli, command)


def invoke_with_streams(command, capsys):
    with mock.patch("cpoutil.main.initialize_platform"), pytest.raises(SystemExit) as result:
        cpoutil.cli.main(command)
    return result.value.code, capsys.readouterr()


_OE_DOM_METHODS = (
    "get_transceiver_info",
    "get_transceiver_dom_real_value",
    "get_transceiver_threshold_info",
)
_ELS_DOM_METHODS = (
    "get_elsfp_info",
    "get_elsfp_dom_real_value",
    "get_elsfp_threshold_info",
)


def _counting_cpo(tag):
    """One port's CPO. DOM values identify this object so a shared read is visible."""
    cpo = FakeCpo()
    api = cpo.api
    api.get_transceiver_info = mock.Mock(return_value={"manufacturer": "OE {}".format(tag)})
    api.get_transceiver_dom_real_value = mock.Mock(return_value={"temperature": float(tag)})
    api.get_transceiver_threshold_info = mock.Mock(return_value={"temphighalarm": float(tag)})
    api.get_elsfp_info = mock.Mock(return_value={"manufacturer": "ELS {}".format(tag)})
    api.get_elsfp_dom_real_value = mock.Mock(return_value={"temperature": float(tag) + 0.5})
    api.get_elsfp_threshold_info = mock.Mock(return_value={"temperature_alarm_high": float(tag)})
    return cpo


def _install_dom_ports(specs):
    """Install one logical port per spec.

    A spec has name, physical, tag, oe, oe_bank, els, and an optional els_bank.
    Omitting els_bank leaves that laser source unbanked.
    """
    devices = {}
    interfaces = {}
    port_config = {}
    ports = {}
    for spec in specs:
        oe = devices.setdefault(spec["oe"], {"device_type": "optical_engine", "max_banks": 1})
        oe["max_banks"] = max(oe["max_banks"], spec["oe_bank"] + 1)
        devices.setdefault(spec["els"], {
            "device_type": "external_laser_source",
            "laser_to_asic_lane_mapping": {},
        })
        els_association = {"device_id": spec["els"]}
        if "els_bank" in spec:
            els_association["bank"] = spec["els_bank"]
            els = devices[spec["els"]]
            els["max_banks"] = max(els.get("max_banks", 1), spec["els_bank"] + 1)
        interfaces[spec["name"]] = {
            "index": [spec["physical"]],
            "lanes": [1, 2],
            "associated_devices": [
                {"device_id": spec["oe"], "bank": spec["oe_bank"]},
                els_association,
            ],
        }
        port_config[spec["name"]] = {"index": (spec["physical"],), "lanes": (1, 2)}
        cpo = _counting_cpo(spec["tag"])
        ports[spec["physical"]] = cpo
        spec["cpo"] = cpo
    cpoutil.cpo_mapping = CpoMapping(
        {"devices": devices, "interfaces": interfaces, "platform_data": {"interfaces": {}}},
        port_config,
    )
    cpoutil.current_port_config = port_config
    cpoutil.cpo_object_map = {
        OPTICAL_ENGINE: {},
        EXTERNAL_LASER_SOURCE: {},
        PORT: ports,
    }
    return specs


class TestDirectPlatformApiCommands(object):
    def setup_method(self):
        cpo = FakeCpo()
        self.cpo = cpo
        cpoutil.cpo_mapping = CpoMapping(CPO_DATA)
        cpoutil.current_port_config = {
            "Ethernet0": {"index": (1,), "lanes": (1, 2)},
            "Ethernet1": {"index": (1,), "lanes": (2,), "subport": "2"},
        }
        cpoutil.cpo_object_map = {
            OPTICAL_ENGINE: {"oe0": cpo},
            EXTERNAL_LASER_SOURCE: {"els0": cpo},
            PORT: {1: cpo},
        }

    def test_oe_status_calls_existing_xcvr_api(self):
        result = invoke(["show", "oe", "status", "0", "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output) == {"oe0": "ModuleReady"}

    def test_els_temperature_calls_public_elsfp_api(self):
        with mock.patch.object(self.cpo.api, "get_module_temperature", return_value=32.5):
            temperature = invoke([
                "show", "els", "temperature", "els0", "--json"
            ])
        assert json.loads(temperature.output) == {"els0": 32.5}

    def test_els_output_power_command_is_not_exposed(self):
        help_result = invoke(["show", "els", "--help"])
        assert help_result.exit_code == 0
        assert "output-power" not in help_result.output
        for suffix in (["0"], ["--help"]):
            result = invoke(["show", "els", "output-power"] + suffix)
            assert result.exit_code == 2
            assert "No such command 'output-power'" in result.output

    @pytest.mark.parametrize("value", [0.0, -5.5, 32.5])
    @pytest.mark.parametrize("index", [None, "0"])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_els_temperature_uses_module_api_without_dom(self, value, index, json_output):
        args = ["show", "els", "temperature"]
        if index is not None:
            args.append(index)
        if json_output:
            args.append("--json")
        with mock.patch.object(self.cpo.api, "get_module_temperature", return_value=value) as module:
            with mock.patch.object(self.cpo.api, "get_elsfp_dom_real_value", side_effect=AssertionError("DOM read")):
                result = invoke(args)
        assert result.exit_code == 0, result.output
        module.assert_called_once_with()
        if json_output:
            assert json.loads(result.output) == {"els0": value}
        else:
            assert float(result.output.splitlines()[-1].split()[-1]) == value

    @pytest.mark.parametrize("resource, command, getter, healthy", [
        ("els", "temperature", "get_module_temperature", 32.5),
        ("els", "status", "get_module_state", "High power mode"),
        ("els", "lpmode", "get_lpmode", False),
        ("oe", "temperature", "get_module_temperature", 71.25),
        ("oe", "status", "get_module_state", "ModuleReady"),
        ("oe", "lpmode", "get_lpmode", True),
    ])
    @pytest.mark.parametrize("error", [None, OSError("read failed")])
    def test_bulk_module_query_keeps_other_results(self, resource, command, getter, healthy, error):
        broken, working = FakeCpo(), FakeCpo()
        read = mock.Mock(return_value=None, side_effect=error)
        setattr(broken if command == "lpmode" else broken.api, getter, read)
        setattr(working if command == "lpmode" else working.api, getter, mock.Mock(return_value=healthy))
        resources = [(resource + "0", broken), (resource + "1", working)]
        args = ["show", resource, command, "--json"]
        with mock.patch.object(cpoutil, "get_resource_cpo_objects", return_value=resources):
            result = invoke(args)
            if error is not None:
                single = invoke(args + ["0"])
                assert single.exit_code == 1
                assert single.output == "Error: read failed\n"
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == {resource + "0": None, resource + "1": healthy}

    @pytest.mark.parametrize("command", ["lpmode", "status", "temperature"])
    @pytest.mark.parametrize("presence_error", [AttributeError("broken presence hook"), OSError("read failed"), None])
    def test_bulk_els_queries_isolate_presence_errors(self, command, presence_error, capsys):
        broken, working = FakeCpo(), FakeCpo()
        broken.get_presence = mock.Mock(return_value=None, side_effect=presence_error)
        broken.elsfp = mock.Mock()
        resources = [("els0", broken), ("els1", working)]
        with mock.patch.object(cpoutil, "get_resource_cpo_objects", return_value=resources):
            status, result = invoke_with_streams(["show", "els", command, "--json"], capsys)
            single_status, single = invoke_with_streams(["show", "els", command, "0", "--json"], capsys)
        assert status == 0, result.err
        records = json.loads(result.out)
        assert records["els0"] is None
        assert records["els1"] is not None
        assert single_status == 1
        assert result.err == single.err
        assert result.err.startswith("Error: ") and "CPO presence" in result.err and "'els0'" in result.err
        assert not broken.elsfp.mock_calls

    @pytest.mark.parametrize("command, getter, expected", [
        (["presence"], "get_presence", {"els": "ELS0", "present": None}),
        (["tx-disable"], "get_tx_disable", {"lane00": None, "lane01": None}),
        (["speed", "application"], "get_application_advertisement", None),
        (["lane-status"], "get_presence", None),
        (["lane-status"], "get_datapath_state", None),
        (["lane-status"], "get_per_lane_state", None),
    ])
    def test_bulk_interface_query_keeps_other_results(self, command, getter, expected, capsys):
        if command == ["lane-status"]:
            # The healthy breakout needs a laser mapping to query ELS lane state.
            with mock.patch.dict(CPO_DATA["devices"]["els0"], laser_to_asic_lane_mapping={"1": [1], "2": [2]}):
                cpoutil.cpo_mapping = CpoMapping(CPO_DATA)
        broken = FakeCpo()
        target = broken if getter in ("get_presence", "get_tx_disable") else broken.api
        setattr(target, getter, mock.Mock(side_effect=OSError("read failed")))
        entries = [("Ethernet0", 1, broken, "Ethernet0"), ("Ethernet1", 1, self.cpo, "Ethernet1")]
        with mock.patch.object(cpoutil, "get_port_cpo_entries", return_value=entries):
            status, result = invoke_with_streams(["show", "interface"] + command + ["--json"], capsys)
        assert status == 0, result.err
        records = json.loads(result.out)
        if getter == "get_presence":
            label = "ELS0" if command == ["lane-status"] else "Ethernet0"
            assert result.err == "Error: Failed to read CPO presence for '{}': read failed\n".format(label)
        else:
            assert result.err == ""
        assert records["Ethernet1"]
        if getter == "get_datapath_state":
            record = records["Ethernet0"]
            assert record["OE Datapath State Error"] == "N/A"
            assert record["Data Path State Indicator"] == {}
            assert record["ELS Lane State"]
            assert records["Ethernet1"]["Data Path State Indicator"]
        elif command == ["lane-status"]:
            assert records["Ethernet0"]["Data Path State Indicator"]
            assert records["Ethernet0"]["ELS Lane State"] == {}
            assert records["Ethernet0"]["ELS Lane State Error"] == "N/A"
            assert records["Ethernet1"]["ELS Lane State"]
        else:
            assert records["Ethernet0"] == expected

    @pytest.mark.parametrize("failure, json_output", [
        ("presence", True),
        ("oe_api", True),
        ("els_api", True),
        ("els_dom", True),
        ("els_dom_runtime", True),
        ("els_api", False),
    ])
    def test_bulk_dom_keeps_healthy_interfaces_and_endpoints(self, failure, json_output, capsys):
        specs = _install_dom_ports([
            {"name": "Ethernet0", "physical": 1, "tag": 1, "oe": "oe0", "oe_bank": 0, "els": "els0"},
            {"name": "Ethernet1", "physical": 2, "tag": 2, "oe": "oe1", "oe_bank": 0, "els": "els1"},
        ])
        broken = specs[0]["cpo"]
        error_type = RuntimeError if failure == "els_dom_runtime" else OSError
        read_error = mock.Mock(side_effect=error_type("read failed"))
        if failure == "presence":
            broken.get_presence = read_error
        elif failure == "oe_api":
            broken.oe = mock.Mock(get_api=read_error)
        elif failure == "els_api":
            broken.elsfp = mock.Mock(get_api=read_error)
        else:
            broken.api.get_elsfp_dom_real_value = read_error
        args = ["show", "interface", "dom"] + (["--json"] if json_output else [])
        entries = [(spec["name"], spec["physical"], spec["cpo"], spec["name"]) for spec in specs]
        with mock.patch.object(cpoutil, "get_port_cpo_entries", return_value=entries):
            status, result = invoke_with_streams(args, capsys)
        assert status == 0, result.err
        if not json_output:
            failed, healthy = result.out.split("Ethernet1: CPO EEPROM detected", 1)
            assert "Read errors: ELS API" in failed
            assert "    ELS:\n        N/A" in failed
            assert "OE 1" in failed
            assert "OE 2" in healthy and "ELS 2" in healthy
            assert result.err == ""
            return
        records = json.loads(result.out)
        record = records["Ethernet0"]
        assert "read failed" in record["read_errors"][0]
        assert records["Ethernet1"]["oe"]["dom"] and records["Ethernet1"]["els"]["dom"]
        if failure == "presence":
            assert record["present"] is None
            assert result.err == "Error: " + record["read_errors"][0] + "\n"
        else:
            assert result.err == ""
            failed = "oe" if failure == "oe_api" else "els"
            healthy = "els" if failed == "oe" else "oe"
            assert record[failed]["dom"] is None and record[healthy]["dom"]

    def test_bulk_dom_reports_failed_shared_els_bank_for_each_port(self, capsys):
        specs = _install_dom_ports([
            {"name": "Ethernet0", "physical": 1, "tag": 1, "oe": "oe0", "oe_bank": 0, "els": "els0"},
            {"name": "Ethernet8", "physical": 2, "tag": 2, "oe": "oe1", "oe_bank": 0, "els": "els0"},
            {"name": "Ethernet16", "physical": 3, "tag": 3, "oe": "oe2", "oe_bank": 0, "els": "els1"},
        ])
        read_error = mock.Mock(side_effect=OSError("read failed"))
        specs[0]["cpo"].elsfp = mock.Mock(get_api=read_error)
        status, result = invoke_with_streams(["show", "interface", "dom", "--json"], capsys)
        assert status == 0 and result.err == ""
        records = json.loads(result.out)
        for name in ("Ethernet0", "Ethernet8"):
            assert "read failed" in records[name]["read_errors"][0]
            assert records[name]["els"]["dom"] is None
            assert records[name]["oe"]["dom"]
        assert records["Ethernet16"]["els"]["dom"]
        read_error.assert_called_once_with()
        specs[1]["cpo"].api.get_elsfp_info.assert_not_called()

    @pytest.mark.parametrize("present", [True, False])
    def test_interface_presence_calls_cpo_instead_of_endpoints(self, present):
        self.cpo.oe = mock.Mock(get_presence=mock.Mock(return_value=not present))
        self.cpo.elsfp = mock.Mock(get_presence=mock.Mock(return_value=not present))
        self.cpo.get_presence = mock.Mock(return_value=present)
        result = invoke(["show", "interface", "presence", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == {"Ethernet0": {"els": "ELS0", "present": present}}
        self.cpo.get_presence.assert_called_once_with()
        self.cpo.oe.get_presence.assert_not_called()
        self.cpo.elsfp.get_presence.assert_not_called()

        table = invoke(["show", "interface", "presence", "-p", "Ethernet0"])
        assert ("Present" if present else "Not present") in table.output
        assert "Interface" in table.output
        assert "ELS" in table.output and "ELS0" in table.output

    def test_presence_lists_all_interfaces_and_breakouts(self):
        result = invoke(["show", "interface", "presence", "--json"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == {
            "Ethernet0": {"els": "ELS0", "present": True},
            "Ethernet1": {"els": "ELS0", "present": True},
        }
        result = invoke(["show", "interface", "presence", "-p", "Ethernet1", "--json"])
        assert json.loads(result.output) == {"Ethernet1": {"els": "ELS0", "present": True}}

    @pytest.mark.parametrize("command", ["presence", "dom"])
    @pytest.mark.parametrize("error", [NotImplementedError(), AttributeError(), OSError("read failed")])
    def test_presence_failures_are_reported_without_endpoint_fallback(self, command, error):
        self.cpo.oe = mock.Mock()
        self.cpo.elsfp = mock.Mock()
        self.cpo.get_presence = mock.Mock(side_effect=error)
        path = ["show", "interface", "presence"] if command == "presence" else ["show", "interface", command]
        result = invoke(path + ["-p", "Ethernet0", "--json"])
        assert result.exit_code != 0
        assert "CPO presence" in result.output and "Ethernet0" in result.output
        assert not self.cpo.oe.mock_calls
        assert not self.cpo.elsfp.mock_calls

    @pytest.mark.parametrize("value", [None, 1, "False"])
    def test_invalid_presence_result_is_not_reported_as_present(self, value):
        self.cpo.get_presence = mock.Mock(return_value=value)
        result = invoke(["show", "interface", "presence", "-p", "Ethernet0"])
        assert result.exit_code != 0
        assert "CPO presence API returned invalid data" in result.output

    @pytest.mark.parametrize("command", ["presence", "dom"])
    @pytest.mark.parametrize("selection", [[], ["-p", "Ethernet0"]])
    def test_inherited_presence_placeholder_is_reported_without_endpoint_reads(self, command, selection):
        cpo = cpoutil.CpoBase(None, mock.Mock(), mock.Mock())
        cpoutil.cpo_object_map[PORT][1] = cpo
        result = invoke(["show", "interface", command] + selection)
        assert result.exit_code == 1
        assert "CPO presence is not implemented for 'Ethernet0'" in result.output
        assert not cpo.oe.mock_calls
        assert not cpo.elsfp.mock_calls

    @pytest.mark.parametrize("path", [["show", "presence"], ["show", "els", "presence"]])
    def test_presence_only_exists_under_interface(self, path):
        result = invoke(path)
        assert result.exit_code == 2
        assert "No such command 'presence'" in result.output

    def test_els_lpmode_has_boolean_json_and_readable_table(self):
        result = invoke(["show", "els", "lpmode", "0", "--json"])
        assert json.loads(result.output) == {"els0": False}

        table = invoke(["show", "els", "lpmode", "0"])
        assert "Off" in table.output

    @pytest.mark.parametrize("json_output", [False, True])
    @pytest.mark.parametrize("api_result", [None, "Low Power Mode"])
    def test_els_lpmode_keeps_platform_result(self, json_output, api_result):
        resources = []
        for resource_id, lpmode in [("els0", api_result), ("els1", False), ("els2", True)]:
            endpoint = mock.Mock(get_lpmode=mock.Mock(return_value=lpmode))
            cpo = mock.Mock(elsfp=endpoint, get_presence=mock.Mock(return_value=True))
            resources.append((resource_id, cpo))
        args = ["show", "els", "lpmode"] + (["--json"] if json_output else [])
        with mock.patch.object(cpoutil, "get_resource_cpo_objects", return_value=resources):
            result = invoke(args)
        assert result.exit_code == 0, result.output
        if json_output:
            assert json.loads(result.output) == {"els0": api_result, "els1": False, "els2": True}
        else:
            assert [line.split() for line in result.output.splitlines()[-3:]] == [
                ["ELS0"] + (api_result or "N/A").split(), ["ELS1", "Off"], ["ELS2", "On"],
            ]

    @pytest.mark.parametrize("command, value, label", [
        ("lpmode", False, "Off"),
        ("status", "High power mode", "High power mode"),
        ("temperature", 32.5, "32.5"),
    ])
    @pytest.mark.parametrize("presence", [True, NotImplementedError()])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_els_queries_skip_absent_and_read_unknown_presence(self, command, value, label, presence, json_output):
        absent = mock.Mock()
        absent_cpo = mock.Mock(elsfp=absent, get_presence=mock.Mock(return_value=False))
        present = mock.Mock(get_lpmode=mock.Mock(return_value=value))
        present.get_api.return_value.get_module_state.return_value = value
        present.get_api.return_value.get_module_temperature.return_value = value
        present_cpo = mock.Mock(elsfp=present, get_presence=mock.Mock(return_value=presence))
        if isinstance(presence, Exception):
            present_cpo.get_presence.side_effect = presence
        resources = [("els0", absent_cpo), ("els1", present_cpo)]
        arguments = ["show", "els", command] + (["--json"] if json_output else [])
        with mock.patch.object(cpoutil, "get_resource_cpo_objects", return_value=resources):
            result = invoke(arguments)
        assert result.exit_code == 0, result.output
        absent_cpo.get_presence.assert_called_once_with()
        present_cpo.get_presence.assert_called_once_with()
        assert not absent.mock_calls
        if json_output:
            assert json.loads(result.output) == {"els0": None, "els1": value}
        else:
            assert any("ELS0" in line and "Not Present" in line for line in result.output.splitlines())
            assert any("ELS1" in line and label in line for line in result.output.splitlines())

    def test_interface_dom_calls_public_oe_and_els_apis(self):
        result = invoke([
            "show", "interface", "dom", "-p", "Ethernet0", "--json"
        ])
        assert result.exit_code == 0, result.output
        values = json.loads(result.output)["Ethernet0"]
        assert values["present"] is True
        assert values["oe"]["info"]["manufacturer"] == "Example OE"
        assert values["els"]["info"]["manufacturer"] == "Example ELS"
        assert values["oe"]["dom"]["temperature"] == 71.25
        assert values["els"]["dom"]["temperature"] == 32.5
        assert values["oe"]["thresholds"]["temphighalarm"] == 90.0
        assert values["els"]["thresholds"]["temperature_alarm_high"] == 75.0
        assert isinstance(values["oe"]["dom"]["temperature"], float)
        for section in values["els"].values():
            assert not any(key.startswith("els_") for key in section)

    def test_interface_dom_reads_each_mapped_bank_once(self):
        # OE groups and ELS groups are independent. A second bank of the same
        # device is its own read, as is a different device.
        specs = _install_dom_ports([
            {"name": "Ethernet0", "physical": 1, "tag": 1,
             "oe": "oe0", "oe_bank": 0, "els": "els0", "els_bank": 0},
            {"name": "Ethernet8", "physical": 2, "tag": 2,
             "oe": "oe0", "oe_bank": 0, "els": "els1", "els_bank": 0},
            {"name": "Ethernet16", "physical": 3, "tag": 3,
             "oe": "oe1", "oe_bank": 0, "els": "els0", "els_bank": 0},
            {"name": "Ethernet24", "physical": 4, "tag": 4,
             "oe": "oe0", "oe_bank": 1, "els": "els1", "els_bank": 1},
        ])
        result = invoke(["show", "interface", "dom", "--json"])
        assert result.exit_code == 0, result.output
        values = json.loads(result.output)
        assert values["Ethernet0"]["oe"]["info"]["manufacturer"] == "OE 1"
        assert values["Ethernet8"]["oe"]["info"]["manufacturer"] == "OE 1"
        assert values["Ethernet16"]["oe"]["info"]["manufacturer"] == "OE 3"
        assert values["Ethernet24"]["oe"]["info"]["manufacturer"] == "OE 4"
        assert values["Ethernet0"]["els"]["info"]["manufacturer"] == "ELS 1"
        assert values["Ethernet8"]["els"]["info"]["manufacturer"] == "ELS 2"
        assert values["Ethernet16"]["els"]["info"]["manufacturer"] == "ELS 1"
        assert values["Ethernet24"]["els"]["info"]["manufacturer"] == "ELS 4"
        called = {"Ethernet0": (1, 1), "Ethernet8": (0, 1), "Ethernet16": (1, 0), "Ethernet24": (1, 1)}
        for spec in specs:
            oe_calls, els_calls = called[spec["name"]]
            for method in _OE_DOM_METHODS:
                assert getattr(spec["cpo"].api, method).call_count == oe_calls
            for method in _ELS_DOM_METHODS:
                assert getattr(spec["cpo"].api, method).call_count == els_calls

    def test_interface_dom_queries_cpo_presence_before_endpoint_apis(self):
        self.cpo.get_presence = mock.Mock(return_value=True)
        self.cpo.oe = mock.Mock()
        self.cpo.elsfp = mock.Mock()
        self.cpo.oe.get_api.return_value = self.cpo.api
        self.cpo.elsfp.get_api.return_value = self.cpo.api
        result = invoke(["show", "interface", "dom", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        self.cpo.get_presence.assert_called_once_with()
        self.cpo.oe.get_presence.assert_not_called()
        self.cpo.elsfp.get_presence.assert_not_called()

    @pytest.mark.parametrize("json_output", [False, True])
    def test_absent_cpo_does_not_read_either_endpoint(self, json_output):
        self.cpo.get_presence = mock.Mock(return_value=False)
        self.cpo.oe = mock.Mock()
        self.cpo.elsfp = mock.Mock()
        args = ["show", "interface", "dom", "-p", "Ethernet0"] + (["--json"] if json_output else [])
        result = invoke(args)
        assert result.exit_code == 0, result.output
        if json_output:
            assert json.loads(result.output) == {"Ethernet0": {"present": False, "oe": {}, "els": {}}}
        else:
            assert result.output.strip() == "Ethernet0: CPO EEPROM not detected"
        assert not self.cpo.oe.mock_calls
        assert not self.cpo.elsfp.mock_calls

    def test_dom_table_separates_endpoint_values_and_preserves_units(self):
        self.cpo.api.get_elsfp_info = mock.Mock(return_value={
            "manufacturer": "Example ELS", "lane_count": 2, "max_optical_power": 3.5, "max_laser_bias": 20,
        })
        self.cpo.api.get_elsfp_dom_real_value = mock.Mock(return_value={
            "temperature": 32.5, "optical_power_lane1": -1.2, "optical_power_lane3": -8.0,
        })
        result = invoke(["show", "interface", "dom", "-p", "Ethernet0"])
        assert result.exit_code == 0, result.output
        oe_section, els_section = result.output.split("    ELS:\n")
        assert "    OE:\n" in oe_section and "Example OE" in oe_section
        assert "71.25C" in oe_section and "32.5C" not in oe_section
        assert "Example ELS" in els_section and "32.5C" in els_section
        assert "71.25C" not in els_section
        assert "Maximum Optical Power: 3.5dBm" in els_section
        assert "Maximum Laser Bias: 20mA" in els_section
        assert "Laser 1 Optical Power: -1.2dBm" in els_section
        assert "Laser 3" not in els_section
        assert els_section.count("TempHighAlarm:") == 1

    def test_dom_json_preserves_api_fields_without_mutating_or_overwriting(self):
        source_values = {}
        for endpoint, methods in {
                "oe": ("get_transceiver_info", "get_transceiver_dom_real_value", "get_transceiver_threshold_info"),
                "els": ("get_elsfp_info", "get_elsfp_dom_real_value", "get_elsfp_threshold_info"),
        }.items():
            source_values[endpoint] = {}
            for section, method in zip(("info", "dom", "thresholds"), methods):
                values = {"shared_name": "{} {}".format(endpoint, section)}
                source_values[endpoint][section] = values
                setattr(self.cpo.api, method, mock.Mock(return_value=values))
        result = invoke(["show", "interface", "dom", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        values = json.loads(result.output)["Ethernet0"]
        for endpoint in ("oe", "els"):
            for section in ("info", "dom", "thresholds"):
                expected = {"shared_name": "{} {}".format(endpoint, section)}
                assert values[endpoint][section] == expected
                assert source_values[endpoint][section] == expected

    def test_dom_formats_complete_public_els_thresholds(self, public_els_threshold_api):
        self.cpo.api.get_elsfp_threshold_info = public_els_threshold_api.get_elsfp_threshold_info
        result = invoke(["show", "interface", "dom", "-p", "Ethernet0"])
        assert result.exit_code == 0, result.output
        els_section = result.output.split("    ELS:\n")[1]
        _, thresholds = els_section.split("        ThresholdValues:\n", 1)
        els_thresholds, cmis_thresholds = thresholds.split("CMISChannelThresholdValues:\n")
        assert [line.strip() for line in els_thresholds.strip().splitlines()] == [
            "TxBiasHighAlarm: 100.0mA", "TxBiasLowAlarm: 10.0mA",
            "TxBiasHighWarning: 90.0mA", "TxBiasLowWarning: 20.0mA",
            "TxPowerHighAlarm: 10.0dBm", "TxPowerLowAlarm: -10.0dBm",
            "TxPowerHighWarning: 9.542dBm", "TxPowerLowWarning: -6.99dBm",
            "TempHighAlarm: 75.0C", "TempLowAlarm: -5.0C",
            "TempHighWarning: 70.0C", "TempLowWarning: 0.0C",
            "VccHighAlarm: 3.6Volts", "VccLowAlarm: 3.0Volts",
            "VccHighWarning: 3.5Volts", "VccLowWarning: 3.1Volts",
        ]
        assert [line.strip() for line in cmis_thresholds.splitlines()] == [
            "RxPowerHighAlarm: 3.01dBm", "RxPowerHighWarning: 0.0dBm",
            "RxPowerLowAlarm: -10.0dBm", "RxPowerLowWarning: -6.99dBm",
            "TxBiasHighAlarm: 20.0mA", "TxBiasHighWarning: 18.0mA",
            "TxBiasLowAlarm: 2.0mA", "TxBiasLowWarning: 4.0mA",
            "TxPowerHighAlarm: 3.01dBm", "TxPowerHighWarning: 0.0dBm",
            "TxPowerLowAlarm: -10.0dBm", "TxPowerLowWarning: -6.99dBm",
        ]
        assert "AdditionalValues:" not in els_section
        public_els_threshold_api.xcvr_eeprom.write.assert_not_called()

    def test_dom_json_retains_distinct_public_els_thresholds(self, public_els_threshold_api):
        self.cpo.api.get_elsfp_threshold_info = public_els_threshold_api.get_elsfp_threshold_info
        result = invoke(["show", "interface", "dom", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        record = json.loads(result.output)["Ethernet0"]
        thresholds = record["els"]["thresholds"]
        assert thresholds == public_els_threshold_api.get_elsfp_threshold_info()
        assert len(thresholds) == 28
        assert thresholds["laser_bias_alarm_high"] == 100.0
        assert thresholds["txbiashighalarm"] == 20.0
        assert thresholds["optical_power_alarm_high"] == 10.0
        assert thresholds["txpowerhighalarm"] == 3.01
        assert record["oe"]["thresholds"] == {"temphighalarm": 90.0}
        assert all(not key.startswith("els_") for key in thresholds)

    def test_dom_cmis_thresholds_handle_unknown_missing_and_extra_fields(self):
        self.cpo.api.get_transceiver_info = mock.Mock(return_value={
            "manufacturer": "Example OE", "vendor_limit": 4,
        })
        self.cpo.api.get_elsfp_info = mock.Mock(return_value={"vendor_limit": 2.5})
        self.cpo.api.get_elsfp_threshold_info = mock.Mock(return_value={
            "txpowerhighalarm": "Unknown", "txpowerlowalarm": "N/A",
            "txbiashighalarm": "20mA", "rxpowerhighalarm": "3.01dBm", "extra_limit": 7,
            "vendor_voltage": 2.5, "vendor_missing": None,
        })
        self.cpo.api.get_transceiver_dom_real_value = mock.Mock(return_value={
            "vendor_voltage": "4V",
        })
        format_maps = {
            "info": {
                "oe": {
                    "manufacturer": {"label": "Vendor Manufacturer"},
                    "vendor_limit": {"label": "OE Limit", "unit": "V"},
                },
                "els": {"vendor_limit": {"label": "ELS Limit", "unit": "mA"}},
            },
            "dom": {
                "oe": {"vendor_voltage": {"label": "OE Rail", "unit": "V"}},
                "els": {
                    "extra_limit": {"unit": "mA"},
                    "vendor_voltage": {"label": "ELS Rail", "unit": "V"},
                    "vendor_missing": {"label": "ELS Spare", "unit": "V"},
                    "txbiashighalarm": {"label": "Vendor Bias", "unit": "V"},
                },
            },
        }
        self.cpo.get_platform_specific_format_map = mock.Mock(
            side_effect=lambda category, endpoint: format_maps[category][endpoint],
        )
        result = invoke(["show", "interface", "dom", "-p", "Ethernet0"])
        assert result.exit_code == 0, result.output
        els_section = result.output.split("    ELS:\n")[1]
        assert "TxPowerHighAlarm: Unknown" in els_section
        assert "TxPowerLowAlarm:" not in els_section
        assert "TxBiasHighAlarm: 20mA\n" in els_section
        assert "RxPowerHighAlarm: 3.01dBm\n" in els_section
        oe_section = result.output.split("    ELS:\n")[0]
        assert "OE Rail: 4V\n" in oe_section
        assert "OE Limit: 4V\n" in oe_section
        assert "Example OE" in oe_section and "Vendor Manufacturer" not in oe_section
        assert "ELS Limit: 2.5mA\n" in els_section
        assert "AdditionalValues:" in els_section and "extra limit: 7mA\n" in els_section
        assert "ELS Rail: 2.5V\n" in els_section
        assert "ELS Spare: N/A\n" in els_section
        assert "Vendor Bias" not in els_section

        result = invoke(["show", "interface", "dom", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        record = json.loads(result.output)["Ethernet0"]
        assert record["oe"]["info"]["vendor_limit"] == 4
        assert record["els"]["info"]["vendor_limit"] == 2.5
        assert record["oe"]["dom"] == {"vendor_voltage": "4V"}
        assert record["els"]["thresholds"]["vendor_voltage"] == 2.5
        assert record["els"]["thresholds"]["vendor_missing"] is None

    def test_interface_tx_disable_supports_breakout_name(self):
        result = invoke([
            "show", "interface", "tx-disable", "-p", "Ethernet1", "--json"
        ])
        assert json.loads(result.output) == {
            "Ethernet1": {
                "lane01": True,
            }
        }

        table = invoke([
            "show", "interface", "tx-disable", "-p", "Ethernet1"
        ])
        assert table.exit_code == 0, table.output
        assert table.output.splitlines()[0].split() == [
            "Interface", "Lane", "Tx", "Disable", "Status"
        ]
        assert table.output.splitlines()[2].split() == ["Ethernet1", "Lane", "2", "true"]

    def test_interface_tx_disable_displays_both_boolean_states(self):
        table = invoke(["show", "interface", "tx-disable", "-p", "Ethernet0"])
        assert table.exit_code == 0, table.output
        assert [row.split() for row in table.output.splitlines()[2:]] == [
            ["Ethernet0", "Lane", "1", "false"],
            ["Ethernet0", "Lane", "2", "true"],
        ]

        result = invoke(["show", "interface", "tx-disable", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == {
            "Ethernet0": {"lane00": False, "lane01": True}
        }

    @pytest.mark.parametrize("port", ["Ethernet0", "Ethernet1"])
    def test_interface_tx_disable_uses_cpo_hook_without_oe_api(self, port):
        self.cpo.get_tx_disable = mock.Mock(return_value=[True, False])
        self.cpo.get_api = mock.Mock(side_effect=AssertionError("unexpected API access"))
        result = invoke(["show", "interface", "tx-disable", "-p", port, "--json"])
        assert result.exit_code == 0, result.output
        expected = {"lane00": True, "lane01": False} if port == "Ethernet0" else {"lane01": False}
        assert json.loads(result.output) == {port: expected}
        self.cpo.get_tx_disable.assert_called_once_with()
        self.cpo.get_api.assert_not_called()

    @pytest.mark.parametrize("error, message", [
        (NotImplementedError(), "get_tx_disable is not implemented"),
        (OSError("control read failed"), "get_tx_disable failed: control read failed"),
    ])
    @pytest.mark.parametrize("selection", [[], ["-p", "Ethernet0"]])
    def test_interface_tx_disable_reports_hook_errors(self, error, message, selection):
        self.cpo.get_tx_disable = mock.Mock(side_effect=error)
        result = invoke(["show", "interface", "tx-disable"] + selection)
        if not selection and isinstance(error, OSError):
            assert result.exit_code == 0, result.output
            assert "N/A" in result.output
            return
        assert result.exit_code == 1, result.output
        assert message in result.output

    def test_interface_application_preserves_public_api_values(self):
        result = invoke([
            "show", "interface", "speed", "application", "-p", "Ethernet0", "--json"
        ])
        assert result.exit_code == 0, result.output
        values = json.loads(result.output)["Ethernet0"]
        assert values["Application Select Controls"] == {"lane00": 1, "lane01": 2}
        assert values["Active Application Control Set"] == {"lane00": 2, "lane01": 1}
        assert values["Application Advertisement"] == {
            str(key): value for key, value in self.cpo.api.get_application_advertisement().items()
        }

    @pytest.mark.parametrize("factory_failure", [False, True])
    def test_interface_application_reports_unsupported_api_on_bulk_query(self, factory_failure):
        if factory_failure:
            self.cpo.oe = mock.Mock(get_api=mock.Mock(side_effect=NotImplementedError))
        else:
            self.cpo.api.get_application_advertisement = mock.Mock(side_effect=NotImplementedError)
        result = invoke(["show", "interface", "speed", "application", "--json"])
        assert result.exit_code == 1, result.output
        assert "not implemented" in result.output

    def test_application_table_has_four_columns_and_full_interface_names(self):
        result = invoke(["show", "interface", "speed", "application", "-p", "Ethernet0"])
        assert result.exit_code == 0, result.output
        assert result.output.splitlines()[0].split("  ")[0] == "Interface"
        assert "Configured Application" in result.output
        assert "Active Application" in result.output
        assert "Configured Speed" not in result.output
        assert "AppSel" not in result.output.splitlines()[0]
        for value in self.cpo.api.get_application_advertisement().values():
            assert value["host_electrical_interface_id"] in result.output
            assert value["module_media_interface_id"] in result.output
        assert "1: 400GAUI-4-L C2M (Annex 120G)" in result.output
        assert "2: CAUI-4 C2M (Annex 83E) with RS(528,514) FEC" in result.output

    def test_breakout_application_does_not_require_els_lane_mapping(self):
        result = invoke([
            "show", "interface", "speed", "application", "-p", "Ethernet1", "--json"
        ])
        assert result.exit_code == 0, result.output
        values = json.loads(result.output)["Ethernet1"]
        assert values["Application Select Controls"] == {"lane01": 2}
        assert values["Active Application Control Set"] == {"lane01": 1}
        assert values["Application Advertisement"]["2"]["host_electrical_interface_id"] == (
            "CAUI-4 C2M (Annex 83E) with RS(528,514) FEC"
        )

    @pytest.mark.parametrize("application", [0, 15])
    def test_unadvertised_application_keeps_the_selected_id(self, monkeypatch, application):
        monkeypatch.setattr(self.cpo.api, "get_application", lambda lane: application)
        result = invoke(["show", "interface", "speed", "application", "-p", "Ethernet1"])
        assert result.exit_code == 0, result.output
        assert "{}: N/A".format(application) in result.output

    def test_application_with_serialized_advertisement_keys(self, monkeypatch):
        advertisements = self.cpo.api.get_application_advertisement()
        monkeypatch.setattr(self.cpo.api, "get_application_advertisement", lambda: {
            str(key): value for key, value in advertisements.items()
        })
        result = invoke(["show", "interface", "speed", "application", "-p", "Ethernet1"])
        assert result.exit_code == 0, result.output
        assert advertisements[2]["host_electrical_interface_id"] in result.output

    def test_interface_lane_status_uses_public_elsfp_api(self):
        result = invoke([
            "show", "interface", "lane-status", "-p", "Ethernet0", "--json"
        ])
        values = json.loads(result.output)["Ethernet0"]
        assert values["Data Path State Indicator"]["lane00"] == \
            "DataPathActivated"
        assert "ELS Status" not in values
        assert "Shared ELS Lasers" not in values
        assert values["ELS Lane State"] == {
            "lane00": "Active",
            "lane01": "Inactive",
        }

    @pytest.mark.parametrize("resource", ["oe", "els"])
    @pytest.mark.parametrize("failure", ["missing", "unimplemented", "factory"])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_lane_status_keeps_the_other_endpoint(self, resource, failure, json_output):
        oe_api, els_api = FakeApi(), FakeApi()
        endpoints = {
            "oe": mock.Mock(get_api=mock.Mock(return_value=oe_api)),
            "els": mock.Mock(get_api=mock.Mock(return_value=els_api)),
        }
        api = oe_api if resource == "oe" else els_api
        method = "get_datapath_state" if resource == "oe" else "get_per_lane_state"
        if failure == "factory":
            endpoints[resource].get_api.side_effect = NotImplementedError()
        elif failure == "unimplemented":
            setattr(api, method, mock.Mock(side_effect=NotImplementedError()))
        else:
            names = ["get_per_lane_state", "xcvr_eeprom"] if resource == "oe" else [
                "get_datapath_state", "xcvr_eeprom"]
            partial = mock.Mock(spec=names)
            partial.xcvr_eeprom = api.xcvr_eeprom
            for name in names:
                if name != "xcvr_eeprom":
                    getattr(partial, name).side_effect = getattr(api, name)
            endpoints[resource].get_api.return_value = partial
        self.cpo.oe = endpoints["oe"]
        self.cpo.elsfp = endpoints["els"]
        self.cpo.elsfp.get_presence.return_value = True
        arguments = ["show", "interface", "lane-status", "-p", "Ethernet0"]
        if json_output:
            arguments.append("--json")
        result = invoke(arguments)
        assert result.exit_code == 0, result.output
        error = "OE Datapath State Error" if resource == "oe" else "ELS Lane State Error"
        if json_output:
            record = json.loads(result.output)["Ethernet0"]
            assert record[error] == "Not supported"
            assert "ELS Status" not in record
            if resource == "oe":
                assert record["Data Path State Indicator"] == {}
                assert record["ELS Lane State"] == {"lane00": "Active", "lane01": "Inactive"}
            else:
                assert record["ELS Lane State"] == {}
                assert record["Data Path State Indicator"]["lane00"] == "DataPathActivated"
        else:
            assert result.output.count("OE datapath state:") == 1
            assert result.output.count("ELS lane state:") == 1
            assert "Not supported" in result.output
            assert ("Active" if resource == "oe" else "DataPathActivated") in result.output

    @pytest.mark.parametrize("json_output", [False, True])
    def test_lane_status_marks_both_unsupported_readers(self, json_output):
        with mock.patch.object(self.cpo.api, "get_datapath_state", side_effect=NotImplementedError()), \
                mock.patch.object(self.cpo.api, "get_per_lane_state", side_effect=NotImplementedError()):
            arguments = ["show", "interface", "lane-status", "-p", "Ethernet0"]
            if json_output:
                arguments.append("--json")
            result = invoke(arguments)
        assert result.exit_code == 0, result.output
        if json_output:
            record = json.loads(result.output)["Ethernet0"]
            assert record["OE Datapath State Error"] == "Not supported"
            assert record["ELS Lane State Error"] == "Not supported"
            assert record["Data Path State Indicator"] == record["ELS Lane State"] == {}
        else:
            assert result.output.count("Not supported") == 2

    @pytest.mark.parametrize("json_output", [False, True])
    def test_lane_status_keeps_oe_when_els_is_absent(self, json_output):
        absent = mock.Mock(spec=["get_api"])
        absent.get_api.side_effect = AssertionError("API access on absent ELS")
        self.cpo.elsfp = absent
        self.cpo.get_presence = mock.Mock(return_value=False)
        args = ["show", "interface", "lane-status", "-p", "Ethernet0"]
        if json_output:
            args.append("--json")
        result = invoke(args)
        assert result.exit_code == 0, result.output
        self.cpo.get_presence.assert_called_once_with()
        absent.get_api.assert_not_called()
        if json_output:
            record = json.loads(result.output)["Ethernet0"]
            assert record["Data Path State Indicator"]["lane00"] == "DataPathActivated"
            assert record["ELS Lane State"] == {}
            assert record["ELS Lane State Error"] == "Not Present"
        else:
            assert "DataPathActivated" in result.output
            assert "Not Present" in result.output

    @pytest.mark.parametrize("presence", [True, NotImplementedError()])
    def test_lane_status_reads_els_when_cpo_presence_is_unknown(self, presence):
        self.cpo.get_presence = mock.Mock(return_value=presence)
        if isinstance(presence, Exception):
            self.cpo.get_presence.side_effect = presence
        result = invoke([
            "show", "interface", "lane-status", "-p", "Ethernet0", "--json"
        ])
        values = json.loads(result.output)["Ethernet0"]
        assert values["Data Path State Indicator"]["lane00"] == \
            "DataPathActivated"
        assert "ELS Status" not in values
        assert values["ELS Lane State"] == {
            "lane00": "Active",
            "lane01": "Inactive",
        }

    def test_els_lane_state_preserves_api_strings(self):
        with mock.patch.object(
                self.cpo.api,
                "get_per_lane_state",
                return_value={
                    "LaneState1": "Output on",
                    "LaneState2": "Output off",
                }):
            result = invoke([
                "show", "interface", "lane-status", "-p", "Ethernet0", "--json"
            ])
        assert result.exit_code == 0, result.output
        status = json.loads(result.output)["Ethernet0"]["ELS Lane State"]
        assert status == {
            "lane00": "Output on",
            "lane01": "Output off",
        }

    @pytest.mark.parametrize("json_output", [True, False])
    def test_els_module_fields_are_not_read_or_displayed(self, json_output):
        api_status = {
            "module_state": "ModuleReady",
            "module_fault_cause": "No Fault",
            "module_low_power_state": "High power mode",
            "interrupt_status": "Interrupt event cleared",
            "enable_lane1": True,
            "vendor_status": {"code": 3},
        }
        arguments = ["show", "interface", "lane-status", "-p", "Ethernet0"]
        if json_output:
            arguments.append("--json")
        with mock.patch.object(self.cpo.api, "get_elsfp_status", return_value=api_status) as aggregate:
            result = invoke(arguments)
        assert result.exit_code == 0, result.output
        aggregate.assert_not_called()
        if json_output:
            assert "ELS Status" not in json.loads(result.output)["Ethernet0"]
        else:
            for label in ("Module State", "Module Fault Cause", "Module Low Power State",
                          "Interrupt Status", "enable_lane1", "vendor_status"):
                assert label not in result.output
            assert "ELS lane state:" in result.output
        assert api_status["module_low_power_state"] == "High power mode"
        assert api_status["vendor_status"] == {"code": 3}

    @pytest.mark.parametrize("status", [None, {}, False, "ModuleReady"])
    def test_els_lane_state_rejects_missing_or_invalid_result(self, status):
        with mock.patch.object(self.cpo.api, "get_per_lane_state", return_value=status):
            result = invoke(["show", "interface", "lane-status", "-p", "Ethernet0", "--json"])
        assert result.exit_code != 0
        assert ("Expected per-lane data" in result.output
                or "did not return data for ELS laser" in result.output)

    @pytest.mark.parametrize("resource, command, method, value", [
        ("els", "status", "get_module_state", "ModuleReady"),
        ("els", "temperature", "get_module_temperature", 32.5),
        ("oe", "status", "get_module_state", "ModuleReady"),
        ("oe", "temperature", "get_module_temperature", 71.25),
    ])
    @pytest.mark.parametrize("selection", [[], ["0"]])
    @pytest.mark.parametrize("failure", ["missing", "unimplemented"])
    def test_module_query_reports_unsupported_hook(self, resource, command, method, value, selection, failure):
        endpoint = mock.Mock()
        if resource == "oe":
            self.cpo.oe = endpoint
        else:
            self.cpo.elsfp = endpoint
        if failure == "missing":
            endpoint.get_api.return_value = mock.Mock(spec=[])
            message = "has no attribute '{}'".format(method)
        else:
            endpoint.get_api.return_value = mock.Mock(
                **{method: mock.Mock(side_effect=NotImplementedError("Unsupported module hook"))}
            )
            message = "Unsupported module hook"
        args = ["show", resource, command, "--json"] + selection
        unsupported = invoke(args)
        assert unsupported.exit_code == 1, unsupported.output
        assert "not implemented" in unsupported.output and message in unsupported.output

        endpoint.get_api.return_value = mock.Mock(**{method: mock.Mock(return_value=value)})
        result = invoke(args)
        assert json.loads(result.output) == {resource + "0": value}

    def test_temperature_keeps_measurement_precision(self):
        temperature = invoke(["show", "oe", "temperature", "0"])
        assert "53.125" in temperature.output

    def test_json_records_use_natural_top_level_order(self, capsys):
        cpoutil.print_records(
            {"els10": True, "els2": True, "els1": True}, True
        )
        output = capsys.readouterr().out
        assert output.index('"els1"') < output.index('"els2"')
        assert output.index('"els2"') < output.index('"els10"')

        cpoutil.print_records(
            {"Ethernet12": 1, "Ethernet4": 1, "Ethernet0": 1}, True
        )
        output = capsys.readouterr().out
        assert output.index('"Ethernet0"') < output.index('"Ethernet4"')
        assert output.index('"Ethernet4"') < output.index('"Ethernet12"')

    def test_unknown_resource_is_rejected(self):
        result = invoke(["show", "oe", "status", "99"])
        assert result.exit_code != 0
        assert "Invalid oe index '99'" in result.output


class DomOptoeEndpoint(OptoeEepromReadWriteMixin):
    def get_presence(self):
        return True

    def __init__(self, path):
        self.path = str(path)

    def get_eeprom_path(self):
        return self.path

    def get_api(self):
        return self.api


class DomSnapshotApi:
    def __init__(self, endpoint):
        self.xcvr_eeprom = cpoutil.XcvrEeprom(endpoint.read_eeprom, endpoint.write_eeprom, None)

    def get_transceiver_info(self):
        return {"manufacturer": self.xcvr_eeprom.reader(0, 2).decode()}

    get_elsfp_info = get_transceiver_info

    def get_transceiver_dom_real_value(self):
        return {"temperature": float(self.xcvr_eeprom.reader(0, 1)[0])}

    get_elsfp_dom_real_value = get_transceiver_dom_real_value

    def get_transceiver_threshold_info(self):
        return {"temphighalarm": float(self.xcvr_eeprom.reader(1, 1)[0])}

    def get_elsfp_threshold_info(self):
        return {"temperature_alarm_high": float(self.xcvr_eeprom.reader(1, 1)[0])}


class TestDomEepromSnapshot:
    def endpoint(self, path):
        endpoint = DomOptoeEndpoint(path)
        endpoint.api = DomSnapshotApi(endpoint)
        return endpoint

    def test_global_dom_preserves_output_and_reads_shared_bytes_once(self, monkeypatch, tmp_path):
        oe_file, els_file = tmp_path / "oe", tmp_path / "els"
        oe_file.write_bytes(b"AB")
        els_file.write_bytes(b"CD")
        cpos = {}
        endpoints = []
        for port in range(1, 4):
            oe, els = self.endpoint(oe_file), self.endpoint(els_file)
            endpoints.extend([oe, els])
            cpo = cpoutil.CpoBase(None, oe, els)
            cpo.get_presence = mock.Mock(return_value=True)
            cpos[port] = cpo
        port_config = {
            "Ethernet{}".format(index * 8): {"index": str(index + 1), "lanes": (1, 2)}
            for index in range(3)
        }
        # Separate OE and ELS devices, so each port still reads. The files are
        # shared; the byte snapshot is what collapses those reads.
        devices = {}
        interfaces = {}
        for index in range(3):
            oe, els = "oe{}".format(index), "els{}".format(index)
            devices[oe] = {"device_type": "optical_engine", "max_banks": 1}
            devices[els] = {
                "device_type": "external_laser_source", "laser_to_asic_lane_mapping": {},
            }
            interfaces["Ethernet{}".format(index * 8)] = {
                "index": [index + 1],
                "lanes": [1, 2],
                "associated_devices": [
                    {"device_id": oe, "bank": 0},
                    {"device_id": els},
                ],
            }
        monkeypatch.setattr(cpoutil, "current_port_config", port_config)
        monkeypatch.setattr(cpoutil, "cpo_mapping", CpoMapping(
            {"devices": devices, "interfaces": interfaces, "platform_data": {"interfaces": {}}},
            port_config,
        ))
        monkeypatch.setattr(cpoutil, "cpo_object_map", {
            PORT: cpos, OPTICAL_ENGINE: {"oe0": cpos[1]}, EXTERNAL_LASER_SOURCE: {"els0": cpos[1]},
        })

        @contextmanager
        def no_snapshot():
            yield lambda endpoint, api: None

        with mock.patch.object(cpoutil, "_eeprom_read_snapshot", no_snapshot):
            with mock.patch("builtins.open", wraps=open) as opened:
                baseline = invoke(["show", "interface", "dom", "--json"])
                baseline_reads = opened.call_count
        with mock.patch("builtins.open", wraps=open) as opened:
            optimized = invoke(["show", "interface", "dom", "--json"])
            optimized_reads = opened.call_count
        assert baseline.exit_code == optimized.exit_code == 0
        assert json.loads(baseline.output) == json.loads(optimized.output)
        assert baseline_reads == 18
        assert optimized_reads == 2
        for endpoint in endpoints:
            assert endpoint.api.xcvr_eeprom.reader == endpoint.read_eeprom

    def test_different_banks_and_paths_do_not_share_values(self, tmp_path):
        from sonic_platform_base.sonic_xcvr.mem_maps.public.cmis.pages.page import CmisPage
        first, second = tmp_path / "first", tmp_path / "second"
        data = bytearray(0x30000)
        bank0 = CmisPage.linear_offset(0x10, 0, 128)
        bank1 = CmisPage.linear_offset(0x10, 1, 128)
        assert bank0 != bank1
        data[bank0] = 17
        data[bank1] = 34
        first.write_bytes(data)
        data[bank0] = 51
        second.write_bytes(data)
        oe = self.endpoint(first)
        peer = self.endpoint(first)
        other = self.endpoint(second)
        with cpoutil._eeprom_read_snapshot() as attach:
            for endpoint in (oe, peer, other):
                attach(endpoint, endpoint.api)
            assert oe.api.xcvr_eeprom.reader(bank0, 1) == bytearray([17])
            assert peer.api.xcvr_eeprom.reader(bank1, 1) == bytearray([34])
            assert other.api.xcvr_eeprom.reader(bank0, 1) == bytearray([51])

    def test_returned_buffers_are_not_shared(self, tmp_path):
        path = tmp_path / "eeprom"
        path.write_bytes(b"ABCD")
        endpoint = self.endpoint(path)
        read = endpoint.api.xcvr_eeprom
        with cpoutil._eeprom_read_snapshot() as attach:
            attach(endpoint, endpoint.api)
            first = read.reader(0, 4)
            first[0] = 0
            second = read.reader(0, 4)
            second[1] = 0
            assert read.reader(0, 4) == bytearray(b"ABCD")

    def test_failed_or_short_reads_are_not_cached(self, tmp_path):
        path = tmp_path / "eeprom"
        endpoint = self.endpoint(path)
        read = endpoint.api.xcvr_eeprom
        with cpoutil._eeprom_read_snapshot() as attach:
            attach(endpoint, endpoint.api)
            assert read.reader(0, 4) is None
            path.write_bytes(b"AB")
            assert read.reader(0, 4) == bytearray(b"AB")
            path.write_bytes(b"WXYZ")
            assert read.reader(0, 4) == bytearray(b"WXYZ")

    @pytest.mark.parametrize("base", [object, OptoeEepromReadWriteMixin])
    def test_snapshot_accepts_compatible_linear_readers(self, base, tmp_path):
        path = tmp_path / "eeprom"
        path.write_bytes(b"ABCD")

        class Endpoint(base):
            write_eeprom = None

            def __init__(self):
                self.reads = []
                self.api = DomSnapshotApi(self)

            def get_api(self):
                return self.api

            def get_eeprom_path(self):
                return str(path)

            def read_eeprom(self, offset, size):
                self.reads.append((offset, size))
                with path.open("rb") as eeprom:
                    eeprom.seek(offset)
                    return bytearray(eeprom.read(size))

        first, second = Endpoint(), Endpoint()
        first_eeprom = first.api.xcvr_eeprom
        second_eeprom = second.api.xcvr_eeprom
        original_first, original_second = first_eeprom.reader, second_eeprom.reader
        with cpoutil._eeprom_read_snapshot() as attach:
            attach(second, first.api)
            assert first_eeprom.reader is original_first
            attach(first)
            attach(second, second.api)
            assert first_eeprom.reader(0, 2) == bytearray(b"AB")
            assert second_eeprom.reader(1, 1) == bytearray(b"B")
            assert first.reads == [(0, 2)]
            assert not second.reads
        assert first_eeprom.reader is original_first
        assert second_eeprom.reader is original_second

    @pytest.mark.parametrize("path_error", [None, AttributeError, NotImplementedError, OSError, KeyError, ValueError])
    def test_snapshot_skips_unavailable_eeprom_path(self, tmp_path, monkeypatch, path_error):
        endpoint = self.endpoint(tmp_path / "unused")
        eeprom = endpoint.api.xcvr_eeprom
        original = eeprom.reader
        get_path = mock.Mock(side_effect=path_error) if path_error else None
        monkeypatch.setattr(endpoint, "get_eeprom_path", get_path)

        with cpoutil._eeprom_read_snapshot() as attach:
            attach(endpoint, endpoint.api)
            assert eeprom.reader is original

    def test_snapshot_expires_and_reader_restores_after_error(self, tmp_path):
        path = tmp_path / "eeprom"
        path.write_bytes(b"AB")
        endpoint = self.endpoint(path)
        read = endpoint.api.xcvr_eeprom
        original = read.reader
        with pytest.raises(RuntimeError, match="stop"):
            with cpoutil._eeprom_read_snapshot() as attach:
                attach(endpoint, endpoint.api)
                attach(endpoint, endpoint.api)
                assert read.reader(0, 2) == bytearray(b"AB")
                raise RuntimeError("stop")
        assert read.reader is original
        path.write_bytes(b"CD")
        with cpoutil._eeprom_read_snapshot() as attach:
            attach(endpoint, endpoint.api)
            assert read.reader(0, 2) == bytearray(b"CD")
        assert read.reader is original

    def test_custom_reader_is_not_wrapped(self, tmp_path):
        endpoint = self.endpoint(tmp_path / "unused")
        read = endpoint.api.xcvr_eeprom
        reader = mock.Mock(return_value=bytearray(b"AB"))
        read.reader = reader
        with cpoutil._eeprom_read_snapshot() as attach:
            attach(endpoint, endpoint.api)
            assert read.reader is reader
            assert read.reader(0, 2) == bytearray(b"AB")
            assert read.reader(0, 2) == bytearray(b"AB")
        assert reader.call_count == 2


class TestApplicationEepromSnapshot:
    @pytest.mark.parametrize("api_kind", ["cmis", "bailly"])
    @pytest.mark.parametrize("port", [None, "Ethernet0"])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_reuses_file_reads_without_changing_application_output(
            self, monkeypatch, tmp_path, api_kind, port, json_output):
        from types import SimpleNamespace
        from sonic_platform_base.sonic_xcvr.api.public.cmis import CmisApi
        from sonic_platform_base.sonic_xcvr.api.broadcom.bailly import BaillyApi
        from sonic_platform_base.sonic_xcvr.codes.broadcom.bailly import BaillyCodes
        from sonic_platform_base.sonic_xcvr.mem_maps.broadcom.bailly import BaillyMemMap

        path = tmp_path / "eeprom"
        data = bytearray(1024 * 1024)
        path.write_bytes(data)
        entries, endpoints = [], []
        expected = {0: list(range(8)), 1: [0, 7, 6, 5, 4, 3, 2, 1]}
        api_class = CmisApi if api_kind == "cmis" else BaillyApi
        for index, bank in enumerate((0, 1, 0)):
            endpoint = DomOptoeEndpoint(path)
            mem_map = BaillyMemMap(BaillyCodes, bank=bank, base_page=0)
            for lane, application in enumerate(expected[bank], 1):
                field = mem_map.get_field("{}_0_{}".format(consts.STAGED_CTRL_APSEL_FIELD, lane))
                data[field.get_offset()] = application << 4
            endpoint.api = api_class(cpoutil.XcvrEeprom(
                endpoint.read_eeprom, endpoint.write_eeprom, mem_map))
            endpoints.append(endpoint)
            name = "Ethernet{}".format(index * 8)
            entries.append((name, index + 1, SimpleNamespace(oe=endpoint), name))
        path.write_bytes(data)
        monkeypatch.setattr(cpoutil, "get_port_cpo_entries", lambda selected: [
            entry for entry in entries if selected is None or entry[3] == selected
        ])
        # One breakout view and two full-bank views, including a shared bank.
        monkeypatch.setattr(cpoutil.cpo_mapping, "lane_positions", lambda name, port_config: (
            (0, 1, 2, 3) if name == "Ethernet0" else tuple(range(8))))
        arguments = ["show", "interface", "speed", "application"]
        if port is not None:
            arguments.extend(["-p", port])
        if json_output:
            arguments.append("--json")

        @contextmanager
        def no_snapshot():
            yield lambda endpoint, api: None

        with mock.patch.object(cpoutil, "_eeprom_read_snapshot", no_snapshot):
            with mock.patch("builtins.open", wraps=open) as opened:
                baseline = invoke(arguments)
                baseline_reads = opened.call_count
        with mock.patch("builtins.open", wraps=open) as opened:
            optimized = invoke(arguments)
            optimized_reads = opened.call_count
        assert baseline.exit_code == optimized.exit_code == 0, (baseline.output, optimized.output)
        assert baseline.output == optimized.output
        if api_kind == "cmis" and port is not None:
            # This single-bank public API path has no repeated addresses.
            assert optimized_reads == baseline_reads
        else:
            assert optimized_reads < baseline_reads
        for endpoint in endpoints:
            assert endpoint.api.xcvr_eeprom.reader == endpoint.read_eeprom
        if json_output:
            records = json.loads(optimized.output)
            assert records["Ethernet0"]["Application Select Controls"] == {
                "lane{:02d}".format(lane): expected[0][lane] for lane in range(4)
            }
            if port is None:
                assert records["Ethernet8"]["Application Select Controls"] == {
                    "lane{:02d}".format(lane): application for lane, application in enumerate(expected[1])
                }
                assert records["Ethernet16"]["Application Select Controls"] == {
                    "lane{:02d}".format(lane): application for lane, application in enumerate(expected[0])
                }


class TestLaneStatusEepromSnapshot:
    def setup_method(self):
        TestDirectPlatformApiCommands.setup_method(self)

    @pytest.mark.parametrize("port", [None, "Ethernet0"])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_preserves_lane_states_and_reuses_shared_oe_els_reads(self, tmp_path, port, json_output):
        from sonic_platform_base.sonic_xcvr.api.public.cmis import CmisApi
        from sonic_platform_base.sonic_xcvr.api.public.elsfp import ElsfpApi
        from sonic_platform_base.sonic_xcvr.codes.public.cmis import CmisCodes
        from sonic_platform_base.sonic_xcvr.codes.public.elsfp import ElsfpCodes
        from sonic_platform_base.sonic_xcvr.mem_maps.public.cmis import CmisMemMap
        from sonic_platform_base.sonic_xcvr.mem_maps.public.cmis.elsfp import ElsfpMemMap
        from sonic_platform_base.sonic_xcvr.fields import elsfp_consts

        path = tmp_path / "eeprom"
        data = bytearray(1024 * 1024)
        oe_map = CmisMemMap(CmisCodes, bank=0)
        els_map = ElsfpMemMap(ElsfpCodes, bank=0)
        # CMIS byte 3 bits 3:1 encode ModuleLowPwr as 1.
        data[els_map.get_field(consts.MODULE_STATE).get_offset()] = 1 << 1
        data[els_map.get_field(elsfp_consts.LANE_ENABLE_FIELD).get_offset()] = 0x0F
        path.write_bytes(data)
        oe, els = DomOptoeEndpoint(path), DomOptoeEndpoint(path)
        oe.api = CmisApi(cpoutil.XcvrEeprom(oe.read_eeprom, oe.write_eeprom, oe_map))
        els.api = ElsfpApi(cpoutil.XcvrEeprom(els.read_eeprom, els.write_eeprom, els_map))
        self.cpo.oe, self.cpo.elsfp = oe, els
        arguments = ["show", "interface", "lane-status"]
        if port is not None:
            arguments.extend(["-p", port])
        if json_output:
            arguments.append("--json")

        @contextmanager
        def no_snapshot():
            yield lambda endpoint, api: None

        with mock.patch.object(cpoutil, "_eeprom_read_snapshot", no_snapshot):
            with mock.patch("builtins.open", wraps=open) as opened:
                baseline = invoke(arguments)
                before_reads = opened.call_count
        with mock.patch("builtins.open", wraps=open) as opened:
            optimized = invoke(arguments)
            after_reads = opened.call_count
        assert baseline.exit_code == optimized.exit_code == 0, (baseline.output, optimized.output)
        assert baseline.output == optimized.output
        if port is None:
            assert after_reads < before_reads
        else:
            # Without the module aggregate, a single port has no repeated reads.
            assert after_reads == before_reads
        for endpoint in (oe, els):
            assert endpoint.api.xcvr_eeprom.reader == endpoint.read_eeprom
        if json_output:
            records = json.loads(optimized.output)
            assert set(records) == ({"Ethernet0"} if port else {"Ethernet0", "Ethernet1"})
            assert "ELS Status" not in records["Ethernet0"]
            assert set(records["Ethernet0"]["ELS Lane State"]) == {"lane00", "lane01"}


class TestReadOptimizations:
    def setup_method(self):
        TestDirectPlatformApiCommands.setup_method(self)

    @pytest.mark.parametrize("state, expected", [(True, True), (False, False)])
    @pytest.mark.parametrize("index", [None, "0"])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_els_lpmode_reads_only_endpoint_hook(self, state, expected, index, json_output):
        arguments = ["show", "els", "lpmode"] + ([index] if index else [])
        if json_output:
            arguments.append("--json")
        with mock.patch.object(self.cpo, "get_lpmode", return_value=state) as read:
            with mock.patch.object(self.cpo.api, "get_elsfp_status", side_effect=AssertionError("aggregate read")):
                result = invoke(arguments)
        assert result.exit_code == 0, result.output
        read.assert_called_once_with()
        if json_output:
            assert json.loads(result.output) == {"els0": expected}
        else:
            assert ("On" if expected else "Off") in result.output

    @pytest.mark.parametrize("state", [None, "ModuleFault", "ModulePwrUp", "Unknown", ""])
    def test_els_lpmode_json_preserves_platform_state(self, state):
        with mock.patch.object(self.cpo, "get_lpmode", return_value=state):
            result = invoke(["show", "els", "lpmode", "0", "--json"])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == {"els0": state}

    @pytest.mark.parametrize("port", [None, "Ethernet0"])
    @pytest.mark.parametrize("json_output", [False, True])
    def test_tx_disable_snapshot_preserves_output_and_reuses_shared_reads(self, tmp_path, port, json_output):
        from sonic_platform_base.sonic_xcvr.api.public.cmis import CmisApi
        from sonic_platform_base.sonic_xcvr.codes.public.cmis import CmisCodes
        from sonic_platform_base.sonic_xcvr.mem_maps.public.cmis import CmisMemMap

        path = tmp_path / "eeprom"
        data = bytearray(1024 * 1024)
        mem_map = CmisMemMap(CmisCodes, bank=0)
        data[mem_map.get_field(consts.TX_DISABLE_FIELD).get_offset()] = 2
        path.write_bytes(data)
        endpoint = DomOptoeEndpoint(path)
        endpoint.api = CmisApi(cpoutil.XcvrEeprom(endpoint.read_eeprom, endpoint.write_eeprom, mem_map))
        endpoint.api.get_tx_disable_support = lambda: True
        self.cpo.oe = endpoint
        self.cpo.get_tx_disable = mock.Mock(side_effect=endpoint.api.get_tx_disable)
        arguments = ["show", "interface", "tx-disable"] + (["-p", port] if port else [])
        if json_output:
            arguments.append("--json")

        @contextmanager
        def no_snapshot():
            yield lambda endpoint, api=None: None

        with mock.patch.object(cpoutil, "_eeprom_read_snapshot", no_snapshot):
            with mock.patch("builtins.open", wraps=open) as opened:
                baseline = invoke(arguments)
                baseline_reads = opened.call_count
        with mock.patch("builtins.open", wraps=open) as opened:
            optimized = invoke(arguments)
            optimized_reads = opened.call_count
        assert baseline.exit_code == optimized.exit_code == 0, (baseline.output, optimized.output)
        assert baseline.output == optimized.output
        assert optimized_reads <= baseline_reads
        if port is None:
            assert optimized_reads < baseline_reads
        assert endpoint.api.xcvr_eeprom.reader == endpoint.read_eeprom

    def test_optional_snapshot_api_failure_preserves_platform_hook(self, tmp_path):
        endpoint = DomOptoeEndpoint(tmp_path / "unused")
        endpoint.get_api = mock.Mock(side_effect=RuntimeError("API unavailable"))
        self.cpo.oe = endpoint
        self.cpo.get_tx_disable = mock.Mock(return_value=[False, True])
        result = invoke(["show", "interface", "tx-disable", "-p", "Ethernet0", "--json"])
        assert result.exit_code == 0, result.output
        self.cpo.get_tx_disable.assert_called_once_with()
