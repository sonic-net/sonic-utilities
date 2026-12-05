#!/bin/bash
#
# Unit test for the BMC auto-generated dump stage of scripts/generate_dump
# (collect_bmc_auto_generated_dumps) and its place among the other BMC steps.
# generate_dump cannot be sourced (it runs main() at the bottom), so, like
# save_sai_failure_dump_test.sh, this extracts the BMC functions and their call sites
# and runs them with python3, timeout and is_bmc_supported mocked. Each case below
# says what it asserts.

# shellcheck disable=SC2034,SC2154  # globals are read and set by the eval'd generate_dump code
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GENERATE_DUMP="${SCRIPT_DIR}/../scripts/generate_dump"
BMC_TECHSUPPORT="/usr/local/bin/bmc_techsupport.py"

PASS=0
FAIL=0

pass() { echo "  [PASS] $1"; PASS=$((PASS + 1)); }
fail() { echo "  [FAIL] $1"; FAIL=$((FAIL + 1)); }

assert_eq() {
    # assert_eq <expected> <actual> <message>
    if [ "$1" == "$2" ]; then
        pass "$3"
    else
        fail "$3 (expected='$1' actual='$2')"
    fi
}

assert_exists() {
    # assert_exists <path> <message>
    if [ -e "$1" ]; then pass "$2"; else fail "$2 (missing: $1)"; fi
}

assert_missing() {
    # assert_missing <path> <message>
    if [ ! -e "$1" ]; then pass "$2"; else fail "$2 (present: $1)"; fi
}

# has_line <line> <text>: <text> holds <line> as a whole line. Plain bash, no pipeline: a
# `grep -q` that exits on its first match can fail a pipefail'd `printf | grep` with SIGPIPE.
has_line() {
    local line
    while IFS= read -r line || [ -n "${line}" ]; do
        [[ "${line}" == "$1" ]] && return 0
    done <<< "$2"
    return 1
}

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
CALLS="${TMP}/python3.calls"
ERRORS="${TMP}/handle_error.calls"
TIMEOUT_CALLS="${TMP}/timeout.calls"
TARBALL="${TMP}/bmc_debug_log_dump.tar.xz"

# The production tarball path is rewritten so the test never touches /tmp.
extract_function() {
    sed -n "/^$1()/,/^}/p" "${GENERATE_DUMP}" \
        | sed "s|/tmp/bmc_debug_log_dump.tar.xz|${TARBALL}|g"
}

# The stage call and the trigger call site in main(), from the stage's comment to the
# trigger block's closing fi.
STAGE_AND_TRIGGER="$(sed -n "/# Collect the BMC's auto-generated dumps\\. Only this stage runs before the trigger/,/^    fi$/p" "${GENERATE_DUMP}")"
# The removal of partial downloads in main(), between the last wait and save_to_tar.
END_OF_RUN="$(sed -n '/^    wait$/,/^    save_to_tar$/p' "${GENERATE_DUMP}" | grep 'auto_generated_dumps/\*\.part' || true)"

# The noop guard of the trigger and the collect step has a global of its own, when generate_dump has it
eval "$(grep '^BMC_NOOP_TASK_ID=' "${GENERATE_DUMP}" || true)"
eval "$(grep '^TIMEOUT_EXIT_CODE=' "${GENERATE_DUMP}")"
eval "$(extract_function collect_bmc_auto_generated_dumps)"
eval "$(extract_function trigger_bmc_debug_log_dump)"
eval "$(extract_function collect_bmc_files)"
if [[ "${STAGE_AND_TRIGGER}" != *"collect_bmc_auto_generated_dumps"* ]] \
    || [[ "${STAGE_AND_TRIGGER}" != *"=\$(trigger_bmc_debug_log_dump)"* ]] \
    || [ -z "${END_OF_RUN}" ] \
    || ! declare -F collect_bmc_auto_generated_dumps trigger_bmc_debug_log_dump collect_bmc_files > /dev/null; then
    echo "Could not extract the BMC steps from ${GENERATE_DUMP}"
    exit 1
fi

# generate_dump changes its exit status only here
handle_error() { echo "$*" >> "${ERRORS}"; }

HELPER_RC=0
HELPER_SILENT=""
TIMEOUT_RC=""

