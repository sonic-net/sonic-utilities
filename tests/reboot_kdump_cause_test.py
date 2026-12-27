# Copyright 2026 Nexthop Systems Inc. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import os
import subprocess
from pathlib import Path

import pytest


SCRIPT = Path(__file__).parents[1] / "scripts" / "reboot"

SYSRQ_DMESG = "[  100.0] Kernel panic - not syncing: sysrq triggered crash\n"
OOM_DMESG = "[  200.0] Kernel panic - not syncing: Out of memory: system-wide panic_on_oom is enabled\n"

# Like the real tool without -f, refuses to write over an existing file.
# A vmcore marked UNREADABLE makes it fail before it touches the output.
FAKE_MAKEDUMPFILE = """#!/bin/bash
grep -q UNREADABLE "$2" && exit 1
set -o noclobber
cat "$2" > "$3"
"""


def kdump_block():
    """The capture-kernel part of scripts/reboot, up to where it leaves to reboot."""
    lines = SCRIPT.read_text().splitlines()
    start = lines.index("VMCORE_FILE=/proc/vmcore")
    end = next(i for i in range(start, len(lines)) if lines[i].strip() == "sync")
    block = "\n".join(lines[start:end] + ["fi"])
    assert "makedumpfile --dump-dmesg /proc/vmcore /tmp/dmesg" in block
    assert "/sbin/reboot" not in block and "exec " not in block and "sysrq-trigger" not in block
    return block


@pytest.fixture
def capture_kernel(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    makedumpfile = bin_dir / "makedumpfile"
    makedumpfile.write_text(FAKE_MAKEDUMPFILE)
    makedumpfile.chmod(0o755)

    vmcore = tmp_path / "vmcore"
    cause_file = tmp_path / "reboot-cause.txt"
    block = kdump_block().replace("/proc/vmcore", str(vmcore)).replace("/tmp/dmesg", str(tmp_path / "dmesg"))
    script = f'REBOOT_CAUSE_FILE="{cause_file}"\nREBOOT_TIME="now"\n{block}\n'
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env['PATH']}"

    def panic(leftover_dmesg, crashed_kernel_dmesg):
        (tmp_path / "dmesg").write_text(leftover_dmesg)
        vmcore.write_text(crashed_kernel_dmesg)
        subprocess.run(["bash", "-c", script], env=env, check=True, capture_output=True, text=True, timeout=10)
        return cause_file.read_text().strip()

    return panic


@pytest.mark.parametrize(
    "leftover, crashed, cause",
    [
        (SYSRQ_DMESG, OOM_DMESG, "Kernel Panic - Out of memory"),
        (OOM_DMESG, SYSRQ_DMESG, "Kernel Panic"),
        (OOM_DMESG, "UNREADABLE\n", "Kernel Panic"),
    ],
    ids=["oom-after-panic", "panic-after-oom", "extraction-fails"],
)
def test_cause_comes_from_current_panic(capture_kernel, leftover, crashed, cause):
    assert capture_kernel(leftover, crashed) == f"{cause} [Time: now]"
