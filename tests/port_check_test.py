#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for scripts/port_check.py (CPO port health check).

Run from the root of sonic-utilities:

    python3 -m pytest tests/port_check_test.py

No database, no chassis and no xcvrd are needed. sonic_platform is replaced
with an empty module for the duration of the import -- port_check builds the
chassis object at module level, which a build machine cannot do -- and every
layer above it is driven through an in-memory stand-in for DbAccess.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import types

import pytest

# The utility lives in scripts/; keep both the in-repo layout (this file in
# tests/) and a side-by-side layout (this file next to port_check.py) working.
_HERE = os.path.dirname(os.path.abspath(__file__))
for _path in ("scripts", os.path.join(_HERE, "..", "scripts"), _HERE):
    if _path not in sys.path:
        sys.path.append(_path)


def _import_port_check():
    """Import port_check with sonic_platform stubbed out, then restore."""
    fake_platform = types.ModuleType("sonic_platform.platform")
    fake_platform.Platform = type("Platform", (), {"get_chassis": lambda self: None})
    fake_pkg = types.ModuleType("sonic_platform")
    fake_pkg.platform = fake_platform

    saved = {name: sys.modules.get(name)
             for name in ("sonic_platform", "sonic_platform.platform")}
    sys.modules["sonic_platform"] = fake_pkg
    sys.modules["sonic_platform.platform"] = fake_platform
    try:
        import port_check
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    return port_check


port_check = _import_port_check()

# Rows every "healthy CPO port" test starts from. Individual tests override
# one table at a time with put(), so the failure each test is about stays
# visible in the test body.
GOOD_CONFIG = {"admin_status": "up", "index": "1", "speed": "1600000"}
GOOD_PORT_TABLE = {"admin_status": "up", "netdev_oper_status": "up"}
GOOD_EEPROM = {
    "type": "QSFP-DD Double Density 8X Pluggable Transceiver",
    "manufacturer": "Micas",
    "model": "CPO-OE-1",
    "serial": "SN0001",
    "els_vendor_pn": "ELS-PN-1",
    "els_vendor_sn": "ELS-SN-1",
    "els_vendor_oui": "0x1234",
}
GOOD_DOM = {"rx1power": "-2.5", "tx1power": "-2.0", "temperature": "45.0", "voltage": "3.3"}
GOOD_DOM_THRESHOLD = {
    "rxpower1highalarm": "2.0",
    "rxpower1lowalarm": "-10.0",
    "txpower1highalarm": "2.0",
    "txpower1lowalarm": "-10.0",
    "temphighalarm": "80",
    "vcc1highalarm": "3.6",
}
GOOD_STATUS_SW = {"cmis_state": "module ready"}
GOOD_STATUS_FLAG = {"rx1los": "False", "tx1los": "False", "els_module_low_power_state": "high power"}
GOOD_PHY = {
    "phy_rx_signal_detect": json.dumps({"0": ["T", 0, 0]}),
    "phy_rx_lock": json.dumps({"0": ["T", 0, 0]}),
}
THRESHOLDS = {"fiber": {"rx_low_dbm": -8.0}, "fdr": {"critical_bin": 1}}


# ---------------------------------------------------------------------------
# In-memory stand-ins
# ---------------------------------------------------------------------------
class FakeDb:
    """DbAccess with rows in a dict: (db, table, key) -> {field: value}."""

    def __init__(self):
        self.rows = {}
        self.oid_map = {}
        self.write_ok = True
        self.fail_connect = False
        self.writes = []
        self.connect_calls = []

    # --- building -----------------------------------------------------
    def put(self, db, table, key, row):
        self.rows[(db, table, key)] = dict(row)
        return self

    def drop(self, db, table, key):
        self.rows.pop((db, table, key), None)
        return self

    # --- DbAccess interface -------------------------------------------
    def connect(self, db_name, namespace=""):
        self.connect_calls.append((db_name, namespace))
        return None if self.fail_connect else object()

    def get_one(self, db_name, table, key, namespace=""):
        return dict(self.rows.get((db_name, table, key), {}))

    def get_all(self, db_name, table, namespace=""):
        return {k: dict(v) for (d, t, k), v in self.rows.items()
                if d == db_name and t == table}

    def has_rows(self, db_name, table, namespace=""):
        return bool(self.get_all(db_name, table, namespace))

    def portname_to_oid_map(self, namespace=""):
        return dict(self.oid_map)

    def write_row(self, db_name, table, key, fields, namespace=""):
        self.writes.append((db_name, table, key, dict(fields)))
        if not self.write_ok:
            return False
        self.rows[(db_name, table, key)] = {k: str(v) for k, v in fields.items()}
        return True

    def reset(self):
        self.rows.clear()


def healthy_db(port="Ethernet0", oid="oid1"):
    """A CPO port whose every table says "fine"."""
    db = FakeDb()
    db.oid_map = {port: oid}
    db.put(port_check.DB_CONFIG, port_check.T_PORT, port, GOOD_CONFIG)
    db.put(port_check.DB_STATE, port_check.T_PORT_TABLE, port, GOOD_PORT_TABLE)
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_INFO, port, GOOD_EEPROM)
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, port, GOOD_DOM)
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_THRESHOLD, port, GOOD_DOM_THRESHOLD)
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_SW, port, GOOD_STATUS_SW)
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, port, GOOD_STATUS_FLAG)
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:%s" % oid, "", GOOD_PHY)
    return db


def data_of(db, port="Ethernet0", namespace="", thresholds=None):
    return port_check.PortData(port, namespace, db,
                               thresholds=THRESHOLDS if thresholds is None else thresholds,
                               portname_to_oid_map=db.oid_map)


class RecordingLog:
    """MonitorLogger that only remembers what it was told."""

    def __init__(self):
        self.entries = []

    @staticmethod
    def gate_line(port, name, value, raw):
        layer = port_check.GATE_LAYER.get(port_check.canonical_gate(name), "-")
        return "GATE L%s %s=%s for %s (raw=%s)" % (layer, name, value, port, raw)

    def _add(self, channel, severity, msg):
        self.entries.append((channel, severity, msg))

    def log(self, severity, msg):
        self._add("log", severity, msg)

    def to_syslog(self, severity, msg):
        self._add("syslog", severity, msg)

    def detail(self, severity, msg):
        self._add("detail", severity, msg)

    def debug(self, msg):
        self._add("debug", None, msg)

    def notice(self, msg):
        self.log(port_check.Severity.NOTICE, msg)

    def warning(self, msg):
        self.log(port_check.Severity.WARNING, msg)

    def error(self, msg):
        self.log(port_check.Severity.ERR, msg)

    def info(self, msg):
        self.log(port_check.Severity.INFO, msg)

    # --- assertions helpers -------------------------------------------
    def messages(self):
        return [msg for _, _, msg in self.entries]

    def channels(self, channel):
        return [msg for ch, _, msg in self.entries if ch == channel]

    def levels(self, channel="log"):
        return [sev for ch, sev, _ in self.entries if ch == channel]


@pytest.fixture
def log():
    return RecordingLog()


@pytest.fixture
def no_sleep(monkeypatch):
    """The FEC checker waits between reads; tests do not."""
    monkeypatch.setattr(port_check.time, "sleep", lambda _seconds: None)


