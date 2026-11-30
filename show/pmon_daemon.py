"""'show pmon-daemon': the Python or Rust implementation of each pmon daemon."""

import click
from natsort import natsorted
from tabulate import tabulate

import utilities_common.cli as clicommon

TABLE = 'PMON_DAEMON'
STATE_TABLE = 'PMON_DAEMON_TABLE'
# Entries pmon reports without applying them: they are never pending.
NOT_APPLIED = ('not_running', 'not_switchable')


def pending(configured, running):
    """Whether pmon, which reads PMON_DAEMON when it starts, has not applied the
    entry yet."""
    if running.get('reason') in NOT_APPLIED:
        return False
    implementation = configured.get('implementation')
    if (running.get('source') == 'config_db') != (implementation is not None):
        return True
    # A daemon runs the implementation CONFIG_DB chose unless pmon says why not.
    if implementation and not running.get('reason') and running.get('implementation') != implementation:
        return True
    platform_api = configured.get('platform_api')
    # A daemon without a platform API to choose (ycabled) reports none.
    return bool(platform_api and running.get('implementation') == 'rust'
                and running.get('platform_api') and running['platform_api'] != platform_api)


@click.command(name='pmon-daemon')
@clicommon.pass_db
def pmon_daemon(db):
    """Show the Python or Rust implementation of each pmon daemon"""
    configured = db.cfgdb.get_table(TABLE)
    state_db = db.db
    running = {}
    for key in state_db.keys(state_db.STATE_DB, STATE_TABLE + '|*') or []:
        running[key.split('|', 1)[1]] = state_db.get_all(state_db.STATE_DB, key)

    header = ['Daemon', 'Configured', 'Configured API', 'Running', 'Running API', 'Source', 'Reason']
    body = []
    stale = False
    for name in natsorted(set(configured) | set(running)):
        entry = configured.get(name, {})
        state = running.get(name, {})
        stale = stale or pending(entry, state)
        body.append([name,
                     entry.get('implementation', '-'),
                     entry.get('platform_api', '-'),
                     state.get('implementation') or '-',
                     state.get('platform_api') or '-',
                     state.get('source', '-'),
                     state.get('reason', '')])
    click.echo(tabulate(body, header))
    if stale:
        click.echo('\n{} has changed since pmon started. Restart pmon to apply: sudo systemctl restart pmon'.format(
            TABLE))
