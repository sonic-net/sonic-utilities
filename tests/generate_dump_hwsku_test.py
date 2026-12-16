import os
import re
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize('collector', ['collect_mellanox', 'collect_nvidia_sdk_dumps'])
def test_vendor_dump_resolves_hwsku_without_config_db_tcp(collector):
    path = Path(__file__).resolve().parents[1] / 'scripts/generate_dump'
    source = path.read_text()
    lookup = re.search(r'(?ms)^read_local_hwsku\(\) \{.*?^\}', source).group()
    setup = re.search(rf'(?ms)^{collector}\(\) \{{.*?^    local sku_folder="[^"\n]+"', source).group()
    program = '''
handle_error() { return "$1"; }
cat() { printf '%s\n' 'SAI_DUMP_STORE_PATH=/tmp'; }
python3() {
    test "$1" = -I && test "$2" = -c || return 1
    command python3 -I -c '
import sys
from types import ModuleType, SimpleNamespace

def get_localhost_info(field, *, use_tcp):
    assert field == "hwsku" and use_tcp is False
    return "test-sku"

sonic = ModuleType("sonic_py_common")
sonic.device_info = SimpleNamespace(get_localhost_info=get_localhost_info,
                                    get_platform=lambda: "test-platform",
                                    is_smartswitch=lambda: False)
sys.modules["sonic_py_common"] = sonic
exec(sys.argv[1])
' "$3"
}
''' + lookup + '\n' + setup + '\n    printf "%s\\n" "$sku_folder"\n}\n' + collector

    result = subprocess.run(['bash', '-eu', '-c', program], check=True,
                            env=dict(os.environ, TIMEOUT_MIN='1'), capture_output=True, text=True)

    assert result.stdout.strip() == '/usr/share/sonic/device/test-platform/test-sku'
