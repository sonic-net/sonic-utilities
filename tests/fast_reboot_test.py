import os
import pytest
import shutil
import subprocess
import tempfile
from pathlib import Path


FAST_REBOOT = Path(__file__).parents[1] / "scripts" / "fast-reboot"


@pytest.mark.parametrize("failure, message", [
    ("", ""),
    ("centralize", "Could not centralize Redis databases"),
    ("instance", "did not return a valid Redis instance name"),
    ("copy", "Could not install the Redis dump"),
    ("empty", "Could not install the Redis dump"),
    ("cleanup", "Could not remove the Redis dump from the database container"),
])
def test_backup_database_publishes_only_a_complete_dump(tmp_path, failure, message):
    warm_dir = tmp_path / "warmboot1"
    warm_dir.mkdir()
    dump = warm_dir / "dump.rdb"
    dump.write_text("old snapshot")
    script = '''
set +e
source <(sed -n '/^function remove_database_backup()/,/^}/p; /^function backup_database()/,/^}/p' "$1")
debug() { :; }
error() { printf '%s\\n' "$*" >&2; }
sonic-db-cli() { :; }
centralize_database() {
    case "$FAILURE" in
        centralize) return 1 ;;
        instance) printf '../invalid\\n' ;;
        *) printf 'redis\\n' ;;
    esac
}
docker() {
    [[ "$1" == cp && "$2" == database1:/var/lib/redis/dump.rdb ]] || return 2
    if [[ "$FAILURE" == empty ]]; then
        : > "$3"
    else
        printf 'new snapshot' > "$3"
    fi
    [[ "$FAILURE" != copy ]]
}
timeout() { [[ "$FAILURE" != cleanup ]]; }
backup_database
'''
    env = dict(os.environ, FAILURE=failure, REBOOT_TYPE="fast-reboot", DEV="1",
               NETNS="asic1", WARM_DIR=str(tmp_path / "warmboot"), REDIS_FILE="dump.rdb")
    result = subprocess.run(["bash", "-c", script, "bash", str(FAST_REBOOT)],
                            env=env, capture_output=True, text=True)

    if failure in ("", "cleanup"):
        assert result.returncode == 0
        assert dump.read_text() == "new snapshot"
    else:
        assert result.returncode == 1
        assert not dump.exists()
    assert message in result.stderr
    assert not list(warm_dir.glob(".redis-backup.*"))


@pytest.mark.parametrize("failing_namespace", ["global", "asic1"])
def test_execute_in_namespaces_collects_backup_failures(tmp_path, failing_namespace):
    command_log = tmp_path / "namespaces"
    script = '''
set +e
source <(sed -n '/^function execute_in_namespaces()/,/^}/p' "$1")
NUM_ASIC=2
ASIC_LIST=(0 1)
FORCE=yes
error() { printf '%s\\n' "$*" >&2; }
backup() {
    printf '%s\\n' "${NETNS:-global}" >> "$COMMAND_LOG"
    [[ "${NETNS:-global}" != "$FAILING_NAMESPACE" ]]
}
execute_in_namespaces all-status backup
status=$?
printf '%s\\n' "${ASIC_LIST[*]}"
exit "$status"
'''
    env = dict(os.environ, COMMAND_LOG=str(command_log), FAILING_NAMESPACE=failing_namespace)
    result = subprocess.run(["bash", "-c", script, "bash", str(FAST_REBOOT)],
                            env=env, capture_output=True, text=True)

    assert result.returncode == 1
    assert result.stdout.strip() == "0 1"
    assert failing_namespace in result.stderr
    assert sorted(command_log.read_text().splitlines()) == ["asic0", "asic1", "global"]


