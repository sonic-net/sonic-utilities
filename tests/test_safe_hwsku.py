import os
from unittest import mock

import pytest

import config.main as config_main
from utilities_common.helper import (
    _SAFE_ENV_ASSIGNMENT_RE,
    _SAFE_HWSKU_RE,
    get_sonic_environment_keys,
    is_safe_hwsku,
    is_sonic_environment_safe,
)

# sonic-utilities-data/templates/sonic-environment.j2
ENV_TEMPLATE = (
    "SONIC_VERSION={{ build_version }}\n"
    "PLATFORM={{ DEVICE_METADATA.localhost.platform }}\n"
    "HWSKU={{ DEVICE_METADATA.localhost.hwsku }}\n"
    "DEVICE_TYPE={{ DEVICE_METADATA.localhost.type }}\n"
    "ASIC_TYPE={{ asic_type }}\n"
)

# An argument-injection payload: unquoted, this becomes extra docker create
# options that bind mount the host root and replace the entrypoint.
ARG_INJECTION = "hlx -v /:/hostroot -v /tmp/boot.sh:/usr/local/bin/supervisord"

# Names taken from device/<vendor>/<platform>/<hwsku> directories and machine.conf
# platform ids, including the only in-tree platform carrying a '.' and the
# shortest and longest hwsku names.
REAL_NAMES = [
    "Force10-S6000",
    "Cisco-8101-C32",
    "ACS-MSN2700-A1",
    "Arista-7050-QX-32S",
    "B6510-48VS8CQ",
    "msft_multi_asic_vs",
    "brcm_gearbox_vs",
    "th4",
    "x86_64-cisco_8000-r0",
    "x86_64-mlnx_x86-r5.0.1400",
    "arm64-marvell_rd98DX35xx_cn9131-r0",
    "x86_64-alphanetworks_snh60a0_320fv2-r0",
    "x86_sku.v2",
]

# Argument delimiters, option-looking values, traversal and shell metacharacters.
UNSAFE_NAMES = [
    "hlx -v /:/hostroot -v /tmp/boot.sh:/usr/local/bin/supervisord -v /tmp/sku",
    "sku with spaces",
    "sku;id",
    "sku/../other",
    "-v",
    "--privileged",
    "sku\nextra",
    "sku\rextra",
    "sku\textra",
    "sku$(id)",
    "sku`id`",
    "sku|id",
    "sku&id",
    "sku*",
    "sku'x",
    'sku"x',
]


@pytest.mark.parametrize("name", REAL_NAMES)
def test_is_safe_hwsku_accepts_real_names(name):
    assert is_safe_hwsku(name)


@pytest.mark.parametrize("name", UNSAFE_NAMES)
def test_is_safe_hwsku_rejects_unsafe_names(name):
    assert not is_safe_hwsku(name)


def test_is_safe_hwsku_rejects_empty():
    assert not is_safe_hwsku("")
    assert not is_safe_hwsku(None)


@pytest.mark.parametrize("name", [".", "..", "...", ".hidden", "..sku", "_sku"])
def test_is_safe_hwsku_rejects_leading_non_alphanumeric(name):
    # Matches the YANG pattern: '..' would walk out of
    # /usr/share/sonic/device/$PLATFORM and mount an unintended path.
    assert not is_safe_hwsku(name)


@pytest.mark.parametrize("name", ["sku.", "sku..v2", "sku_", "sku-"])
def test_is_safe_hwsku_accepts_dots_after_the_first_character(name):
    assert is_safe_hwsku(name)


@pytest.mark.parametrize("env", [
    "PLATFORM=..\nHWSKU=Cisco-8101-C32\n",
    "PLATFORM=x86_64-cisco_8000-r0\nHWSKU=..\n",
    "PLATFORM=x86_64-cisco_8000-r0\nHWSKU=.\n",
])
def test_environment_rejects_reserved_path_components(env):
    assert not is_sonic_environment_safe(env)


@pytest.mark.parametrize("name", ["\nreboot", "reboot\n", " safe", "safe ", "\tsafe", "safe\n\n"])
def test_is_safe_hwsku_does_not_trim_before_validating(name):
    # The value must be checked exactly as stored: trimming would validate a
    # different string than the one rendered into sonic-environment.
    assert not is_safe_hwsku(name)


