import os
from pathlib import Path
import shutil
import subprocess

import pytest


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
REBOOT_SCRIPT = SCRIPTS_DIR / "reboot"
FAST_REBOOT_SCRIPT = SCRIPTS_DIR / "fast-reboot"
SOFT_REBOOT_SCRIPT = SCRIPTS_DIR / "soft-reboot"
SMARTSWITCH_HELPER = SCRIPTS_DIR / "reboot_smartswitch_helper"


def _write_exe(path, body):
    path.write_text("#!/bin/bash\n" + body + "\n")
    path.chmod(0o755)


def _build_reboot_sandbox(tmp_path, *, set_epoch_mode="ok", use_platform_reboot=False):
    """Build an isolated sandbox around scripts/reboot (never invokes real reboot)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    device_dir = tmp_path / "device"
    platform_dir = device_dir / "test-platform"
    platform_dir.mkdir(parents=True, exist_ok=True)
    host_dir = tmp_path / "sandbox-host"
    host_dir.mkdir(parents=True, exist_ok=True)
    warmboot_dir = host_dir / "warmboot"
    warmboot_dir.mkdir(parents=True, exist_ok=True)
    call_log = tmp_path / "calls.log"
    real_jq = shutil.which("jq")
    assert real_jq is not None, "jq is required by the reboot sandbox"

    set_epoch_path = bin_dir / "set-epoch.sh"
    cap_header = "# sonic-set-epoch-capabilities: monotonic-flush\n"
    if set_epoch_mode == "ok":
        _write_exe(set_epoch_path, f'{cap_header}echo "set-epoch.sh" >> "{call_log}"\nexit 0')
    elif set_epoch_mode == "fail":
        _write_exe(set_epoch_path, f'{cap_header}echo "set-epoch.sh" >> "{call_log}"\necho "epoch err" >&2\nexit 1')
    elif set_epoch_mode == "stall":
        _write_exe(set_epoch_path, f'{cap_header}echo "set-epoch.sh" >> "{call_log}"\n/bin/sleep 30\nexit 0')
    elif set_epoch_mode == "legacy":
        _write_exe(set_epoch_path, f'echo "legacy-set-epoch.sh" >> "{call_log}"\nexit 0')
    elif set_epoch_mode == "absent":
        pass
    else:
        raise ValueError(set_epoch_mode)

    script = REBOOT_SCRIPT.read_text()
    replacements = {
        'DEVPATH="/usr/share/sonic/device"': f'DEVPATH="{device_dir}"',
        'declare -r WATCHDOG_UTIL="/usr/local/bin/watchdogutil"': (
            f'declare -r WATCHDOG_UTIL="{bin_dir / "watchdogutil"}"'
        ),
        'declare -r SET_EPOCH_SCRIPT="/usr/local/sbin/set-epoch.sh"': (
            f'declare -r SET_EPOCH_SCRIPT="{set_epoch_path}"'
        ),
        'REBOOT_CAUSE_FILE="/host/reboot-cause/reboot-cause.txt"': (
            f'REBOOT_CAUSE_FILE="{host_dir / "reboot-cause.txt"}"'
        ),
        'WARM_DIR="/host/warmboot"': f'WARM_DIR="{warmboot_dir}"',
        '/sbin/kexec -u -a': "kexec -u -a",
        'IMAGE_PATH="/host/image-${NEXT_SONIC_IMAGE#SONiC-OS-}"': (
            f'IMAGE_PATH="{host_dir}/image-${{NEXT_SONIC_IMAGE#SONiC-OS-}}"'
        ),
        'filename="/host/test-`date +%Y%m%d-%H%M%S`"': (
            f'filename="{host_dir}/test-`date +%Y%m%d-%H%M%S`"'
        ),
        "VMCORE_FILE=/proc/vmcore": f"VMCORE_FILE={tmp_path / 'no-vmcore'}",
        'FIRMWARE_AU_STATUS_DIR="/tmp/firmwareupdate"': (
            f'FIRMWARE_AU_STATUS_DIR="{tmp_path / "firmwareupdate"}"'
        ),
        'REBOOT_CONFIG_FILE="/etc/sonic/reboot.conf"': (
            f'REBOOT_CONFIG_FILE="{tmp_path / "reboot.conf"}"'
        ),
        'SHUTDOWN_IN_PROGRESS_DIR="/run/sonic"': (
            f'SHUTDOWN_IN_PROGRESS_DIR="{tmp_path / "run-sonic"}"'
        ),
        "source reboot_smartswitch_helper": f'source "{SMARTSWITCH_HELPER}"',
        'if [[ "$EUID" -ne 0 ]]; then': "if false; then",
        "/sbin/fstrim -av": "fstrim -av",
        "exec /sbin/reboot ${REBOOT_FLAGS}": 'exec sbin_reboot ${REBOOT_FLAGS}',
        "/sbin/reboot ${REBOOT_FLAGS}": "sbin_reboot ${REBOOT_FLAGS}",
        "/sbin/reboot\n": "sbin_reboot\n",
    }
    for old, new in replacements.items():
        assert old in script, f"expected pattern missing from scripts/reboot: {old}"
        script = script.replace(old, new)

    # Guard against accidental leakage of live /host/ or /sbin/kexec paths in sandboxed code.
    active_lines = [ln for ln in script.splitlines() if not ln.lstrip().startswith("#")]
    active_text = "\n".join(active_lines)
    assert "/sbin/kexec" not in active_text
    assert '"/host/' not in active_text
    assert " /host/" not in active_text
    assert "=/host/" not in active_text

    copied = tmp_path / "reboot"
    copied.write_text(script)
    copied.chmod(0o755)

    (bin_dir / "jq").symlink_to(real_jq)
    _write_exe(bin_dir / "logname", "echo testuser")
    _write_exe(bin_dir / "logger", f'echo "logger $*" >> "{call_log}"')
    _write_exe(bin_dir / "sleep", "exit 0")
    _write_exe(bin_dir / "sync", f'echo "sync $*" >> "{call_log}"')
    _write_exe(bin_dir / "fstrim", f'echo "fstrim $*" >> "{call_log}"')
    _write_exe(bin_dir / "kexec", f'echo "kexec $*" >> "{call_log}"\nexit 0')
    _write_exe(
        bin_dir / "timeout",
        f"""
