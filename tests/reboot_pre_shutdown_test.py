import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
REBOOT_SCRIPT = SCRIPTS_DIR / "reboot"
SMARTSWITCH_HELPER = SCRIPTS_DIR / "reboot_smartswitch_helper"
SWITCH_HOST_ENV = {
    "REBOOT_TEST_IS_DPU": "False",
    "REBOOT_TEST_IS_SWITCH_HOST": "True",
}


@pytest.mark.parametrize("is_switch_host", [True, False])
def test_switch_host_identity_helper(tmp_path, is_switch_host):
    """Run the script's embedded Python, independently of the PATH stubs."""
    match = re.search(
        r"^function is_switch_host_device\(\)\n\{.*?^\}",
        REBOOT_SCRIPT.read_text(), re.MULTILINE | re.DOTALL)
    assert match is not None
    assert "python3 -I -c" in match.group()
    package = tmp_path / "sonic_py_common"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "device_info.py").write_text(
        "def is_switch_host():\n    return {}\n".format(is_switch_host))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "python3").symlink_to(sys.executable)
    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + os.defpath
    # Isolated mode ignores PYTHONPATH; inject only the test package explicitly.
    helper = match.group().replace(
        "from sonic_py_common import device_info;",
        "import sys; sys.path.insert(0, {!r}); from sonic_py_common import device_info;".format(str(tmp_path)))
    result = subprocess.run(
        ["bash", "-c", helper + "\nis_switch_host_device"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=10)
    assert (result.returncode == 0) is is_switch_host
    assert result.stderr == ""


def _write_executable(path, body):
    path.write_text("#!/bin/bash\n{}\n".format(body))
    path.chmod(0o700)


def _build_reboot_sandbox(tmp_path, stop_after_precheck, run_platform_reboot=False):
    """Build a PATH sandbox around a copied reboot script."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    device_dir = tmp_path / "device"
    platform_dir = device_dir / "test-platform"
    platform_dir.mkdir(parents=True)
    call_log = tmp_path / "calls.log"
    real_jq = shutil.which("jq")
    assert real_jq is not None, "jq is required by the reboot sandbox"

    script = REBOOT_SCRIPT.read_text()
    replacements = {
        'DEVPATH="/usr/share/sonic/device"': 'DEVPATH="{}"'.format(device_dir),
        'declare -r WATCHDOG_UTIL="/usr/local/bin/watchdogutil"': (
            'declare -r WATCHDOG_UTIL="{}"'.format(bin_dir / "watchdogutil")
        ),
        'REBOOT_CAUSE_FILE="/host/reboot-cause/reboot-cause.txt"': (
            'REBOOT_CAUSE_FILE="{}"'.format(tmp_path / "reboot-cause.txt")
        ),
        "VMCORE_FILE=/proc/vmcore": "VMCORE_FILE={}".format(tmp_path / "no-vmcore"),
        'FIRMWARE_AU_STATUS_DIR="/tmp/firmwareupdate"': (
            'FIRMWARE_AU_STATUS_DIR="{}"'.format(tmp_path / "firmwareupdate")
        ),
        'REBOOT_CONFIG_FILE="/etc/sonic/reboot.conf"': (
            'REBOOT_CONFIG_FILE="{}"'.format(tmp_path / "reboot.conf")
        ),
        'if [[ "$EUID" -ne 0 ]]; then': (
            'if [[ "$EUID" -ne 0 && "${REBOOT_TEST_ALLOW_NON_ROOT}" != "yes" ]]; then'
        ),
        'WARM_DIR="/host/warmboot"': 'WARM_DIR="{}"'.format(tmp_path / "warmboot"),
        "/sbin/kexec -u -a": "kexec -u -a",
        "/sbin/fstrim -av": "fstrim -av",
        "if test -f /usr/local/bin/ctrmgr_tools.py": "if false",
        'if [ -x ${DEVPATH}/${PLATFORM}/${PLAT_REBOOT} ]; then': (
            'echo "UNREACHABLE-OS-REBOOT" >> "$REBOOT_TEST_CALL_LOG"\n'
            'exit 99\n'
            'if [ -x ${DEVPATH}/${PLATFORM}/${PLAT_REBOOT} ]; then'
        ),
    }
    if run_platform_reboot:
        # Let the platform reboot tool run, but still never the OS-level reboot.
        del replacements['if [ -x ${DEVPATH}/${PLATFORM}/${PLAT_REBOOT} ]; then']
        replacements['VERBOSE=yes debug "Issuing OS-level reboot ..." >&2'] = (
            'echo "UNREACHABLE-OS-REBOOT" >> "$REBOOT_TEST_CALL_LOG"\n'
            'exit 99'
        )
    for old, new in replacements.items():
        assert script.count(old) == 1
        script = script.replace(old, new)

    if stop_after_precheck:
        old = "setup_reboot_variables\nreboot_pre_check\n"
        new = "setup_reboot_variables\nreboot_pre_check\nexit 0\n"
        assert script.count(old) == 1
        script = script.replace(old, new)

    test_reboot = bin_dir / "reboot-under-test"
    test_reboot.write_text(script)
    test_reboot.chmod(0o700)
    shutil.copy2(SMARTSWITCH_HELPER, bin_dir / SMARTSWITCH_HELPER.name)

    _write_executable(
        bin_dir / "sonic-cfggen",
        """case "$*" in
  *DEVICE_METADATA.localhost.platform*) echo test-platform ;;
  *asic_type*) echo "${REBOOT_TEST_ASIC_TYPE:-broadcom}" ;;
  *DEVICE_METADATA.localhost.subtype*) echo "" ;;
  *asan*) echo no ;;
