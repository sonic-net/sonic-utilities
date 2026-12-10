import json
import os
import re
import sys
import syslog
from unittest import mock

import pytest

sys.path.append("scripts")
import bgp_stale_route_mitigation as mit  # noqa: E402

DOWN = "10.0.0.33"
UP = "10.0.0.35"
V6_DOWN = "fc00::42"
EST_EPOCH = 1000000
P1 = "10.200.47.128/25"
P2 = "10.200.48.128/25"
P3 = "10.200.49.0/26"


def path(peer, **flags):
    p = {"peerId": peer, "valid": True}
    p.update(flags)
    return p


class FakeFrr(object):
    """Minimal vtysh model: per-AFI peers, per-peer routes, neighbor and prefix detail JSON."""

    def __init__(self):
        self.version = "10.4.1"
        self.peers = {"ipv4": {DOWN: {"state": "Active", "pfxRcd": 3, "peerState": "OK"},
                               UP: {"state": "Established", "pfxRcd": 10, "peerState": "OK"}},
                      "ipv6": {}}
        self.neighbor_routes = {}
        self.neighbors = {}
        self.prefixes = {}
        self.clear_rc = 0
        self.clear_out = ""
        self.calls = []

    def establish(self, peer, eor=True, uptime_ms=30000, afi="ipv4"):
        self.peers[afi][peer]["state"] = "Established"
        info = {"bgpState": "Established", "bgpTimerUpEstablishedEpoch": EST_EPOCH,
                "bgpTimerUpMsec": uptime_ms, "gracefulRestartInfo": {"endOfRibRecv": {}}}
        if eor:
            info["gracefulRestartInfo"]["endOfRibRecv"][mit.AFI_JSON_KEY[afi]] = True
        self.neighbors[peer] = info

    def run_vtysh(self, namespace, cmd):
        self.calls.append((namespace, cmd))
        words = cmd.split()
        if cmd == "show version":
            return 0, "FRRouting {} (vlab-03).\n".format(self.version)
        if cmd.startswith("clear "):
            # Same grammar as FRR 10.4 (bgp_vty.c clear_ip_bgp_prefix / clear_bgp_ipv6_safi_prefix).
            if not re.match(r"clear bgp (prefix [0-9.]+/\d+|ipv6 unicast prefix [0-9a-f:]+/\d+)$", cmd):
                return 1, "% Unknown command: " + cmd
            return self.clear_rc, self.clear_out
        afi = words[2]
        if cmd.endswith("summary json"):
            out = {"peers": self.peers[afi]}
        elif cmd.endswith("routes json"):
            out = {"routes": self.neighbor_routes.get(words[5], {})}
        elif words[3] == "neighbors":
            out = {words[4]: self.neighbors.get(words[4], {})}
        else:
            out = self.prefixes.get(words[4], {})
        return 0, json.dumps(out)

    def clears(self):
        return [(ns, cmd) for ns, cmd in self.calls if cmd.startswith("clear ")]

    def shows(self, text):
        return [cmd for _, cmd in self.calls if text in cmd]


@pytest.fixture
def frr(tmp_path):
    fake = FakeFrr()
    with mock.patch.object(mit, "run_vtysh", side_effect=fake.run_vtysh), \
            mock.patch.object(mit, "STATE_FILE", str(tmp_path / "state.json")), \
            mock.patch.object(mit, "LOCK_FILE", str(tmp_path / "lock")), \
            mock.patch.object(mit, "DISABLE_FILE", str(tmp_path / "disable")), \
            mock.patch.object(mit.os, "geteuid", return_value=0), \
            mock.patch.object(mit.multi_asic, "get_namespace_list", return_value=[""]), \
            mock.patch.object(mit.syslog, "syslog") as fake_syslog:
        fake.syslog = fake_syslog
        yield fake


def state():
    with open(mit.STATE_FILE) as f:
        return json.load(f)


