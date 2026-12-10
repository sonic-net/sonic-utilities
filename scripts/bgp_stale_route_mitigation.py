#!/usr/bin/env python3
"""
bgp_stale_route_mitigation.py

Temporary mitigation for FRR 10.4 batched peer clearing skipping prefixes
(fixed upstream by FRRouting/frr#20482). When a BGP peer goes down, some of
its paths can escape the clearing walk. They stay installed and keep
attracting traffic for a peer that is gone. Meant to be run every minute by
monit; every run is idempotent.

Stage 1 (peer down): a peer that is not Established and whose clearing has
completed must have an accepted prefix count of 0. If it does not, the
surviving paths are recorded in the state file and the selected ones are
cleared ("clear bgp [ipv6 unicast] prefix"), which re-runs best path selection
and withdraws them, since paths from non-Established peers are not eligible.
The surviving path itself stays in the BGP table.

Stage 2 (peer back): when the peer re-advertises a surviving prefix, FRR
ignores it as a duplicate and does not re-run best path selection, so the
path stays unselected (no best path, or missing from ECMP). Once the peer is
Established and its End-of-RIB was received, a path whose lastUpdate is newer
than the session establishment was re-advertised and is cleared once more.
A path that was not re-advertised was withdrawn by the peer while the session
was down; it is only reported (see report_withdrawn()).

A state entry is removed only after its second clear succeeded, or when the
path is gone, the peer is removed or bgp was restarted.
"""

import argparse
import fcntl
import ipaddress
import json
import os
import re
import subprocess
import sys
import syslog
import time

from sonic_py_common import multi_asic

SYSLOG_IDENTIFIER = "bgp_stale_route_mitigation"
# FRR grammar: "clear [ip] bgp prefix A.B.C.D/M" and "clear [ip] bgp ipv6 <safi> prefix X:X::X:X/M".
CLEAR_PREFIX_CMD = {"ipv4": "clear bgp prefix {}", "ipv6": "clear bgp ipv6 unicast prefix {}"}
STATE_FILE = "/tmp/bgp_stale_route_mitigation.json"
LOCK_FILE = "/tmp/bgp_stale_route_mitigation.lock"
DISABLE_FILE = "/etc/sonic/bgp_stale_route_mitigation.disable"

SUPPORTED_FRR_VERSION_PREFIX = "10.4."
AFIS = ("ipv4", "ipv6")
AFI_JSON_KEY = {"ipv4": "ipv4Unicast", "ipv6": "ipv6Unicast"}
STATE_ESTABLISHED = "Established"
STATES_CLEARING = ("Clearing", "Deleted")
PEER_STATE_NSF_PASSIVE = "NSF passive"

# Peers that did not negotiate graceful restart do not expose End-of-RIB;
# for them the lastUpdate check starts this long after establishment.
EOR_FALLBACK_SECS = 600
# Clock skew allowed between the epochs of two separate show commands.
LAST_UPDATE_TOLERANCE_SECS = 2
WITHDRAWN_REPORT_INTERVAL_SECS = 600
MAX_CLEARS_PER_RUN = 100
RUN_BUDGET_SECS = 40
LOOKUP_CHUNK_SIZE = 50
CMD_TIMEOUT_SECS = 30

RC_OK = 0
RC_ATTENTION = 1
RC_FATAL = 2

verbose = False


def log(level, msg):
    if level == syslog.LOG_DEBUG and not verbose:
        return
    syslog.syslog(level, msg)
    print(msg)


def asic_id(namespace):
    if namespace == multi_asic.DEFAULT_NAMESPACE:
        return None
    return multi_asic.get_asic_id_from_name(namespace)


def run_vtysh(namespace, cmds):
    argv = ["vtysh"]
    aid = asic_id(namespace)
    if aid is not None:
        argv += ["-n", str(aid)]
    for cmd in cmds:
        argv += ["-c", cmd]
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=CMD_TIMEOUT_SECS)
    return proc.returncode, proc.stdout


def bgp_container_started(namespace):
    aid = asic_id(namespace)
    name = "bgp" if aid is None else "bgp{}".format(aid)
    try:
        proc = subprocess.run(["docker", "inspect", "-f", "{{.State.StartedAt}}", name],
                              capture_output=True, text=True, timeout=CMD_TIMEOUT_SECS)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def parse_json_stream(text):
    """Parse the concatenated JSON objects printed by one vtysh call with several -c."""
    decoder = json.JSONDecoder()
    objs = []
    idx = 0
    while True:
        while idx < len(text) and text[idx].isspace():
            idx += 1
        if idx >= len(text):
            return objs
        obj, idx = decoder.raw_decode(text, idx)
        objs.append(obj)