esac""",
    )
    _write_executable(
        bin_dir / "python3",
        """echo "python3 $*" >> "$REBOOT_TEST_CALL_LOG"
case "$*" in
  *get_num_dpus*) echo "${REBOOT_TEST_NUM_DPUS:-0}" ;;
  *is_dpu*) echo "${REBOOT_TEST_IS_DPU:-False}" ;;
  *is_switch_host*) echo "${REBOOT_TEST_IS_SWITCH_HOST:-False}" ;;
  *is_smartswitch*) echo "${REBOOT_TEST_IS_SMARTSWITCH:-False}" ;;
  *) echo False ;;
esac""",
    )
    _write_executable(
        bin_dir / "jq",
        '''echo "jq $*" >> "$REBOOT_TEST_CALL_LOG"
exec "$REBOOT_TEST_REAL_JQ" "$@"''',
    )
    _write_executable(
        bin_dir / "sonic-installer",
        """case "$1" in
  list)
    echo "sonic-installer list" >> "$REBOOT_TEST_CALL_LOG"
    echo "Next: SONiC-OS-test"
    ;;
  verify-next-image)
    echo "sonic-installer verify-next-image" >> "$REBOOT_TEST_CALL_LOG"
    echo "${REBOOT_TEST_VERIFY_MESSAGE:-}"
    exit "${REBOOT_TEST_VERIFY_RC:-0}"
    ;;
esac""",
    )
    _write_executable(
        platform_dir / "platform_reboot_pre_check",
        'echo "platform-pre-check" >> "$REBOOT_TEST_CALL_LOG"\n'
        'exit "$REBOOT_TEST_PRECHECK_RC"',
    )
    _write_executable(
        platform_dir / "platform_update_reboot_cause",
        'echo "platform-update-reboot-cause" >> "$REBOOT_TEST_CALL_LOG"\n'
        'exit "${REBOOT_TEST_PLATFORM_CAUSE_RC:-0}"',
    )
    _write_executable(
        platform_dir / "pre_reboot_hook",
        'echo "pre-reboot-hook" >> "$REBOOT_TEST_CALL_LOG"\n'
        'exit "${REBOOT_TEST_HOOK_RC:-0}"',
    )
    _write_executable(
        platform_dir / "platform_fw_au_reboot_handle",
        'echo "platform-fw-au-reboot-handle $*" >> "$REBOOT_TEST_CALL_LOG"\n'
        'exit "${REBOOT_TEST_FW_AU_RC:-0}"',
    )
    (platform_dir / "asic.conf").write_text(
        'NUM_ASIC="${REBOOT_TEST_NUM_ASIC:-1}"\n'
    )
    if run_platform_reboot:
        _write_executable(
            platform_dir / "platform_reboot",
            'echo "platform-reboot${*:+ $*}" >> "$REBOOT_TEST_CALL_LOG"',
        )
    _write_executable(
        bin_dir / "logger",
        'echo "logger $*" >> "$REBOOT_TEST_CALL_LOG"' if run_platform_reboot else "exit 0",
    )
    _write_executable(bin_dir / "logname", "echo root")
    for command in ("touch", "rm"):
        _write_executable(bin_dir / command, "exit 0")
    _write_executable(
        bin_dir / "systemctl",
        'echo "systemctl $*" >> "$REBOOT_TEST_CALL_LOG"\n'
        'exit "${REBOOT_TEST_SYSTEMCTL_RC:-0}"',
    )
    _write_executable(
        bin_dir / "docker",
        """echo "docker $*" >> "$REBOOT_TEST_CALL_LOG"