echo "timeout $*" >> "{call_log}"
exec "{shutil.which("python3")}" -c '
import os, signal, subprocess, sys
args = sys.argv[1:]
sig = signal.SIGTERM
i = 0
while i < len(args) and args[i].startswith("-"):
    if args[i] in ("-s", "--signal"):
        sig_name = args[i + 1].upper()
        if not sig_name.startswith("SIG"):
            sig_name = "SIG" + sig_name
        sig = getattr(signal, sig_name)
        i += 2
    else:
        i += 1
secs = min(float(args[i]), 1.0) if os.environ.get("REBOOT_TEST_SHORT_TIMEOUT") else float(args[i])
cmd = args[i + 1:]
p = subprocess.Popen(cmd, start_new_session=True)
try:
    sys.exit(p.wait(timeout=secs))
except subprocess.TimeoutExpired:
    try:
        os.killpg(p.pid, sig)
    except ProcessLookupError:
        pass
    p.wait()
    sys.exit(124)
' "$@"
""",
    )
    _write_exe(bin_dir / "sbin_reboot", f'echo "sbin_reboot $*" >> "{call_log}"\nexit 0')
    _write_exe(bin_dir / "sonic-installer", "echo 'Current: SONiC-OS-test'\necho 'Next: SONiC-OS-test'")
    _write_exe(bin_dir / "sonic-db-cli", "exit 0")
    _write_exe(bin_dir / "systemctl", "exit 0")
    _write_exe(bin_dir / "docker", "exit 0")
    _write_exe(bin_dir / "config", "exit 0")
    _write_exe(
        bin_dir / "sonic-cfggen",
        """
case "$*" in
    *DEVICE_METADATA.localhost.platform*) echo "test-platform" ;;
    *asic_type*) echo "vs" ;;
    *DEVICE_METADATA.localhost.subtype*) echo "" ;;
    *asan*) echo "no" ;;
    *) echo "" ;;