# Records each call. "-m auto-generated-dumps" writes a summary line, a dump and a partial
# download into the -p directory (nothing when HELPER_SILENT is set) and exits with
# HELPER_RC; "-m trigger" returns a task id; "-m collect" writes the -p file.
python3() {
    echo "$*" >> "${CALLS}"
    local prev="" target=""
    for arg in "$@"; do
        [ "${prev}" == "-p" ] && target="${arg}"
        prev="${arg}"
    done
    case "$*" in
        *"-m auto-generated-dumps"*)
            if [ -z "${HELPER_SILENT}" ]; then
                echo "stage_result=ok" > "${target}/summary.txt"
                echo "dump" > "${target}/bmc_auto_generated_dump_7.tar.zst"
                : > "${target}/8.part"
            fi
            return "${HELPER_RC}"
            ;;
        *"-m trigger"*) echo "task-42" ;;
        *"-m collect"*) echo "bmc-dump" > "${target}" ;;
    esac
}

# The timeout wrapper of the stage (--foreground --kill-after=5s <duration> <command>): records
# its three options and runs the command; TIMEOUT_RC simulates a stop.
timeout() {
    echo "$1 $2 $3" >> "${TIMEOUT_CALLS}"
    shift 3
    local rc=0
    "$@" || rc=$?
    if [ -n "${TIMEOUT_RC}" ]; then
        return "${TIMEOUT_RC}"
    fi
    return "${rc}"
}

# setup <noop: true|false> <platform: bmc|no-bmc>
setup() {
    NOOP=$1
    if [ "$2" == "bmc" ]; then
        is_bmc_supported() { return 0; }
    else
        is_bmc_supported() { return 1; }
    fi
    if $NOOP; then
        MKDIR="echo mkdir"; CP="echo cp"; RM="echo rm"
    else
        MKDIR="mkdir"; CP="cp"; RM="rm"
    fi
    V=""
    TARDIR="${TMP}/tardir"
    TECHSUPPORT_TIME_INFO="${TMP}/time_info"
    DUMP_DIR="${TARDIR}/bmc/auto_generated_dumps"
    HELPER_RC=0
    HELPER_SILENT=""
    TIMEOUT_RC=""
    rm -rf "${TARDIR}" "${TARBALL}"
    : > "${CALLS}"
    : > "${ERRORS}"
    : > "${TIMEOUT_CALLS}"
    : > "${TECHSUPPORT_TIME_INFO}"
}

# The removal of partial downloads as main() runs it: one command among others, under the ERR
# trap and without errexit. The output is what generate_dump would print.
eval "end_of_run_commands() {
    trap 'handle_error \$? \$LINENO' ERR
${END_OF_RUN}
    :
}"
end_of_run() {
    ( set +e; end_of_run_commands ) 2>&1
}

# The stage and the trigger as main() runs them, then the collect step behind the same "-1"
# guard that main() uses.
run_bmc_steps() {
    eval "${STAGE_AND_TRIGGER}"
    if [ "$bmc_debug_log_dump_task_id" != "-1" ]; then
        collect_bmc_files "$bmc_debug_log_dump_task_id"
    fi
}

STAGE_CMD="timeout --foreground --kill-after=5s 40s python3 ${BMC_TECHSUPPORT} -m auto-generated-dumps -p ${TMP}/tardir/bmc/auto_generated_dumps -b 30"

# ===========================================================================
echo "Case 1: noop mode on a BMC platform prints the stage command and does not run the stage"
setup true bmc
OUT="$(run_bmc_steps)"
if has_line "${STAGE_CMD}" "${OUT}"; then
    pass "the stage command is printed"
else
    fail "the stage command is not printed: $(printf '%q' "${OUT}")"
fi
if [[ "$(cat "${CALLS}")" == *"-m auto-generated-dumps"* ]]; then
    fail "the stage helper was run in noop mode: $(cat "${CALLS}")"
else
    pass "the stage helper is not run in noop mode"
fi
assert_missing "${DUMP_DIR}" "no stage directory is created in noop mode"
assert_eq "" "$(end_of_run)" "the end of the run prints nothing in noop mode"

# ===========================================================================
echo "Case 2: real mode on a BMC platform runs the stage, then the trigger, then the collect step"
setup false bmc
OUT="$(run_bmc_steps)"
assert_eq "${BMC_TECHSUPPORT} -m auto-generated-dumps -p ${DUMP_DIR} -b 30" "$(sed -n '1p' "${CALLS}")" \
    "the stage helper runs first"
assert_eq "${BMC_TECHSUPPORT} -m trigger" "$(sed -n '2p' "${CALLS}")" "the trigger runs second"
assert_eq "${BMC_TECHSUPPORT} -m collect -p ${TARBALL} -t task-42" "$(sed -n '3p' "${CALLS}")" \
    "the collect step runs last, with its command line unchanged"
