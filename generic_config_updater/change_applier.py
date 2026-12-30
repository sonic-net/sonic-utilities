import copy
import json
import subprocess
import jsondiff
import importlib
import os
import tempfile
import time
from collections import defaultdict
from swsscommon.swsscommon import ConfigDBConnector
from sonic_py_common import multi_asic
from .gu_common import GenericConfigUpdaterError, genericUpdaterLogging
from .gu_common import JsonChange
from . import services_validator

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
UPDATER_CONF_FILE = f"{SCRIPT_DIR}/gcu_services_validator.conf.json"
logger = genericUpdaterLogging.get_logger(title="Change Applier")

print_to_console = False


def set_verbose(verbose=False):
    global print_to_console, logger

    print_to_console = verbose
    if verbose:
        logger.set_min_log_priority_debug()
    else:
        logger.set_min_log_priority_notice()


def log_debug(m):
    logger.log(logger.LOG_PRIORITY_DEBUG, m, print_to_console)


def log_notice(m):
    logger.log(logger.LOG_PRIORITY_NOTICE, m, print_to_console)


def log_error(m):
    logger.log(logger.LOG_PRIORITY_ERROR, m, print_to_console)


def get_config_db(scope=multi_asic.DEFAULT_NAMESPACE):
    config_db = ConfigDBConnector(use_unix_socket_path=True, namespace=scope, authenticate=True)
    config_db.connect()
    return config_db


def set_config(config_db, tbl, key, data):
    config_db.set_entry(tbl, key, data)


def prune_empty_table(data):
    # For JSON Patch empty entries are valid
    # With redis, when last key is removed, the table gets removed too.
    #
    # Hence where required, prune tables with no keys.
    #
    tables = list(data.keys())
    for tbl in tables:
        if not data[tbl]:
            data.pop(tbl)
    return data


class DryRunChangeApplier:

    def __init__(self, config_wrapper):
        self.config_wrapper = config_wrapper

    def apply(self, current_configdb: dict, change: JsonChange) -> dict:
        return self.config_wrapper.apply_change_to_config_db(current_configdb, change)

    def remove_backend_tables_from_config(self, data):
        return data

    def restart_services(self):
        return True


def _field_value(entry, field, defaults):
    value = entry.get(field)
    return defaults.get(field) if value in (None, "", []) else value


RESTART_FIRST = ("copp-config", "swss")


def _restart_order(unit):
    base = unit.split("@")[0]
    return (RESTART_FIRST.index(base) if base in RESTART_FIRST else len(RESTART_FIRST), unit)


def _restart_rule_matches(rule, old_tbl, upd_tbl):
    fields = rule.get("fields")
    if fields is None:
        return old_tbl != upd_tbl
    defaults = rule.get("defaults", {})
    unless = rule.get("unless")
    for key in set(old_tbl) | set(upd_tbl):
        upd_entry = upd_tbl.get(key, {})
        if unless and all(upd_entry.get(field) == value for field, value in unless.items()):
            continue
        for field in fields:
            old_value = _field_value(old_tbl.get(key, {}), field, defaults)
            upd_value = _field_value(upd_entry, field, defaults)
            if old_value == upd_value:
                continue
            if rule.get("modified_only") and (old_value is None or upd_value is None):
                continue
            return True
    return False