def down_with_survivors(frr):
    frr.neighbor_routes[DOWN] = {
        P1: [path(DOWN, bestpath=True)],
        P2: [path(DOWN, multipath=True)],
        P3: [path(DOWN)],
        "10.200.50.0/26": [path(DOWN, stale=True, bestpath=True)],
        "10.200.51.0/26": [{"peerId": DOWN, "removed": True, "bestpath": True}],
    }


def detail(peer, epoch, **flags):
    return {"paths": [{"peer": {"peerId": peer}, "lastUpdate": {"epoch": epoch}, "valid": True, **flags}]}


def clear_cmd(prefix):
    return ("", "clear bgp prefix {}".format(prefix))


def test_healthy_no_route_dumps(frr):
    frr.peers["ipv4"][DOWN]["pfxRcd"] = 0
    assert mit.run() == mit.RC_OK
    assert frr.clears() == []
    assert frr.shows("routes json") == []
    assert state() == {}


@pytest.mark.parametrize("info", [
    {"state": "Clearing", "pfxRcd": 3},
    {"state": "Deleted", "pfxRcd": 3},
    {"state": "Active", "pfxRcd": 3, "peerState": "NSF passive"},
    {"state": "Idle", "pfxRcd": 0},
])
def test_stage1_skips_peers_that_are_not_candidates(frr, info):
    frr.peers["ipv4"][DOWN] = info
    down_with_survivors(frr)
    assert mit.run() == mit.RC_OK
    assert frr.shows("routes json") == []
    assert frr.clears() == []


def test_stage1_clears_selected_and_records_all_survivors(frr):
    down_with_survivors(frr)
    assert mit.run() == mit.RC_OK
    # Best (P1) and ECMP member (P2) are cleared; unselected P3 is only recorded;
    # GR stale and removed paths are not survivors.
    assert frr.clears() == [clear_cmd(P1), clear_cmd(P2)]
    assert sorted(e["prefix"] for e in state().values()) == [P1, P2, P3]


def test_stage1_rerun_while_peer_down_keeps_entries(frr):
    down_with_survivors(frr)
    mit.run()
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN)], P2: [path(DOWN)], P3: [path(DOWN)]}
    frr.calls = []
    assert mit.run() == mit.RC_OK
    assert frr.clears() == []
    assert len(state()) == 3


def test_stage2_drops_entries_when_down_peer_paths_are_gone(frr):
    down_with_survivors(frr)
    mit.run()
    frr.peers["ipv4"][DOWN]["pfxRcd"] = 0
    assert mit.run() == mit.RC_OK
    assert state() == {}


def test_stage2_waits_for_end_of_rib(frr):
    down_with_survivors(frr)
    mit.run()
    frr.establish(DOWN, eor=False, uptime_ms=60000)
    frr.calls = []
    assert mit.run() == mit.RC_OK
    assert frr.clears() == []
    assert frr.shows("unicast 10.200") == []
    assert len(state()) == 3


def test_stage2_clears_readvertised_prefixes_after_end_of_rib(frr):
    down_with_survivors(frr)
    mit.run()
    frr.establish(DOWN)
    for p in (P1, P2, P3):
        frr.prefixes[p] = detail(DOWN, EST_EPOCH + 1)
    frr.calls = []
    assert mit.run() == mit.RC_OK
    assert frr.clears() == [clear_cmd(P1), clear_cmd(P2), clear_cmd(P3)]
    assert state() == {}
    frr.calls = []
    assert mit.run() == mit.RC_OK
    assert frr.clears() == []


def test_stage2_ecmp_prefix_with_other_best_path_is_cleared(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN, multipath=True)]}
    mit.run()
    frr.establish(DOWN)
    frr.prefixes[P1] = {"paths": [
        {"peer": {"peerId": UP}, "lastUpdate": {"epoch": 1}, "bestpath": {"overall": True}},
        {"peer": {"peerId": DOWN}, "lastUpdate": {"epoch": EST_EPOCH}, "valid": True}]}
    frr.calls = []
    assert mit.run() == mit.RC_OK
    assert frr.clears() == [clear_cmd(P1)]
    assert state() == {}