def test_environment_accepts_rendered_file():
    env = (
        "SONIC_VERSION=202511.1\n"
        "PLATFORM=x86_64-cisco_8000-r0\n"
        "HWSKU=Cisco-8101-C32\n"
        "DEVICE_TYPE=LeafRouter\n"
        "ASIC_TYPE=cisco-8000\n"
    )
    assert is_sonic_environment_safe(env)


@pytest.mark.parametrize("line_ending", ["\r\n", "\u2028", "\v"])
def test_environment_rejects_non_lf_line_terminators_in_values(line_ending):
    # These bytes remain part of the assignment value when sourced by a shell;
    # validation must not normalize them away before checking.
    assert not is_sonic_environment_safe("HWSKU=SafeSKU{}".format(line_ending))


def test_environment_accepts_unset_platform_and_hwsku():
    # The database container mounts no hwsku directory, so an unset value must
    # not be treated as unsafe.
    assert is_sonic_environment_safe("SONIC_VERSION=1\nPLATFORM=\nHWSKU=\n")
    assert is_sonic_environment_safe("SONIC_VERSION=1\nDEVICE_TYPE=LeafRouter\n")
    assert is_sonic_environment_safe("")


@pytest.mark.parametrize("env_text", [None, b"HWSKU=SafeSKU\n", 0])
def test_environment_rejects_missing_or_non_text_input(env_text):
    # Absence is the caller's to handle; a missing render is never reported as safe.
    assert not is_sonic_environment_safe(env_text)


@pytest.mark.parametrize("pattern, value", [
    (_SAFE_HWSKU_RE, "SafeSKU\n"),
    (_SAFE_ENV_ASSIGNMENT_RE, "HWSKU=SafeSKU\n"),
])
def test_safe_patterns_reject_trailing_newline_under_match(pattern, value):
    # $ would match before the newline; the anchors must hold even without fullmatch.
    assert pattern.match(value) is None


def test_environment_rejects_space_injected_hwsku():
    assert not is_sonic_environment_safe("PLATFORM=ok\nHWSKU=hlx -v /:/hostroot\n")


def test_environment_rejects_newline_injected_command():
    # A newline in hwsku yields a line of its own, which runs as a command when
    # the file is sourced by the root container start scripts.
    env = "PLATFORM=ok\nHWSKU=hlx\n/tmp/payload.sh\nDEVICE_TYPE=LeafRouter\n"
    assert not is_sonic_environment_safe(env)


@pytest.mark.parametrize("injected", [
    "BAD=1",
    "PATH=/tmp/evil",
    "SONIC_DB_CLI=/tmp/evil",
    "SONIC_CFGGEN=/tmp/evil",
])
def test_environment_rejects_newline_injected_assignment(injected):
    # An injected line that parses as an assignment is no safer than one that
    # does not: the start scripts source this file after setting SONIC_DB_CLI
    # and SONIC_CFGGEN, so an injected value redirects a root command.
    env = "PLATFORM=ok\nHWSKU=SafeSKU\n{}\n".format(injected)
    assert not is_sonic_environment_safe(env)


def test_environment_rejects_duplicate_key():
    # A second assignment wins when the file is sourced.
    assert not is_sonic_environment_safe("HWSKU=SafeSKU\nHWSKU=other\n")


def test_environment_rejects_newline_injected_reboot():
    assert not is_sonic_environment_safe("HWSKU=SafeSKU\nreboot\n")


def test_environment_rejects_unsafe_platform_and_device_type():
    # platform and type come from the same CONFIG_DB table as hwsku.
    assert not is_sonic_environment_safe("PLATFORM=../../../tmp/evil\n")
    assert not is_sonic_environment_safe("DEVICE_TYPE=a;id\n")
    assert not is_sonic_environment_safe("ASIC_TYPE=$(id)\n")


def write_template(tmp_path, text, name="sonic-environment.j2"):
    template = tmp_path / name
    template.write_text(text)
    return str(template)


def test_environment_keys_come_from_the_template(tmp_path):
    keys = get_sonic_environment_keys(write_template(tmp_path, ENV_TEMPLATE))
    assert keys == {"SONIC_VERSION", "PLATFORM", "HWSKU", "DEVICE_TYPE", "ASIC_TYPE"}


