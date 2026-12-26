"""Tests for utilities_common.netstat rate formatting (1024-based units)."""

from utilities_common.netstat import STATUS_NA, format_brate, format_util


def test_format_brate_uses_1024_units():
    # > 10,000,000 bytes/s -> MB path (divides by 1024*1024)
    assert format_brate(11 * 1024 * 1024) == "11.00 MB/s"
    # > 10,000 bytes/s -> KB path (divides by 1024)
    assert format_brate(20 * 1024) == "20.00 KB/s"
    # <= 10,000 bytes/s -> B path
    assert format_brate(9999) == "9999.00 B/s"


def test_format_brate_status_na_passthrough():
    assert format_brate(STATUS_NA) == STATUS_NA


def test_format_util_uses_1024_conversion():
    """50% of a 1000 Mb/s port: util = brate / (port_rate * 1024 * 1024 / 8) * 100."""
    port_rate_mbps = 1000
    line_rate_bytes_per_sec = port_rate_mbps * 1024 * 1024 / 8.0
    assert format_util(0.5 * line_rate_bytes_per_sec, port_rate_mbps) == "50.00%"


def test_format_util_status_na_passthrough():
    assert format_util(STATUS_NA, 1000) == STATUS_NA
    assert format_util(12345, STATUS_NA) == STATUS_NA