def fake_module(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    return module


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def test_lane_mask_builds_a_bitmap():
    assert port_check.lane_mask([0, 1]) == "0x03"
    assert port_check.lane_mask([7]) == "0x80"
    assert port_check.lane_mask([]) == ""
    assert port_check.lane_mask([None, -1]) == ""


def test_text_helpers_normalise_database_values():
    assert port_check.to_text(None) == ""
    assert port_check.to_text("  up  ") == "up"
    assert port_check.to_lower_text(" UP ") == "up"
    assert port_check.lowercase_field_names({"AdMin_Status": "up"}) == {"admin_status": "up"}


def test_to_bool_accepts_sonic_spellings():
    for text in ("1", "true", "YES", "on", "up", "ok", "present"):
        assert port_check.to_bool(text) is True
    for text in ("0", "false", "no", "off", "down", "absent"):
        assert port_check.to_bool(text) is False
    assert port_check.to_bool("maybe") is None
    assert port_check.to_bool(None) is None


def test_to_float_rejects_garbage():
    assert port_check.to_float("1,234.5") == 1234.5
    assert port_check.to_float("N/A") is None
    assert port_check.to_float("") is None
    assert port_check.to_float("nan") is None
    assert port_check.to_float("inf") is None
    assert port_check.to_float(None) is None


def test_all_in_and_first_field():
    assert port_check.all_in(("a", "b"), ("a", "b", "c")) is True
    assert port_check.all_in(("a", "z"), ("a", "b")) is False
    assert port_check.first_field({}, "index") == ""
    assert port_check.first_field({"Index": "3"}, "index") == "3"
    assert port_check.first_field({"index": "", "other": "1"}, "index", "other") == "1"
    assert port_check.first_float_field({"temp": "42.5"}, "temperature", "temp") == 42.5


def test_truncate_and_join_and_evidence():
    assert port_check.truncate("abc", 10) == "abc"
    assert port_check.truncate("abcdefghij", 6) == "abc..."
    assert port_check.join_or_dash([]) == "-"
    assert port_check.join_or_dash(["a", "b"]) == "a,b"
    assert port_check.evidence([("a", None), ("b", ""), ("c", 1)]) == "c=1"
    assert port_check.evidence([]) == ""


def test_port_name_sort_key_orders_numerically():
    names = ["Ethernet128", "Ethernet8", "EthernetO0"]
    assert sorted(names, key=port_check.port_name_sort_key)[:2] == ["Ethernet8", "Ethernet128"]
    assert port_check.port_name_sort_key("EthernetO0") == ("EthernetO", 0, "EthernetO0")


# ---------------------------------------------------------------------------
# Gate ladder
# ---------------------------------------------------------------------------
def test_legacy_gate_name_still_fires():
    """A gate saved by an older build must not read as 'did not fire'."""
    assert port_check.gate_is_set("MODULE_ABSENT",
                                  {port_check.G_ELS_MODULE_ABSENT: True}) is True
    assert port_check.gate_is_set(port_check.G_ELS_MODULE_ABSENT,
                                  {"MODULE_ABSENT": True}) is True
    assert port_check.gate_is_set("MODULE_ABSENT", {}) is False


def test_gate_descriptions_have_both_directions():
    assert port_check.canonical_gate("PORT_ADMIN_DOWN") == port_check.G_CPO_PORT_ADMIN_DOWN
    assert "admin_status is up" in port_check.gate_run_condition("PORT_ADMIN_DOWN")
    assert "admin_status is not up" in port_check.gate_skip_reason("PORT_ADMIN_DOWN")
    # An unknown gate keeps its own name in both directions.
    assert port_check.gate_skip_reason("NOT_A_GATE") == "NOT_A_GATE"
    assert port_check.gate_run_condition("NOT_A_GATE") == "NOT_A_GATE"


def test_outermost_gate_is_reported():
    """Port admin down (L2) is the cause; fiber absent (L4) is its symptom."""
    gates = {
        port_check.G_CPO_PORT_ADMIN_DOWN: True,
        port_check.G_CPO_FIBER_ABSENT: True,
    }
    blocker = port_check.topmost_fired_gate(
        (port_check.G_CPO_FIBER_ABSENT, port_check.G_CPO_PORT_ADMIN_DOWN), gates)
    assert blocker == port_check.G_CPO_PORT_ADMIN_DOWN


def test_gate_ties_keep_the_order_the_checker_declared():
    gates = {port_check.G_CPO_PORT_OPER_DOWN: True, port_check.G_ELS_NO_DOM: True}
    names = (port_check.G_ELS_NO_DOM, port_check.G_CPO_PORT_OPER_DOWN)
    assert port_check.topmost_fired_gate(names, gates) == port_check.G_ELS_NO_DOM


def test_no_gate_fired_returns_empty_string():
    names = (port_check.G_CPO_PORT_ADMIN_DOWN, port_check.G_ELS_MODULE_ABSENT)
    assert port_check.topmost_fired_gate(names, {}) == ""


# ---------------------------------------------------------------------------
# xcvrd probe
# ---------------------------------------------------------------------------
def test_xcvrd_probe_never_blocks_the_round(monkeypatch):
    """No psutil means 'assume running': the probe must not silence a round."""
    monkeypatch.setattr(port_check, "psutil", None)
    assert port_check.xcvrd_is_running() is True


def test_xcvrd_probe_finds_the_process_by_name_or_cmdline(monkeypatch):
    class Proc:
        def __init__(self, info):
            self.info = info

    class FakePsutil:
        NoSuchProcess = type("NoSuchProcess", (Exception,), {})
        AccessDenied = type("AccessDenied", (Exception,), {})

        def __init__(self, procs):
            self.procs = procs

        def process_iter(self, fields):
            return iter(self.procs)

    monkeypatch.setattr(port_check, "psutil", FakePsutil([Proc({"name": "xcvrd", "cmdline": []})]))
    assert port_check.xcvrd_is_running() is True

    monkeypatch.setattr(port_check, "psutil",
                        FakePsutil([Proc({"name": "python3", "cmdline": ["python3", "/usr/bin/xcvrd"]})]))
    assert port_check.xcvrd_is_running() is True

    monkeypatch.setattr(port_check, "psutil", FakePsutil([Proc({"name": "bash", "cmdline": None})]))
    assert port_check.xcvrd_is_running() is False


def test_xcvrd_probe_ignores_processes_that_vanished(monkeypatch):
    class FakePsutil:
        NoSuchProcess = type("NoSuchProcess", (Exception,), {})
        AccessDenied = type("AccessDenied", (Exception,), {})

        def __init__(self):
            self.procs = [self._gone(), self._alive()]

        def _gone(self):
            exc = self.NoSuchProcess

            class Gone:
                @property
                def info(self):
                    raise exc("gone")
            return Gone()

        @staticmethod
        def _alive():
            return type("Alive", (), {"info": {"name": "bash", "cmdline": []}})()

        def process_iter(self, fields):
            return iter(self.procs)

    monkeypatch.setattr(port_check, "psutil", FakePsutil())
    assert port_check.xcvrd_is_running() is False


# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------
def test_threshold_number_walks_the_path():
    cfg = {"fiber": {"rx_low_dbm": "-8.0"}, "fdr": {"critical_bin": 2}}
    assert port_check.threshold_number(cfg, ("fiber", "rx_low_dbm")) == -8.0
    assert port_check.threshold_number(cfg, ("fiber", "missing")) is None
    assert port_check.threshold_number({"fiber": "not-a-dict"}, ("fiber", "rx_low_dbm")) is None
    assert port_check.threshold_number(cfg, ("nope",)) is None


def test_validate_thresholds_lists_missing_keys():
    problems = port_check.validate_thresholds({"fiber": {"rx_low_dbm": -8.0}})
    assert problems == ["missing_or_invalid:fdr.critical_bin"]
    assert port_check.validate_thresholds(
        {"fiber": {"rx_low_dbm": -8.0}, "fdr": {"critical_bin": 1}}) == []


def test_missing_threshold_file_is_a_config_error():
    with pytest.raises(port_check.ConfigError):
        port_check.load_thresholds("/nonexistent/port_health_thresholds.json")


def test_load_thresholds_reads_json_and_rejects_non_objects(tmp_path):
    good = tmp_path / "ok.json"
    good.write_text(json.dumps({"fiber": {"rx_low_dbm": -8.0}}), encoding="utf-8")
    assert port_check.load_thresholds(str(good)) == {"fiber": {"rx_low_dbm": -8.0}}

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not json", encoding="utf-8")
    with pytest.raises(port_check.ConfigError):
        port_check.load_thresholds(str(bad_json))

    not_object = tmp_path / "list.json"
    not_object.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(port_check.ConfigError):
        port_check.load_thresholds(str(not_object))


def test_device_hwsku_and_default_path_follow_sonic_py_common(monkeypatch):
    device_info = fake_module("device_info",
                              get_hwsku=lambda: " M2-W6940-64X1-FR4 ",
                              get_platform=lambda: "x86_64-micas")
    monkeypatch.setitem(sys.modules, "sonic_py_common", fake_module("sonic_py_common"))
    monkeypatch.setitem(sys.modules, "sonic_py_common.device_info", device_info)

    assert port_check.device_hwsku() == "M2-W6940-64X1-FR4"
    assert port_check.default_threshold_path() == os.path.join(
        "/usr/share/sonic/device", "x86_64-micas", "M2-W6940-64X1-FR4",
        port_check.THRESHOLD_FILENAME)


def test_device_hwsku_and_default_path_fall_back_without_sonic_py_common(monkeypatch):
    monkeypatch.setitem(sys.modules, "sonic_py_common", None)
    monkeypatch.setitem(sys.modules, "sonic_py_common.device_info", None)
    assert port_check.device_hwsku() is None
    assert port_check.default_threshold_path() == port_check.LEGACY_THRESHOLD_PATH


def test_device_hwsku_falls_back_when_helpers_raise(monkeypatch):
    def boom():
        raise RuntimeError("no platform")

    device_info = fake_module("device_info", get_hwsku=boom, get_platform=boom)
    monkeypatch.setitem(sys.modules, "sonic_py_common", fake_module("sonic_py_common"))
    monkeypatch.setitem(sys.modules, "sonic_py_common.device_info", device_info)
    assert port_check.device_hwsku() is None
    assert port_check.default_threshold_path() == port_check.LEGACY_THRESHOLD_PATH


# ---------------------------------------------------------------------------
# DbAccess
# ---------------------------------------------------------------------------
class FakeTable:
    def __init__(self, store, name, fail_get_keys=False, fail_get=False):
        self.store = store
        self.name = name
        self.fail_get_keys = fail_get_keys
        self.fail_get = fail_get

    def getKeys(self):
        if self.fail_get_keys:
            raise RuntimeError("no keys")
        return list(self.store.get(self.name, {}))

    def get(self, key):
        if self.fail_get:
            raise RuntimeError("no row")
        row = self.store.get(self.name, {}).get(key)
        if row is None:
            return False, []
        return True, list(row.items())

    def set(self, key, pairs):
        self.store.setdefault(self.name, {})[key] = dict(pairs)


def install_fake_swss(monkeypatch, store, fail_table=None, fail_connector=False):
    class FakeSwss:
        @staticmethod
        def DBConnector(db_name, timeout, wait, namespace):
            if fail_connector:
                raise RuntimeError("no db")
            store.setdefault(db_name, {})
            return types.SimpleNamespace(db_name=db_name, store=store[db_name])

        @staticmethod
        def Table(conn, name):
            if fail_table and fail_table == name:
                raise RuntimeError("no table")
            return FakeTable(conn.store, name)

    monkeypatch.setattr(port_check.DbAccess, "_swss", staticmethod(lambda: FakeSwss))
    monkeypatch.setitem(sys.modules, "sonic_py_common", None)
    monkeypatch.setitem(sys.modules, "sonic_py_common.daemon_base", None)
    return FakeSwss


def test_db_access_reads_rows_and_caches_them(monkeypatch):
    store = {port_check.DB_CONFIG: {port_check.T_PORT: {"Ethernet0": {"admin_status": "up"}}}}
    install_fake_swss(monkeypatch, store)
    db = port_check.DbAccess(RecordingLog())

    assert db.connect(port_check.DB_CONFIG) is not None
    assert db.get_one(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0") == {"admin_status": "up"}
    assert db.get_one(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet4") == {}
    assert db.get_all(port_check.DB_CONFIG, port_check.T_PORT) == {
        "Ethernet0": {"admin_status": "up"}}
    assert db.has_rows(port_check.DB_CONFIG, port_check.T_PORT) is True
    assert db.has_rows(port_check.DB_CONFIG, "OTHER") is False
    # Cached: a second read does not re-open the table.
    port_check.DbAccess(RecordingLog())
    db.reset()
    assert db.get_one(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0") == {"admin_status": "up"}


def test_db_access_survives_a_broken_table(monkeypatch):
    store = {port_check.DB_CONFIG: {port_check.T_PORT: {"Ethernet0": {"admin_status": "up"}}}}
    install_fake_swss(monkeypatch, store, fail_table=port_check.T_PORT)
    db = port_check.DbAccess(RecordingLog())
    assert db.get_all(port_check.DB_CONFIG, port_check.T_PORT) == {}
    assert db.get_one(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0") == {}
    assert db.write_row(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"a": 1}) is False


def test_db_access_marks_an_unreachable_database(monkeypatch):
    store = {}
    install_fake_swss(monkeypatch, store, fail_connector=True)
    db = port_check.DbAccess(RecordingLog())
    assert db.connect(port_check.DB_CONFIG) is None
    assert db.failed is True
    assert db.table(port_check.DB_CONFIG, port_check.T_PORT) is None


def test_db_access_get_all_skips_rows_that_cannot_be_read(monkeypatch):
    class HalfBrokenTable(FakeTable):
        def get(self, key):
            if key == "Ethernet4":
                raise RuntimeError("gone")
            return super().get(key)

    store = {port_check.DB_CONFIG: {port_check.T_PORT: {
        "Ethernet0": {"admin_status": "up"}, "Ethernet4": {"admin_status": "up"}}}}

    class FakeSwss:
        DBConnector = staticmethod(lambda db, timeout, wait, namespace: types.SimpleNamespace(store=store[db]))
        Table = staticmethod(lambda conn, name: HalfBrokenTable(conn.store, name))

    monkeypatch.setattr(port_check.DbAccess, "_swss", staticmethod(lambda: FakeSwss))
    monkeypatch.setitem(sys.modules, "sonic_py_common", None)
    db = port_check.DbAccess(RecordingLog())
    assert list(db.get_all(port_check.DB_CONFIG, port_check.T_PORT)) == ["Ethernet0"]


def test_db_access_write_row_persists_and_reports_failure(monkeypatch):
    store = {port_check.DB_CONFIG: {port_check.T_PORT: {}}}
    install_fake_swss(monkeypatch, store)
    db = port_check.DbAccess(RecordingLog())
    assert db.write_row(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0",
                        {"admin_status": "up", "index": 1}) is True
    assert store[port_check.DB_CONFIG][port_check.T_PORT]["Ethernet0"] == {
        "admin_status": "up", "index": "1"}

    class BrokenTable(FakeTable):
        def set(self, key, pairs):
            raise RuntimeError("write rejected")

    class FakeSwss:
        DBConnector = staticmethod(lambda db, timeout, wait, namespace: types.SimpleNamespace(store=store[db]))
        Table = staticmethod(lambda conn, name: BrokenTable(conn.store, name))

    monkeypatch.setattr(port_check.DbAccess, "_swss", staticmethod(lambda: FakeSwss))
    broken = port_check.DbAccess(RecordingLog())
    assert broken.write_row(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"a": 1}) is False


def test_portname_to_oid_map_reads_both_layouts(monkeypatch):
    flat = {port_check.DB_COUNTERS: {port_check.T_COUNTERS_NAME_MAP: {
        "": {"Ethernet0": "oid1", "Ethernet4": ""}}}}
    install_fake_swss(monkeypatch, flat)
    assert port_check.DbAccess(RecordingLog()).portname_to_oid_map() == {"Ethernet0": "oid1"}

    per_row = {port_check.DB_COUNTERS: {port_check.T_COUNTERS_NAME_MAP: {
        "Ethernet0": {"oid": "oid1"}, "Ethernet4": {"9": "oid2"}, "Ethernet8": {"a": "1", "b": "2"}}}}
    install_fake_swss(monkeypatch, per_row)
    assert port_check.DbAccess(RecordingLog()).portname_to_oid_map() == {
        "Ethernet0": "oid1", "Ethernet4": "oid2"}


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
def test_truncating_handler_empties_the_file_and_leaves_a_marker(tmp_path):
    path = tmp_path / "detail.log"
    handler = port_check.TruncatingFileHandler(str(path), max_bytes=200)
    logger = logging.getLogger("port_check.truncate.test")
    logger.handlers = []
    logger.propagate = False
    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)

    for index in range(20):
        logger.debug("line %d %s" % (index, "x" * 40))

    handler.close()
    text = path.read_text(encoding="utf-8")
    assert handler.truncation_count >= 1
    assert "DETAIL_LOG_TRUNCATED" in text
    assert len(text) < 4000


def test_truncating_handler_measures_a_missing_file_as_zero(tmp_path):
    path = tmp_path / "detail.log"
    handler = port_check.TruncatingFileHandler(str(path), max_bytes=0)
    handler.close()
    path.unlink()
    assert handler._size() == 0


def test_monitor_logger_writes_both_channels(tmp_path):
    path = tmp_path / "detail.log"
    monitor = port_check.MonitorLogger("port_check.logging.test", level="DEBUG",
                                       use_syslog=False, detail_path=str(path))
    monitor.notice("n")
    monitor.warning("w")
    monitor.error("e")
    monitor.info("i")
    monitor.log(port_check.Severity.ERR, "both")
    monitor.to_syslog(port_check.Severity.ERR, "syslog-only")
    monitor.detail(port_check.Severity.DEBUG, "detail-only")
    monitor.debug("debug")

    text = path.read_text(encoding="utf-8")
    assert "n" in text and "w" in text and "e" in text and "i" in text
    assert "both" in text and "detail-only" in text and "debug" in text


def test_monitor_logger_level_mapping():
    assert port_check.MonitorLogger._level("debug") == logging.DEBUG
    assert port_check.MonitorLogger._level("NOTICE") == logging.INFO + 1
    assert port_check.MonitorLogger._level("ERROR") == logging.ERROR
    assert port_check.MonitorLogger._level("CRIT") == logging.CRITICAL
    assert port_check.MonitorLogger._level("nonsense") == logging.INFO + 1

    assert port_check.MonitorLogger._py_level(port_check.Severity.EMERG) == logging.CRITICAL
    assert port_check.MonitorLogger._py_level(port_check.Severity.ERR) == logging.ERROR
    assert port_check.MonitorLogger._py_level(port_check.Severity.WARNING) == logging.WARNING
    assert port_check.MonitorLogger._py_level(port_check.Severity.NOTICE) == logging.INFO + 1
    assert port_check.MonitorLogger._py_level(port_check.Severity.INFO) == logging.INFO
    assert port_check.MonitorLogger._py_level(port_check.Severity.DEBUG) == logging.DEBUG


def test_monitor_logger_gate_line_names_the_layer():
    line = port_check.MonitorLogger.gate_line(
        "Ethernet0", port_check.G_CPO_PORT_ADMIN_DOWN, True, None)
    assert line.startswith("GATE L2 CPO_PORT_ADMIN_DOWN=true")
    assert "raw=unknown" in line
    unknown = port_check.MonitorLogger.gate_line("Ethernet0", "NOT_A_GATE", False, False)
    assert unknown.startswith("GATE L- NOT_A_GATE=false")


def test_monitor_logger_survives_missing_detail_directory(tmp_path, capsys):
    monitor = port_check.MonitorLogger("port_check.logging.baddir", use_syslog=False,
                                       detail_path=str(tmp_path / "missing" / "x.log"))
    assert monitor.detail_path == ""
    monitor.notice("still works")


def test_monitor_logger_falls_back_when_syslog_is_unavailable(monkeypatch):
    class BrokenSysLog:
        LOG_USER = 1
        priority_map = {}

        def __init__(self, *args, **kwargs):
            raise OSError("no /dev/log")

    monkeypatch.setattr(logging.handlers, "SysLogHandler", BrokenSysLog)
    monitor = port_check.MonitorLogger("port_check.logging.nosyslog", use_syslog=True,
                                       detail_path=None)
    monitor.notice("stderr only")
    assert monitor.detail_path == ""


# ---------------------------------------------------------------------------
# PortData
# ---------------------------------------------------------------------------
def test_port_data_reads_config_and_state_rows():
    db = healthy_db()
    data = data_of(db)
    assert data.port_config_info["admin_status"] == "up"
    assert data.port_state_info["netdev_oper_status"] == "up"
    assert data.admin == "up"
    assert data.oper_status() is False
    assert data.admin_down_value() is False
    assert data.module_presence_value() is True
    assert data.cmis_state == "module ready"


def test_port_data_reports_admin_down_field_by_field():
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0",
           {"admin_status": "down", "index": "1"})
    db.put(port_check.DB_STATE, port_check.T_PORT_TABLE, "Ethernet0",
           {"admin_status": "up", "netdev_oper_status": "up"})
    assert data_of(db).admin_down_value() is True

    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"index": "1"})
    db.put(port_check.DB_STATE, port_check.T_PORT_TABLE, "Ethernet0", {"netdev_oper_status": "up"})
    assert data_of(db).admin_down_value() is True

    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"admin_status": "up"})
    db.put(port_check.DB_STATE, port_check.T_PORT_TABLE, "Ethernet0", {})
    # The configured state alone is enough: no applied state is not a conflict.
    assert data_of(db).admin_down_value() is False

    db.put(port_check.DB_STATE, port_check.T_PORT_TABLE, "Ethernet0",
           {"admin_status": "up", "netdev_oper_status": "down"})
    assert data_of(db).admin_down_value() is False
    assert data_of(db).oper_status() is True
    assert data_of(db).admin == "up"


