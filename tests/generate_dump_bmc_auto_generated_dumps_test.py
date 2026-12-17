"""
Pytest wrapper for generate_dump_bmc_auto_generated_dumps_test.sh, the bash unit test of the BMC
auto-generated dump stage of scripts/generate_dump (like save_sai_failure_dump_test.py).
"""

import os
import subprocess


def test_generate_dump_bmc_auto_generated_dumps():
    test_dir = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(test_dir, "generate_dump_bmc_auto_generated_dumps_test.sh")

    result = subprocess.run(
        ["bash", script],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    print(result.stdout)
    assert result.returncode == 0, f"generate_dump_bmc_auto_generated_dumps_test.sh failed:\n{result.stdout}"