case "$1" in
  exec)
    if [[ -n "${REBOOT_TEST_SYNCD_FAIL_TARGET:-}" &&
          "$3" == "$REBOOT_TEST_SYNCD_FAIL_TARGET" ]]; then
        exit "${REBOOT_TEST_SYNCD_FAIL_RC:-7}"
    fi
    exit "${REBOOT_TEST_SYNCD_RC:-0}"
    ;;
  kill)
    exit "${REBOOT_TEST_PMON_KILL_RC:-0}"
    ;;
  inspect)
    if [[ "${REBOOT_TEST_PMON_INSPECT_RC:-0}" -ne 0 ]]; then
        exit "$REBOOT_TEST_PMON_INSPECT_RC"
    fi
    echo "${REBOOT_TEST_PMON_RUNNING:-false}"
    ;;
esac""",
    )
    _write_executable(
        bin_dir / "config",
        'echo "config $*" >> "$REBOOT_TEST_CALL_LOG"\nexit 0',
    )
    _write_executable(
        bin_dir / "kexec",
        'echo "kexec $*" >> "$REBOOT_TEST_CALL_LOG"\nexit 0',
    )
    _write_executable(
        bin_dir / "sync",
        'echo "sync${*:+ $*}" >> "$REBOOT_TEST_CALL_LOG"\n'
        'if [[ "$1" == "-f" ]]; then\n'
        '    [[ -e "$2" ]] || { echo "sync: error opening $2" >&2; exit 1; }\n'
        '    exit "${REBOOT_TEST_SYNC_FS_RC:-0}"\n'
        'fi\n'
        'exit "${REBOOT_TEST_SYNC_RC:-0}"',
    )
    _write_executable(
        bin_dir / "fstrim",
        'echo "fstrim $*" >> "$REBOOT_TEST_CALL_LOG"\n'
        'exit "${REBOOT_TEST_FSTRIM_RC:-0}"',
    )
    _write_executable(
        bin_dir / "sleep",
        'echo "sleep $*" >> "$REBOOT_TEST_CALL_LOG"\nexit 0',
    )
    _write_executable(
        bin_dir / "watchdogutil",
        'echo "watchdogutil $*" >> "$REBOOT_TEST_CALL_LOG"\n'
        'printf "%s\\n" "${REBOOT_TEST_WATCHDOG_OUTPUT:-Watchdog armed for 180 seconds}"\n'
        'exit "${REBOOT_TEST_WATCHDOG_RC:-0}"',
    )

    env = os.environ.copy()
    env.update(
        {
            "PATH": "{}:{}".format(bin_dir, env["PATH"]),
            "REBOOT_TEST_ALLOW_NON_ROOT": "yes",
            "REBOOT_TEST_CALL_LOG": str(call_log),
            "REBOOT_TEST_REAL_JQ": real_jq,
            "REBOOT_TEST_PLATFORM_JSON_PATH": str(platform_dir / "platform.json"),
            "REBOOT_TEST_PRECHECK_RC": "0",
        }
    )
    return test_reboot, call_log, env


@pytest.fixture
def reboot_sandbox(tmp_path):
    """Stop the copied script immediately after its pre-checks."""
    return _build_reboot_sandbox(tmp_path, stop_after_precheck=True)


@pytest.fixture
def full_reboot_sandbox(tmp_path):
    """Run the copied script through its safe pre-shutdown exit."""
    return _build_reboot_sandbox(tmp_path, stop_after_precheck=False)


@pytest.fixture
def platform_reboot_sandbox(tmp_path):
    """Run the copied script through a stub platform reboot tool."""
    return _build_reboot_sandbox(tmp_path, stop_after_precheck=False, run_platform_reboot=True)


def _run_reboot(sandbox, arguments, **environment):
    test_reboot, call_log, env = sandbox
    env.update({key: str(value) for key, value in environment.items()})
    platform_data = {}
    platform_fields = {
        "REBOOT_TEST_HOOK_TIMEOUT": "pre_shutdown_hook_timeout_secs",
        "REBOOT_TEST_WATCHDOG_MIN": "pre_shutdown_min_watchdog_secs",
    }
    for env_name, field_name in platform_fields.items():
        raw_value = env.get(env_name, "missing")
        if raw_value == "missing":
            continue
        try:
            platform_data[field_name] = json.loads(raw_value)
        except json.JSONDecodeError:
            platform_data[field_name] = raw_value
    Path(env["REBOOT_TEST_PLATFORM_JSON_PATH"]).write_text(
        json.dumps(platform_data)
    )
    result = subprocess.run(
        [str(test_reboot)] + arguments,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    calls = call_log.read_text().splitlines()
    return result, calls


@pytest.mark.parametrize(
    "arguments,is_dpu",
    [([], False), (["-p"], True)],
    ids=["plain-reboot", "dpu-pre-shutdown"],
)
def test_platform_pre_check_failure_propagates_original_rc(
        reboot_sandbox, arguments, is_dpu):
    test_reboot, call_log, env = reboot_sandbox
    env["REBOOT_TEST_IS_DPU"] = str(is_dpu)
    env["REBOOT_TEST_PRECHECK_RC"] = "3"

    result = subprocess.run(
        [str(test_reboot)] + arguments,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    calls = call_log.read_text().splitlines()
    assert result.returncode == 3
    assert "Platform reboot pre-check failed: rc=3" in result.stdout
    assert "platform-pre-check" in calls
    assert "sonic-installer verify-next-image" not in calls


@pytest.mark.parametrize(
    "arguments,is_dpu",
    [([], False), (["-p"], True)],
    ids=["plain-reboot", "dpu-pre-shutdown"],
)
def test_next_image_verification_failure_uses_existing_exit_code(
        reboot_sandbox, arguments, is_dpu):
    test_reboot, call_log, env = reboot_sandbox
    env["REBOOT_TEST_IS_DPU"] = str(is_dpu)
    env["REBOOT_TEST_PRECHECK_RC"] = "0"
    env["REBOOT_TEST_VERIFY_RC"] = "7"
    env["REBOOT_TEST_VERIFY_MESSAGE"] = "next image validation failed"

    result = subprocess.run(
        [str(test_reboot)] + arguments,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    calls = call_log.read_text().splitlines()
    assert result.returncode == 21
    assert (
        "Failed to verify next image: next image validation failed" in result.stdout
    )
    assert calls.index("platform-pre-check") < calls.index(
        "sonic-installer verify-next-image"
    )


@pytest.mark.parametrize(
    "arguments,is_dpu",
    [([], False), (["-p"], True)],
    ids=["plain-reboot", "dpu-pre-shutdown"],
)
def test_platform_pre_check_success_keeps_existing_flow(
        reboot_sandbox, arguments, is_dpu):
    test_reboot, call_log, env = reboot_sandbox
    env["REBOOT_TEST_IS_DPU"] = str(is_dpu)
    env["REBOOT_TEST_PRECHECK_RC"] = "0"

    result = subprocess.run(
        [str(test_reboot)] + arguments,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    calls = call_log.read_text().splitlines()
    assert result.returncode == 0
    assert calls.index("platform-pre-check") < calls.index(
        "sonic-installer verify-next-image"
    )


def test_non_switch_host_keeps_pre_shutdown_rejection(full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        REBOOT_TEST_IS_DPU="False",
        REBOOT_TEST_IS_SWITCH_HOST="False",
    )

    assert result.returncode == 1
    assert "'-p' option specified for a non-DPU" in result.stderr
    assert "systemctl disable pmon" not in calls
    assert not any(call.startswith("docker inspect") for call in calls)


def test_full_sandbox_blocks_any_os_reboot(full_reboot_sandbox):
    result, calls = _run_reboot(full_reboot_sandbox, [])

    assert result.returncode == 99
    assert "UNREACHABLE-OS-REBOOT" in calls
    assert "systemctl disable pmon" not in calls
    assert not any(call.startswith("docker inspect") for call in calls)


def test_switch_host_runs_existing_teardown_without_dpu_helper(
        full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV
    )

    assert result.returncode == 0
    assert not any("get_num_dpus" in call for call in calls)
    assert "pre-reboot-hook" not in calls
    cause_file = full_reboot_sandbox[0].parent.parent / "reboot-cause.txt"
    flush_calls = [call for call in calls if call.startswith("sync -f ")]
    assert flush_calls == ["sync -f {}".format(cause_file)]
    ordered_calls = [
        "docker exec -i syncd /usr/bin/syncd_request_shutdown --cold",
        "systemctl disable pmon",
        "systemctl stop pmon",
        "docker kill pmon",
        "docker inspect -f {{.State.Running}} pmon",
        "kexec -u -a",
        "sync",
        "fstrim -av",
        "platform-update-reboot-cause",
        flush_calls[0],
        "watchdogutil arm -s 180",
    ]
    assert [calls.index(call) for call in ordered_calls] == sorted(
        calls.index(call) for call in ordered_calls
    )


def test_smartswitch_host_keeps_dhcp_gate_but_skips_dpu_legs(
        full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_IS_SMARTSWITCH="True"
    )

    assert result.returncode == 0
    assert "config dhcp_server ipv4 disable bridge-midplane" in calls
    assert not any("get_num_dpus" in call for call in calls)


@pytest.mark.parametrize(
    "syncd_failure_env",
    [
        {"REBOOT_TEST_SYNCD_RC": 7},
        {
            "REBOOT_TEST_NUM_ASIC": 2,
            "REBOOT_TEST_SYNCD_FAIL_TARGET": "syncd0",
        },
    ],
    ids=["single-asic", "multi-asic"],
)
def test_dpu_identity_wins_and_strict_failures_remain_best_effort(
        full_reboot_sandbox, syncd_failure_env):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        REBOOT_TEST_IS_DPU="True",
        REBOOT_TEST_IS_SWITCH_HOST="True",
        REBOOT_TEST_PMON_RUNNING="true",
        REBOOT_TEST_SYNC_RC=8,
        REBOOT_TEST_HOOK_RC=9,
        REBOOT_TEST_WATCHDOG_OUTPUT="Failed to arm watchdog",
        REBOOT_TEST_WATCHDOG_RC=5,
        **syncd_failure_env
    )

    assert result.returncode == 0
    assert any("get_num_dpus" in call for call in calls)
    assert not any(call.startswith("jq ") for call in calls)
    assert "systemctl stop pmon" in calls
    assert "docker kill pmon" in calls
    assert not any(call.startswith("docker inspect") for call in calls)
    assert "fstrim -av" in calls
    assert "pre-reboot-hook" in calls
    assert "watchdogutil arm" in calls
    assert "platform-fw-au-reboot-handle reboot-under-test" in calls
    assert not any(call.startswith("sync -f") for call in calls)


def test_switch_host_plain_reboot_remains_non_strict(
        full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        [],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_SYNCD_RC=7,
        REBOOT_TEST_PMON_RUNNING="true",
        REBOOT_TEST_SYNC_RC=8,
        REBOOT_TEST_HOOK_RC=9,
        REBOOT_TEST_WATCHDOG_OUTPUT="Failed to arm watchdog",
        REBOOT_TEST_WATCHDOG_RC=5
    )

    assert result.returncode == 99
    assert "UNREACHABLE-OS-REBOOT" in calls
    assert not any(call.startswith("jq ") for call in calls)
    assert "systemctl disable pmon" not in calls
    assert "systemctl stop pmon" in calls
    assert "docker kill pmon" in calls
    assert not any(call.startswith("docker inspect") for call in calls)
    assert "fstrim -av" in calls
    assert "pre-reboot-hook" in calls
    assert "watchdogutil arm" in calls
    assert "platform-fw-au-reboot-handle reboot-under-test" in calls
    assert not any(call.startswith("sync -f") for call in calls)


def test_dpu_and_pre_shutdown_options_remain_mutually_exclusive(
        full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p", "-d", "DPU0"],
        **SWITCH_HOST_ENV
    )

    assert result.returncode == 1
    assert "'-p' option specified for a non-DPU" in result.stderr
    assert not any("get_num_dpus" in call for call in calls)
    assert "systemctl disable pmon" not in calls


@pytest.mark.parametrize(
    "failure_env,expected_syncd_calls",
    [
        (
            {"REBOOT_TEST_SYNCD_RC": 7},
            ["docker exec -i syncd /usr/bin/syncd_request_shutdown --cold"],
        ),
        (
            {
                "REBOOT_TEST_NUM_ASIC": 2,
                "REBOOT_TEST_SYNCD_FAIL_TARGET": "syncd0",
            },
            [
                "docker exec -i syncd0 /usr/bin/syncd_request_shutdown --cold",
            ],
        ),
        (
            {
                "REBOOT_TEST_NUM_ASIC": 2,
                "REBOOT_TEST_SYNCD_FAIL_TARGET": "syncd1",
            },
            [
                "docker exec -i syncd0 /usr/bin/syncd_request_shutdown --cold",
                "docker exec -i syncd1 /usr/bin/syncd_request_shutdown --cold",
            ],
        ),
    ],
    ids=["single-asic", "multi-asic-first", "multi-asic-last"],
)
def test_strict_syncd_shutdown_failure_is_fatal(
        full_reboot_sandbox, failure_env, expected_syncd_calls):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        **failure_env
    )

    assert result.returncode != 0
    assert "PRE-SHUTDOWN FAILED: syncd shutdown request" in result.stdout
    assert [call for call in calls if call.startswith("docker exec -i syncd")] == (
        expected_syncd_calls
    )
    assert "systemctl disable pmon" not in calls


def test_strict_mellanox_path_keeps_existing_syncd_skip(full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_ASIC_TYPE="mellanox",
        REBOOT_TEST_SYNCD_RC=7
    )

    assert result.returncode == 0
    assert not any(call.startswith("docker exec -i syncd") for call in calls)
    assert any(call.startswith("docker inspect") for call in calls)


@pytest.mark.parametrize(
    "failure_env,expected_message",
    [
        (
            {"REBOOT_TEST_PMON_RUNNING": "true"},
            "PRE-SHUTDOWN FAILED: pmon still running",
        ),
        (
            {"REBOOT_TEST_PMON_INSPECT_RC": 5},
            "PRE-SHUTDOWN FAILED: unable to verify pmon stopped",
        ),
    ],
    ids=["still-running", "inspect-error"],
)
def test_strict_pmon_postcondition_failure_is_fatal(
        full_reboot_sandbox, failure_env, expected_message):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        **failure_env
    )

    assert result.returncode != 0
    assert expected_message in result.stdout
    assert any(call.startswith("docker inspect") for call in calls)
    assert "kexec -u -a" not in calls


def test_strict_flush_failure_is_fatal(full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_SYNC_FS_RC=6
    )

    cause_file = full_reboot_sandbox[0].parent.parent / "reboot-cause.txt"
    assert result.returncode == 1
    assert "PRE-SHUTDOWN FAILED: sync" in result.stdout
    assert "platform-update-reboot-cause" in calls
    assert "sync -f {}".format(cause_file) in calls
    assert not any(call.startswith("watchdogutil") for call in calls)


def test_plain_sync_failure_stays_best_effort(full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_SYNC_RC=6
    )

    assert result.returncode == 0
    assert "watchdogutil arm -s 180" in calls


def test_switch_host_pre_shutdown_skips_firmware_auto_update_handler(
        full_reboot_sandbox, tmp_path):
    fw_dir = tmp_path / "firmwareupdate"
    fw_dir.mkdir()
    (fw_dir / "cold_fw_au_task").write_text("BIOS\n")
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-v", "-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_FW_AU_RC=5
    )

    assert result.returncode == 0
    assert "Skipping the firmware auto-update handler for switch-host pre-shutdown" in (
        result.stdout
    )
    assert not any(call.startswith("platform-fw-au-reboot-handle") for call in calls)
    assert "platform-update-reboot-cause" in calls
    assert "watchdogutil arm -s 180" in calls


def test_plain_reboot_still_runs_firmware_auto_update_handler(full_reboot_sandbox):
    result, calls = _run_reboot(full_reboot_sandbox, [])

    assert result.returncode == 99
    assert "UNREACHABLE-OS-REBOOT" in calls
    assert "platform-fw-au-reboot-handle reboot-under-test" in calls
    assert calls.index("platform-fw-au-reboot-handle reboot-under-test") < calls.index(
        "platform-update-reboot-cause"
    )


def test_plain_reboot_syncs_right_before_platform_reboot_tool(platform_reboot_sandbox):
    result, calls = _run_reboot(platform_reboot_sandbox, [])

    assert result.returncode == 99
    assert "UNREACHABLE-OS-REBOOT" in calls
    platform_reboot = calls.index("platform-reboot")
    assert calls[platform_reboot - 2:platform_reboot] == [
        "logger Rebooting with platform test-platform specific tool ...",
        "sync",
    ]


def test_switch_host_pre_shutdown_skips_platform_hook(full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-v", "-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_HOOK_RC=9
    )

    assert result.returncode == 0
    assert "Skipping the pre-reboot script for switch-host pre-shutdown" in (
        result.stdout
    )
    assert "pre-reboot-hook" not in calls
    assert "watchdogutil arm -s 180" in calls


@pytest.mark.parametrize(
    "old_value", ["0", "1", "300", "-1", '"invalid"', "false", "null"],
)
def test_retired_platform_timing_keys_do_not_change_fixed_limits(
        full_reboot_sandbox, old_value):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_HOOK_TIMEOUT=old_value,
        REBOOT_TEST_WATCHDOG_MIN=old_value
    )

    assert result.returncode == 0
    assert "pre-reboot-hook" not in calls
    assert "watchdogutil arm -s 180" in calls
    assert not any(call.startswith("jq ") for call in calls)


@pytest.mark.parametrize(
    "watchdog_output",
    [
        "Failed to arm watchdog",
        "Watchdog armed for 010 seconds",
        "Watchdog armed for 180 seconds trailing",
        "Armed watchdog for 180 seconds",
    ],
    ids=[
        "failure-sentence",
        "leading-zero",
        "trailing-garbage",
        "different-sentence",
    ],
)
def test_strict_watchdog_rejects_unproved_output(
        full_reboot_sandbox, watchdog_output):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_WATCHDOG_OUTPUT=watchdog_output
    )

    assert result.returncode != 0
    assert "PRE-SHUTDOWN FAILED: watchdog arm/readback" in result.stdout
    assert "watchdogutil arm -s 180" in calls


@pytest.mark.parametrize("seconds", [0, 100, 179])
def test_strict_watchdog_rejects_readback_below_minimum(full_reboot_sandbox, seconds):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_WATCHDOG_OUTPUT="Watchdog armed for {} seconds".format(seconds)
    )

    assert result.returncode != 0
    assert (
        "PRE-SHUTDOWN FAILED: watchdog readback {}s below required 180s".format(seconds)
        in result.stdout
    )
    assert "watchdogutil arm -s 180" in calls


@pytest.mark.parametrize(
    "watchdog_seconds", [180, 181, 9223372036854776000],
    ids=["minimum", "above-minimum", "above-int64"],
)
def test_strict_watchdog_accepts_proved_readback(
        full_reboot_sandbox, watchdog_seconds):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-v", "-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_WATCHDOG_OUTPUT=(
            "Watchdog armed for {} seconds".format(watchdog_seconds)
        )
    )

    assert result.returncode == 0
    assert "watchdog armed: {}s (required minimum 180s)".format(
        watchdog_seconds
    ) in result.stdout
    assert "watchdogutil arm -s 180" in calls


def test_strict_watchdog_requires_executable_utility(full_reboot_sandbox):
    watchdog_path = full_reboot_sandbox[0].parent / "watchdogutil"
    watchdog_path.unlink()

    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV
    )

    assert result.returncode != 0
    assert "PRE-SHUTDOWN FAILED: watchdog utility unavailable" in result.stdout
    assert not any(call.startswith("watchdogutil arm") for call in calls)


def test_strict_path_retains_named_best_effort_steps(full_reboot_sandbox):
    result, calls = _run_reboot(
        full_reboot_sandbox,
        ["-p"],
        **SWITCH_HOST_ENV,
        REBOOT_TEST_FSTRIM_RC=9,
        REBOOT_TEST_PLATFORM_CAUSE_RC=8
    )

    assert result.returncode == 0
    assert "kexec -u -a" in calls
    assert "fstrim -av" in calls
    assert "platform-update-reboot-cause" in calls