def test_port_data_admin_unknown_when_nothing_is_stored():
    assert data_of(FakeDb()).admin == "unknown"


def test_port_data_cmis_and_module_state():
    db = healthy_db()
    assert data_of(db).cmis_state == "module ready"
    assert data_of(db).els_cmis_state == "high power"
    assert data_of(db).module_state == ""
    assert data_of(db).cmis_not_ready_value() is False

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_SW, "Ethernet0", {})
    assert data_of(db).cmis_not_ready_value() is True

    for value in ("failed", "unknown", "not ready", "not_ready"):
        db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_SW, "Ethernet0",
               {"cmis_state": value})
        assert data_of(db).cmis_not_ready_value() is True

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS, "Ethernet0",
           {"module_state": "Offline"})
    assert data_of(db).module_state == "offline"


def test_port_data_eeprom_presence_and_readability():
    empty = data_of(FakeDb())
    assert empty.module_presence_value() is False
    assert empty.eeprom_unreadable_value() is False

    db = healthy_db()
    assert data_of(db).eeprom_unreadable_value() is False

    for row in ({"type": "n/a"}, {"manufacturer": "N/A", "model": "na", "serial": "0"},
                {"manufacturer": "0xff", "model": "0x00", "serial": "0x00"}):
        db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_INFO, "Ethernet0", row)
        assert data_of(db).eeprom_unreadable_value() is True


def test_port_data_copper_value_follows_the_temperature_string():
    db = healthy_db()
    assert data_of(db).copper_value() is False
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, "Ethernet0",
           {"temperature": "N/A"})
    assert data_of(db).copper_value() is True
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, "Ethernet0", {})
    assert data_of(db).copper_value() is True
    assert data_of(FakeDb()).copper_value() is False


def test_port_data_dom_and_threshold_presence():
    assert data_of(FakeDb()).dom_missing_value() is True
    assert data_of(healthy_db()).dom_missing_value() is False

    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, "Ethernet0",
           {"temperature": "40"})
    assert data_of(db).dom_missing_value() is False

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, "Ethernet0", {"vendor": "x"})
    assert data_of(db).dom_missing_value() is True

    assert data_of(FakeDb()).threshold_missing_value() is True
    assert data_of(healthy_db()).threshold_missing_value() is False

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_THRESHOLD, "Ethernet0",
           {"vendor": "x"})
    assert data_of(db).threshold_missing_value() is True

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_THRESHOLD, "Ethernet0",
           {"TempHighAlarm": "80"})
    assert data_of(db).threshold_missing_value() is False


def test_port_data_fiber_absent_reads_rx_los_per_lane():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"rx1los": "True", "rx2los": "True"})
    assert data_of(db).fiber_absent_value() is True

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"rx1los": "True", "rx2los": "False"})
    assert data_of(db).fiber_absent_value() is False


def test_port_data_flag_parser_covers_module_and_lane_flags():
    db = healthy_db()
    data = data_of(db)

    temp = data.lane_tx_rx_power_bias_temp_alarm_info(
        {"tempHAlarm": "True", "tempLAlarm": "False", "vccHWarn": "1"}, "", "temp")
    assert temp == {0: False}
    assert data.lane_tx_rx_power_bias_temp_alarm_info(
        {"tempHAlarm": "True"}, "", "temp", "HAlarm") == {0: True}
    assert data.lane_tx_rx_power_bias_temp_alarm_info(
        {"tempHAlarm": "True"}, "", "temp", "LAlarm") == {}

    els = data.lane_tx_rx_power_bias_temp_alarm_info(
        {"els_tempHAlarm": "True"}, "", "els_temp", "HAlarm")
    assert els == {0: True}
    assert data.lane_tx_rx_power_bias_temp_alarm_info(
        {"vccHAlarm": "True"}, "", "els_vcc") == {}

    power = data.lane_tx_rx_power_bias_temp_alarm_info(
        {"tx1powerHAlarm": "True", "rx1powerHAlarm": "True", "tx2powerHAlarm": "maybe"}, "tx", "power")
    assert power == {1: True}
    assert data.lane_tx_rx_power_bias_temp_alarm_info(
        {"tx1powerHAlarm": "True"}, "rx", "power") == {}

    bias = data.lane_tx_rx_power_bias_temp_alarm_info(
        {"tx1biasLAlarm": "1", "tx2biasLAlarm": "0"}, "tx", "bias", "LAlarm")
    assert bias == {1: True, 2: False}

    fault = data.lane_tx_rx_power_bias_temp_alarm_info({"tx1fault": "True"}, "tx", "fault")
    assert fault == {1: True}

    los = data.lane_tx_rx_power_bias_temp_alarm_info(
        {"rx1los": "True", "tx1los": "True"}, "rx", "los")
    assert los == {1: True}
    hostlane = data.lane_tx_rx_power_bias_temp_alarm_info(
        {"rx1los": "True", "rx1los_hostlane": "False"}, "rx", "los", variant="hostlane")
    assert hostlane == {1: False}

    cdrlol = data.lane_tx_rx_power_bias_temp_alarm_info({"tx2cdrlol": "True"}, "tx", "cdrlol")
    assert cdrlol == {2: True}

    eq = data.lane_tx_rx_power_bias_temp_alarm_info({"tx2_eq_fault": "True"}, "tx", "eq_fault")
    assert eq == {2: True}

    assert data.lane_tx_rx_power_bias_temp_alarm_info({"x": "1"}, "", "unknown-kind") == {}


def test_port_data_power_and_bias_values():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, "Ethernet0",
           {"rx1power": "-2.5", "tx1power": "-2.0", "tx2bias": "6.5"})
    data = data_of(db)
    assert data.lane_tx_rx_power_bias_info("rx", "power") == {1: -2.5}
    assert data.lane_tx_rx_power_bias_info("tx", "power")[1] == -2.0
    assert data.lane_tx_rx_power_bias_info("tx", "bias")[2] == 6.5

    # A module-level field with no lane number is reported on lane 1.
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_SENSOR, "Ethernet0",
           {"rxpower": "-3.0"})
    assert data_of(db).lane_tx_rx_power_bias_info("rx", "power") == {1: -3.0}


def test_port_data_lane_attr_parses_json_and_plain_values():
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:oid1", "", {
        "phy_rx_signal_detect": json.dumps({"0": ["F", 0, 0], "1": ["T", 0, 0]}),
        "phy_rx_lock": json.dumps({"0": True, "1": "0", "2": 1}),
        "broken": "not json",
        "listy": "[1, 2]",
        "badlane": json.dumps({"x": "1"}),
        "empty": json.dumps({"3": []}),
    })
    data = data_of(db)
    assert data.lane_attr("phy_rx_signal_detect") == {0: False, 1: True}
    assert data.lane_attr("phy_rx_lock") == {0: True, 1: False, 2: True}
    assert data.lane_attr("broken") == {}
    assert data.lane_attr("listy") == {}