def show_json(namespace, cmd):
    ret, out = run_vtysh(namespace, [cmd])
    if ret != 0:
        raise RuntimeError("'{}' failed with {}".format(cmd, ret))
    return json.loads(out) if out.strip() else {}


def same_ip(a, b):
    try:
        return ipaddress.ip_address(a) == ipaddress.ip_address(b)
    except ValueError:
        return a == b


def frr_version(namespace):
    ret, out = run_vtysh(namespace, ["show version"])
    match = re.search(r"FRRouting (\S+)", out) if ret == 0 else None
    return match.group(1) if match else ""


def get_peers(namespace, afi):
    summary = show_json(namespace, "show bgp {} unicast summary json".format(afi))
    peers = summary.get("peers")
    if peers is None:
        for value in summary.values():
            if isinstance(value, dict) and "peers" in value:
                peers = value["peers"]
                break
    return peers or {}


def load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE) as f:
            state = json.load(f)
        if not isinstance(state, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as e:
        log(syslog.LOG_WARNING, "Ignoring unreadable state file {}: {}".format(STATE_FILE, e))
        return {}
    required = ("ns", "afi", "peer", "prefix", "bgp_started")
    return {k: v for k, v in state.items() if isinstance(v, dict) and all(r in v for r in required)}


def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE_FILE)


def entry_key(namespace, afi, peer, prefix):
    return "|".join((namespace, afi, peer, prefix))


def is_selected(paths):
    return any(p.get("bestpath") or p.get("multipath") for p in paths)