assert_eq "3" "$(wc -l < "${CALLS}")" "no other helper call is made"
assert_eq "--foreground --kill-after=5s 40s" "$(cat "${TIMEOUT_CALLS}")" \
    "the helper runs under the hard stop: SIGTERM after 40 s, SIGKILL 5 s later"
assert_eq "stage_result=ok" "$(cat "${DUMP_DIR}/summary.txt")" "summary.txt is left as the helper wrote it"
if grep -q '^\[ collect_bmc_auto_generated_dumps \] : [0-9]* msec$' "${TECHSUPPORT_TIME_INFO}"; then
    pass "the timing entry of the stage is written"
else
    fail "the timing entry of the stage is missing: $(cat "${TECHSUPPORT_TIME_INFO}")"
fi
assert_exists "${TARDIR}/bmc/bmc_debug_log_dump.tar.xz" "the debug log dump is copied into the bmc directory"
assert_eq "" "$(cat "${ERRORS}")" "the exit status of generate_dump is not changed"

# ===========================================================================
echo "Case 3: a helper that timeout stopped is recorded and the trigger still runs"
setup false bmc
TIMEOUT_RC=${TIMEOUT_EXIT_CODE}
OUT="$(run_bmc_steps)"
assert_eq "stage_result=ok
stage_result=killed" "$(cat "${DUMP_DIR}/summary.txt")" "stage_result=killed is appended to summary.txt"
assert_eq "${BMC_TECHSUPPORT} -m trigger" "$(sed -n '2p' "${CALLS}")" "the trigger still runs"
assert_eq "" "$(cat "${ERRORS}")" "the exit status of generate_dump is not changed"

# ===========================================================================
echo "Case 3b: a helper that timeout stopped with SIGKILL (exit 137) is recorded the same way"
setup false bmc
TIMEOUT_RC=137
HELPER_SILENT=1
OUT="$(run_bmc_steps)"
assert_eq "stage_result=killed" "$(cat "${DUMP_DIR}/summary.txt")" "summary.txt holds stage_result=killed alone"
assert_eq "${BMC_TECHSUPPORT} -m trigger" "$(sed -n '2p' "${CALLS}")" "the trigger still runs"

# ===========================================================================
echo "Case 4: a helper that fails is recorded with its exit status and the trigger still runs"
setup false bmc
HELPER_RC=3
OUT="$(run_bmc_steps)"
assert_eq "stage_result=ok
stage_result=helper-failed:3" "$(cat "${DUMP_DIR}/summary.txt")" "stage_result=helper-failed:<rc> is appended"
assert_eq "${BMC_TECHSUPPORT} -m trigger" "$(sed -n '2p' "${CALLS}")" "the trigger still runs"
assert_eq "" "$(cat "${ERRORS}")" "the exit status of generate_dump is not changed"

# ===========================================================================
echo "Case 5: partial downloads are removed at the end of the run, not after the stage"
setup false bmc
TIMEOUT_RC=${TIMEOUT_EXIT_CODE}
OUT="$(run_bmc_steps)"
assert_exists "${DUMP_DIR}/8.part" "a partial download stays after the stage"
assert_eq "" "$(end_of_run)" "the end of the run prints nothing"
assert_missing "${DUMP_DIR}/8.part" "the partial download is removed at the end of the run"
assert_exists "${DUMP_DIR}/bmc_auto_generated_dump_7.tar.zst" "a saved dump stays"
assert_exists "${DUMP_DIR}/summary.txt" "summary.txt stays"
assert_eq "" "$(cat "${ERRORS}")" "the exit status of generate_dump is not changed"

# ===========================================================================
echo "Case 6: a platform without a BMC skips the stage in both modes"
setup true no-bmc
OUT="$(run_bmc_steps)"
assert_eq "" "$(cat "${CALLS}")" "bmc_techsupport.py is never run in noop mode"
if [[ "${OUT}" == *"-m auto-generated-dumps"* ]]; then
    fail "the stage command is printed without a BMC"
else
    pass "the stage command is not printed without a BMC"
fi
setup false no-bmc
OUT="$(run_bmc_steps)"
assert_eq "" "$(cat "${CALLS}")" "bmc_techsupport.py is never run in real mode"
assert_eq "" "$(cat "${TECHSUPPORT_TIME_INFO}")" "no timing entry of the stage is written"
assert_missing "${DUMP_DIR}" "no stage directory is created without a BMC"
assert_eq "" "$(end_of_run)" "the end of the run has nothing to remove and prints nothing"
assert_eq "" "$(cat "${ERRORS}")" "the end of the run reports no error"

# ---------------------------------------------------------------------------
echo ""
echo "Results: ${PASS} passed, ${FAIL} failed"
[ "${FAIL}" -eq 0 ]