def test_port_data_lane_snr_vga_info_matches_both_shapes():
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:oid1", "", {
        "snr0": "21.5", "lane1_snr": "19.0", "vga0": "3", "snrX": "1"})
    data = data_of(db)
    assert data.lane_snr_vga_info("snr") == {0: 21.5, 1: 19.0}
    assert data.lane_snr_vga_info("vga") == {0: 3.0}


def test_port_data_counters_need_an_oid():
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "COUNTERS:oid1", "", {"SAI_PORT_STAT_IF_IN_FEC_CORRECTABLE_FRAMES": "7"})
    db.put(port_check.DB_COUNTERS, "RATES:oid1", "", {"SAI_PORT_STAT_IF_IN_FEC_CODEWORD_ERRORS_S1_last": "5"})
    data = data_of(db)
    assert data.get_counters_field("SAI_PORT_STAT_IF_IN_FEC_CORRECTABLE_FRAMES") == 7
    assert data.get_counters_field("missing") is None
    assert data.get_fdr_counters_field("SAI_PORT_STAT_IF_IN_FEC_CODEWORD_ERRORS_S1_last") == 5
    assert data.get_fdr_counters_field("missing") is None

    no_oid = port_check.PortData("Ethernet0", "", db, portname_to_oid_map={})
    assert no_oid.get_counters() == {}
    assert no_oid.get_counters_field("x") is None
    assert no_oid.get_fdr_counters() == {}
    assert no_oid.get_fdr_counters_field("x") is None
    assert no_oid.has_counters_oid_value() is None


def test_port_data_counts_bad_counter_values_as_missing():
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "COUNTERS:oid1", "", {"bad": "abc"})
    db.put(port_check.DB_COUNTERS, "RATES:oid1", "", {"bad": "abc"})
    data = data_of(db)
    assert data.get_counters_field("bad") is None
    assert data.get_fdr_counters_field("bad") is None


def test_port_data_signal_detect_gate():
    assert data_of(FakeDb()).port_missing_signal_value() is True
    db = healthy_db()
    assert data_of(db).port_missing_signal_value() is False
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:oid1", "", {"phy_rx_signal_detect": "{}"})
    assert data_of(db).port_missing_signal_value() is True
    assert data_of(db).has_counters_oid_value() is True


def test_port_data_is_cpo_port_asks_the_chassis(monkeypatch):
    db = healthy_db()

    class Chassis:
        def __init__(self, answer):
            self.answer = answer

        def get_cpo(self, index):
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer

    monkeypatch.setattr(port_check, "platform_chassis", None)
    assert data_of(db).is_cpo_port() is False

    monkeypatch.setattr(port_check, "platform_chassis", Chassis(object()))
    assert data_of(db).is_cpo_port() is True

    monkeypatch.setattr(port_check, "platform_chassis", Chassis(None))
    assert data_of(db).is_cpo_port() is False

    for exc in (NotImplementedError(), AttributeError(), IndexError(), TypeError(), ValueError()):
        monkeypatch.setattr(port_check, "platform_chassis", Chassis(exc))
        assert data_of(db).is_cpo_port() is False

    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"admin_status": "up"})
    assert data_of(db).is_cpo_port() is False

    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"index": "abc"})
    assert data_of(db).is_cpo_port() is False


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------
def test_findings_sort_and_join():
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT")
    warn = port_check.Finding(port="Ethernet0", code="SIGNAL_WARNING")
    info = port_check.Finding(port="Ethernet0", code="MODULE_PRESENCE_ABSENT")
    ordered = port_check.sort_most_severe_first([warn, info, err])
    codes = [f.code for f in ordered]
    assert codes == ["ASIC_SIGNAL_ASSERT", "SIGNAL_WARNING", "MODULE_PRESENCE_ABSENT"]
    assert port_check.most_severe_finding([]) is None
    assert port_check.most_severe_finding([warn]).code == "SIGNAL_WARNING"
    assert port_check.join_finding_codes([err, warn]) == "ASIC_SIGNAL_ASSERT,SIGNAL_WARNING"
    assert port_check.join_finding_codes([]) == ""
    assert err.definition.action == port_check.Action.VENDOR_ESCALATION
    assert err.severity == port_check.Severity.ERR


def test_finding_collector_merges_lanes_and_keeps_the_first_message():
    collector = port_check.FindingCollector("Ethernet0")
    assert bool(collector) is False
    collector.add("ASIC_SIGNAL_ASSERT", lane=0, msg="first")
    collector.add("ASIC_SIGNAL_ASSERT", lane=2, msg="second", pairs=[("a", 1)])
    collector.add("SIGNAL_WARNING", lane=1)
    assert bool(collector) is True

    findings = collector.findings()
    assert [f.code for f in findings] == ["ASIC_SIGNAL_ASSERT", "SIGNAL_WARNING"]
    assert findings[0].lanes == "0x05"
    assert findings[0].msg == "first"
    assert findings[0].evidence == "a=1"
    assert findings[1].msg == port_check.ISSUES["SIGNAL_WARNING"].summary


def test_checker_catalogue_properties():
    checker = port_check.AsicSignalChecker()
    assert "admin_status is up" in checker.runs_when
    assert "admin_status is not up" in checker.skipped_when

    always = port_check.ELS_ModulePresenceChecker()
    assert always.runs_when == "always"
    assert always.skipped_when == "never"

    with pytest.raises(NotImplementedError):
        port_check.Checker().run(None)


# ---------------------------------------------------------------------------
# Checkers
# ---------------------------------------------------------------------------
def test_module_presence_checker_distinguishes_cpo_from_pluggable(monkeypatch):
    db = FakeDb()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", GOOD_CONFIG)
    checker = port_check.ELS_ModulePresenceChecker()

    monkeypatch.setattr(port_check, "platform_chassis", None)
    findings = checker.run(data_of(db))
    assert [f.code for f in findings] == ["MODULE_PRESENCE_ABSENT"]
    assert findings[0].evidence == "table=TRANSCEIVER_INFO"

    class Chassis:
        def get_cpo(self, index):
            return object()

    monkeypatch.setattr(port_check, "platform_chassis", Chassis())
    findings = checker.run(data_of(db))
    assert [f.code for f in findings] == ["ELS_MODULE_PRESENCE_ABSENT"]

    assert checker.run(data_of(healthy_db())) == []


def test_eeprom_checkers_flag_blank_identifiers():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_INFO, "Ethernet0",
           {"els_vendor_pn": "", "els_vendor_sn": "n/a", "els_vendor_oui": "0x00"})
    findings = port_check.ELS_ModuleEepromChecker().run(data_of(db))
    assert [f.code for f in findings] == ["ELS_MODULE_EEPROM_BAD_ID"]

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_INFO, "Ethernet0",
           {"manufacturer": "0xff", "model": "", "serial": "n/a"})
    findings = port_check.OE_ModuleEepromChecker().run(data_of(db))
    assert [f.code for f in findings] == ["OE_MODULE_EEPROM_BAD_ID"]

    assert port_check.ELS_ModuleEepromChecker().run(data_of(healthy_db())) == []
    assert port_check.OE_ModuleEepromChecker().run(data_of(healthy_db())) == []


def test_cmis_state_checkers():
    db = healthy_db()
    assert port_check.ELS_CmisStateChecker().run(data_of(db)) == []
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"els_module_low_power_state": "Low_Power"})
    findings = port_check.ELS_CmisStateChecker().run(data_of(db))
    assert [f.code for f in findings] == ["ELS_CMIS_SW_NOT_READY"]

    for state in ("", "unknown", "n/a"):
        db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
               {"els_module_low_power_state": state})
        assert port_check.ELS_CmisStateChecker().run(data_of(db)) == []

    db = healthy_db()
    assert port_check.OE_CmisStateChecker().run(data_of(db)) == []
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_SW, "Ethernet0",
           {"cmis_state": "failed"})
    findings = port_check.OE_CmisStateChecker().run(data_of(db))
    assert [f.code for f in findings] == ["OE_CMIS_SW_NOT_READY"]


def test_dom_info_checker_reports_missing_dom_and_thresholds():
    findings = port_check.OE_DomInfoChecker().run(data_of(FakeDb()))
    assert [f.code for f in findings] == ["OE_MODULE_NO_DOM_INFO", "OE_MODULE_NO_DOM_THRESHOLD"]
    assert port_check.OE_DomInfoChecker().run(data_of(healthy_db())) == []


def test_dom_tx_checker_reports_every_tx_flag():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_FLAG, "Ethernet0", {
        "tx1powerHAlarm": "True", "tx2powerLAlarm": "True",
        "tx1powerHWarn": "True", "tx2powerLWarn": "True",
        "tx1biasHAlarm": "True", "tx2biasLAlarm": "True",
        "tx1biasHWarn": "True", "tx2biasLWarn": "True",
    })
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"tx1fault": "True", "tx2los": "True"})
    findings = port_check.OE_DomTxInfoChecker().run(data_of(db))
    codes = [f.code for f in findings]
    assert codes == [
        "OE_MODULE_TX_POWER_LOW_ALARM", "OE_MODULE_TX_POWER_HIGH_ALARM",
        "OE_MODULE_TX_POWER_LOW_WARN", "OE_MODULE_TX_POWER_HIGH_WARN",
        "OE_MODULE_TX_BIAS_LOW_ALARM", "OE_MODULE_TX_BIAS_HIGH_ALARM",
        "OE_MODULE_TX_BIAS_LOW_WARN", "OE_MODULE_TX_BIAS_HIGH_WARN",
        "OE_MODULE_TX_FAULT", "OE_MODULE_TX_LOS",
    ]
    assert all(f.lanes for f in findings)
    assert port_check.OE_DomTxInfoChecker().run(data_of(healthy_db())) == []


def test_dom_rx_checker_reports_every_rx_flag():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_FLAG, "Ethernet0", {
        "rx1powerHAlarm": "True", "rx2powerLAlarm": "True",
        "rx1powerHWarn": "True", "rx2powerLWarn": "True",
    })
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"rx1los": "True", "rx2los": "False"})
    findings = port_check.OE_DomRxChecker().run(data_of(db))
    assert [f.code for f in findings] == [
        "OE_MODULE_RX_POWER_LOW_ALARM", "OE_MODULE_RX_POWER_HIGH_ALARM",
        "OE_MODULE_RX_POWER_LOW_WARN", "OE_MODULE_RX_POWER_HIGH_WARN",
        "OE_MODULE_RX_LOS",
    ]
    assert port_check.OE_DomRxChecker().run(data_of(healthy_db())) == []


def test_temp_voltage_checkers_cover_all_eight_flags():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_FLAG, "Ethernet0", {
        "tempHAlarm": "True", "tempLAlarm": "True", "tempHWarn": "True", "tempLWarn": "True",
        "vccHAlarm": "True", "vccLAlarm": "True", "vccHWarn": "True", "vccLWarn": "True",
    })
    findings = port_check.OE_DomTempVoltChecker().run(data_of(db))
    assert [f.code for f in findings] == [
        "OE_MODULE_TEMP_HIGH_ALARM", "OE_MODULE_TEMP_LOW_ALARM",
        "OE_MODULE_TEMP_HIGH_WARN", "OE_MODULE_TEMP_LOW_WARN",
        "OE_MODULE_VOLTAGE_HIGH_ALARM", "OE_MODULE_VOLTAGE_LOW_ALARM",
        "OE_MODULE_VOLTAGE_HIGH_WARN", "OE_MODULE_VOLTAGE_LOW_WARN",
    ]

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_FLAG, "Ethernet0", {
        "els_tempHAlarm": "True", "els_tempLAlarm": "True",
        "els_tempHWarn": "True", "els_tempLWarn": "True",
        "els_vccHAlarm": "True", "els_vccLAlarm": "True",
        "els_vccHWarn": "True", "els_vccLWarn": "True",
    })
    findings = port_check.ELS_DomTempVoltChecker().run(data_of(db))
    assert [f.code for f in findings] == [
        "ELS_MODULE_TEMP_HIGH_ALARM", "ELS_MODULE_TEMP_LOW_ALARM",
        "ELS_MODULE_TEMP_HIGH_WARN", "ELS_MODULE_TEMP_LOW_WARN",
        "ELS_MODULE_VOLTAGE_HIGH_ALARM", "ELS_MODULE_VOLTAGE_LOW_ALARM",
        "ELS_MODULE_VOLTAGE_HIGH_WARN", "ELS_MODULE_VOLTAGE_LOW_WARN",
    ]

    assert port_check.OE_DomTempVoltChecker().run(data_of(healthy_db())) == []
    assert port_check.ELS_DomTempVoltChecker().run(data_of(healthy_db())) == []