class Mitigator(object):
    def __init__(self, state, dryrun=False, now=None):
        self.state = state
        self.dryrun = dryrun
        self.rc = RC_OK
        self.start = time.monotonic()
        self.now = int(time.time()) if now is None else now
        self.clears = 0
        self.cleared = set()
        self.limit_logged = False

    def attention(self):
        self.rc = RC_ATTENTION

    def budget_left(self):
        if self.clears < MAX_CLEARS_PER_RUN and time.monotonic() - self.start < RUN_BUDGET_SECS:
            return True
        if not self.limit_logged:
            log(syslog.LOG_WARNING, "Clear limit for this run reached, continuing next run")
            self.limit_logged = True
        return False

    def clear(self, namespace, afi, prefix, reason):
        """Re-run best path selection for prefix; returns True on success."""
        if (namespace, afi, prefix) in self.cleared:
            return True
        if not self.budget_left():
            return False
        cmd = CLEAR_PREFIX_CMD[afi].format(prefix)
        ns_text = " in namespace {}".format(namespace) if namespace else ""
        if self.dryrun:
            log(syslog.LOG_NOTICE, "Dry run, would run '{}'{} ({})".format(cmd, ns_text, reason))
            self.cleared.add((namespace, afi, prefix))
            return True
        self.clears += 1
        ret, out = run_vtysh(namespace, [cmd])
        if ret != 0 or out.lstrip().startswith("%"):
            log(syslog.LOG_ERR, "'{}'{} failed with {}: {}".format(cmd, ns_text, ret, out.strip()))
            self.attention()
            return False
        log(syslog.LOG_NOTICE, "Ran '{}'{} ({})".format(cmd, ns_text, reason))
        self.cleared.add((namespace, afi, prefix))
        return True

    def drop(self, key, reason):
        entry = self.state.pop(key)
        log(syslog.LOG_INFO, "Done with {} {} from peer {}: {}".format(
            entry["afi"], entry["prefix"], entry["peer"], reason))

    def process(self, namespaces):
        for namespace in namespaces:
            try:
                self.process_namespace(namespace)
            except Exception as e:
                log(syslog.LOG_ERR, "Namespace '{}' failed: {!r}".format(namespace, e))
                self.attention()
        return self.rc

    def process_namespace(self, namespace):
        started = bgp_container_started(namespace)
        for key, entry in list(self.state.items()):
            if entry["ns"] == namespace and entry["bgp_started"] != started:
                self.drop(key, "bgp was restarted")
        for afi in AFIS:
            peers = get_peers(namespace, afi)
            survivors = self.stage1(namespace, afi, peers, started)
            self.stage2(namespace, afi, peers, survivors)

    def stage1(self, namespace, afi, peers, started):
        """Find and clear paths that survived clearing of a down peer."""
        survivors = {}
        for ip, info in sorted(peers.items()):
            state = info.get("state", "")
            if (state == STATE_ESTABLISHED or state in STATES_CLEARING or
                    info.get("peerState") == PEER_STATE_NSF_PASSIVE or not info.get("pfxRcd")):
                continue
            routes = show_json(namespace, "show bgp {} unicast neighbors {} routes json".format(
                afi, ip)).get("routes", {})
            peer_survivors = {}
            for prefix, paths in routes.items():
                live = [p for p in paths
                        if not p.get("removed") and not p.get("stale") and not p.get("history")]
                if live:
                    peer_survivors[prefix] = is_selected(live)
            survivors[ip] = peer_survivors
            if not peer_survivors:
                continue
            log(syslog.LOG_WARNING, "Peer {} is {} but {} {} paths survived clearing ({} selected)".format(
                ip, state, len(peer_survivors), afi, sum(peer_survivors.values())))
            for prefix, selected in sorted(peer_survivors.items()):
                key = entry_key(namespace, afi, ip, prefix)
                if key not in self.state:
                    self.state[key] = {"ns": namespace, "afi": afi, "peer": ip, "prefix": prefix,
                                       "bgp_started": started, "first_seen": self.now}
                if selected:
                    self.clear(namespace, afi, prefix, "path from down peer {} is selected".format(ip))
        return survivors

    def stage2(self, namespace, afi, peers, survivors):
        """Clear recorded prefixes once their peer is back and re-advertised them."""
        by_peer = {}
        for key, entry in self.state.items():
            if entry["ns"] == namespace and entry["afi"] == afi:
                by_peer.setdefault(entry["peer"], []).append(key)
        for ip, keys in sorted(by_peer.items()):
            info = peers.get(ip)
            if info is None:
                for key in keys:
                    self.drop(key, "peer is no longer configured")
                continue
            state = info.get("state", "")
            if state in STATES_CLEARING or info.get("peerState") == PEER_STATE_NSF_PASSIVE:
                continue
            if state != STATE_ESTABLISHED:
                peer_survivors = survivors.get(ip, {})
                for key in keys:
                    if self.state[key]["prefix"] not in peer_survivors:
                        self.drop(key, "path is gone")
                continue
            self.stage2_established(namespace, afi, ip, keys)

    def stage2_established(self, namespace, afi, ip, keys):
        neighbor = show_json(namespace, "show bgp {} neighbors {} json".format(afi, ip)).get(ip, {})
        est_epoch = neighbor.get("bgpTimerUpEstablishedEpoch")
        if neighbor.get("bgpState") != STATE_ESTABLISHED or est_epoch is None:
            return
        eor = neighbor.get("gracefulRestartInfo", {}).get("endOfRibRecv", {}).get(AFI_JSON_KEY[afi])
        if eor is not True and neighbor.get("bgpTimerUpMsec", 0) < EOR_FALLBACK_SECS * 1000:
            log(syslog.LOG_DEBUG, "Waiting for End-of-RIB {} from {}".format(afi, ip))
            return
        prefixes = [self.state[key]["prefix"] for key in keys]
        details = self.lookup_prefixes(namespace, afi, prefixes)
        for key, detail in zip(keys, details):
            paths = [p for p in detail.get("paths", [])
                     if same_ip(p.get("peer", {}).get("peerId", ""), ip)]
            if not paths or all(p.get("removed") for p in paths):
                self.drop(key, "path is gone")
                continue
            last_update = max(p.get("lastUpdate", {}).get("epoch", 0) for p in paths)
            if last_update >= est_epoch - LAST_UPDATE_TOLERANCE_SECS:
                if self.clear(namespace, afi, self.state[key]["prefix"],
                              "re-advertised by {} after it came back".format(ip)):
                    self.drop(key, "best path recalculated after peer came back")
            else:
                self.report_withdrawn(key, est_epoch, last_update)

    def lookup_prefixes(self, namespace, afi, prefixes):
        details = []
        for i in range(0, len(prefixes), LOOKUP_CHUNK_SIZE):
            chunk = prefixes[i:i + LOOKUP_CHUNK_SIZE]
            ret, out = run_vtysh(namespace, ["show bgp {} unicast {} json".format(afi, p) for p in chunk])
            objs = parse_json_stream(out) if ret == 0 else []
            if len(objs) != len(chunk):
                raise RuntimeError("prefix lookup returned {} results for {} prefixes (rc {})".format(
                    len(objs), len(chunk), ret))
            details.extend(objs)
        return details

    def report_withdrawn(self, key, est_epoch, last_update):
        # TODO: needs discussion; this scenario is only reported, not mitigated.
        #
        # The peer did not re-advertise this prefix after it came back, so it was withdrawn while
        # the session was down and the path that survived the buggy clearing walk is stale: FRR
        # never got (and never will get) a withdraw for it.
        #
        # After stage 1 the stale path is not selected, because best path selection skips paths
        # from peers that are not Established. Once the peer is Established again the stale path
        # (still VALID) is a candidate, but nothing re-runs best path selection for the prefix
        # yet, so nothing is installed. Any later trigger re-runs it and the stale path becomes
        # best again, installed via a peer that does not have the prefix and advertised to our
        # other peers, i.e. a blackhole. Triggers include another peer advertising or withdrawing
        # the prefix, a next-hop change, or "clear bgp prefix" (which is why this script must not
        # clear it). Reproduced on a 202511 vlab with the prefix withdrawn while the link was
        # down:
        #   - another peer advertises the prefix -> ECMP via both peers, part of the traffic is
        #     blackholed;
        #   - that peer withdraws it again -> only the stale path is left, best and installed,
        #     all traffic is blackholed.
        #
        # FRR has no command to delete a single path. "clear bgp <peer> soft in" does not help,
        # because SONiC peer groups use soft-reconfiguration inbound and the adj-RIB-in entry
        # survived the clearing walk too. A hard reset of the neighbor removes the path but takes
        # down all of the neighbor's routes (an outage), so it is not an option in production and
        # is neither done nor suggested here. Other options to evaluate:
        # enhanced route refresh (needs soft-reconfiguration inbound removed), bgp restart.
        entry = self.state[key]
        self.attention()
        if self.now - entry.get("last_reported", 0) < WITHDRAWN_REPORT_INTERVAL_SECS:
            # Syslog is rate limited; stdout still gives the monit alert a meaningful message.
            print("Stale {} path {} from peer {} still awaiting operator action".format(
                entry["afi"], entry["prefix"], entry["peer"]))
            return
        entry["last_reported"] = self.now
        log(syslog.LOG_ERR, "Stale {} path {} from peer {}{}: not re-advertised since the session came up "
            "(last update {}, established {}); operator action needed".format(
                entry["afi"], entry["prefix"], entry["peer"],
                " in namespace {}".format(entry["ns"]) if entry["ns"] else "",
                last_update, est_epoch))


