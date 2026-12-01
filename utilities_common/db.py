from sonic_py_common import multi_asic, device_info
from swsscommon.swsscommon import ConfigDBConnector, ConfigDBPipeConnector, SonicV2Connector, SonicDBConfig
from utilities_common import constants
from utilities_common.multi_asic import multi_asic_ns_choices


class Db(object):
    def __init__(self, authenticate=False, *, use_tcp=True, local_databases=None):
        self.cfgdb_clients = {}
        self.db_clients = {}
        options = {"use_unix_socket_path": not use_tcp}
        if authenticate:
            options["authenticate"] = True
        self.cfgdb = ConfigDBConnector(**options)
        self.cfgdb.connect()
        if local_databases is None:
            self.cfgdb_pipe = ConfigDBPipeConnector(**options)
            self.cfgdb_pipe.connect()
        self.db = SonicV2Connector(host="127.0.0.1", **options)

        if local_databases is None:
            self.db_list = list(self.db.get_db_list())
            # Skip connecting to chassis databases in line cards.
            if not device_info.is_supervisor():
                try:
                    self.db_list.remove('CHASSIS_APP_DB')
                    self.db_list.remove('CHASSIS_STATE_DB')
                except Exception:
                    pass
        else:
            self.db_list = list(local_databases)

        for db_id in self.db_list:
            self.db.connect(db_id)

        self.cfgdb_clients[constants.DEFAULT_NAMESPACE] = self.cfgdb
        self.db_clients[constants.DEFAULT_NAMESPACE] = self.db

        if local_databases is None and multi_asic.is_multi_asic():
            if not SonicDBConfig.isGlobalInit():
                SonicDBConfig.initializeGlobalConfig()
            self.ns_list = multi_asic_ns_choices()
            for ns in self.ns_list:
                self.cfgdb_clients[ns] = (
                    multi_asic.connect_config_db_for_ns(ns, use_tcp=use_tcp, authenticate=authenticate)
                )
                self.db_clients[ns] = multi_asic.connect_to_all_dbs_for_ns(
                    ns, use_tcp=use_tcp, authenticate=authenticate,
                )

    def get_data(self, table, key):
        data = self.cfgdb.get_table(table)
        return data[key] if key in data else None