def test_environment_keys_fall_back_when_template_is_unusable(tmp_path):
    default = {"SONIC_VERSION", "PLATFORM", "HWSKU", "DEVICE_TYPE", "ASIC_TYPE"}
    assert get_sonic_environment_keys(str(tmp_path / "absent.j2")) == default
    assert get_sonic_environment_keys(write_template(tmp_path, "{# nothing #}\n")) == default


def test_environment_accepts_new_key_added_by_the_installed_image(tmp_path):
    # sonic-installer renders the template of the image being installed. A new
    # image adding a variable must not be rejected by the running image.
    next_template = ENV_TEMPLATE + "NEW_FEATURE_FLAG={{ new_feature_flag }}\n"
    rendered = (
        "SONIC_VERSION=202511.1\n"
        "PLATFORM=x86_64-cisco_8000-r0\n"
        "HWSKU=Cisco-8101-C32\n"
        "DEVICE_TYPE=LeafRouter\n"
        "ASIC_TYPE=cisco-8000\n"
        "NEW_FEATURE_FLAG=enabled\n"
    )
    assert not is_sonic_environment_safe(rendered)
    keys = get_sonic_environment_keys(write_template(tmp_path, next_template))
    assert is_sonic_environment_safe(rendered, keys)


@pytest.mark.parametrize("injected", ["PATH=/tmp/evil", "SONIC_DB_CLI=/tmp/evil", "BAD=1"])
def test_environment_still_rejects_keys_absent_from_the_template(tmp_path, injected):
    keys = get_sonic_environment_keys(write_template(tmp_path, ENV_TEMPLATE))
    rendered = "HWSKU=SafeSKU\n{}\n".format(injected)
    assert not is_sonic_environment_safe(rendered, keys)


SONIC_ENV_TEMPLATE_FILE = "/usr/share/sonic/templates/sonic-environment.j2"
SONIC_VERSION_YML_FILE = "/etc/sonic/sonic_version.yml"
SONIC_ENV_FILE = "/etc/sonic/sonic-environment"
PREVIOUS_ENV = "SONIC_VERSION=1\nPLATFORM=x86_64-kvm_x86_64-r0\nHWSKU=Force10-S6000\n"


def run_update_sonic_environment(fs, rendered):
    fs.create_file(SONIC_ENV_TEMPLATE_FILE, contents=ENV_TEMPLATE)
    fs.create_file(SONIC_VERSION_YML_FILE)
    fs.create_file(SONIC_ENV_FILE, contents=PREVIOUS_ENV)

    def render(command, display_cmd=False):
        target = command[-1].split(',')[1]
        with open(target, 'w') as rendered_file:
            rendered_file.write(rendered)

    with mock.patch('config.main.clicommon.run_command', side_effect=render) as run_command:
        config_main.update_sonic_environment()

    # The template is rendered to a temporary file, never straight over the live one.
    assert run_command.call_args[0][0][-1] == "{},{}.tmp".format(SONIC_ENV_TEMPLATE_FILE, SONIC_ENV_FILE)
    assert not os.path.exists(SONIC_ENV_FILE + ".tmp")
    with open(SONIC_ENV_FILE) as env_file:
        return env_file.read()


def test_update_sonic_environment_replaces_file_with_safe_render(fs):
    rendered = (
        "SONIC_VERSION=202511.1\n"
        "PLATFORM=x86_64-kvm_x86_64-r0\n"
        "HWSKU=Force10-S6000\n"
        "DEVICE_TYPE=LeafRouter\n"
        "ASIC_TYPE=vs\n"
    )
    assert run_update_sonic_environment(fs, rendered) == rendered
    assert os.stat(SONIC_ENV_FILE).st_mode & 0o777 == 0o644


@pytest.mark.parametrize("rendered", [
    "PLATFORM=x86_64-kvm_x86_64-r0\nHWSKU={}\n".format(ARG_INJECTION),
    "PLATFORM=x86_64-kvm_x86_64-r0\nHWSKU=Force10-S6000\nreboot\n",
    "PLATFORM=x86_64-kvm_x86_64-r0\nHWSKU=Force10-S6000\nSONIC_DB_CLI=/tmp/evil\n",
])
def test_update_sonic_environment_keeps_previous_file_on_unsafe_render(fs, rendered):
    assert run_update_sonic_environment(fs, rendered) == PREVIOUS_ENV
