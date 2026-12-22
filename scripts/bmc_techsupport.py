#!/usr/bin/env python3

"""
bmc_techsupport script.
    This script is invoked by the generate_dump script for BMC techsupport fetching,
    but also can be invoked manually to trigger and collect BMC debug log dump.

    The usage of this script is divided into three parts:
        1. Collecting the BMC's auto-generated dumps
            * In this step we download the dumps that the BMC created on its own, for example after
              one of its processes crashed, into the directory <dir>. We record the outcome of every
              dump entry in <dir>/summary.txt and the listing of the BMC in <dir>/entries.json.
            * It must run before a new debug log dump is triggered, because that dump makes the BMC
              rotate its older dumps away.
            * It is invoked with the parameter '--mode auto-generated-dumps --path <dir> --budget <seconds>'
              E.g.: /usr/local/bin/bmc_techsupport.py --mode auto-generated-dumps --path <dir> --budget 30

        2. Triggering BMC debug log dump Redfish task
            * In this case the script triggers a POST request to BMC to start collecting debug log dump.
            * In this script we will print the new task-id to the console output
              to collect the debug log dump once the task-id has finished.
            * This step is non-blocking, task-id is returned immediately.
            * It is invoked with the parameter '--mode trigger'
              E.g.: /usr/local/bin/bmc_techsupport.py --mode trigger

        3. Collecting BMC debug log dump
            * In this step we will wait for the task-id to finish if it has not finished.
            * Blocking action until we get the file or encounter an ERROR or Timeout.
            * It is invoked with the parameter '--mode collect --task <task-id> --path <path>'
              E.g.: /usr/local/bin/bmc_techsupport.py --mode collect --path <path> --task <task-id>

    Basically, in the generate_dump script we will call the first two methods
    at the beginning of its process and the third method towards the end of the process.
"""


import argparse
import json
import os
import re
import signal
import sonic_platform
import sys
import time
from sonic_py_common.syslogger import SysLogger


TIMEOUT_FOR_GET_BMC_DEBUG_LOG_DUMP_IN_SECONDS = 60
SYSLOG_IDENTIFIER = "bmc_techsupport"
log = SysLogger(SYSLOG_IDENTIFIER)


def printable(value):
    '''
        A value from the BMC as one token for summary.txt: at most 128 characters, with a '?' for
        each character outside a fixed set. A missing or empty value reads 'absent'.
    '''
    if value is None or value == '':
        return 'absent'
    return re.sub(r'[^A-Za-z0-9._:,+-]', '?', str(value))[:128]


def collect_auto_generated_dumps(dest_dir, budget):
    '''
        Collect the BMC's auto-generated dumps into the existing directory dest_dir and record the
        outcome there: entries.json holds the listing as the BMC sent it, summary.txt holds one line
        per dump entry and the stage result. A failure is recorded and logged, not raised.
    '''
    start_time = time.monotonic()
    stage, result = 'ok', {}
    try:
        bmc = sonic_platform.platform.Platform().get_chassis().get_bmc()
        if bmc is None:
            stage = 'not-supported:no-bmc'
        elif not hasattr(bmc, 'collect_auto_generated_dumps'):
            stage = 'not-supported:no-method'
        else:
            _, result = bmc.collect_auto_generated_dumps(dest_dir, budget=budget)
            stage = printable(result['stage'])
    except NotImplementedError:
        stage = 'not-supported:not-implemented'
    except Exception as e:
        log.log_warning(f'BMC auto-generated dump collection failed: {type(e).__name__}: {e}')
        stage, result = 'collection-failed', {}
    if stage.startswith('not-supported:'):
        log.log_notice(f'BMC auto-generated dump collection is not supported by this platform: {stage}')

    # A record that lacks a key, or that is not a dictionary, must not stop the record files
    entries = result.get('entries')
    records = [r for r in entries if isinstance(r, dict)] if isinstance(entries, list) else []
    lines = ['# BMC dump entries as listed; selected = the dumps the platform collects '
             '(by default every entry whose OriginatorType is not Client)']
    for r in records:
        line = (f"id={printable(r.get('id'))}  created={printable(r.get('created'))}  "
                f"originator_type={printable(r.get('originator_type'))}  size={printable(r.get('size'))}  "
                f"selected={'yes' if r.get('selected') else 'no'}  result={printable(r.get('result'))}")
        if r.get('reason'):
            line += f"  reason={printable(r['reason'])}"
        if r.get('path'):
            line += f"  file={printable(os.path.basename(str(r['path'])))}"
        lines.append(line)
    lines.append(f'elapsed_ms={int((time.monotonic() - start_time) * 1000)}')
    lines.append(f'stage_result={stage}')
    try:
        with open(os.path.join(dest_dir, 'entries.json'), 'w') as f:
            json.dump({'Members': result.get('members', [])}, f, indent=2)
        with open(os.path.join(dest_dir, 'summary.txt'), 'w') as f:
            f.write('\n'.join(lines) + '\n')
    except OSError as e:
        log.log_warning(f'Failed to write the record files of the BMC auto-generated dumps: {e.strerror}')

    log.log_notice('BMC auto-generated dumps: seen {}, selected {}, downloaded {}, skipped {}, failed {}'.format(
        len(records),
        sum(1 for r in records if r.get('selected')),
        sum(1 for r in records if r.get('result') == 'downloaded'),
        sum(1 for r in records if r.get('result') == 'skipped'),
        sum(1 for r in records if r.get('result') == 'failed')))


