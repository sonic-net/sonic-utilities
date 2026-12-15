"""Check host and ASIC dump commands with the real shell helpers."""
import os
from pathlib import Path
import re
import shlex
import subprocess

import pytest


@pytest.mark.parametrize('database,host_namespace,num_asics,transport', [
    ('CONFIG_DB', False, 1, 'unix_socket'),
    ('STATE_DB', True, 2, 'unix_socket'),
    ('APPL_DB', False, 2, 'unix_socket'),
    ('CHASSIS_APP_DB', True, 2, 'tcp'),
    ('CHASSIS_STATE_DB', False, 2, 'tcp'),
])
def test_dump_keeps_local_sockets_and_chassis_tcp(tmp_path, database, host_namespace, num_asics, transport):
    path = Path(__file__).resolve().parents[1] / 'scripts/generate_dump'
    source = path.read_text()
    helpers = [re.search(rf'(?ms)^{name}\(\) \{{.*?^\}}', source).group()
               for name in ('save_cmd_all_ns', 'save_redis')]
    capture = tmp_path / 'arguments'
    program = '\n'.join(helpers) + '''
handle_error() { return "$1"; }
save_cmd() { printf '%s\\0' "$@" >> "$CAPTURE"; }
save_redis "$DATABASE" dump "$HOST_NAMESPACE" redact_config
'''
    env = dict(os.environ, CAPTURE=str(capture), DATABASE=database, NUM_ASICS=str(num_asics),
               HOST_NAMESPACE='true' if host_namespace else 'false')
    subprocess.run(['bash', '-eu', '-c', program], env=env, check=True,
                   capture_output=True, text=True)

    base = ['sonic-db-dump', '-t', transport]
    args = ['-n', database, '-y']
    expected = [(base + args, 'dump.json')]
    if not host_namespace and num_asics > 1:
        for asic in range(num_asics):
            namespace = f'asic{asic}'
            command = (base + ['--netns', namespace] if transport == 'unix_socket'
                       else ['sonic-netns-exec', namespace] + base)
            expected.append((command + args, f'dump.json.{asic}'))

    values = capture.read_text().split('\0')[:-1]
    assert len(values) == 4 * len(expected)
    for index, (command, filename) in enumerate(expected):
        offset = 4 * index
        assert shlex.split(values[offset]) == command
        assert values[offset + 1:offset + 4] == [filename, 'false', 'redact_config']