def run(dryrun=False):
    if os.path.exists(DISABLE_FILE):
        log(syslog.LOG_INFO, "Disabled by {}".format(DISABLE_FILE))
        return RC_OK
    if os.geteuid() != 0:
        log(syslog.LOG_ERR, "Must be run as root")
        return RC_FATAL
    with open(LOCK_FILE, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            log(syslog.LOG_INFO, "Another instance is running")
            return RC_OK
        namespaces = multi_asic.get_namespace_list()
        version = frr_version(namespaces[0])
        if not version.startswith(SUPPORTED_FRR_VERSION_PREFIX):
            log(syslog.LOG_DEBUG, "Not needed for FRR version '{}'".format(version))
            return RC_OK
        state = load_state()
        rc = Mitigator(state, dryrun).process(namespaces)
        if not dryrun:
            save_state(state)
        return rc


def main(argv=None):
    global verbose
    parser = argparse.ArgumentParser(
        description="Detect and mitigate BGP paths that survived clearing of a down peer (FRR 10.4)")
    parser.add_argument("-d", "--dryrun", action="store_true", help="only print the clear commands")
    parser.add_argument("-v", "--verbose", action="store_true", help="print debug messages")
    args = parser.parse_args(argv)
    verbose = args.verbose
    syslog.openlog(SYSLOG_IDENTIFIER)
    return run(args.dryrun)


if __name__ == "__main__":
    sys.exit(main())