def run_cpa_tunnel_check(tmp_path, tunnel_type="", tunnel_term_type=""):
    command_log = tmp_path / "commands.log"
    script = f'''
EXIT_LEFTOVER_CPA_TUNNEL=30
source <(sed -n '/^function abort_reboot_if_cpa_tunnel_is_leftover()/,/^}}/p' "{FAST_REBOOT}")

debug() {{ :; }}
error() {{ printf '%s\n' "$*" >&2; }}
sonic-db-cli() {{
    printf '%s\n' "$*" >> "$COMMAND_LOG"
    if [[ "$3" == "KEYS" && "$4" == "ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL:*" ]]; then
        if [[ -n "$TUNNEL_TYPE" ]]; then
            printf 'ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL:oid:0x1\n'
        fi
    elif [[ "$3" == "HGET" && "$5" == "SAI_TUNNEL_ATTR_TYPE" ]]; then
        printf '%s\n' "$TUNNEL_TYPE"
    elif [[ "$3" == "KEYS" && "$4" == "ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL_TERM_TABLE_ENTRY:*" ]]; then
        if [[ -n "$TUNNEL_TERM_TYPE" ]]; then
            printf 'ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL_TERM_TABLE_ENTRY:oid:0x2\n'
        fi
    elif [[ "$3" == "HGET" && "$5" == "SAI_TUNNEL_TERM_TABLE_ENTRY_ATTR_TUNNEL_TYPE" ]]; then
        printf '%s\n' "$TUNNEL_TERM_TYPE"
    fi
}}

abort_reboot_if_cpa_tunnel_is_leftover
'''
    env = os.environ.copy()
    env["COMMAND_LOG"] = str(command_log)
    env["TUNNEL_TYPE"] = tunnel_type
    env["TUNNEL_TERM_TYPE"] = tunnel_term_type
    result = subprocess.run(
        ["bash", "-c", script], env=env, capture_output=True, text=True
    )
    return result, command_log.read_text().splitlines()


class TestFastReboot:
    @pytest.mark.parametrize(
        "working_script,failing_script", [
            pytest.param('whoami', 'logname', id='without_logname'),
            pytest.param('logname', 'whoami', id='without_whoami'),
        ]
    )
    def test_fast_reboot_user(self, working_script, failing_script):
        test_path = os.path.dirname(os.path.abspath(__file__))
        fast_reboot = os.path.join(test_path, '..', 'scripts', 'fast-reboot')
        with tempfile.TemporaryDirectory() as tmp_dir:
            working_script_path = os.path.join(tmp_dir, working_script)
            with open(working_script_path, 'w') as f:
                f.write('echo root')
                os.chmod(working_script_path, 0o700)
            shutil.copy('/bin/false', os.path.join(tmp_dir, failing_script))
            shutil.copy('/bin/true', os.path.join(tmp_dir, 'sonic-cfggen'))
            shutil.copy('/bin/true', os.path.join(tmp_dir, 'sonic-db-cli'))
            env = os.environ.copy()
            env['PATH'] = f"{tmp_dir}:{env.get('PATH', '')}"
            res = subprocess.run([fast_reboot, '-h'], env=env)
        assert res.returncode == 0

    def test_cpa_tunnel_check_uses_uds_and_continues_without_vxlan(self, tmp_path):
        result, commands = run_cpa_tunnel_check(
            tmp_path,
            tunnel_type="SAI_TUNNEL_TYPE_IPINIP",
            tunnel_term_type="SAI_TUNNEL_TYPE_IPINIP",
        )

        assert result.returncode == 0
        assert commands == [
            "--unixsocket ASIC_DB KEYS ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL:*",
            "--unixsocket ASIC_DB HGET ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL:oid:0x1 SAI_TUNNEL_ATTR_TYPE",
            "--unixsocket ASIC_DB KEYS ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL_TERM_TABLE_ENTRY:*",
            "--unixsocket ASIC_DB HGET "
            "ASIC_STATE:SAI_OBJECT_TYPE_TUNNEL_TERM_TABLE_ENTRY:oid:0x2 "
            "SAI_TUNNEL_TERM_TABLE_ENTRY_ATTR_TUNNEL_TYPE",
        ]

    @pytest.mark.parametrize(
        "tunnel_type,tunnel_term_type",
        [
            ("SAI_TUNNEL_TYPE_VXLAN", ""),
            ("", "SAI_TUNNEL_TYPE_VXLAN"),
        ],
    )
    def test_cpa_tunnel_check_aborts_for_leftover_vxlan(
        self, tmp_path, tunnel_type, tunnel_term_type
    ):
        result, commands = run_cpa_tunnel_check(
            tmp_path,
            tunnel_type=tunnel_type,
            tunnel_term_type=tunnel_term_type,
        )

        assert result.returncode == 30
        assert "Device has leftover CPA tunnel configuration" in result.stderr
        assert commands
        assert all(command.startswith("--unixsocket ASIC_DB ") for command in commands)

