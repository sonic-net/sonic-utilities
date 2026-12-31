"""Run the real scripts/generate_dump option loop, traps and finalize step with a stubbed collector."""
from pathlib import Path
import re
import subprocess
from unittest.mock import patch

from click.testing import CliRunner
import pytest

import show.main

# Host tools that generate_dump calls outside of the collectors.
STUBS = '''
whoami() { echo root; }
show() { :; }
sonic-db-cli() { :; }
python3() { echo test-platform; }
setsid() { :; }
'''

# Takes the place of everything that main() runs before finalize.
COLLECTOR = '''main() {
    trap 'handle_error $? $LINENO' ERR
    echo "OPTIONS: SAVE_STDERR=$SAVE_STDERR DEBUG_DUMP=$DEBUG_DUMP ENABLE_FLOW_DUMP=$ENABLE_FLOW_DUMP" \
"TIMEOUT_MIN=$TIMEOUT_MIN SINCE_DATE=$SINCE_DATE"
    $MKDIR -p "$LOGDIR"
    $TAR -chf "$TARFILE" -C "$DUMPDIR" "$BASE"
    save_cmd "ls collector-error" "collector" true
    %s
'''

OK = 'true'
ERROR = 'false'
TERMINATED = 'kill -TERM $$'


def run_generate_dump(tmp_path, args, collector=OK):
    source = (Path(__file__).resolve().parents[1] / 'scripts/generate_dump').read_text()
    source, count = re.subn(r'(?ms)^main\(\) \{.*?(?=^    finalize$)', lambda _: COLLECTOR % collector, source)
    assert count == 1
    source = re.sub(r'/var/(?=dump\b)|/tmp/', lambda _: f'{tmp_path}/', source)
    script = tmp_path / 'generate_dump'
    script.write_text(STUBS + source)
    return subprocess.run(['bash', str(script)] + args, capture_output=True, text=True, timeout=60)


def options(result):
    line = re.search(r'^OPTIONS: (.*)$', result.stdout, re.M)
    assert line, result.stdout + result.stderr
    return dict(item.split('=', 1) for item in line.group(1).split(' '))


def techsupport_args(cli_arguments):
    """Return the generate_dump arguments that "show techsupport" builds."""
    with patch('show.main.run_command') as run_command:
        result = CliRunner().invoke(show.main.cli.commands['techsupport'], cli_arguments)
    assert result.exit_code == 0, result.output
    cmd = run_command.call_args[0][0]
    return cmd[cmd.index('generate_dump') + 1:]


@pytest.mark.parametrize('cli_arguments,expected', [
    ([], {'SAVE_STDERR': 'true', 'DEBUG_DUMP': 'false'}),
    (['-r'], {'SAVE_STDERR': 'false', 'DEBUG_DUMP': 'false'}),
    (['-r', '--debug-dump', '--flow-dump', '--cmd-timeout', '7', '--since', '@5'],
     {'SAVE_STDERR': 'false', 'DEBUG_DUMP': 'true', 'ENABLE_FLOW_DUMP': 'true',
      'TIMEOUT_MIN': '7', 'SINCE_DATE': '@5'}),
])
def test_show_techsupport_options_reach_generate_dump(tmp_path, cli_arguments, expected):
    result = run_generate_dump(tmp_path, techsupport_args(cli_arguments))
    assert result.returncode == 0, result.stderr
    assert expected.items() <= options(result).items()


@pytest.mark.parametrize('args', [['-r', '-d', '-t', '7'], ['-rdt', '7'], ['-t', '7', '-d', '-r']])
def test_redirect_stderr_does_not_consume_next_option(tmp_path, args):
    parsed = options(run_generate_dump(tmp_path, args))
    assert (parsed['SAVE_STDERR'], parsed['DEBUG_DUMP'], parsed['TIMEOUT_MIN']) == ('false', 'true', '7')


@pytest.mark.parametrize('args,collector,returncode', [
    ([], OK, 0),
    ([], ERROR, 0),
    (['-r'], OK, 0),
    (['-r'], ERROR, 1),
    ([], TERMINATED, 8),
    (['-r'], TERMINATED, 8),
])
def test_exit_code(tmp_path, args, collector, returncode):
    result = run_generate_dump(tmp_path, args, collector)
    assert result.returncode == returncode, result.stdout + result.stderr
    assert ('ERR: RC:-1 observed on line' in result.stderr) == (collector == ERROR)
    # The archive is complete in every case, and its name is the last line unless the run was terminated.
    archive, = (tmp_path / 'dump').glob('sonic_dump_*.tar.gz')
    assert (result.stdout.splitlines()[-1] == str(archive)) == (collector != TERMINATED)


@pytest.mark.parametrize('args,on_stderr', [([], False), (['-r'], True)])
def test_collector_stderr(tmp_path, args, on_stderr):
    result = run_generate_dump(tmp_path, args)
    assert ("cannot access 'collector-error'" in result.stderr) == on_stderr


@pytest.mark.parametrize('args,message', [
    (['-q'], 'Invalid option: -q'),
    (['-r', '-q'], 'Invalid option: -q'),
    (['-s'], 'Option -s requires an argument'),
    (['-r', '-t'], 'Option -t requires an argument'),
])
def test_invalid_options_are_rejected(tmp_path, args, message):
    result = run_generate_dump(tmp_path, args)
    assert result.returncode == 1
    assert message in result.stderr
    assert 'OPTIONS:' not in result.stdout