class StubPortData:
    """The slice of PortData a single checker touches."""

    def __init__(self, port="Ethernet0", sd=None, lock=None, snr=None, vga=None):
        self.port = port
        self.namespace = ""
        self._lane_attrs = {
            "phy_rx_signal_detect": sd or {},
            "phy_rx_lock": lock or {},
        }
        self._numeric = {"snr": snr or {}, "vga": vga or {}}

    def lane_attr(self, name):
        return dict(self._lane_attrs.get(name, {}))

    def lane_snr_vga_info(self, name):
        return dict(self._numeric.get(name, {}))


def test_asic_signal_checker_flags_only_the_dead_lane():
    """Lane 1 lost SD while light arrives: one finding, lane mask 0x02."""
    data = StubPortData(sd={0: True, 1: False}, lock={0: True, 1: True})
    findings = port_check.AsicSignalChecker().run(data)

    assert len(findings) == 1
    assert findings[0].code == "ASIC_SIGNAL_ASSERT"
    assert findings[0].lanes == "0x02"
    assert "sd=0:1,1:0" in findings[0].evidence


def test_asic_signal_checker_flags_lock_lost_while_sd_is_high():
    data = StubPortData(sd={0: True, 1: True}, lock={0: True, 1: False},
                        snr={0: 20.5, 1: 18.0}, vga={0: 3, 1: 4})
    findings = port_check.AsicSignalChecker().run(data)
    assert len(findings) == 1
    assert findings[0].lanes == "0x02"
    assert "snr=0:20.5,1:18" in findings[0].evidence
    assert "vga=0:3,1:4" in findings[0].evidence


def test_asic_signal_checker_ignores_lock_when_sd_is_low():
    data = StubPortData(sd={0: False}, lock={0: False})
    findings = port_check.AsicSignalChecker().run(data)
    assert len(findings) == 1
    assert findings[0].lanes == "0x01"


def test_asic_signal_checker_silent_when_all_lanes_are_good():
    data = StubPortData(sd={0: True, 1: True}, lock={0: True, 1: True})
    assert port_check.AsicSignalChecker().run(data) == []


def test_no_light_is_a_gate_not_a_finding():
    """
    RX LOS on every lane means the fiber gate stops the checker before it
    runs, so a dark port is reported once as "no fiber", not per lane as a
    SerDes fault. A single dark lane still reaches run() and is reported.
    """
    checker = port_check.AsicSignalChecker()
    assert port_check.G_CPO_FIBER_ABSENT in checker.gates
    blocker = port_check.topmost_fired_gate(
        checker.gates, {port_check.G_CPO_FIBER_ABSENT: True})
    assert blocker == port_check.G_CPO_FIBER_ABSENT


def test_firmware_checker_reads_both_fault_flags():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"datapath_firmware_fault": "True"})
    findings = port_check.OE_FirmwareChecker().run(data_of(db))
    assert [f.code for f in findings] == ["OE_MODULE_FW_FAULT"]

    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"module_firmware_fault": "1"})
    assert [f.code for f in port_check.OE_FirmwareChecker().run(data_of(db))] == ["OE_MODULE_FW_FAULT"]
    assert port_check.OE_FirmwareChecker().run(data_of(healthy_db())) == []


# --- signal quality --------------------------------------------------------
def fec_db(counts, baseline=None, counters=None):
    db = healthy_db()
    rows = {}
    if counters is not None:
        rows.update(counters)
    else:
        rows["SAI_PORT_STAT_IF_IN_FEC_NOT_CORRECTABLE_FRAMES"] = str(counts[0])
    rows.setdefault("SAI_PORT_STAT_IF_IN_FEC_CORRECTABLE_FRAMES", "11")
    rows.setdefault("SAI_PORT_STAT_IF_IN_FEC_SYMBOL_ERRORS", "3")
    db.put(port_check.DB_COUNTERS, "COUNTERS:oid1", "", rows)
    db.put(port_check.DB_COUNTERS, "RATES:oid1", "",
           {"SAI_PORT_STAT_IF_IN_FEC_CODEWORD_ERRORS_S1_last": "9"})
    if baseline is not None:
        db.put(port_check.DB_STATE, port_check.T_PORT_FEC_UNCOUNTERS, "Ethernet0",
               {"fec_not_correctable": str(baseline)})
    return db


def test_signal_quality_confirms_growth_across_reads(no_sleep, monkeypatch):
    db = fec_db([5])
    reads = iter([5, 6, 7])
    checker = port_check.SignalQualityChecker()
    monkeypatch.setattr(checker, "_read_fec_count", lambda data: next(reads, None))
    monkeypatch.setattr(checker, "_save_fec_count",
                        lambda data, value: db.put(port_check.DB_STATE,
                                                   port_check.T_PORT_FEC_UNCOUNTERS,
                                                   "Ethernet0", {"fec_not_correctable": value}) or True)

    findings = checker.run(data_of(db))
    assert [f.code for f in findings] == ["SIGNAL_WARNING"]
    assert "kept growing" in findings[0].msg
    assert "fdr_bin_data=9" in findings[0].evidence


def test_signal_quality_drops_a_chain_that_stops_growing(no_sleep, monkeypatch):
    db = fec_db([5])
    reads = iter([5, 6, 6])
    checker = port_check.SignalQualityChecker()
    saved = []
    monkeypatch.setattr(checker, "_read_fec_count", lambda data: next(reads, None))
    monkeypatch.setattr(checker, "_save_fec_count", lambda data, value: saved.append(value) or True)

    assert checker.run(data_of(db)) == []
    assert saved == [6]


def test_signal_quality_refreshes_a_counter_that_went_backwards(no_sleep, monkeypatch):
    db = fec_db([3], baseline=9)
    checker = port_check.SignalQualityChecker()
    saved = []
    monkeypatch.setattr(checker, "_save_fec_count", lambda data, value: saved.append(value) or True)
    assert checker.run(data_of(db)) == []
    assert saved == [3]


def test_signal_quality_is_silent_when_the_counter_did_not_move(no_sleep):
    db = fec_db([5], baseline=5)
    assert port_check.SignalQualityChecker().run(data_of(db)) == []


def test_signal_quality_is_silent_without_a_counter(no_sleep):
    db = fec_db([5], counters={})
    assert port_check.SignalQualityChecker().run(data_of(db)) == []


def test_signal_quality_without_fdr_threshold_skips_only_that_half(no_sleep, monkeypatch):
    db = fec_db([5])
    checker = port_check.SignalQualityChecker()
    reads = iter([5, 6, 7])
    monkeypatch.setattr(checker, "_read_fec_count", lambda data: next(reads, None))
    monkeypatch.setattr(checker, "_save_fec_count", lambda data, value: True)
    findings = checker.run(data_of(db, thresholds={"fiber": {"rx_low_dbm": -8.0}}))
    assert "fdr_bin_data=None" in findings[0].evidence


def test_signal_quality_reports_the_first_observation(no_sleep, monkeypatch):
    db = fec_db([4])
    checker = port_check.SignalQualityChecker()
    reads = iter([4, 5, 6])
    monkeypatch.setattr(checker, "_read_fec_count", lambda data: next(reads, None))
    monkeypatch.setattr(checker, "_save_fec_count", lambda data, value: True)
    findings = checker.run(data_of(db))
    assert "n/a(first observation)" in findings[0].evidence


def test_signal_quality_reads_the_stored_baseline():
    db = fec_db([5], baseline=7)
    data = data_of(db)
    checker = port_check.SignalQualityChecker()
    assert checker._get_previous_fec_count(data) == 7

    db.put(port_check.DB_STATE, port_check.T_PORT_FEC_UNCOUNTERS, "Ethernet0", {})
    assert checker._get_previous_fec_count(data_of(db)) is None

    db.put(port_check.DB_STATE, port_check.T_PORT_FEC_UNCOUNTERS, "Ethernet0",
           {"fec_not_correctable": "abc"})
    assert checker._get_previous_fec_count(data_of(db)) is None


# ---------------------------------------------------------------------------
# STATE_DB store
# ---------------------------------------------------------------------------
def make_port_result(port="Ethernet0", namespace="", findings=None,
                     gated_by="", skipped=None):
    return port_check.PortResult(port=port, namespace=namespace,
                                 findings=findings or [], gated=bool(gated_by),
                                 gated_by=gated_by, skipped=skipped or [])


def test_state_row_of_a_healthy_port_is_complete():
    row = port_check.StateDbStore.build_state_row(make_port_result())
    assert row["severity"] == "OK"
    assert row["error_code"] == ""
    assert row["change_count"] == "0"
    assert set(row) == set(port_check.StateDbStore.ROW_FIELDS)


def test_state_row_names_the_most_severe_finding_but_keeps_all_codes():
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT", lanes="0x01")
    warn = port_check.Finding(port="Ethernet0", code="SIGNAL_WARNING")
    row = port_check.StateDbStore.build_state_row(make_port_result(findings=[warn, err]))
    assert row["error_code"] == "ASIC_SIGNAL_ASSERT"
    assert row["severity"] == "ERR"
    assert row["action"] == port_check.Action.VENDOR_ESCALATION
    assert row["lane_mask"] == "0x01"
    assert row["active_codes"] == "ASIC_SIGNAL_ASSERT,SIGNAL_WARNING"


def test_frozen_row_moves_codes_out_of_the_verdict_fields():
    old = {"error_code": "ASIC_SIGNAL_ASSERT", "severity": "ERR",
           "active_codes": "ASIC_SIGNAL_ASSERT", "retained_codes": "",
           "first_seen": "2026-01-01T00:00:00", "change_count": "2"}
    row = port_check.StateDbStore.frozen_row(old, port_check.G_CPO_PORT_ADMIN_DOWN)
    assert row["severity"] == "OK"
    assert row["error_code"] == ""
    assert row["gated_by"] == port_check.G_CPO_PORT_ADMIN_DOWN
    assert row["retained_codes"] == "ASIC_SIGNAL_ASSERT"
    assert row["first_seen"] == "2026-01-01T00:00:00"
    assert row["change_count"] == "2"

    already_frozen = {"retained_codes": "SIGNAL_WARNING", "error_code": ""}
    assert port_check.StateDbStore.frozen_row(already_frozen, "G")["retained_codes"] == "SIGNAL_WARNING"

    legacy = {"error_code": "SIGNAL_WARNING"}
    assert port_check.StateDbStore.frozen_row(legacy, "G")["retained_codes"] == "SIGNAL_WARNING"

    fresh = port_check.StateDbStore.frozen_row({}, "G")
    assert fresh["retained_codes"] == ""
    assert fresh["change_count"] == "0"


def test_code_set_and_counter_helpers():
    row = {"active_codes": "A,B", "retained_codes": "C", "change_count": "4"}
    store = port_check.StateDbStore
    assert store.active_codes_of(row) == {"A", "B"}
    assert store.retained_codes_of(row) == {"C"}
    assert store.active_codes_of({}) == set()
    assert store.change_count_of(row) == 4
    assert store.change_count_of({"change_count": "abc"}) == 0
    assert store.change_count_of({}) == 0


def test_verdict_unchanged_compares_the_fingerprint_only():
    new = port_check.StateDbStore.build_state_row(make_port_result())
    assert port_check.StateDbStore.verdict_unchanged(dict(new), new) is True
    assert port_check.StateDbStore.verdict_unchanged({}, new) is False

    gated = dict(new)
    gated["gated_by"] = port_check.G_CPO_PORT_ADMIN_DOWN
    assert port_check.StateDbStore.verdict_unchanged(new, gated) is False


