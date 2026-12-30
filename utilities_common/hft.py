"""Helpers shared by HFT CLI modules."""

from sonic_py_common import device_info
from swsscommon.swsscommon import ConfigDBConnector

SUPPORTED_PLATFORMS = (
    'x86_64-nvidia_sn5600-r0',
    'x86_64-nvidia_sn5600_simx-r0',
    'x86_64-nvidia_sn5640-r0',
    'x86_64-nvidia_sn5640_simx-r0',
    'x86_64-nvidia_sn6600_ld-r0',
    'x86_64-nvidia_sn6600_ld_simx-r0',
    'x86_64-nvidia_sn6600_simx-r0',
    'x86_64-nvidia_sn6810_ld-r0',
    'x86_64-nvidia_sn6810_ld_simx-r0',
    'x86_64-nvidia_sn5640-r0',
    'x86_64-kvm_x86_64-r0',
    'x86_64-arista_7060x6_64pe_b',
)


def is_supported_platform(platform_name=None, *, wait_for_init=True):
    """Return True when the current platform supports HFT commands."""
    target_platform = platform_name
    if target_platform is None:
        try:
            if wait_for_init:
                target_platform = device_info.get_platform()
            else:
                target_platform = device_info.get_platform(config_db=None)
                if target_platform is None:
                    # Config registers this optional command before a recovery reload can run.
                    db = ConfigDBConnector()
                    db.connect(False)
                    target_platform = device_info.get_platform(config_db=db)
        except Exception:
            return False
    return target_platform in SUPPORTED_PLATFORMS