class BMCDebugDumpExtractor:
    '''
        Class to trigger and extract BMC debug log dump
    '''

    INVALID_TASK_ID = '-1'
    TRIGGER_MODE = 'trigger'
    COLLECT_MODE = 'collect'
    AUTO_GENERATED_DUMPS_MODE = 'auto-generated-dumps'

    def __init__(self):
        platform = sonic_platform.platform.Platform()
        chassis = platform.get_chassis()
        self.bmc = chassis.get_bmc()

    def trigger_debug_dump(self):
        '''
        Trigger BMC debug log dump and prints the running task id to the console output
        '''
        try:
            task_id = BMCDebugDumpExtractor.INVALID_TASK_ID
            log.log_info("Triggering BMC debug log dump Redfish task")
            (ret, (task_id, err_msg)) = self.bmc.trigger_bmc_debug_log_dump()
            if ret != 0:
                raise Exception(err_msg)
            log.log_info(f'Successfully triggered BMC debug log dump - Task-id: {task_id}')
        except Exception as e:
            log.log_error(f'Failed to trigger BMC debug log dump - {str(e)}')
        finally:
            # generate_dump script captures the task id from the console output via $(...) syntax
            print(f'{task_id}')

    def extract_debug_dump_file(self, task_id, filepath):
        '''
            Extract BMC debug log dump file for the given task id and save it to the given filepath
        '''
        try:
            if task_id is None or task_id == BMCDebugDumpExtractor.INVALID_TASK_ID:
                raise Exception('Invalid Task-ID')
            log_dump_dir = os.path.dirname(filepath)
            log_dump_filename = os.path.basename(filepath)
            if not log_dump_dir or not log_dump_filename:
                raise Exception(f'Invalid given filepath: {filepath}')
            if not log_dump_filename.endswith('.tar.xz'):
                raise Exception(f'Invalid given filepath extension, should be .tar.xz: {log_dump_filename}')

            start_time = time.time()
            log.log_info("Collecting BMC debug log dump")
            ret, err_msg = self.bmc.get_bmc_debug_log_dump(
                task_id=task_id,
                filename=log_dump_filename,
                path=log_dump_dir,
                timeout=TIMEOUT_FOR_GET_BMC_DEBUG_LOG_DUMP_IN_SECONDS
            )
            end_time = time.time()
            duration = end_time - start_time
            if ret != 0:
                timeout_msg = (
                    f'BMC debug log dump does not finish within '
                    f'{TIMEOUT_FOR_GET_BMC_DEBUG_LOG_DUMP_IN_SECONDS} seconds: {err_msg}'
                )
                log.log_error(timeout_msg)
                raise Exception(err_msg)
            log.log_info(f'Finished successfully collecting BMC debug log dump. Duration: {duration} seconds')
        except Exception as e:
            log.log_error(f'Failed to collect BMC debug log dump - {str(e)}')


def main(mode, task_id, filepath, budget):
    if mode == BMCDebugDumpExtractor.AUTO_GENERATED_DUMPS_MODE:
        # On the SIGTERM of generate_dump's timeout, exit through 'finally' so that the BMC session is closed
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
        collect_auto_generated_dumps(filepath, budget)
        return
    try:
        extractor = BMCDebugDumpExtractor()
        if extractor.bmc is None:
            raise Exception('BMC instance is not available')
    except Exception as e:
        log.log_error(f'Failed to initialize BMCDebugDumpExtractor: {str(e)}')
        if mode == BMCDebugDumpExtractor.TRIGGER_MODE:
            print(f'{BMCDebugDumpExtractor.INVALID_TASK_ID}')
        return
    if mode == BMCDebugDumpExtractor.TRIGGER_MODE:
        extractor.trigger_debug_dump()
    elif mode == BMCDebugDumpExtractor.COLLECT_MODE:
        if not task_id or not filepath:
            log.log_error("Both --task and --path arguments are required for 'collect' mode")
            return
        extractor.extract_debug_dump_file(task_id, filepath)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BMC tech-support generator script.")
    parser.add_argument(
        '-m', '--mode',
        choices=['collect', 'trigger', 'auto-generated-dumps'],
        required=True,
        help="Mode of operation: 'collect' for collecting debug dump, 'trigger' for triggering debug dump task "
             "or 'auto-generated-dumps' for collecting the dumps that the BMC created on its own."
    )
    parser.add_argument('-p', '--path', help="Path to save the BMC debug log dump file, "
                                             "or the directory for the BMC's auto-generated dumps.")
    parser.add_argument('-t', '--task', help="Task-ID to monitor and collect the debug dump from.")
    parser.add_argument('-b', '--budget', type=int,
                        help="Seconds in which the 'auto-generated-dumps' mode can start a download.")
    args = parser.parse_args()
    if args.mode == BMCDebugDumpExtractor.AUTO_GENERATED_DUMPS_MODE and (not args.path or args.budget is None):
        parser.error("Both --path and --budget arguments are required for 'auto-generated-dumps' mode")
    mode = args.mode
    task_id = args.task
    filepath = args.path
    main(mode, task_id, filepath, args.budget)