esac
""",
    )
    _write_exe(
        bin_dir / "python3",
        """
if [[ "$*" == *"is_switch_host"* ]]; then
    echo "False"
elif [[ "$*" == *"is_smartswitch"* ]]; then
    echo "False"
else
    echo "False"
fi
""",
    )

    if use_platform_reboot:
        _write_exe(
            platform_dir / "platform_reboot",
            f'echo "platform_reboot $*" >> "{call_log}"\nexit 0',
        )

    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + "/usr/bin:/bin"
    return copied, env, call_log


def test_reboot_invokes_set_epoch_before_sync_and_platform_reboot(tmp_path):
    script, env, call_log = _build_reboot_sandbox(tmp_path, set_epoch_mode="ok", use_platform_reboot=True)
    res = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=15)

    assert res.returncode == 0
    lines = call_log.read_text().splitlines()
    assert "set-epoch.sh" in lines
    assert "sync " in lines
    assert "platform_reboot " in lines
    assert lines.index("set-epoch.sh") < lines.index("sync ") < lines.index("platform_reboot ")


def test_reboot_continues_when_set_epoch_fails(tmp_path):
    script, env, call_log = _build_reboot_sandbox(tmp_path, set_epoch_mode="fail", use_platform_reboot=False)
    res = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=15)

    assert res.returncode == 0
    lines = call_log.read_text().splitlines()
    assert "set-epoch.sh" in lines
    assert any("Failed to persist clock epoch" in line for line in lines)
    assert "sbin_reboot " in lines


def test_reboot_gracefully_skips_absent_set_epoch(tmp_path):
    script, env, call_log = _build_reboot_sandbox(tmp_path, set_epoch_mode="absent", use_platform_reboot=False)
    res = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=15)

    assert res.returncode == 0
    lines = call_log.read_text().splitlines()
    assert "set-epoch.sh" not in lines
    assert "sbin_reboot " in lines


def test_reboot_continues_when_set_epoch_stalls(tmp_path):
    script, env, call_log = _build_reboot_sandbox(tmp_path, set_epoch_mode="stall", use_platform_reboot=False)
    env["REBOOT_TEST_SHORT_TIMEOUT"] = "1"
    res = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=15)

    assert res.returncode == 0
    lines = call_log.read_text().splitlines()
    assert any(line.startswith("timeout -s KILL 15 ") for line in lines)
    assert "set-epoch.sh" in lines
    assert any("Failed to persist clock epoch: rc=124" in line for line in lines)
    assert "sbin_reboot " in lines


def test_reboot_skips_legacy_unhardened_set_epoch(tmp_path):
    script, env, call_log = _build_reboot_sandbox(tmp_path, set_epoch_mode="legacy", use_platform_reboot=False)
    res = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=15)

    assert res.returncode == 0
    lines = call_log.read_text().splitlines()
    assert "legacy-set-epoch.sh" not in lines
    assert "sbin_reboot " in lines


@pytest.mark.parametrize("script_path", [FAST_REBOOT_SCRIPT, SOFT_REBOOT_SCRIPT])
def test_kexec_reboot_scripts_wire_best_effort_set_epoch_before_sync(script_path):
    text = script_path.read_text()
    assert 'SET_EPOCH_SCRIPT="/usr/local/sbin/set-epoch.sh"' in text
    assert (
        'if [[ -x "${SET_EPOCH_SCRIPT}" ]] && '
        "grep -q '^# sonic-set-epoch-capabilities:.*monotonic-flush' "
        '"${SET_EPOCH_SCRIPT}" 2>/dev/null; then'
    ) in text
    assert (
        'timeout -s KILL 15 "${SET_EPOCH_SCRIPT}" || '
        '{ debug "WARNING: Failed to persist clock epoch: rc=$?" || true; }'
    ) in text
    assert text.index("${SET_EPOCH_SCRIPT}") < text.index("echo \"User issued '${REBOOT_SCRIPT_NAME}' command")
