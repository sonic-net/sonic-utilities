"""Check the BGP collectors of generate_dump with the real shell functions."""
import os
from pathlib import Path
import re
import shlex
import subprocess

import pytest

# Prints the FRR output of the vtysh -c command it is given.
VTYSH = '''#!/bin/bash
while [ "$#" -gt 0 ]; do
    case "$1" in
        -n) shift 2 ;;
        -c) cmd=$2; shift 2 ;;
        *) shift ;;
    esac
done
case "$cmd" in
    'show ip bgp neighbors') echo 'BGP neighbor is 10.0.0.1, remote AS 65100, local AS 65000, external link' ;;
    'show bgp ipv6 neighbors') echo 'BGP neighbor is fc00::2, remote AS 65100, local AS 65000, external link' ;;
    'show vrf') printf "$VRFS" ;;
    'show ip bgp vrf Vrf1 neighbors') echo 'BGP neighbor is 10.1.1.2, remote AS 65200, local AS 65000, external link' ;;
    'show ip bgp vrf Vrf2 neighbors') echo 'BGP neighbor is 10.2.2.2, remote AS 65300, local AS 65000, external link' ;;
esac
'''


def run_functions(tmp_path, names, stubs, call, env):
    source = (Path(__file__).resolve().parents[1] / 'scripts/generate_dump').read_text()
    functions = [re.search(rf'(?ms)^{name}\(\) \{{.*?^\}}', source).group() for name in names]
    capture = tmp_path / 'arguments'
    env = dict(os.environ, CAPTURE=str(capture), TIMEOUT_MIN='1', EXT_GENERAL='1', **env)
    result = subprocess.run(['bash', '-u', '-c', '\n'.join(functions + [stubs, call])], env=env,
                            capture_output=True, text=True)
    values = capture.read_text().split('\0')[:-1] if capture.exists() else []
    return result, values


def neighbor_routes(ns, commands):
    return ['vtysh'] + [arg for command in commands for arg in ns + ['-Ec', command]]


@pytest.mark.parametrize('asic_id,ns', [('', []), ('1', ['-n', '1'])], ids=['single_asic', 'asic1'])
@pytest.mark.parametrize('vrfs,vrf_commands', [
    pytest.param('', [], id='no_vrf'),
    pytest.param('vrf Vrf9 id 7 table 1009 (configured)\\n', [], id='vrf_without_neighbor'),
    pytest.param('vrf Vrf1 id 5 table 1001 (configured)\\nvrf Vrf9 id 7 table 1009 (configured)\\n'
                 'vrf Vrf2 id 6 table 1002 (configured)\\n',
                 ['show ip bgp vrf Vrf1 neighbors 10.1.1.2 advertised-routes',
                  'show ip bgp vrf Vrf1 neighbors 10.1.1.2 routes',
                  'show ip bgp vrf Vrf2 neighbors 10.2.2.2 advertised-routes',
                  'show ip bgp vrf Vrf2 neighbors 10.2.2.2 routes'], id='vrfs_with_neighbors'),
])
def test_save_bgp_neighbor_saves_vrf_neighbor_routes(tmp_path, asic_id, ns, vrfs, vrf_commands):
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    (bin_dir / 'vtysh').write_text(VTYSH)
    (bin_dir / 'vtysh').chmod(0o755)
    stubs = '''save_cmd() { printf '%s\\0' "$@" >> "$CAPTURE"; }'''
    result, values = run_functions(tmp_path, ('handle_error', 'get_vtysh_namespace', 'save_bgp_neighbor'), stubs,
                                   'save_bgp_neighbor ' + asic_id,
                                   {'PATH': f'{bin_dir}:{os.environ["PATH"]}', 'VRFS': vrfs})

    expected = [
        (neighbor_routes(ns, ['show bgp ipv4 neighbors 10.0.0.1 advertised-routes',
                              'show bgp ipv4 neighbors 10.0.0.1 routes']), 'ip.bgp.neigh.adv.rcv.routes'),
        (neighbor_routes(ns, ['show bgp ipv6 neighbors fc00::2 advertised-routes',
                              'show bgp ipv6 neighbors fc00::2 routes']), 'ipv6.bgp.neigh.adv.rcv.routes'),
    ]
    if vrf_commands:
        expected.append((neighbor_routes(ns, vrf_commands), 'ip.bgp.neigh.vrf.adv.rcv.routes'))
    assert [(shlex.split(values[i]), values[i + 1]) for i in range(0, len(values), 2)] == expected
    assert result.stderr == ''


def test_save_bgp_info_saves_each_command_to_its_own_file(tmp_path):
    stubs = '''
save_vtysh() { printf '%s\\0' "$1" "$2" >> "$CAPTURE"; }
save_bgp_neighbor_all_ns() { :; }
'''
    result, values = run_functions(tmp_path, ('handle_error', 'save_bgp_info'), stubs, 'save_bgp_info',
                                   {'IS_SUPERVISOR': 'false', 'IS_SWITCH_BMC': 'false'})

    filenames = values[1::2]
    assert len(set(filenames)) == len(filenames)
    files = dict(zip(values[0::2], filenames))
    assert files['show ip bgp vrf all nexthop'] == 'bgp.vrf.all.nexthop'
    assert files['show ip bgp vrf all update-group'] == 'bgp.vrf.all.update_group'
    assert result.stderr == ''