def test_store_load_uses_the_namespace_in_the_key():
    db = FakeDb()
    db.put(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0", {"severity": "OK"})
    db.put(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet4", {"severity": "OK"})
    store = port_check.StateDbStore(db, RecordingLog())
    store.load([""])
    assert set(store.rows) == {"Ethernet0", "Ethernet4"}

    store.load(["asic0"])
    assert set(store.rows) == {"asic0|Ethernet0", "asic0|Ethernet4"}
    assert store.row_key("Ethernet0", "") == "Ethernet0"
    assert store.row_key("Ethernet0", "asic0") == "asic0|Ethernet0"


def test_store_writes_a_new_verdict_once():
    db = FakeDb()
    store = port_check.StateDbStore(db, RecordingLog())
    store.load([""])
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT", lanes="0x01")

    state = store.record(make_port_result(findings=[err]))
    assert state["changed"] is True
    assert state["change_count"] == 1
    assert state["first_seen"]
    assert len(db.writes) == 1
    assert db.rows[(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0")]["error_code"] == \
        "ASIC_SIGNAL_ASSERT"

    again = store.record(make_port_result(findings=[
        port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT", lanes="0x01")]))
    assert again["changed"] is False
    assert again["change_count"] == 1
    assert len(db.writes) == 1


def test_store_reports_recovery_when_the_codes_clear():
    db = FakeDb()
    db.put(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0", {
        "error_code": "ASIC_SIGNAL_ASSERT", "severity": "ERR",
        "active_codes": "ASIC_SIGNAL_ASSERT", "lane_mask": "0x01",
        "first_seen": "2026-01-01T00:00:00", "change_count": "1", "gated_by": "",
        "retained_codes": "", "action": port_check.Action.VENDOR_ESCALATION})
    store = port_check.StateDbStore(db, RecordingLog())
    store.load([""])

    state = store.record(make_port_result())
    assert state["recovered"] == ["ASIC_SIGNAL_ASSERT"]
    assert state["change_count"] == 2
    assert db.rows[(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0")]["severity"] == "OK"


def test_store_freezes_a_gated_port_without_calling_it_repaired():
    db = FakeDb()
    db.put(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0", {
        "error_code": "ASIC_SIGNAL_ASSERT", "severity": "ERR",
        "active_codes": "ASIC_SIGNAL_ASSERT", "first_seen": "2026-01-01T00:00:00",
        "change_count": "1", "gated_by": "", "retained_codes": ""})
    store = port_check.StateDbStore(db, RecordingLog())
    store.load([""])

    state = store.record(make_port_result(gated_by=port_check.G_CPO_PORT_ADMIN_DOWN))
    assert state["recovered"] == []
    assert state["changed"] is True
    assert state["first_seen"] == "2026-01-01T00:00:00"
    assert state["retained"] == "ASIC_SIGNAL_ASSERT"

    row = db.rows[(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0")]
    assert row["gated_by"] == port_check.G_CPO_PORT_ADMIN_DOWN
    assert row["severity"] == "OK"

    # Staying gated changes nothing and writes nothing.
    before = len(db.writes)
    assert store.record(make_port_result(gated_by=port_check.G_CPO_PORT_ADMIN_DOWN))["changed"] is False
    assert len(db.writes) == before


def test_store_keeps_the_episode_clock_when_a_port_returns_unchanged():
    db = FakeDb()
    db.put(port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0", {
        "error_code": "", "severity": "OK", "active_codes": "", "gated_by":
        port_check.G_CPO_PORT_ADMIN_DOWN, "retained_codes": "ASIC_SIGNAL_ASSERT",
        "first_seen": "2026-01-01T00:00:00", "change_count": "3"})
    store = port_check.StateDbStore(db, RecordingLog())
    store.load([""])

    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT", lanes="0x01")
    state = store.record(make_port_result(findings=[err]))
    assert state["changed"] is True
    assert state["first_seen"] == "2026-01-01T00:00:00"
    assert state["recovered"] == []


def test_store_does_not_remember_a_failed_write():
    db = FakeDb()
    db.write_ok = False
    store = port_check.StateDbStore(db, RecordingLog())
    store.load([""])
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT")
    state = store.record(make_port_result(findings=[err]))
    assert state["changed"] is True
    assert store.rows == {}

    db.write_ok = True
    assert store.record(make_port_result(findings=[err]))["changed"] is True


def test_store_puts_a_namespaced_row_under_a_namespaced_key():
    db = FakeDb()
    store = port_check.StateDbStore(db, RecordingLog())
    store.load(["asic0"])
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT")
    store.record(make_port_result(namespace="asic0", findings=[err]))
    assert (port_check.DB_STATE, port_check.T_PORT_HEALTH, "Ethernet0") in db.rows
    assert store.rows["asic0|Ethernet0"]["change_count"] == "1"


# ---------------------------------------------------------------------------
# PortMonitor: gates and selection
# ---------------------------------------------------------------------------
def monitor(db, log, thresholds=None, **kwargs):
    return port_check.PortMonitor(THRESHOLDS if thresholds is None else thresholds,
                                  log, db=db, **kwargs)


def test_collect_gate_flags_stops_at_admin_down(log):
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"admin_status": "down"})
    gates, lines = monitor(db, log)._collect_gate_flags(data_of(db), {})
    assert gates[port_check.G_CPO_PORT_ADMIN_DOWN] is True
    assert len(lines) == 1
    assert port_check.G_ELS_MODULE_ABSENT not in gates


def test_collect_gate_flags_stops_at_a_missing_module(log):
    db = FakeDb()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", GOOD_CONFIG)
    db.put(port_check.DB_STATE, port_check.T_PORT_TABLE, "Ethernet0", GOOD_PORT_TABLE)
    gates, lines = monitor(db, log)._collect_gate_flags(data_of(db), {})
    assert gates[port_check.G_ELS_MODULE_ABSENT] is True
    assert port_check.G_CPO_FIBER_ABSENT not in gates
    assert len(lines) == 2


def test_collect_gate_flags_walks_the_whole_ladder(log):
    db = healthy_db()
    gates, lines = monitor(db, log)._collect_gate_flags(data_of(db), {})
    assert gates == {
        port_check.G_CPO_PORT_ADMIN_DOWN: False,
        port_check.G_ELS_MODULE_ABSENT: False,
        port_check.G_CPO_CMIS_SM_NOT_READY: False,
        port_check.G_CPO_FIBER_ABSENT: False,
        port_check.G_CPO_PORT_OPER_DOWN: False,
        port_check.G_ELS_NO_DOM: False,
        port_check.G_ELS_NO_DOM_THRESHOLD: False,
        port_check.G_CPO_NO_COUNTERS_OID: False,
        port_check.G_NO_RX_LOW_THRESHOLD: False,
    }
    assert len(lines) == 9
    assert all(line.startswith("GATE L") for line in lines)


def test_missing_rx_threshold_fires_the_configuration_gate(log):
    db = healthy_db()
    gates, _ = monitor(db, log, thresholds={"fdr": {"critical_bin": 1}})._collect_gate_flags(
        data_of(db), {})
    assert gates[port_check.G_NO_RX_LOW_THRESHOLD] is True


def test_choose_checkers_skips_everything_on_admin_down(log):
    plan, skipped = monitor(healthy_db(), log)._choose_checkers(
        {port_check.G_CPO_PORT_ADMIN_DOWN: True})
    assert plan == []
    assert len(skipped) == len(port_check.ALL_CHECKERS)
    assert {gate for _, gate in skipped} == {port_check.G_CPO_PORT_ADMIN_DOWN}


def test_choose_checkers_skips_everything_when_xcvrd_is_gone(log):
    plan, skipped = monitor(healthy_db(), log)._choose_checkers({port_check.G_XCVRD_STATUS: True})
    assert plan == []
    assert {gate for _, gate in skipped} == {port_check.G_XCVRD_STATUS}


def test_choose_checkers_names_the_blocking_gate_per_checker(log):
    gates = {port_check.G_CPO_FIBER_ABSENT: True}
    plan, skipped = monitor(healthy_db(), log)._choose_checkers(gates)
    names = [checker.name for checker in plan]
    assert "asic_serdes" not in names
    assert "oe_module_dom_rx" not in names
    assert ("asic_serdes", port_check.G_CPO_FIBER_ABSENT) in skipped
    assert "els_module_presence" in names


def test_log_skipped_checkers_reports_every_gate(log):
    db = healthy_db()
    data = data_of(db)
    mon = monitor(db, log)
    mon._log_skipped_checkers(data, {port_check.G_CPO_FIBER_ABSENT: True,
                                     port_check.G_CPO_PORT_ADMIN_DOWN: False},
                              [("asic_serdes", port_check.G_CPO_FIBER_ABSENT)])
    messages = log.messages()
    assert any("ACTIVE_GATES=CPO_FIBER_ABSENT" in msg for msg in messages)
    assert any("CHECK=asic_serdes SKIPPED_BY=CPO_FIBER_ABSENT" in msg for msg in messages)

    log.entries.clear()
    mon._log_skipped_checkers(data, {}, [])
    assert log.entries == []


# ---------------------------------------------------------------------------
# PortMonitor: run_once
# ---------------------------------------------------------------------------
def test_run_once_reports_a_healthy_box(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    result = monitor(db, log).run_once()
    assert result.exit_code == 0
    assert result.result == "PASS"
    assert len(result.ports) == 1
    assert result.ports[0].findings == []
    assert db.writes, "the healthy verdict is persisted as the memory for next round"


def test_run_once_fails_on_a_dead_serdes_lane(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:oid1", "",
           {"phy_rx_signal_detect": json.dumps({"0": ["F", 0, 0]}),
            "phy_rx_lock": json.dumps({"0": ["T", 0, 0]})})
    result = monitor(db, log).run_once()
    assert result.exit_code == 1
    assert result.result == "FAIL"
    assert result.worst == port_check.Severity.ERR
    assert result.ports[0].findings[0].code == "ASIC_SIGNAL_ASSERT"


def test_run_once_skips_a_port_that_is_admin_down(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"admin_status": "down"})
    result = monitor(db, log).run_once()
    port = result.ports[0]
    assert port.gated is True
    assert port.gated_by == port_check.G_CPO_PORT_ADMIN_DOWN
    assert port.findings == []
    assert any("MONITOR_SUSPENDED" in msg for msg in log.messages())


def test_run_once_leaves_the_table_alone_when_xcvrd_is_dead(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: False)
    db = healthy_db()
    result = monitor(db, log).run_once()
    assert result.data_unavailable is True
    assert db.writes == []
    assert any("XCVRD_NOT_RUNNING" in msg for msg in log.messages())


def test_run_once_fails_the_self_check_without_a_database(log, monkeypatch):
    db = FakeDb()
    db.fail_connect = True
    result = monitor(db, log).run_once()
    assert result.exit_code == 2
    assert result.result == "ERROR"
    assert result.self_check_error == "db_unreachable"


def test_run_once_fails_the_self_check_without_ports(log, monkeypatch):
    result = monitor(FakeDb(), log).run_once()
    assert result.exit_code == 2
    assert result.self_check_error == "no_port_inventory"


def test_run_once_survives_a_checker_that_raises(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)

    class Boom(port_check.Checker):
        name = "boom"

        def run(self, port_data):
            raise RuntimeError("kaboom")

    monkeypatch.setattr(port_check, "ALL_CHECKERS", (Boom(),))
    result = monitor(healthy_db(), log).run_once()
    assert any("CHECKER_FAILED" in msg and "kaboom" in msg for msg in log.messages())
    assert result.ports[0].findings == []


def test_run_once_honours_only_port(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet4",
           {"admin_status": "up", "index": "2"})
    result = monitor(db, log, only_port="Ethernet4").run_once()
    assert [port.port for port in result.ports] == ["Ethernet4"]


def test_run_once_ranks_the_most_frequent_codes(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:oid1", "",
           {"phy_rx_signal_detect": json.dumps({"0": ["F", 0, 0]}),
            "phy_rx_lock": json.dumps({"0": ["T", 0, 0]})})
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG, "Ethernet0",
           {"tx1fault": "True", "rx1los": "False"})
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_FLAG, "Ethernet0",
           {"tx1powerHAlarm": "True"})
    result = monitor(db, log).run_once()
    assert 1 <= len(result.top_issues) <= 3
    assert all(isinstance(issue, str) for issue in result.top_issues)


def test_run_once_counts_gated_and_checked_ports_in_the_summary(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet4",
           {"admin_status": "down", "index": "2"})
    monitor(db, log).run_once()
    detail = " ".join(log.channels("detail"))
    assert "PORTS_CHECKED=2" in detail
    assert "GATED_PORTS=1" in detail


def test_run_forever_stops_on_request(log, monkeypatch):
    monkeypatch.setattr(port_check.time, "sleep", lambda _s: None)
    db = healthy_db()
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    mon = monitor(db, log)

    calls = []

    def fake_once():
        calls.append(1)
        mon._stop = True
        return port_check.RunResult(exit_code=1, result="FAIL")

    monkeypatch.setattr(mon, "run_once", fake_once)
    assert mon.run_forever(2) == 1
    assert calls == [1]
    assert any("START" in msg for msg in log.messages())
    assert any("STOP" in msg for msg in log.messages())


def test_namespaces_falls_back_to_the_global_one(log, monkeypatch):
    monkeypatch.setitem(sys.modules, "sonic_py_common", None)
    monkeypatch.setitem(sys.modules, "sonic_py_common.multi_asic", None)
    assert port_check.PortMonitor.namespaces() == [""]

    multi_asic = fake_module("multi_asic", get_namespace_list=lambda: ["asic0", "asic1"])
    monkeypatch.setitem(sys.modules, "sonic_py_common", fake_module("sonic_py_common"))
    monkeypatch.setitem(sys.modules, "sonic_py_common.multi_asic", multi_asic)
    assert port_check.PortMonitor.namespaces() == ["asic0", "asic1"]


def test_get_port_name_ignores_non_ethernet_rows(log):
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "PortChannel1", {"admin_status": "up"})
    mon = monitor(db, log)
    assert mon.get_port_name("") == ["Ethernet0"]
    assert mon.get_port_name("") == ["Ethernet0"]
    assert monitor(db, log, only_port="Ethernet4").get_port_name("") == []


# ---------------------------------------------------------------------------
# PortMonitor: reporting
# ---------------------------------------------------------------------------
def port_with(findings, gated_by=""):
    return make_port_result(findings=findings, gated_by=gated_by)


def test_log_port_result_is_quiet_when_nothing_moved(log):
    mon = monitor(healthy_db(), log)
    mon._log_port_result(port_with([]), port_check.RunResult(), {"changed": False})
    assert log.entries == []


def test_log_port_result_writes_the_verdict_every_round_by_default(log):
    mon = monitor(healthy_db(), log, log_all=True)
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT", lanes="0x01",
                             msg="signal detect or lock is low", evidence="sd=0:0")
    result = port_check.RunResult()
    mon._log_port_result(port_with([err]), result, {"changed": True, "first_seen": "t0",
                                                    "change_count": 1},
                         ["GATE L4 CPO_FIBER_ABSENT=false for Ethernet0 (raw=false)"])
    assert result.emitted == 1
    assert any("GATE L4" in msg for msg in log.channels("detail"))
    brief = " ".join(log.channels("syslog"))
    assert "ERR_CODE=ASIC_SIGNAL_ASSERT" in brief
    detail = " ".join(log.channels("detail"))
    assert "SEVERITY=ERR" in detail
    assert "LANES=0x01" in detail
    assert "CHANGE_COUNT=1" in detail
    assert "SINCE=t0" in detail


def test_log_port_result_reports_recovery_once(log):
    mon = monitor(healthy_db(), log, log_all=False)
    result = port_check.RunResult()
    mon._log_port_result(port_with([]), result,
                         {"changed": True, "recovered": ["ASIC_SIGNAL_ASSERT"]})
    assert result.recovered == 1
    assert any("ERR_CODE=ERR_CODE_RECOVERED" in msg for msg in log.channels("log"))
    assert any("RECOVERED=ASIC_SIGNAL_ASSERT" in msg for msg in log.channels("detail"))


def test_log_port_result_announces_a_suspension_with_retained_codes(log):
    mon = monitor(healthy_db(), log, log_all=False)
    result = port_check.RunResult()
    mon._log_port_result(port_with([], gated_by=port_check.G_CPO_PORT_ADMIN_DOWN), result,
                         {"changed": True, "retained": "ASIC_SIGNAL_ASSERT",
                          "first_seen": "t0", "change_count": 2})
    brief = " ".join(log.channels("log"))
    assert "MONITOR_SUSPENDED" in brief
    detail = " ".join(log.channels("detail"))
    assert "RETAINED_CODE=ASIC_SIGNAL_ASSERT" in detail
    assert "CHANGE_COUNT=2" in detail


def test_log_port_result_keeps_a_bare_suspension_in_the_detail_log(log):
    mon = monitor(healthy_db(), log, log_all=False)
    result = port_check.RunResult()
    mon._log_port_result(port_with([], gated_by=port_check.G_ELS_MODULE_ABSENT), result,
                         {"changed": True, "retained": ""})
    assert log.channels("log") == [] or all("SUSPENDED" not in m for m in log.channels("log"))
    detail = " ".join(log.channels("detail"))
    assert "RETAINED_CODE=-" in detail


def test_log_port_result_flushes_the_ladder_on_a_change(log):
    mon = monitor(healthy_db(), log, log_all=False)
    err = port_check.Finding(port="Ethernet0", code="SIGNAL_WARNING")
    mon._log_port_result(port_with([err]), port_check.RunResult(),
                         {"changed": True, "first_seen": "", "change_count": 1},
                         ["GATE L1 XCVRD_STATUS=false for Ethernet0 (raw=false)"])
    assert any("GATE L1" in msg for msg in log.channels("detail"))


def test_log_port_result_formats_namespaced_lines(log):
    mon = monitor(healthy_db(), log, log_all=True)
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT")
    port = make_port_result(namespace="asic0", findings=[err])
    port.device_ports = "Ethernet0 Ethernet4"
    mon._log_port_result(port, port_check.RunResult(), {"changed": True})
    detail = " ".join(log.channels("detail"))
    assert "NS=asic0" in detail
    assert "PORTS=Ethernet0Ethernet4" in detail


def test_summary_severity_mapping(log):
    mon = monitor(healthy_db(), log)
    assert mon._summary_severity(port_check.RunResult(result="FAIL")) == port_check.Severity.WARNING
    assert mon._summary_severity(port_check.RunResult(result="ERROR")) == port_check.Severity.WARNING
    assert mon._summary_severity(port_check.RunResult(result="PASS")) == port_check.Severity.NOTICE


def test_most_severe_of_ports(log):
    mon = monitor(healthy_db(), log)
    assert mon._most_severe_of_ports([]) is None
    warn = make_port_result(findings=[port_check.Finding(port="a", code="SIGNAL_WARNING")])
    err = make_port_result(findings=[port_check.Finding(port="b", code="ASIC_SIGNAL_ASSERT")])
    assert mon._most_severe_of_ports([warn, err]) == port_check.Severity.ERR
    assert mon._most_severe_of_ports([warn]) == port_check.Severity.WARNING


def test_request_stop_flags_the_loop(log):
    mon = monitor(healthy_db(), log)
    assert mon._stop is False
    mon.request_stop()
    assert mon._stop is True


# ---------------------------------------------------------------------------
# JSON output
# ---------------------------------------------------------------------------
def test_finding_port_and_result_to_dict():
    err = port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT", lanes="0x01",
                             msg="m", evidence="e")
    item = port_check.finding_to_dict(err)
    assert item == {"code": "ASIC_SIGNAL_ASSERT", "severity": "ERR",
                    "action": port_check.Action.VENDOR_ESCALATION,
                    "lanes": "0x01", "message": "m", "evidence": "e"}

    healthy = port_check.port_to_dict(make_port_result())
    assert healthy["severity"] == "OK"
    assert healthy["gated_by"] is None
    assert healthy["first_seen"] is None
    assert healthy["active"] == []

    gated = port_check.port_to_dict(make_port_result(gated_by="G", skipped=[("c", "G")]))
    assert gated["gated"] is True
    assert gated["gated_by"] == "G"
    assert gated["skipped"] == [{"checker": "c", "gate": "G"}]

    result = port_check.RunResult(exit_code=1, result="FAIL", worst=port_check.Severity.ERR,
                                  duration_ms=5, top_issues=["x"])
    result.ports = [make_port_result(findings=[err])]
    as_dict = port_check.result_to_dict(result, checked=1, failed=1, gated=0)
    assert as_dict["worst_severity"] == "ERR"
    assert as_dict["ports_failed"] == 1
    assert as_dict["ports"][0]["active"][0]["code"] == "ASIC_SIGNAL_ASSERT"
    assert json.dumps(as_dict)


def test_result_to_dict_of_an_empty_run():
    as_dict = port_check.result_to_dict(port_check.RunResult())
    assert as_dict["worst_severity"] is None
    assert as_dict["self_check_error"] is None
    assert as_dict["ports"] == []


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def test_arg_bool_accepts_both_spellings():
    assert port_check._arg_bool(" TRUE ") is True
    assert port_check._arg_bool("on") is True
    assert port_check._arg_bool("0") is False
    assert port_check._arg_bool("Off") is False
    with pytest.raises(port_check.argparse.ArgumentTypeError):
        port_check._arg_bool("maybe")


def test_parser_defaults_and_flags():
    parser = port_check.build_parser()
    args = parser.parse_args([])
    assert args.log_all is True
    assert args.interval is None
    assert args.thresholds is None
    assert args.detail_log == port_check.DETAIL_LOG_PATH

    args = parser.parse_args(["--once", "--json", "--log-all", "false", "--no-syslog",
                              "--port", "Ethernet0", "-m", "DEBUG"])
    assert args.log_all is False
    assert args.json is True
    assert args.no_syslog is True
    assert args.port == "Ethernet0"
    assert args.log_level == "DEBUG"


def test_gate_layer_key_orders_by_layer():
    assert port_check.gate_layer_key(port_check.G_XCVRD_STATUS)[0] == 1


def test_print_checks_lists_every_checker(capsys):
    assert port_check.print_checks() == 0
    out = capsys.readouterr().out
    assert "Port Monitor Check Catalogue" in out
    assert "[1] els_module_presence" in out
    assert "Gates by layer" in out
    for checker in port_check.ALL_CHECKERS:
        assert checker.name in out


def test_main_list_checks_returns_before_touching_the_database(monkeypatch, capsys):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "something-else")
    assert port_check.main(["--list-checks"]) == 0
    assert "Check Catalogue" in capsys.readouterr().out