# fast-reboot runs its main flow at the top level and cannot be sourced, so these
# tests extract the CPA functions with sed and run them against stub commands.
CPA_FUNCTIONS = ['debug', 'error', 'abort_reboot_if_cpa_tunnel_is_leftover', 'setup_control_plane_assistant']

# KEYS returns one object of the requested type when FAKE_VXLAN_TUNNEL=yes; HGET reports it as VxLAN.
SONIC_DB_CLI_STUB = '''#!/bin/bash
if [[ "$3" == "KEYS" && "${FAKE_VXLAN_TUNNEL}" == "yes" ]]; then
    echo "${4%\\*}oid:0x2a000000000001"
elif [[ "$3" == "HGET" ]]; then
    echo "SAI_TUNNEL_TYPE_VXLAN"
fi
'''

ASSISTANT_STUB = '''#!/bin/bash
echo "assistant $*" >> "${CALL_LOG}"
'''


def run_setup_control_plane_assistant(tmp_path, vxlan_tunnel, assistant_ip_list, hwsku='Force10-S6000'):
    for name, body in (('sonic-db-cli', SONIC_DB_CLI_STUB), ('neighbor_advertiser', ASSISTANT_STUB),
                       ('logger', '#!/bin/bash\n')):
        stub = tmp_path / name
        stub.write_text(body)
        stub.chmod(0o755)
    call_log = tmp_path / 'calls.log'
    call_log.touch()

    fast_reboot = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'fast-reboot')
    extract = ';'.join('/^function {}()/,/^}}/p'.format(name) for name in CPA_FUNCTIONS)
    driver = (
        f'source <(grep -E "^EXIT_[A-Z_]+=[0-9]+$" "{fast_reboot}")\n'
        f'source <(sed -n \'{extract}\' "{fast_reboot}")\n'
        f'for f in {" ".join(CPA_FUNCTIONS)}; do declare -F $f > /dev/null || exit 99; done\n'
        'check_mirror_session_acls() { echo "check_mirror_session_acls" >> "${CALL_LOG}"; }\n'
        'setup_control_plane_assistant\n'
    )
    env = os.environ.copy()
    env.update({
        'PATH': f"{tmp_path}:{env.get('PATH', '')}",
        'FAKE_VXLAN_TUNNEL': 'yes' if vxlan_tunnel else 'no',
        'ASSISTANT_IP_LIST': assistant_ip_list,
        'ASSISTANT_SCRIPT': str(tmp_path / 'neighbor_advertiser'),
        'HWSKU': hwsku,
        'CALL_LOG': str(call_log),
    })
    res = subprocess.run(['bash', '-e', '-c', driver], env=env, capture_output=True, text=True)
    assert res.returncode != 99, 'functions not extracted from fast-reboot: {}'.format(res.stderr)
    return res, call_log.read_text().splitlines()


class TestControlPlaneAssistantLeftoverTunnel:
    def test_vxlan_tunnel_without_cpa_does_not_abort(self, tmp_path):
        res, calls = run_setup_control_plane_assistant(tmp_path, vxlan_tunnel=True, assistant_ip_list='')
        assert res.returncode == 0, res.stderr
        assert calls == []

    def test_vxlan_tunnel_on_cpa_incapable_hwsku_does_not_abort(self, tmp_path):
        res, calls = run_setup_control_plane_assistant(
            tmp_path, vxlan_tunnel=True, assistant_ip_list='10.0.0.1', hwsku='DellEMC-Z9332f-M-O16C64')
        assert res.returncode == 0, res.stderr
        assert calls == []

    def test_leftover_tunnel_with_cpa_aborts(self, tmp_path):
        res, calls = run_setup_control_plane_assistant(tmp_path, vxlan_tunnel=True, assistant_ip_list='10.0.0.1')
        assert res.returncode == 30
        assert 'leftover CPA tunnel' in res.stderr
        assert calls == []

    def test_no_tunnel_with_cpa_sets_up_assistant(self, tmp_path):
        res, calls = run_setup_control_plane_assistant(tmp_path, vxlan_tunnel=False, assistant_ip_list='10.0.0.1')
        assert res.returncode == 0, res.stderr
        assert calls == ['assistant -s 10.0.0.1 -m set', 'check_mirror_session_acls']
