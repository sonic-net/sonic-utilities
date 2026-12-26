"""Tests for the queue rate columns (Pkts/s, Bytes/s, Bits/s) in queuestat.

The real swsscommon / sonic_py_common modules and the mock DB come from
tests/conftest.py, so this file must not replace anything in sys.modules.
"""

import os
from collections import OrderedDict
from datetime import datetime
from types import SimpleNamespace
from unittest import mock

import pytest

from utilities_common.general import load_module_from_source

test_path = os.path.dirname(os.path.abspath(__file__))
modules_path = os.path.dirname(test_path)
scripts_path = os.path.join(modules_path, "scripts")

RATE_HEADERS = ["Pkts/s", "Bytes/s", "Bits/s"]


@pytest.fixture(scope="module")
def queuestat():
    """Load scripts/queuestat once for this file."""
    return load_module_from_source("queuestat", os.path.join(scripts_path, "queuestat"))


@pytest.fixture
def counter_buckets(queuestat):
    """Queuestat.__init__ adds the trim buckets for non-VOQ queues; do the same here."""
    with mock.patch.dict(queuestat.counter_bucket_dict, queuestat.trim_counter_bucket_dict):
        yield


@pytest.fixture
def not_supervisor(queuestat):
    with mock.patch.object(queuestat.device_info, "is_supervisor", return_value=False):
        yield


def make_self(all=False, trim=False, voq=False):
    """Minimal stand-in for a Queuestat instance, enough for cnstat_print()."""
    return SimpleNamespace(all=all, trim=trim, voq=voq, namespace="", namespace_str="")


def make_cnstat():
    cnstat = OrderedDict()
    cnstat["time"] = datetime.now()
    cnstat["Ethernet0:0"] = {
        "queuetype": "UC",
        "queueindex": "0",
        "totalpacket": "10",
        "totalbytes": "100",
        "droppacket": "0",
        "dropbytes": "0",
        "trimpkt": "0",
        "trimsentpkt": "0",
        "trimdroppkt": "0",
    }
    return cnstat


def test_headers_end_with_rate_columns(queuestat):
    for hdr in (queuestat.std_header, queuestat.all_header,
                queuestat.trim_header, queuestat.voq_header):
        assert hdr[-3:] == RATE_HEADERS


def test_table_shows_rate_values(queuestat, not_supervisor, capsys):
    ratestat = {"Ethernet0:0": queuestat.RateStats(1111.0, 2222.0, 17776.0)}

    queuestat.Queuestat.cnstat_print(
        make_self(), "Ethernet0", make_cnstat(),
        json_opt=False, non_zero=False, ratestat_dict=ratestat)
    out = capsys.readouterr().out

    for col in RATE_HEADERS:
        assert col in out
    for val in ("1,111", "2,222", "17,776"):
        assert val in out


def test_missing_rates_show_na(queuestat, not_supervisor, capsys):
    queuestat.Queuestat.cnstat_print(
        make_self(), "Ethernet0", make_cnstat(),
        json_opt=False, non_zero=False, ratestat_dict={})
    out = capsys.readouterr().out

    row = [line for line in out.splitlines() if "UC0" in line][0]
    assert row.split()[-3:] == ["N/A", "N/A", "N/A"]


@pytest.mark.parametrize("all_opt,trim_opt", [(False, False), (True, False), (False, True)])
def test_json_includes_rate_fields(queuestat, all_opt, trim_opt):
    ratestat = {"Ethernet0:0": queuestat.RateStats(1111.0, 2222.0, 17776.0)}

    out = queuestat.Queuestat.cnstat_print(
        make_self(all=all_opt, trim=trim_opt), "Ethernet0", make_cnstat(),
        json_opt=True, non_zero=False, ratestat_dict=ratestat)

    q = out["Ethernet0"]["UC0"]
    assert q["qpktsps"] == "1,111"
    assert q["qbytesps"] == "2,222"
    assert q["qbitsps"] == "17,776"


def test_get_cnstat_reads_rates_table(queuestat, counter_buckets):
    """get_cnstat() returns (counters, rates); rates come from RATES:<queue oid>."""
    oid = "oid:0x15000000000357"
    rates = {"Q_PPS": "10", "Q_BPS": "1000", "Q_bPS": "8000"}

    def db_get(_db, key, field):
        if key == queuestat.COUNTERS_QUEUE_INDEX_MAP:
            return "0"
        if key == queuestat.COUNTERS_QUEUE_TYPE_MAP:
            return queuestat.SAI_QUEUE_TYPE_UNICAST
        if key == "RATES:" + oid:
            return rates.get(field)
        return "0"

    fake = SimpleNamespace(voq=False, namespace_str="",
                           db=SimpleNamespace(COUNTERS_DB="COUNTERS_DB", get=db_get))

    cnstat, ratestat = queuestat.Queuestat.get_cnstat(fake, {"Ethernet0:0": oid})

    assert cnstat["Ethernet0:0"]["queuetype"] == "UC"
    assert ratestat["Ethernet0:0"] == queuestat.RateStats(10.0, 1000.0, 8000.0)


def test_get_cnstat_missing_rates_are_na(queuestat, counter_buckets):
    def db_get(_db, key, _field):
        if key == queuestat.COUNTERS_QUEUE_INDEX_MAP:
            return "0"
        if key == queuestat.COUNTERS_QUEUE_TYPE_MAP:
            return queuestat.SAI_QUEUE_TYPE_UNICAST
        if key.startswith("RATES:"):
            return None
        return "0"

    fake = SimpleNamespace(voq=False, namespace_str="",
                           db=SimpleNamespace(COUNTERS_DB="COUNTERS_DB", get=db_get))

    _, ratestat = queuestat.Queuestat.get_cnstat(fake, {"Ethernet0:0": "oid:0x1"})

    na = queuestat.STATUS_NA
    assert ratestat["Ethernet0:0"] == queuestat.RateStats(na, na, na)


def test_get_cnstat_no_queue_map_returns_pair(queuestat):
    fake = SimpleNamespace(voq=False, namespace_str="", db=None)
    cnstat, ratestat = queuestat.Queuestat.get_cnstat(fake, None)
    assert "time" in cnstat
    assert ratestat == OrderedDict()
