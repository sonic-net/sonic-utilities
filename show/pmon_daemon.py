"""'show pmon-daemon': the Python or Rust implementation of each pmon daemon."""

import click
from natsort import natsorted
from tabulate import tabulate

import utilities_common.cli as clicommon

TABLE = 'PMON_DAEMON'
STATE_TABLE = 'PMON_DAEMON_TABLE'
FIELDS = ('implementation', 'platform_api')


def pending(configured, running):
    """Whether the entry differs from the one pmon read when it started, which
    pmon records in STATE_DB as config_db_<field>."""
    return any(configured.get(field, '') != running.get('config_db_' + field, '') for field in FIELDS)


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
