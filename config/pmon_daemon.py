"""'config pmon-daemon': choose the Python or Rust implementation of pmon daemons.

CONFIG_DB PMON_DAEMON|<daemon> overrides the platform's pmon_daemon_control.json,
field by field. pmon reads the table when it starts, and records in STATE_DB
PMON_DAEMON_TABLE what each daemon it can switch runs.
"""

import click
from jsonpatch import JsonPatchConflict

import utilities_common.cli as clicommon
from .validated_config_db_connector import ValidatedConfigDBConnector

TABLE = 'PMON_DAEMON'
STATE_TABLE = 'PMON_DAEMON_TABLE'
IMPLEMENTATIONS = ('python', 'rust')
PLATFORM_APIS = ('pyo3', 'native')
DEFAULT = 'default'
# The Rust ycabled has no platform API to choose.
NO_PLATFORM_API = ('ycabled',)
APPLY = 'Restart pmon to apply: sudo systemctl restart pmon'


def switchable_daemons(db):
    """The daemons pmon runs and can switch, as pmon reported when it started."""
    state_db = db.db
    daemons = []
    for key in state_db.keys(state_db.STATE_DB, STATE_TABLE + '|*') or []:
        if state_db.get(state_db.STATE_DB, key, 'implementation'):
            daemons.append(key.split('|', 1)[1])
    return sorted(daemons)


def targets(db, daemon, field, value):
    """The daemons whose PMON_DAEMON entry the command changes."""
    if value == DEFAULT:
        # Any entry can go back to the platform's choice, running or not.
        configured = sorted(name for name, entry in db.cfgdb.get_table(TABLE).items() if field in entry)
        return configured if daemon == 'all' else [name for name in configured if name == daemon]
    if field == 'platform_api' and daemon in NO_PLATFORM_API:
        raise click.ClickException('{} has no platform API to choose'.format(daemon))
    switchable = switchable_daemons(db)
    if field == 'platform_api':
        switchable = [name for name in switchable if name not in NO_PLATFORM_API]
    if not switchable:
        raise click.ClickException('pmon has not reported a daemon it can switch; is pmon running?')
    if daemon == 'all':
        return switchable
    if daemon not in switchable:
        raise click.ClickException('{} is not a daemon pmon runs and can switch here: choose from {}'.format(
            daemon, ', '.join(switchable)))
    return [daemon]


def update(db, daemon, field, value):
    names = targets(db, daemon, field, value)
    if not names:
        click.echo('No {} entry sets {}: nothing to change'.format(TABLE, field))
        return
    config_db = ValidatedConfigDBConnector(db.cfgdb)
    for name in names:
        entry = db.cfgdb.get_entry(TABLE, name)
        if value == DEFAULT:
            del entry[field]
        else:
            entry[field] = value
        try:
            # An entry without fields is removed.
            config_db.set_entry(TABLE, name, entry or None)
        except (ValueError, JsonPatchConflict) as e:
            raise click.ClickException('Invalid ConfigDB. Error: {}'.format(e))
        click.echo('{}: {} {}'.format(
            name, field, "set to the platform's choice" if value == DEFAULT else 'set to ' + value))
    click.echo(APPLY)


@click.group(name='pmon-daemon', cls=clicommon.AliasedGroup)
def pmon_daemon():
    """Choose the Python or Rust implementation of pmon daemons"""
    pass


@pmon_daemon.command(name='implementation')
@click.argument('daemon', metavar='<daemon>|all')
@click.argument('implementation', metavar='python|rust|default', type=click.Choice(IMPLEMENTATIONS + (DEFAULT,)))
@clicommon.pass_db
def implementation_cmd(db, daemon, implementation):
    """Run a daemon's Python or Rust implementation, or the platform's choice

    'all' is every daemon pmon runs and can switch. A daemon without a Rust
    binary in the image, or whose platform API is Python 2, runs in Python.
    The change takes effect when pmon restarts.
    """
    update(db, daemon, 'implementation', implementation)


@pmon_daemon.command(name='platform-api')
@click.argument('daemon', metavar='<daemon>|all')
@click.argument('platform_api', metavar='pyo3|native|default', type=click.Choice(PLATFORM_APIS + (DEFAULT,)))
@click.option('-y', '--yes', is_flag=True, help='Do not ask before choosing native')
@clicommon.pass_db
def platform_api_cmd(db, daemon, platform_api, yes):
    """Reach the platform API through PyO3, natively, or as the platform chooses

    Applies to the Rust daemon: pyo3 calls the platform's Python sonic_platform
    package, native a Rust implementation of the platform API. The change takes
    effect when pmon restarts.
    """
    if platform_api == 'native' and not yes:
        click.confirm('On an image without a native platform API, a Rust daemon set to native exits at startup.'
                      ' Continue?', abort=True)
    update(db, daemon, 'platform_api', platform_api)