def test_stage2_no_end_of_rib_falls_back_after_timeout(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN, bestpath=True)]}
    mit.run()
    frr.establish(DOWN, eor=False, uptime_ms=mit.EOR_FALLBACK_SECS * 1000)
    frr.prefixes[P1] = detail(DOWN, EST_EPOCH)
    assert mit.run() == mit.RC_OK
    assert state() == {}


def test_stage2_withdrawn_path_is_reported_not_cleared(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN, bestpath=True)]}
    mit.run()
    frr.establish(DOWN)
    frr.prefixes[P1] = detail(DOWN, EST_EPOCH - 300)
    frr.calls = []
    assert mit.run() == mit.RC_ATTENTION
    assert frr.clears() == []
    assert list(state().values())[0]["prefix"] == P1
    errors = [c for c in frr.syslog.call_args_list if c[0][0] == syslog.LOG_ERR]
    assert len(errors) == 1 and errors[0][0][1].endswith("operator action needed")
    # Reported again on every run until an operator fixes it.
    assert mit.run() == mit.RC_ATTENTION
    assert frr.clears() == []
    assert len([c for c in frr.syslog.call_args_list if c[0][0] == syslog.LOG_ERR]) == 2


def test_stage2_clear_failure_keeps_entry(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN)]}
    mit.run()
    frr.establish(DOWN)
    frr.prefixes[P1] = detail(DOWN, EST_EPOCH)
    frr.clear_rc = 1
    assert mit.run() == mit.RC_ATTENTION
    assert len(state()) == 1
    frr.clear_rc, frr.clear_out = 0, "% Unknown command"
    assert mit.run() == mit.RC_ATTENTION
    assert len(state()) == 1
    frr.clear_out = ""
    assert mit.run() == mit.RC_OK
    assert state() == {}


@pytest.mark.parametrize("prefix_json", [{}, {"paths": [{"peer": {"peerId": DOWN}, "removed": True}]}])
def test_stage2_drops_entry_when_path_is_gone(frr, prefix_json):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN)]}
    mit.run()
    frr.establish(DOWN)
    frr.prefixes[P1] = prefix_json
    assert mit.run() == mit.RC_OK
    assert frr.clears() == []
    assert state() == {}


def test_stage2_peer_flaps_again_before_second_clear(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN, bestpath=True)]}
    mit.run()
    frr.establish(DOWN, eor=False)
    mit.run()
    frr.peers["ipv4"][DOWN]["state"] = "Clearing"
    frr.calls = []
    assert mit.run() == mit.RC_OK
    assert len(state()) == 1
    frr.peers["ipv4"][DOWN]["state"] = "Active"
    assert mit.run() == mit.RC_OK
    assert frr.clears() == [clear_cmd(P1)]
    assert len(state()) == 1


def test_stage2_neighbor_not_established_anymore_waits(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN)]}
    mit.run()
    frr.establish(DOWN)
    frr.neighbors[DOWN]["bgpState"] = "Idle"
    assert mit.run() == mit.RC_OK
    assert len(state()) == 1


def test_entries_dropped_for_unconfigured_peer(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN)]}
    mit.run()
    del frr.peers["ipv4"][DOWN]
    assert mit.run() == mit.RC_OK
    assert state() == {}


def test_dryrun_does_not_clear_or_save(frr):
    down_with_survivors(frr)
    assert mit.run(dryrun=True) == mit.RC_OK
    assert frr.clears() == []
    assert not os.path.exists(mit.STATE_FILE)


def test_run_time_budget(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN, bestpath=True)]}
    with mock.patch.object(mit, "RUN_BUDGET_SECS", -1):
        assert mit.run() == mit.RC_OK
    assert frr.clears() == []
    assert len(state()) == 1
    assert mit.run() == mit.RC_OK
    assert frr.clears() == [clear_cmd(P1)]