def test_main_is_inert_on_an_unrelated_hwsku(monkeypatch):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6951-64HC-CP")

    def boom(*_args, **_kwargs):
        raise AssertionError("must not build a monitor")

    monkeypatch.setattr(port_check, "PortMonitor", boom)
    assert port_check.main(["--once"]) == 0


def test_main_reports_a_bad_threshold_file(monkeypatch, capsys):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    assert port_check.main(["--once", "--thresholds", "/nonexistent/x.json"]) == 2
    assert "SELF_CHECK_FAILED REASON=config" in capsys.readouterr().err


class FakeMonitor:
    """Stands in for PortMonitor once main() has parsed the arguments."""

    last = None

    def __init__(self, thresholds, log, only_port=None, verbose=False, log_all=False):
        self.thresholds = thresholds
        self.log = log
        self.only_port = only_port
        self.verbose = verbose
        self.log_all = log_all
        self.result = port_check.RunResult(exit_code=0, result="PASS")
        self.forever_interval = None
        FakeMonitor.last = self

    def run_once(self):
        return self.result

    def run_forever(self, interval):
        self.forever_interval = interval
        return self.result.exit_code

    def request_stop(self, *_args):
        pass


def test_main_runs_one_round(monkeypatch, tmp_path):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    monkeypatch.setattr(port_check.signal, "signal", lambda *_a: None)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")

    assert port_check.main(["--once", "--thresholds", str(path), "--no-syslog",
                            "--no-detail-log"]) == 0
    assert FakeMonitor.last.log_all is True


