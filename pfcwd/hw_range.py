"""Hardware PFC watchdog timer ranges: the limits the SAI publishes in STATE_DB
PFC_WD_STATE_TABLE|PFC_WD, the range each timer can take, and timers read the way orchagent
reads them.

Kept free of import-time side effects (no logger, no DB, no click) so code outside the pfcwd
CLI can use it without changing its syslog identity.
"""

# Per-port CLI limits
DETECTION_TIME_RANGE = (100, 5000)
RESTORATION_TIME_RANGE = (100, 60000)
# (CONFIG_DB field, hardware limit name, configuration range)
HW_TIMERS = (
    ('detection_time', 'detection', DETECTION_TIME_RANGE),
    ('restoration_time', 'restoration', RESTORATION_TIME_RANGE),
)
GLOBAL_TIMERS = (
    ('detection_time', 'detection', (20, 7500)),
    ('restoration_time', 'restoration', (20, 60000)),
)


def parse_hw_recovery_limits(entry):
    """Return the hardware timer limits from a STATE_DB PFC_WD_STATE_TABLE|PFC_WD entry, each
    None if not reported, or None unless the watchdog runs in hardware."""
    if not entry or entry.get('RECOVERY_MECHANISM', '').upper() != 'HARDWARE':
        return None

    def limit(field):
        try:
            return int(entry[field])
        except (KeyError, TypeError, ValueError):
            return None

    return {
        'detection_min': limit('DETECTION_TIME_MIN'),
        'detection_max': limit('DETECTION_TIME_MAX'),
        'restoration_min': limit('RESTORATION_TIME_MIN'),
        'restoration_max': limit('RESTORATION_TIME_MAX'),
    }


def configurable_limits(limits, global_mode=False):
    """Return {field: (min, max)} each hardware timer can be set to: the hardware range narrowed to
    the one sonic-pfcwd.yang allows; min > max means no value is in both. A timer whose limits are
    not reported, or whose maximum is 0 (orchagent then refuses every value), is left out and not
    checked."""
    ranges = {}
    timers = GLOBAL_TIMERS if global_mode else HW_TIMERS
    for field, name, (yang_low, yang_high) in timers:
        low, high = limits[name + '_min'], limits[name + '_max']
        if low is not None and high:
            ranges[field] = (max(low, yang_low), min(high, yang_high))
    return ranges


def parse_timer(value):
    """Return a PFC_WD timer as orchagent reads it (swss-common to_uint: stoul with base 0, so a
    leading 0 is octal and 0x hex, and nothing may follow the number), or None where orchagent
    would not read a number."""
    if isinstance(value, bool):
        return None
    text = str(value).lstrip(" \t\n\v\f\r")
    if text.startswith("+"):
        text = text[1:]
    if text[:2].lower() == "0x":
        digits, base = text[2:], 16
        valid = bool(digits) and all(c in "0123456789abcdefABCDEF" for c in digits)
    elif len(text) > 1 and text[0] == "0":
        digits, base = text, 8
        valid = all(c in "01234567" for c in digits)
    else:
        digits, base = text, 10
        valid = bool(digits) and all(c in "0123456789" for c in digits)
    return int(digits, base) if valid else None


def timers_outside_range(entry, ranges):
    """Check the hardware timers of one PFC_WD port entry, read as orchagent reads them.

    Return ({field: value} for each timer outside its range in ranges, as configurable_limits
    returns them, and [field] for each timer orchagent would not read as a number). A timer
    with no range is only checked for being a number.
    """
    outside, unreadable = {}, []
    for field, _, _ in HW_TIMERS:
        if field not in entry:
            continue
        value = parse_timer(entry[field])
        if value is None:
            unreadable.append(field)
        elif field in ranges and not ranges[field][0] <= value <= ranges[field][1]:
            outside[field] = value
    return outside, unreadable


def hw_range_updates(table, limits):
    """Return {port: {field: value}} for every port timer of a PFC_WD table outside the
    hardware limits, each set to the nearest value both the hardware and sonic-pfcwd.yang
    allow, so 'config save' never stores a timer YANG validation rejects.

    A timer configurable_limits() leaves out is not checked. Nor is a timer for which no value
    is in both ranges, or a value that does not parse: those are left for orchagent to report.
    """
    ranges = {field: (low, high) for field, (low, high) in configurable_limits(limits).items() if low <= high}
    updates = {}
    for port, entry in table.items():
        if port == "GLOBAL":
            continue
        outside, _ = timers_outside_range(entry, ranges)
        for field, value in outside.items():
            low, high = ranges[field]
            updates.setdefault(port, {})[field] = low if value < low else high
    return updates
