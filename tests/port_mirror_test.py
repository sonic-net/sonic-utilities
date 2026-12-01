"""Tests for namespace-local sampling ownership."""

import pytest

from utilities_common import port_mirror


@pytest.mark.parametrize('namespace', [None, 'localhost', 'asic0', 'asic2'])
@pytest.mark.parametrize('global_entry', [{}, {'admin_state': 'down'}, {'admin_state': 'up'}])
def test_sampling_modes_conflict_in_same_namespace(namespace, global_entry):
    config = {
        'SFLOW': {'global': global_entry},
        'PORT_MIRROR_SAMPLE': {'Ethernet0|rx': {'admin_state': 'down'}},
    }
    if namespace is not None:
        config = {namespace: config}
    with pytest.raises(ValueError, match='cannot coexist'):
        port_mirror.validate_sampling_config(config)


@pytest.mark.parametrize('sflow_scope,sample_scope', [
    ('localhost', 'asic0'), ('asic0', 'asic1'), ('asic1', 'asic0'),
])
def test_sampling_modes_are_independent_across_namespaces(sflow_scope, sample_scope):
    config = {
        sflow_scope: {'SFLOW': {'global': {'admin_state': 'up'}}},
        sample_scope: {'PORT_MIRROR_SAMPLE': {'Ethernet0|rx': {'admin_state': 'up'}}},
    }
    port_mirror.validate_sampling_config(config)


def test_unbound_hwsflow_session_does_not_claim_sampling_mode():
    port_mirror.validate_sampling_config({
        'SFLOW': {'global': {'admin_state': 'up'}},
        'MIRROR_SESSION': {'export1': {'type': 'HWSFLOW'}},
    })