def test_main_can_turn_repeats_off(monkeypatch, tmp_path):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps({"fiber": {"rx_low_dbm": -8.0},
                                "fdr": {"critical_bin": 1},
                                "bootup_silence_sec": 30}), encoding="utf-8")

    assert port_check.main(["--once", "--thresholds", str(path), "--no-syslog",
                            "--no-detail-log", "--log-all", "false"]) == 0
    assert FakeMonitor.last.log_all is False


def test_main_prints_json(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")

    def run_once(self):
        result = port_check.RunResult(exit_code=1, result="FAIL")
        result.ports = [make_port_result(findings=[
            port_check.Finding(port="Ethernet0", code="ASIC_SIGNAL_ASSERT")])]
        return result

    monkeypatch.setattr(FakeMonitor, "run_once", run_once)
    assert port_check.main(["--once", "--json", "--thresholds", str(path),
                            "--no-syslog", "--no-detail-log"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["result"] == "FAIL"
    assert payload["ports_failed"] == 1
    assert payload["ports"][0]["failed"] is True


def test_main_prints_no_json_for_an_empty_round(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")
    assert port_check.main(["--once", "--json", "--thresholds", str(path),
                            "--no-syslog", "--no-detail-log"]) == 0
    assert capsys.readouterr().out == ""


def test_main_runs_the_daemon_loop(monkeypatch, tmp_path):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    monkeypatch.setattr(port_check.signal, "signal", lambda *_a: None)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")

    assert port_check.main(["--interval", "1", "--thresholds", str(path),
                            "--no-syslog", "--no-detail-log"]) == 0
    assert FakeMonitor.last.forever_interval == 2  # clamped to the 2 s floor


def test_main_turns_a_self_check_error_into_exit_code_two(monkeypatch, tmp_path):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")

    def boom(self):
        raise port_check.SelfCheckError("db_unreachable")

    monkeypatch.setattr(FakeMonitor, "run_once", boom)
    assert port_check.main(["--once", "--thresholds", str(path),
                            "--no-syslog", "--no-detail-log"]) == 2


def test_main_warns_about_invalid_thresholds(monkeypatch, tmp_path):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps({"fiber": {"rx_low_dbm": -8.0}}), encoding="utf-8")

    captured = {}

    class CapturingLog:
        def __init__(self, *args, **kwargs):
            captured["self"] = self
            self.paths = []
            self.detail_path = "-"

        def detail(self, *args):
            pass

        def warning(self, msg):
            self.paths.append(msg)

        def notice(self, msg):
            self.paths.append(msg)

    monkeypatch.setattr(port_check, "MonitorLogger", CapturingLog)
    assert port_check.main(["--once", "--thresholds", str(path), "--no-syslog"]) == 0
    assert any("THRESHOLD_INVALID" in msg for msg in captured["self"].paths)


# ---------------------------------------------------------------------------
# Remaining edges: connector preference, verbose reporting, stop handling
# ---------------------------------------------------------------------------
def test_register_rejects_a_duplicate_issue_key():
    with pytest.raises(RuntimeError):
        port_check.register("SIGNAL_WARNING", port_check.Severity.ERR,
                            port_check.Action.NO_ACTION, "duplicate")


def test_db_access_prefers_the_sonic_py_common_connector(monkeypatch):
    class Conn:
        pass

    daemon_base = fake_module("daemon_base", db_connect=lambda db_name, namespace, **kwargs: Conn())
    monkeypatch.setitem(sys.modules, "sonic_py_common", fake_module("sonic_py_common"))
    monkeypatch.setitem(sys.modules, "sonic_py_common.daemon_base", daemon_base)

    db = port_check.DbAccess(RecordingLog())
    assert isinstance(db.connect(port_check.DB_CONFIG, "asic0"), Conn)
    assert db.failed is False


def test_db_access_separates_protected_read_and_write_connections(monkeypatch):
    calls = []

    def connect(name, namespace, **options):
        calls.append((name, namespace, options))
        return object()

    daemon = fake_module("daemon_base", db_connect=connect)
    monkeypatch.setitem(sys.modules, "sonic_py_common", fake_module("sonic_py_common", daemon_base=daemon))
    monkeypatch.setattr(port_check, "redis_socket_is_protected", lambda db, ns: ns == "asic1")
    db = port_check.DbAccess(RecordingLog())
    reader = db.connect(port_check.DB_STATE, "asic1")
    writer = db.connect(port_check.DB_STATE, "asic1", write=True)
    legacy = db.connect(port_check.DB_STATE, "asic0")

    assert reader is not writer
    assert db.connect(port_check.DB_STATE, "asic1", write=True) is writer
    assert db.connect(port_check.DB_STATE, "asic0", write=True) is legacy
    assert calls == [
        (port_check.DB_STATE, "asic1", {"use_tcp": False, "authenticate": False}),
        (port_check.DB_STATE, "asic1", {"use_tcp": False, "authenticate": True}),
        (port_check.DB_STATE, "asic0", {"use_tcp": True, "authenticate": False}),
    ]


def test_db_access_survives_getkeys_and_get_failures(monkeypatch):
    store = {port_check.DB_CONFIG: {port_check.T_PORT: {"Ethernet0": {"admin_status": "up"}}}}

    class NoKeys(FakeTable):
        def getKeys(self):
            raise RuntimeError("no keys")

    class NoGet(FakeTable):
        def get(self, key):
            raise RuntimeError("no row")

    for table_class, row in ((NoKeys, {"admin_status": "up"}), (NoGet, {})):
        class FakeSwss:
            DBConnector = staticmethod(lambda db, timeout, wait, namespace: types.SimpleNamespace(store=store[db]))
            Table = staticmethod(lambda conn, name, cls=table_class: cls(conn.store, name))

        monkeypatch.setattr(port_check.DbAccess, "_swss", staticmethod(lambda: FakeSwss))
        db = port_check.DbAccess(RecordingLog())
        assert db.get_all(port_check.DB_CONFIG, port_check.T_PORT) == {}
        assert db.get_one(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0") == row


def test_monitor_logger_reaches_a_working_syslog_handler(monkeypatch):
    written = []

    class DummySysLog(logging.Handler):
        LOG_USER = 1
        priority_map = {}

        def __init__(self, *args, **kwargs):
            super().__init__()

        def emit(self, record):
            written.append(record.getMessage())

    monkeypatch.setattr(logging.handlers, "SysLogHandler", DummySysLog)
    monitor = port_check.MonitorLogger("port_check.logging.syslog", use_syslog=True,
                                       detail_path=None)
    monitor.notice("through syslog")
    assert "through syslog" in written


def test_truncating_handler_reports_a_failed_truncate(tmp_path):
    handler = port_check.TruncatingFileHandler(str(tmp_path / "detail.log"), max_bytes=10)
    handler.stream.write("x")
    handler.stream.flush()

    class Stuck:
        def flush(self):
            pass

        def seek(self, position):
            raise OSError("cannot seek")

        def truncate(self, size):
            raise OSError("cannot truncate")

        def write(self, text):
            return len(text)

    handler.stream = Stuck()
    handler._truncate()
    # The truncate could not run, but the handler reported it and kept going.
    assert handler.truncation_count == 1
    assert isinstance(handler.stream, Stuck)
    handler.close()


def test_port_data_exposes_the_flag_change_counters():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_DOM_FLAG_CHANGE_COUNT, "Ethernet0",
           {"tx1powerHAlarm": "2"})
    db.put(port_check.DB_STATE, port_check.T_TRANSCEIVER_STATUS_FLAG_CHANG_COUNT, "Ethernet0",
           {"rx1los": "3"})
    data = data_of(db)
    assert data.module_dom_flags_change_count == {"tx1powerHAlarm": "2"}
    assert data.module_status_flag_change_count == {"rx1los": "3"}


def test_port_data_lane_attr_skips_a_lane_key_that_is_not_a_number():
    db = healthy_db()
    db.put(port_check.DB_COUNTERS, "PORT_PHY_ATTR:oid1", "",
           {"phy_rx_lock": json.dumps({"x": "1", "0": "1"})})
    assert data_of(db).lane_attr("phy_rx_lock") == {0: True}


def test_collector_keeps_the_first_message_it_was_given():
    collector = port_check.FindingCollector("Ethernet0")
    collector.add("ASIC_SIGNAL_ASSERT", lane=0, msg="first")
    collector.add("ASIC_SIGNAL_ASSERT", lane=1, msg="second")
    assert collector.findings()[0].msg == "first"


def test_previous_fec_count_of_a_row_without_the_field():
    db = healthy_db()
    db.put(port_check.DB_STATE, port_check.T_PORT_FEC_UNCOUNTERS, "Ethernet0", {"other": "1"})
    checker = port_check.SignalQualityChecker()
    assert checker._get_previous_fec_count(data_of(db)) is None


def test_save_fec_count_writes_the_baseline():
    db = healthy_db()
    checker = port_check.SignalQualityChecker()
    assert checker._save_fec_count(data_of(db), 5) is True
    assert db.rows[(port_check.DB_STATE, port_check.T_PORT_FEC_UNCOUNTERS, "Ethernet0")] == {
        "fec_not_correctable": "5"}
    assert checker._read_fec_count(data_of(healthy_db())) is None


def test_run_once_logs_skipped_checkers_in_verbose_mode(log, monkeypatch):
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    db = healthy_db()
    db.put(port_check.DB_CONFIG, port_check.T_PORT, "Ethernet0", {"admin_status": "down"})
    monitor(db, log, verbose=True).run_once()
    assert any("SKIPPED_BY=CPO_PORT_ADMIN_DOWN" in msg for msg in log.channels("detail"))


def test_run_once_stops_before_the_first_namespace(log, monkeypatch):
    mon = monitor(healthy_db(), log)
    mon._stop = True
    result = mon.run_once()
    assert result.ports == []
    assert result.result == "PASS"


def test_suspended_and_recovery_lines_carry_the_namespace(log):
    mon = monitor(healthy_db(), log, log_all=False)
    mon._log_port_result(port_with([], gated_by=port_check.G_CPO_PORT_ADMIN_DOWN)
                         if False else make_port_result(namespace="asic0",
                                                        gated_by=port_check.G_CPO_PORT_ADMIN_DOWN),
                         port_check.RunResult(),
                         {"changed": True, "retained": "ASIC_SIGNAL_ASSERT"})
    assert any("NS=asic0" in msg for msg in log.channels("detail"))

    log.entries.clear()
    mon._log_port_result(make_port_result(namespace="asic0"), port_check.RunResult(),
                         {"changed": True, "recovered": ["SIGNAL_WARNING"]})
    assert any("NS=asic0" in msg and "RECOVERED=" in msg for msg in log.channels("detail"))


def test_run_forever_stops_when_the_signal_arrives_during_the_sleep(log, monkeypatch):
    db = healthy_db()
    monkeypatch.setattr(port_check, "xcvrd_is_running", lambda: True)
    mon = monitor(db, log)
    monkeypatch.setattr(mon, "run_once", lambda: port_check.RunResult(exit_code=0))
    monkeypatch.setattr(port_check.time, "sleep", lambda _s: setattr(mon, "_stop", True))
    assert mon.run_forever(3) == 0


def test_main_json_counts_gated_ports(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(port_check, "device_hwsku", lambda: "M2-W6940-64X1-FR4")
    monkeypatch.setattr(port_check, "PortMonitor", FakeMonitor)
    path = tmp_path / "thr.json"
    path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")

    def run_once(self):
        result = port_check.RunResult(exit_code=0, result="PASS")
        result.ports = [make_port_result(gated_by=port_check.G_CPO_PORT_ADMIN_DOWN)]
        return result

    monkeypatch.setattr(FakeMonitor, "run_once", run_once)
    assert port_check.main(["--once", "--json", "--thresholds", str(path),
                            "--no-syslog", "--no-detail-log"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["gated_ports"] == 1
    assert payload["ports"][0]["gated_by"] == port_check.G_CPO_PORT_ADMIN_DOWN