def test_ipv6_multi_asic_commands(frr):
    frr.peers["ipv6"] = {V6_DOWN: {"state": "Connect", "pfxRcd": 1}}
    frr.neighbor_routes[V6_DOWN] = {"fc00:1::/64": [path(V6_DOWN, bestpath=True)]}
    with mock.patch.object(mit.multi_asic, "get_namespace_list", return_value=["asic0"]):
        frr.peers["ipv4"][DOWN]["pfxRcd"] = 0
        assert mit.run() == mit.RC_OK
    assert frr.clears() == [("asic0", "clear bgp ipv6 unicast prefix fc00:1::/64")]
    assert list(state().values())[0]["ns"] == "asic0"


def test_namespace_failure_is_reported_and_others_continue(frr):
    frr.prefixes[P1] = detail(DOWN, EST_EPOCH)
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN)]}
    mit.run()
    frr.establish(DOWN)
    with mock.patch.object(mit, "show_json", side_effect=RuntimeError("vtysh failed")):
        assert mit.run() == mit.RC_ATTENTION
    assert len(state()) == 1


def test_corrupt_state_file_starts_fresh(frr):
    with open(mit.STATE_FILE, "w") as f:
        f.write("{not json")
    down_with_survivors(frr)
    assert mit.run() == mit.RC_OK
    assert len(state()) == 3
    with open(mit.STATE_FILE, "w") as f:
        json.dump({"bad": {"prefix": P1}, "list": []}, f)
    assert mit.load_state() == {}
    with open(mit.STATE_FILE, "w") as f:
        f.write("[]")
    assert mit.load_state() == {}


def test_guards(frr, tmp_path):
    frr.version = "10.0.1"
    assert mit.run() == mit.RC_OK
    assert frr.shows("summary") == []
    open(mit.DISABLE_FILE, "w").close()
    assert mit.run() == mit.RC_OK
    os.remove(mit.DISABLE_FILE)
    with mock.patch.object(mit.os, "geteuid", return_value=1000):
        assert mit.run() == mit.RC_FATAL
    with mock.patch.object(mit.fcntl, "flock", side_effect=BlockingIOError):
        assert mit.run() == mit.RC_OK


def test_main_parses_arguments(frr):
    with mock.patch.object(mit, "run", return_value=mit.RC_OK) as fake_run:
        assert mit.main(["--dryrun"]) == mit.RC_OK
    fake_run.assert_called_once_with(True)


def test_get_peers_nested_summary():
    with mock.patch.object(mit, "show_json", return_value={"ipv4Unicast": {"peers": {DOWN: {}}}}):
        assert mit.get_peers("", "ipv4") == {DOWN: {}}
    with mock.patch.object(mit, "show_json", return_value={}):
        assert mit.get_peers("", "ipv4") == {}


def test_show_json_and_run_vtysh():
    proc = mock.Mock(returncode=0, stdout='{"x": 1}')
    with mock.patch.object(mit.subprocess, "run", return_value=proc) as fake_run, \
            mock.patch.object(mit.multi_asic, "get_asic_id_from_name", return_value=1):
        assert mit.show_json("asic1", "show x json") == {"x": 1}
    assert fake_run.call_args[0][0] == ["vtysh", "-n", "1", "-c", "show x json"]
    proc.stdout = ""
    with mock.patch.object(mit.subprocess, "run", return_value=proc):
        assert mit.show_json("", "show x json") == {}
    proc.returncode = 1
    with mock.patch.object(mit.subprocess, "run", return_value=proc):
        with pytest.raises(RuntimeError):
            mit.show_json("", "show x json")


def test_stage1_counter_without_live_paths_records_nothing(frr):
    frr.neighbor_routes[DOWN] = {P1: [path(DOWN, stale=True, bestpath=True)]}
    assert mit.run() == mit.RC_OK
    assert frr.clears() == []
    assert state() == {}