class ChangeApplier:

    updater_conf = None

    def __init__(self, scope=multi_asic.DEFAULT_NAMESPACE):
        self.scope = scope
        self.config_db = get_config_db(self.scope)
        self.backend_tables = [
            "BUFFER_PG",
            "BUFFER_PROFILE",
            "FLEX_COUNTER_TABLE"
        ]
        self.restart_tables = defaultdict(set)
        self.restart_resets = defaultdict(set)
        self.restart_features = {}
        if (not ChangeApplier.updater_conf) and os.path.exists(UPDATER_CONF_FILE):
            with open(UPDATER_CONF_FILE, "r") as s:
                ChangeApplier.updater_conf = json.load(s)

    def _invoke_cmd(self, cmd, old_cfg, upd_cfg, keys):
        # cmd is in the format as <package/module name>.<method name>
        #
        method_name = cmd.split(".")[-1]
        module_name = ".".join(cmd.split(".")[0:-1])

        module = importlib.import_module(module_name, package=None)
        method_to_call = getattr(module, method_name)

        return method_to_call(old_cfg, upd_cfg, keys)

    def _services_validate(self, old_cfg, upd_cfg, keys):
        lst_svcs = set()
        lst_cmds = set()
        if not keys:
            # calling apply with no config would invoke
            # default validation, if any
            #
            keys[""] = {}

        tables = ChangeApplier.updater_conf["tables"]
        for tbl in keys:
            lst_svcs.update(tables.get(tbl, {}).get("services_to_validate", []))

        services = ChangeApplier.updater_conf["services"]
        for svc in lst_svcs:
            lst_cmds.update(services.get(svc, {}).get("validate_commands", []))

        for cmd in lst_cmds:
            ret = self._invoke_cmd(cmd, old_cfg, upd_cfg, keys)
            if not ret:
                log_error("service invoked: {} failed with ret={}".format(cmd, ret))
                return ret
            log_debug("service invoked: {}".format(cmd))
        return 0

    def _upd_data(self, tbl, run_tbl, upd_tbl, upd_keys):
        for key in set(run_tbl.keys()).union(set(upd_tbl.keys())):
            run_data = run_tbl.get(key, None)
            upd_data = upd_tbl.get(key, None)

            if run_data != upd_data:
                set_config(self.config_db, tbl, key, upd_data)
                upd_keys[tbl][key] = {}
                log_debug("Patch affected tbl={} key={}".format(tbl, key))

    def _report_mismatch(self, run_data, upd_data):
        log_error("run_data vs expected_data: {}".format(
            str(jsondiff.diff(run_data, upd_data))[0:40]))

    def apply(self, current_configdb: dict, change: JsonChange) -> dict:
        run_data = current_configdb
        upd_data = prune_empty_table(change.apply(run_data, in_place=False))
        upd_keys = defaultdict(dict)

        for tbl in sorted(set(run_data.keys()).union(set(upd_data.keys()))):
            self._upd_data(tbl, run_data.get(tbl, {}), upd_data.get(tbl, {}), upd_keys)

        self._collect_restarts(run_data, upd_data)
        ret = self._services_validate(run_data, upd_data, upd_keys)
        # The above function returns 0 on success as it uses shell return codes
        if ret != 0:
            log_error("Failed to apply Json change")

        # There was a sanity check in this position originally that appeared
        # to be development-time code to ensure things were operating correctly.
        # It would retrieve the configdb from Redis and perform transformation
        # and comparison.  Its not possible for the configuration to not be what
        # we expect since we have a known state we are mutating with a lock.
        # That said we are leaving in the final configuration comparison in
        # PatchApplier "just in case".
        #
        # However, this code did hide a pretty nasty race condition since there
        # is no feedback loop for when config_db changes are actually consumed.
        # This check would consume high CPU and would take a good amount of
        # time (0.5s - 1s).
        #
        # The below sleep is functionally equivalent in terms of preventing the
        # race condition (without the high CPU that might cause other control
        # plane issues), but is of course not the proper fix.
        #
        # An upstream SONiC issue will be opened for the race condition, and
        # until resolved leaving this comment in place for future reference.
        time.sleep(1)

        # Interestingly this function returns the updated data and doesn't
        # propagate an error.  Maybe it should?  Or are exceptions thrown
        # from _upd_data on failure?  We seem to intentionally only log on
        # _services_validate()
        return upd_data

    def _collect_restarts(self, old_cfg, upd_cfg):
        is_host = self.scope == multi_asic.DEFAULT_NAMESPACE
        tables = (ChangeApplier.updater_conf or {}).get("tables", {})
        for tbl, tbl_conf in tables.items():
            for rule in tbl_conf.get("restart_on_change", []):
                if rule.get("host_only") and not is_host:
                    continue
                if not _restart_rule_matches(rule, old_cfg.get(tbl, {}), upd_cfg.get(tbl, {})):
                    continue
                suffix = ""
                if rule.get("per_asic"):
                    if not is_host:
                        suffix = "@" + multi_asic.get_asic_id_from_name(self.scope)
                    elif multi_asic.is_multi_asic():
                        continue
                for unit in rule.get("units", []):
                    self.restart_tables[unit + suffix].add(tbl)
                    self.restart_resets[unit + suffix].update(u + suffix for u in rule.get("reset_failed", []))
        self.restart_features = upd_cfg.get("FEATURE", {})

    def restart_services(self):
        # Rules are matched per change but restarted once per patch (per scope):
        # a service whose config is read only at start would otherwise restart
        # for every sorted change and could hit systemd's start limit.
        units, self.restart_tables = self.restart_tables, defaultdict(set)
        resets, self.restart_resets = self.restart_resets, defaultdict(set)
        ok = True
        for unit in sorted(units, key=_restart_order):
            changed = ", ".join(sorted(units[unit]))
            if self.restart_features.get(unit.split("@")[0], {}).get("state") in ("disabled", "always_disabled"):
                log_notice("{} changed; {} is disabled, not restarting it".format(changed, unit))
                continue
            if services_validator.unit_missing(unit):
                log_notice("{} changed; this image has no {}, not restarting it".format(changed, unit))
                continue
            log_notice("{} changed; restarting {}".format(changed, unit))
            services_validator.command_wrapper(["systemctl", "reset-failed", unit] + sorted(resets[unit] - {unit}))
            if not services_validator._service_restart(unit):
                log_error("Failed to restart {} after {} changed".format(unit, changed))
                ok = False
        return ok

    def remove_backend_tables_from_config(self, data):
        for key in self.backend_tables:
            data.pop(key, None)
