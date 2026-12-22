#!/usr/bin/env python3
"""Hardware-free tests for issue 31825. Supply the path to the reboot helper.
Only Bash functions are invoked, with DB, CLI, disk, DHCP and DPU workers mocked.
No real reboot, DB access, SSH, configuration or platform calls.
"""
import pathlib
import subprocess
import sys
import unittest

HELPER = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "reboot_smartswitch_helper"

SHELL = r'''
source "$1"
EXIT_SUCCESS=0
EXIT_ERROR=1
shift
IFS=, read -ra OPER <<< "$1"
IFS=, read -ra ADMIN <<< "$2"
IFS=, read -ra RAW <<< "$3"
DHCP=$4
EXISTS=$5
DB_ERROR=$6
DISK=$7
WORKER=$8
get_num_dpus() { echo "${#OPER[@]}"; }
show() {
    local i=${4#DPU}
    if [[ "${OPER[$i]}" == CLI_ERROR ]]; then return 1; fi
    printf '  DPU%s  DPU module  %s  %s  %s  serial  N/A\n' \
        "$i" "$i" "${OPER[$i]}" "${ADMIN[$i]}"
}
sonic-db-cli() {
    case "$1:$2:$3" in
        STATE_DB:HGET:CHASSIS_MODULE_TABLE\|DPU*)
            local i=${3##*DPU}
            [[ "$DB_ERROR" != state ]] || return 1
            [[ "${RAW[$i]}" == MISSING ]] || echo "${RAW[$i]}"
            ;;
        CONFIG_DB:EXISTS:DHCP_SERVER_IPV4\|bridge-midplane)
            [[ "$DB_ERROR" != exists ]] || return 1
            echo "$EXISTS"
            ;;
        CONFIG_DB:HGET:DHCP_SERVER_IPV4\|bridge-midplane)
            [[ "$DB_ERROR" != hget ]] || return 1
            [[ "$DHCP" == MISSING ]] || echo "$DHCP"
            ;;
        *) echo "UNEXPECTED DB: $*" >&2; return 99 ;;
    esac
    return 0
}
debug() { :; }
config() { echo "dhcp:$3"; return 0; }
check_dpu_reboot_disk_space() { echo "disk:$1"; [[ "$DISK" != "$1" ]]; }
reboot_dpu() { echo "worker:$1"; [[ "$WORKER" != "$1" ]]; }
trap 'restore_midplane_dhcp_on_failure $?' EXIT
prepare_smartswitch_reboot || exit 1
reboot_all_dpus "$(get_num_dpus)"
exit $?
'''


class RebootRegression(unittest.TestCase):
    def case(self, oper="Offline,Offline", admin="down,down",
             raw="Offline,Offline", dhcp="MISSING", exists="0",
             db_error="none", disk="none", worker="none", rc=0, events=()):
        result = subprocess.run(
            ["bash", "-c", SHELL, "mock-test", str(HELPER),
             oper, admin, raw, dhcp, exists, db_error, disk, worker],
            capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, rc, result.stderr + result.stdout)
        self.assertCountEqual(result.stdout.splitlines(), events, result.stderr)

    def test_01_dark_no_dhcp(self):
        self.case()

    def test_02_dark_explicit_empty_slot_no_dhcp(self):
        self.case(oper="Empty,Offline", raw="Empty,Offline")

    def test_dark_with_configured_disabled_dhcp(self):
        self.case(dhcp="disabled", exists="1")

    def test_dark_with_configured_enabled_dhcp(self):
        self.case(dhcp="enabled", exists="1", events=("dhcp:disable",))

    def test_dark_malformed_existing_pool(self):
        self.case(dhcp="MISSING", exists="1", rc=1)

    def test_dark_db_exists_failure(self):
        self.case(db_error="exists", rc=1)

    def test_dark_db_exists_invalid_output(self):
        self.case(exists="ERROR", rc=1)

    def test_dark_existing_pool_read_failure(self):
        self.case(dhcp="disabled", exists="1", db_error="hget", rc=1)

    def test_dark_empty_missing_oper_field(self):
        self.case(oper="Empty,Offline", raw="MISSING,Offline", rc=1)

    def test_dark_empty_db_read_failure(self):
        self.case(oper="Empty,Offline", raw="Empty,Offline", db_error="state", rc=1)

    def test_empty_admin_up(self):
        self.case(oper="Empty,Offline", admin="up,down", raw="Empty,Offline", rc=1)

    def test_offline_admin_up_missing_dhcp(self):
        self.case(admin="up,down", rc=1)

    def test_offline_admin_up_enabled_dhcp_keeps_gate(self):
        self.case(admin="up,down", dhcp="enabled", exists="1",
                  events=("dhcp:disable",))

    def test_online_missing_dhcp(self):
        self.case(oper="Online,Offline", admin="up,down", rc=1, events=("disk:dpu0",))

    def test_online_even_if_admin_down_not_dark(self):
        self.case(oper="Online,Offline", admin="down,down", rc=1, events=("disk:dpu0",))

    def test_lit_success(self):
        self.case(oper="Online,Online", admin="up,up", dhcp="enabled", exists="1",
                  events=("disk:dpu0", "disk:dpu1", "dhcp:disable", "worker:dpu0", "worker:dpu1"))

    def test_lit_disk_failure_before_side_effects(self):
        self.case(oper="Online,Online", admin="up,up", dhcp="enabled", exists="1",
                  disk="dpu1", rc=1, events=("disk:dpu0", "disk:dpu1"))

    def test_lit_worker_failure_restores_dhcp(self):
        self.case(oper="Online,Online", admin="up,up", dhcp="enabled", exists="1",
                  worker="dpu1", rc=1,
                  events=("disk:dpu0", "disk:dpu1", "dhcp:disable", "worker:dpu0", "worker:dpu1", "dhcp:enable"))

    def test_unknown_status(self):
        self.case(oper="Unknown,Offline", rc=1)

    def test_cli_error(self):
        self.case(oper="CLI_ERROR,Offline", rc=1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        HELPER = pathlib.Path(sys.argv.pop(1)).resolve()
    if not HELPER.is_file():
        sys.exit("Usage: python3 test_issue31825.py /path/to/reboot_smartswitch_helper [-v]")
    unittest.main(verbosity=2)
