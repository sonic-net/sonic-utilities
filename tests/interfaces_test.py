import os
import pytest
import traceback

from click.testing import CliRunner
from tabulate import tabulate
from unittest import mock
from utilities_common.intf_filter import parse_interface_in_filter

import config.main as config
import show.main as show
from show import interfaces as interfaces_mod
from utilities_common.db import Db

show_interfaces_alias_output = """\
Name         Alias
-----------  -------
Ethernet0    etp1
Ethernet4    etp2
Ethernet8    etp3
Ethernet12   etp4
Ethernet16   etp5
Ethernet20   etp6
Ethernet24   etp7
Ethernet28   etp8
Ethernet32   etp9
Ethernet36   etp10
Ethernet40   etp11
Ethernet44   etp12
Ethernet48   etp13
Ethernet52   etp14
Ethernet56   etp15
Ethernet60   etp16
Ethernet64   etp17
Ethernet68   etp18
Ethernet72   etp19
Ethernet76   etp20
Ethernet80   etp21
Ethernet84   etp22
Ethernet88   etp23
Ethernet92   etp24
Ethernet96   etp25
Ethernet100  etp26
Ethernet104  etp27
Ethernet108  etp28
Ethernet112  etp29
Ethernet116  etp30
Ethernet120  etp31
Ethernet124  etp32
"""

show_interfaces_alias_Ethernet0_output = """\
Name       Alias
---------  -------
Ethernet0  etp1
"""

show_interfaces_neighbor_expected_output = """\
LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
-----------  ----------  --------------  ------------------  --------------  --------------
Ethernet112  ARISTA01T1  Ethernet1       None                10.250.0.51     LeafRouter
Ethernet116  ARISTA02T1  Ethernet1       None                10.250.0.52     LeafRouter
Ethernet120  ARISTA03T1  Ethernet1       None                10.250.0.53     LeafRouter
Ethernet124  ARISTA04T1  Ethernet1       None                10.250.0.54     LeafRouter
"""

show_interfaces_neighbor_expected_output_t1 = """\
LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
-----------  ----------  --------------  ------------------  --------------  --------------
Ethernet0    ARISTA01T2  Ethernet1       None                172.16.137.56   SpineRouter
Ethernet4    ARISTA01T2  Ethernet2       None                172.16.137.56   SpineRouter
Ethernet8    ARISTA03T2  Ethernet1       None                172.16.137.57   SpineRouter
Ethernet12   ARISTA03T2  Ethernet2       None                172.16.137.57   SpineRouter
Ethernet16   ARISTA05T2  Ethernet1       None                172.16.137.58   SpineRouter
Ethernet20   ARISTA05T2  Ethernet2       None                172.16.137.58   SpineRouter
Ethernet24   ARISTA07T2  Ethernet1       None                172.16.137.59   SpineRouter
Ethernet28   ARISTA07T2  Ethernet2       None                172.16.137.59   SpineRouter
Ethernet32   ARISTA09T2  Ethernet1       None                172.16.137.60   SpineRouter
Ethernet36   ARISTA09T2  Ethernet2       None                172.16.137.60   SpineRouter
Ethernet40   ARISTA11T2  Ethernet1       None                172.16.137.61   SpineRouter
Ethernet44   ARISTA11T2  Ethernet2       None                172.16.137.61   SpineRouter
Ethernet48   ARISTA13T2  Ethernet1       None                172.16.137.62   SpineRouter
Ethernet52   ARISTA13T2  Ethernet2       None                172.16.137.62   SpineRouter
Ethernet56   ARISTA15T2  Ethernet1       None                172.16.137.63   SpineRouter
Ethernet60   ARISTA15T2  Ethernet2       None                172.16.137.63   SpineRouter
Ethernet64   ARISTA01T0  Ethernet1       None                172.16.137.64   ToRRouter
Ethernet68   ARISTA02T0  Ethernet1       None                172.16.137.65   ToRRouter
Ethernet72   ARISTA03T0  Ethernet1       None                172.16.137.66   ToRRouter
Ethernet76   ARISTA04T0  Ethernet1       None                172.16.137.67   ToRRouter
Ethernet80   ARISTA05T0  Ethernet1       None                172.16.137.68   ToRRouter
Ethernet84   ARISTA06T0  Ethernet1       None                172.16.137.69   ToRRouter
Ethernet88   ARISTA07T0  Ethernet1       None                172.16.137.70   ToRRouter
Ethernet92   ARISTA08T0  Ethernet1       None                172.16.137.71   ToRRouter
Ethernet96   ARISTA09T0  Ethernet1       None                172.16.137.72   ToRRouter
Ethernet100  ARISTA10T0  Ethernet1       None                172.16.137.73   ToRRouter
Ethernet104  ARISTA11T0  Ethernet1       None                172.16.137.74   ToRRouter
Ethernet108  ARISTA12T0  Ethernet1       None                172.16.137.75   ToRRouter
Ethernet112  ARISTA13T0  Ethernet1       None                172.16.137.76   ToRRouter
Ethernet116  ARISTA14T0  Ethernet1       None                172.16.137.77   ToRRouter
Ethernet120  ARISTA15T0  Ethernet1       None                172.16.137.78   ToRRouter
Ethernet124  ARISTA16T0  Ethernet1       None                172.16.137.79   ToRRouter
"""

show_interfaces_neighbor_expected_output_Ethernet112 = """\
LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
-----------  ----------  --------------  ------------------  --------------  --------------
Ethernet112  ARISTA01T1  Ethernet1       None                10.250.0.51     LeafRouter
"""

show_interfaces_neighbor_expected_output_t1_Ethernet0 = """\
LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
-----------  ----------  --------------  ------------------  --------------  --------------
Ethernet0    ARISTA01T2  Ethernet1       None                172.16.137.56   SpineRouter
"""

show_interfaces_neighbor_expected_output_etp29 = """\
LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
-----------  ----------  --------------  ------------------  --------------  --------------
etp29        ARISTA01T1  Ethernet1       None                10.250.0.51     LeafRouter
"""

show_interfaces_neighbor_expected_output_t1_Ethernet1_1 = """\
LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
-----------  ----------  --------------  ------------------  --------------  --------------
Ethernet1/1  ARISTA01T2  Ethernet1       None                172.16.137.56   SpineRouter
"""

show_interfaces_portchannel_output = """\
Flags: A - active, I - inactive, Up - up, Dw - Down, N/A - not available,
       S - selected, D - deselected, * - not synced
  No.  Team Dev         Protocol     Ports
-----  ---------------  -----------  --------------
 0001  PortChannel0001  LACP(A)(Dw)  Ethernet112(D)
 0002  PortChannel0002  LACP(A)(Up)  Ethernet116(S)
 0003  PortChannel0003  LACP(A)(Up)  Ethernet120(S)
 0004  PortChannel0004  LACP(A)(Up)  N/A
 1001  PortChannel1001  N/A
"""

show_interfaces_portchannel_in_alias_mode_output = """\
Flags: A - active, I - inactive, Up - up, Dw - Down, N/A - not available,
       S - selected, D - deselected, * - not synced
  No.  Team Dev         Protocol     Ports
-----  ---------------  -----------  --------
 0001  PortChannel0001  LACP(A)(Dw)  etp29(D)
 0002  PortChannel0002  LACP(A)(Up)  etp30(S)
 0003  PortChannel0003  LACP(A)(Up)  etp31(S)
 0004  PortChannel0004  LACP(A)(Up)  N/A
 1001  PortChannel1001  N/A
"""

show_interfaces_switchport_status_output = """\
Interface        Mode
---------------  ------
Ethernet0        routed
Ethernet4        trunk
Ethernet8        routed
Ethernet12       routed
Ethernet16       trunk
Ethernet20       routed
Ethernet24       trunk
Ethernet28       trunk
Ethernet36       routed
Ethernet40       routed
Ethernet44       routed
Ethernet48       routed
Ethernet52       routed
Ethernet56       routed
Ethernet60       routed
Ethernet64       routed
Ethernet68       routed
Ethernet72       routed
Ethernet76       routed
Ethernet80       routed
Ethernet84       routed
Ethernet88       routed
Ethernet92       routed
Ethernet96       routed
Ethernet100      routed
Ethernet104      routed
Ethernet108      routed
Ethernet116      routed
Ethernet124      routed
PortChannel0001  routed
PortChannel0002  routed
PortChannel0003  routed
PortChannel0004  routed
PortChannel1001  trunk
"""

show_interfaces_switchport_config_output = """\
Interface        Mode    Untagged    Tagged
---------------  ------  ----------  --------
Ethernet0        routed
Ethernet4        trunk   1000
Ethernet8        routed  1000
Ethernet12       routed  1000
Ethernet16       trunk   1000
Ethernet20       routed
Ethernet24       trunk   2000
Ethernet28       trunk   2000
Ethernet36       routed
Ethernet40       routed
Ethernet44       routed
Ethernet48       routed
Ethernet52       routed
Ethernet56       routed
Ethernet60       routed
Ethernet64       routed
Ethernet68       routed
Ethernet72       routed
Ethernet76       routed
Ethernet80       routed
Ethernet84       routed
Ethernet88       routed
Ethernet92       routed
Ethernet96       routed
Ethernet100      routed
Ethernet104      routed
Ethernet108      routed
Ethernet116      routed
Ethernet124      routed
PortChannel0001  routed
PortChannel0002  routed
PortChannel0003  routed
PortChannel0004  routed
PortChannel1001  trunk               4000
"""

show_interfaces_switchport_config_in_alias_mode_output = """\
Interface        Mode    Untagged    Tagged
---------------  ------  ----------  --------
etp1             routed
etp2             trunk   1000
etp3             routed  1000
etp4             routed  1000
etp5             trunk   1000
etp6             routed
etp7             trunk   2000
etp8             trunk   2000
etp10            routed
etp11            routed
etp12            routed
etp13            routed
etp14            routed
etp15            routed
etp16            routed
etp17            routed
etp18            routed
etp19            routed
etp20            routed
etp21            routed
etp22            routed
etp23            routed
etp24            routed
etp25            routed
etp26            routed
etp27            routed
etp28            routed
etp30            routed
etp32            routed
PortChannel0001  routed
PortChannel0002  routed
PortChannel0003  routed
PortChannel0004  routed
PortChannel1001  trunk               4000
"""

intf_flap_expected_output_with_data = """\
Interface      Flap Count  Admin    Oper    Link Down TimeStamp(UTC)    Link Up TimeStamp(UTC)
-----------  ------------  -------  ------  --------------------------  ------------------------
Ethernet0               3  Up       Down    Sat Jan 17 00:04:42 2025    Sat Jan 18 00:08:42 2025
"""

intf_flap_expected_output_with_data_concise = """\
Interface    Flap Count    Admin    Oper     Link Down TimeStamp(UTC)    Link Up TimeStamp(UTC)
-----------  ------------  -------  -------  --------------------------  ------------------------
Ethernet4    Never         Unknown  Unknown  Never                       Never
"""

intf_flap_expected_output_all_data = """\
Interface    Flap Count    Admin    Oper     Link Down TimeStamp(UTC)    Link Up TimeStamp(UTC)
-----------  ------------  -------  -------  --------------------------  ------------------------
Ethernet0    3             Up       Down     Sat Jan 17 00:04:42 2025    Sat Jan 18 00:08:42 2025
Ethernet4    Never         Unknown  Unknown  Never                       Never
Ethernet8    Never         Unknown  Unknown  Never                       Never
Ethernet12   Never         Unknown  Unknown  Never                       Never
Ethernet16   7             Up       Up       Sat Jan 19 00:04:42 2025    Sat Jan 20 00:04:42 2025
Ethernet20   Never         Unknown  Unknown  Never                       Never
Ethernet24   Never         Up       Up       Never                       Never
Ethernet28   Never         Up       Up       Never                       Never
Ethernet32   Never         Up       Up       Never                       Never
Ethernet36   7             Up       Up       Never                       Sat Jan 20 00:04:42 2025
Ethernet40   Never         Unknown  Unknown  Never                       Never
Ethernet44   Never         Unknown  Unknown  Never                       Never
Ethernet48   Never         Unknown  Unknown  Never                       Never
Ethernet52   Never         Unknown  Unknown  Never                       Never
Ethernet56   Never         Unknown  Unknown  Never                       Never
Ethernet60   Never         Unknown  Unknown  Never                       Never
Ethernet64   Never         Unknown  Unknown  Never                       Never
Ethernet68   Never         Unknown  Unknown  Never                       Never
Ethernet72   Never         Unknown  Unknown  Never                       Never
Ethernet76   Never         Unknown  Unknown  Never                       Never
Ethernet80   Never         Unknown  Unknown  Never                       Never
Ethernet84   Never         Unknown  Unknown  Never                       Never
Ethernet88   Never         Unknown  Unknown  Never                       Never
Ethernet92   Never         Unknown  Unknown  Never                       Never
Ethernet96   Never         Unknown  Unknown  Never                       Never
Ethernet100  Never         Unknown  Unknown  Never                       Never
Ethernet104  Never         Unknown  Unknown  Never                       Never
Ethernet108  Never         Unknown  Unknown  Never                       Never
Ethernet112  Never         Up       Up       Never                       Never
Ethernet116  Never         Up       Up       Never                       Never
Ethernet120  Never         Up       Up       Never                       Never
Ethernet124  Never         Up       Up       Never                       Never
"""

intf_errors_Ethernet64 = """\
Port Errors                     Count  Last timestamp(UTC)
----------------------------  -------  ---------------------
code group error                    0  Never
crc rate                            0  Never
data unit crc error                 0  Never
data unit misalignment error        0  Never
data unit size                      0  Never
fec alignment loss                  0  Never
fec sync loss                       0  Never
high ber error                      0  Never
high ser error                      0  Never
mac local fault                    26  2025-01-17 18:40:56
mac remote fault                14483  2025-01-17 19:51:12
no rx reachability                  0  Never
oper error status                   2  2025-01-17 19:51:12
signal local error                  0  Never
"""

intf_errors_Ethernet16 = """\
Port Errors                     Count  Last timestamp(UTC)
----------------------------  -------  ---------------------
code group error                    0  Never
crc rate                            0  Never
data unit crc error                 0  Never
data unit misalignment error        0  Never
data unit size                      0  Never
fec alignment loss                  0  Never
fec sync loss                       0  Never
high ber error                      0  Never
high ser error                      0  Never
mac local fault                     0  Never
mac remote fault                    0  Never
no rx reachability                  0  Never
oper error status                   0  Never
signal local error                  0  Never
"""

intf_errors_Ethernet32 = """\
Port Errors                     Count  Last timestamp(UTC)
----------------------------  -------  ---------------------
code group error                    0  Never
crc rate                            0  Never
data unit crc error                 0  Never
data unit misalignment error        0  Never
data unit size                      0  Never
fec alignment loss                  0  Never
fec sync loss                       3  2025-01-16 13:45:20
high ber error                      1  2025-01-16 14:30:10
high ser error                      0  Never
mac local fault                     5  2025-01-16 12:05:34
mac remote fault                    0
no rx reachability                  0  Never
oper error status                   0  Never
signal local error                  0  Never
"""

intf_errors_Ethernet48 = """\
Port Errors                     Count  Last timestamp(UTC)
----------------------------  -------  ---------------------
code group error                    0  Never
crc rate                            0  Never
data unit crc error                 0  Never
data unit misalignment error        0  Never
data unit size                      0  Never
fec alignment loss                  0  Never
fec sync loss                       0  Never
high ber error                      0  Never
high ser error                      0  Never
mac local fault                     0
mac remote fault                    0
no rx reachability                  0  Never
oper error status                   0  Never
signal local error                  0  Never
"""

# PHY Signal expected outputs
phy_signal_all_options_output = """\
Interface: Ethernet0 (ASIC)
================================================================================
RX Signal Detect:    Current State    Changes    Last Change (UTC)
-------------------  ---------------  ---------  -------------------
Lane0:               T                5          2023-03-15 13:20:00
Lane1:               F                0          Never

FEC Alignment Lock:    Current State    Changes    Last Change (UTC)
---------------------  ---------------  ---------  -------------------
Lane0:                 T*               10         2023-03-15 13:20:00
Lane1:                 T                3          2023-03-15 13:20:00

Interface: Ethernet0 (System)
================================================================================
RX Signal Detect:    Current State    Changes    Last Change (UTC)
-------------------  ---------------  ---------  -------------------
Lane20:              T                2          2023-03-15 13:20:00
Lane21:              T                0          Never

FEC Alignment Lock: No data available

Interface: Ethernet0 (Line)
================================================================================
RX Signal Detect:    Current State    Changes    Last Change (UTC)
-------------------  ---------------  ---------  -------------------
Lane0:               T                0          Never
Lane1:               T                0          Never

FEC Alignment Lock: No data available

"""

phy_signal_no_data_output = """\
No PHY attribute data available for Ethernet4
Ensure 'counterpoll phy enable' has been run
"""

# PHY SERDES expected outputs
phy_serdes_all_options_output = """\
Interface: Ethernet0 (ASIC)
================================================================================
RX SNR:
--------------------------------------------------------------------------------
Lane:  0      1      2      3
SNR:   36697  35200  34500  36000

RX VGA:
--------------------------------------------------------------------------------
Lane:  0    1   2   3
VGA:   100  95  98  102

TX FIR Taps:
Lane    Tap0    Tap1
------  ------  ------
0       -10     5
1       -8      6

Interface: Ethernet0 (System)
================================================================================
RX SNR:
--------------------------------------------------------------------------------
Lane:  20     21
SNR:   29.13  29.95

RX VGA: No data available

TX FIR Taps: No data available

Interface: Ethernet0 (Line)
================================================================================
RX SNR:
--------------------------------------------------------------------------------
Lane:  0      1
SNR:   30.66  30.53

RX VGA: No data available

TX FIR Taps: No data available

"""

phy_serdes_no_data_output = """\
No PHY SERDES data available for Ethernet4
Ensure 'counterpoll phy enable' has been run
"""

# PHY Signal alias mode expected output
phy_signal_alias_mode_output = """\
Interface: etp1 (ASIC)
================================================================================
RX Signal Detect:    Current State    Changes    Last Change (UTC)
-------------------  ---------------  ---------  -------------------
Lane0:               T                5          2023-03-15 13:20:00
Lane1:               F                0          Never

Interface: etp1 (System)
================================================================================
RX Signal Detect:    Current State    Changes    Last Change (UTC)
-------------------  ---------------  ---------  -------------------
Lane20:              T                2          2023-03-15 13:20:00
Lane21:              T                0          Never

Interface: etp1 (Line)
================================================================================
RX Signal Detect:    Current State    Changes    Last Change (UTC)
-------------------  ---------------  ---------  -------------------
Lane0:               T                0          Never
Lane1:               T                0          Never

"""

# PHY SERDES alias mode expected output
phy_serdes_alias_mode_output = """\
Interface: etp1 (ASIC)
================================================================================
RX SNR:
--------------------------------------------------------------------------------
Lane:  0      1      2      3
SNR:   36697  35200  34500  36000

Interface: etp1 (System)
================================================================================
RX SNR:
--------------------------------------------------------------------------------
Lane:  20     21
SNR:   29.13  29.95

Interface: etp1 (Line)
================================================================================
RX SNR:
--------------------------------------------------------------------------------
Lane:  0      1
SNR:   30.66  30.53

"""


class TestInterfaces(object):
    @classmethod
    def setup_class(cls):
        print("SETUP")

    def test_show_interfaces(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"], [])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

    def test_show_interfaces_alias(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["alias"], [])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_interfaces_alias_output

    def test_show_interfaces_alias_Ethernet0(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["alias"], ["Ethernet0"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_interfaces_alias_Ethernet0_output

    def test_show_interfaces_alias_etp1(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(show.cli.commands["interfaces"].commands["alias"], ["etp1"])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_interfaces_alias_Ethernet0_output

    def test_show_interfaces_alias_invalid_name(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["alias"], ["Ethernet3"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Error: Invalid interface name Ethernet3" in result.output

    def test_add_remove_sys_mac_portchannel(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        with mock.patch.object(config, 'run_vtysh_command'):
            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["add"],
                ["PortChannel0001", "00:01:01:01:01:02"],
                obj=obj,
            )
            print(result.exit_code)
            print(result.output)
            assert result.exit_code == 0
            pc_table = obj['config_db'].get_table("PORTCHANNEL")
            assert pc_table["PortChannel0001"]['system_mac'] == "00:01:01:01:01:02"

            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["add"],
                ["PortChannel0001", "00:01:01:01:01:03"],
                obj=obj,
            )
            print(result.exit_code)
            print(result.output)
            assert result.exit_code == 0
            pc_table = obj['config_db'].get_table("PORTCHANNEL")
            assert pc_table["PortChannel0001"]['system_mac'] == "00:01:01:01:01:03"

            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["remove"],
                ["PortChannel0001", "00:01:01:01:01:02"],
                obj=obj,
            )
            print(result.exit_code)
            print(result.output)
            assert result.exit_code == 2
            pc_table = obj['config_db'].get_table("PORTCHANNEL")
            assert pc_table["PortChannel0001"]['system_mac'] == "00:01:01:01:01:03"

            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["remove"],
                ["PortChannel0001", "00:01:01:01:01:03"],
                obj=obj,
            )
            print(result.exit_code)
            print(result.output)
            assert result.exit_code == 0
            pc_table = obj['config_db'].get_table("PORTCHANNEL")
            assert 'system_mac' not in pc_table["PortChannel0001"]

    def test_invalid_multicast_sys_mac_portchannel(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        result = runner.invoke(
            config.config.commands["interface"].commands["sys-mac"].commands["add"],
            ["PortChannel0001", "01:01:01:01:01:02"],
            obj=obj,
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "System MAC address 01:01:01:01:01:02 is multicast, only unicast allowed." in result.output

    def test_invalid_sys_mac_portchannel(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        result = runner.invoke(
            config.config.commands["interface"].commands["sys-mac"].commands["add"],
            ["PortChannel0001", "00:01:01:01:01:"],
            obj=obj,
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "System MAC address 00:01:01:01:01: format is not valid." in result.output

    def test_sys_mac_no_evpn_es_does_not_call_vtysh(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        with mock.patch.object(config, 'run_vtysh_command') as mock_vtysh:
            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["add"],
                ["PortChannel0001", "00:01:01:01:01:03"],
                obj=obj,
            )

        assert result.exit_code == 0, result.output
        mock_vtysh.assert_not_called()
        pc_table = obj['config_db'].get_table("PORTCHANNEL")
        assert pc_table["PortChannel0001"]['system_mac'] == "00:01:01:01:01:03"

    def test_sys_mac_type3_programs_frr_before_config_db(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        db.cfgdb.set_entry("EVPN_ETHERNET_SEGMENT", "PortChannel0001", {
            "type": "TYPE_3_MAC_BASED",
            "esi": "AUTO",
            "df_pref": "32767",
        })

        with mock.patch.object(config, 'run_vtysh_command') as mock_vtysh:
            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["add"],
                ["PortChannel0001", "00:01:01:01:01:03"],
                obj=obj,
            )

        assert result.exit_code == 0, result.output
        mock_vtysh.assert_called_once()
        vtysh_cmd = mock_vtysh.call_args[0][0]
        assert "evpn mh es-id 0001" in vtysh_cmd
        assert "evpn mh es-sys-mac 00:01:01:01:01:03" in vtysh_cmd
        pc_table = obj['config_db'].get_table("PORTCHANNEL")
        assert pc_table["PortChannel0001"]['system_mac'] == "00:01:01:01:01:03"

    def test_sys_mac_frr_failure_does_not_update_config_db(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}
        db.cfgdb.set_entry("EVPN_ETHERNET_SEGMENT", "PortChannel0001", {
            "type": "TYPE_3_MAC_BASED",
            "esi": "AUTO",
            "df_pref": "32767",
        })

        def fail_vtysh(cmd, ctx):
            ctx.fail("vtysh failed")

        with mock.patch.object(config, 'run_vtysh_command', side_effect=fail_vtysh):
            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["add"],
                ["PortChannel0001", "00:01:01:01:01:03"],
                obj=obj,
            )

        assert result.exit_code != 0, result.output
        assert "vtysh failed" in result.output
        pc_table = obj['config_db'].get_table("PORTCHANNEL")
        assert pc_table["PortChannel0001"]['system_mac'] == "00:01:01:01:01:02"

    def test_sys_mac_config_db_failure_is_reported(self):
        runner = CliRunner()
        db = Db()
        obj = {'config_db': db.cfgdb}

        with mock.patch.object(config, 'run_vtysh_command') as mock_vtysh, \
                mock.patch.object(db.cfgdb, 'mod_entry', side_effect=ValueError("DB write failed")):
            result = runner.invoke(
                config.config.commands["interface"].commands["sys-mac"].commands["add"],
                ["PortChannel0001", "00:01:01:01:01:03"],
                obj=obj,
            )

        assert result.exit_code != 0, result.output
        mock_vtysh.assert_not_called()
        assert "Invalid ConfigDB" in result.output

    def test_show_interfaces_naming_mode_default(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["naming_mode"], [])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output.rstrip() == "default"

    def test_show_interfaces_naming_mode_alias(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(show.cli.commands["interfaces"].commands["naming_mode"], [])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output.rstrip() == "alias"

    def test_show_interfaces_neighbor_expected(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], [])
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_neighbor_expected_output

    def test_show_interfaces_neighbor_expected_t1(self, setup_t1_topo):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], [])
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_neighbor_expected_output_t1

    def test_show_interfaces_neighbor_expected_Ethernet112(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], ["Ethernet112"])
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_neighbor_expected_output_Ethernet112

    def test_show_interfaces_neighbor_expected_t1_Ethernet0(self, setup_t1_topo):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], ["Ethernet0"])
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_neighbor_expected_output_t1_Ethernet0

    def test_show_interfaces_neighbor_expected_etp29(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], ["etp29"])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_neighbor_expected_output_etp29

    def test_show_interfaces_neighbor_expected_t1_Ethernet1_1(self, setup_t1_topo):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], ["Ethernet1/1"])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_neighbor_expected_output_t1_Ethernet1_1

    def test_show_interfaces_neighbor_expected_Ethernet0(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["neighbor"].commands["expected"], ["Ethernet0"])
        print(result.exit_code)
        print(result.output)
        # traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output.rstrip() == "No neighbor information available for interface Ethernet0"

    def test_show_interfaces_portchannel(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["portchannel"], [])
        print(result.exit_code)
        print(result.output)
        traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_portchannel_output

    def test_show_interfaces_portchannel_in_alias_mode(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(show.cli.commands["interfaces"].commands["portchannel"], [])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        traceback.print_tb(result.exc_info[2])
        assert result.exit_code == 0
        assert result.output == show_interfaces_portchannel_in_alias_mode_output

    @mock.patch('sonic_py_common.multi_asic.get_port_table', mock.MagicMock(return_value={}))
    def test_supervisor_show_interfaces_alias_etp1_with_waring(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(show.cli.commands["interfaces"].commands["alias"], ["etp1"])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0

    @mock.patch('sonic_py_common.multi_asic.get_port_table', mock.MagicMock(return_value={}))
    @mock.patch('sonic_py_common.device_info.is_supervisor', mock.MagicMock(return_value=True))
    def test_supervisor_show_interfaces_alias_etp1_without_waring(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(show.cli.commands["interfaces"].commands["alias"], ["etp1"])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0

    def test_parse_interface_in_filter(self):
        intf_filter = "Ethernet0"
        intf_list = parse_interface_in_filter(intf_filter)
        assert len(intf_list) == 1
        assert intf_list[0] == "Ethernet0"
        intf_filter = "Ethernet1-3"
        intf_list = parse_interface_in_filter(intf_filter)
        assert len(intf_list) == 3
        assert intf_list == ["Ethernet1", "Ethernet2", "Ethernet3"]
        intf_filter = "Ethernet-BP10"
        intf_list = parse_interface_in_filter(intf_filter)
        assert len(intf_list) == 1
        assert intf_list[0] == "Ethernet-BP10"
        intf_filter = "Ethernet-BP10-12"
        intf_list = parse_interface_in_filter(intf_filter)
        assert len(intf_list) == 3
        assert intf_list == ["Ethernet-BP10", "Ethernet-BP11", "Ethernet-BP12"]
        # Malformed ranges must raise instead of being silently dropped
        for intf_filter in ["Ethernet320-Ethernet376", "Ethernet0-", "Ethernet0-foo",
                            "Eth0-3", "Ethernet-BP10-Ethernet-BP12",
                            # start of range greater than the end
                            "Ethernet8-4", "PortChannel10-2", "Ethernet-BP12-10"]:
            with pytest.raises(ValueError):
                parse_interface_in_filter(intf_filter)

    def test_show_interfaces_switchport_status(self):
        runner = CliRunner()
        db = Db()
        result = runner.invoke(
            config.config.commands["switchport"].commands["mode"], ["routed", "PortChannel0001"], obj=db)
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        result = runner.invoke(show.cli.commands["interfaces"].commands["switchport"].commands["status"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_interfaces_switchport_status_output

    def test_show_interfaces_switchport_config(self):
        runner = CliRunner()
        result = runner.invoke(show.cli.commands["interfaces"].commands["switchport"].commands["config"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_interfaces_switchport_config_output

    def test_show_interfaces_switchport_config_in_alias_mode(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(show.cli.commands["interfaces"].commands["switchport"].commands["config"])
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == show_interfaces_switchport_config_in_alias_mode_output

    def test_show_intf_flap_no_data(self):
        """Test case for an interface with no flap data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["flap"], ["Ethernet5"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 2

    def test_show_intf_flap_with_data(self):
        """Test case for an interface with valid flap data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["flap"], ["Ethernet0"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_flap_expected_output_with_data

    def test_show_intf_flap_with_data_concise(self):
        """Test case for an interface with valid flap data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["flap"], ["Ethernet4"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_flap_expected_output_with_data_concise

    def test_show_intf_flap_with_all_ports_data(self):
        """Test case for an interface with valid flap data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["flap"])
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_flap_expected_output_all_data

    def test_show_intf_errors_filled_data(self):
        """Test case for an interface with filled error data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["errors"], ["Ethernet64"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_errors_Ethernet64

    def test_show_intf_errors_empty_data(self):
        """Test case for an interface with no error data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["errors"], ["Ethernet16"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_errors_Ethernet16

    def test_show_intf_errors_partial_data(self):
        """Test case for an interface with partial error data."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["errors"], ["Ethernet32"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_errors_Ethernet32

    def test_show_intf_errors_default_values(self):
        """Test case for an interface with default values."""
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["errors"], ["Ethernet48"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == intf_errors_Ethernet48

    # PHY Signal Tests
    def test_phy_signal_no_options(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet0"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "At least one option must be specified" in result.output

    def test_phy_signal_invalid_interface(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Eth-invalid", "--rxsig"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid interface name" in result.output

    @mock.patch('show.interfaces.multi_asic.get_port_table')
    def test_phy_signal_not_in_port_map(self, mock_port_table):
        runner = CliRunner()
        # Use Ethernet100 which is NOT in COUNTERS_PORT_NAME_MAP
        mock_port_table.return_value = {'Ethernet100': {}}
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet100", "--rxsig"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert "No PHY attribute data available" in result.output

    def test_phy_signal_no_data(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet4", "--rxsig"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == phy_signal_no_data_output

    def test_phy_signal_all_options(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet0", "--rxsig", "--feclock"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == phy_signal_all_options_output

    def test_phy_signal_alias_mode(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["etp1", "--rxsig"]
        )
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == phy_signal_alias_mode_output

    def test_phy_signal_namespace(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet0", "--rxsig", "-n", ""]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

    # PHY SERDES Tests
    def test_phy_signal_rxlock_rxpcs(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet0", "--rxlock", "--rxpcs"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert "RX Lock Status:" in result.output
        assert "Lane0:" in result.output
        assert "PCS RX Link Status" in result.output

    def test_phy_signal_gearbox_sections(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-signal"],
            ["Ethernet0", "--rxsig", "--rxlock"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert "Interface: Ethernet0 (ASIC)" in result.output
        assert "Interface: Ethernet0 (System)" in result.output
        assert "Interface: Ethernet0 (Line)" in result.output
        assert "Lane20:" in result.output

    def test_phy_serdes_rxffe_pam4eye(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Ethernet0", "--rxffe", "--pam4eye"]
        )
        print(result.output)
        assert result.exit_code == 0
        assert "RX FFE Taps:" in result.output
        assert "PAM4 Eye Values:" in result.output
        assert "Upper Ht" in result.output
        assert "Interface: Ethernet0 (System)" in result.output
        assert "Interface: Ethernet0 (Line)" in result.output

    def test_phy_display_helpers_edge_cases(self):
        import show.interfaces as show_interfaces
        # Invalid JSON and missing data branches of the display helpers
        show_interfaces.display_phy_pam4_eye_attribute("PAM4 Eye Values", None)
        show_interfaces.display_phy_pam4_eye_attribute("PAM4 Eye Values", "not json")
        show_interfaces.display_phy_pam4_eye_attribute("PAM4 Eye Values", "{}")
        show_interfaces.display_phy_taps_attribute("RX FFE Taps", None)
        show_interfaces.display_phy_taps_attribute("RX FFE Taps", "not json")
        show_interfaces.display_phy_taps_attribute("RX FFE Taps", "{}")

    def test_phy_serdes_no_options(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Ethernet0"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "At least one option must be specified" in result.output

    def test_phy_serdes_invalid_interface(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Eth-invalid", "--snr"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code != 0
        assert "Invalid interface name" in result.output

    @mock.patch('show.interfaces.multi_asic.get_port_table')
    def test_phy_serdes_not_in_port_map(self, mock_port_table):
        runner = CliRunner()
        # Use Ethernet100 which is NOT in COUNTERS_PORT_NAME_MAP
        mock_port_table.return_value = {'Ethernet100': {}}
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Ethernet100", "--snr"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert "No PHY SERDES data available" in result.output

    def test_phy_serdes_no_data(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Ethernet4", "--snr"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == phy_serdes_no_data_output

    def test_phy_serdes_all_options(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Ethernet0", "--snr", "--rxvga", "--txfir"]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == phy_serdes_all_options_output

    def test_phy_serdes_alias_mode(self):
        runner = CliRunner()
        os.environ['SONIC_CLI_IFACE_MODE'] = "alias"
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["etp1", "--snr"]
        )
        os.environ['SONIC_CLI_IFACE_MODE'] = "default"
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0
        assert result.output == phy_serdes_alias_mode_output

    def test_phy_serdes_namespace(self):
        runner = CliRunner()
        result = runner.invoke(
            show.cli.commands["interfaces"].commands["phy-serdes"],
            ["Ethernet0", "--snr", "-n", ""]
        )
        print(result.exit_code)
        print(result.output)
        assert result.exit_code == 0

    @classmethod
    def teardown_class(cls):
        print("TEARDOWN")


class MockLabelPortDb:
    APPL_DB = 0

    def __init__(self, oper_status):
        self._oper_status = oper_status

    def get(self, dbid, key, field):
        if dbid == self.APPL_DB and field == 'oper_status':
            return self._oper_status.get(key)
        return None


def setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns,
                                oper_status_by_ns=None, multi_asic=False):
    namespaces = list(port_tables_by_ns.keys())
    oper_status_by_ns = oper_status_by_ns or {}
    asic_indexes = {'': 0}
    asic_indexes.update({namespace: index for index, namespace in enumerate(namespaces)})

    monkeypatch.setattr(interfaces_mod.device_info, 'get_platform_json_data', lambda: platform_data)
    monkeypatch.setattr(interfaces_mod.multi_asic, 'is_multi_asic', lambda: multi_asic)
    monkeypatch.setattr(interfaces_mod.multi_asic, 'get_namespace_list', lambda: namespaces)
    monkeypatch.setattr(interfaces_mod.multi_asic, 'get_asic_index_from_namespace',
                        lambda namespace: asic_indexes[namespace])
    monkeypatch.setattr(interfaces_mod.multi_asic, 'get_port_table',
                        lambda namespace=None, *, use_tcp: port_tables_by_ns[namespace])
    monkeypatch.setattr(interfaces_mod.multi_asic, 'connect_to_all_dbs_for_ns',
                        lambda namespace=None, *, use_tcp: MockLabelPortDb(oper_status_by_ns.get(namespace, {})))


def invoke_labelport_status():
    runner = CliRunner()
    return runner.invoke(
        show.cli.commands["interfaces"].commands["label-port"].commands["status"],
        []
    )


def expected_labelport_output(rows, lane_count=4):
    header = ['Label Port'] + [f'Lane {index + 1}' for index in range(lane_count)]
    return tabulate(rows, header, tablefmt="outline") + "\n"


class TestInterfacesLabelPortStatus(object):
    def test_basic_single_asic(self, monkeypatch):
        platform_data = {
            'label_port_lanes_mapping': {
                '1': ['0', '1', '2', '3'],
                '2': ['4', '5', '6', '7'],
            }
        }
        port_tables_by_ns = {
            '': {
                'Ethernet0': {'lanes': '0,1,2,3'},
                'Ethernet4': {'lanes': '4,5,6,7'},
            }
        }
        oper_status_by_ns = {
            '': {
                'PORT_TABLE:Ethernet0': 'up',
                'PORT_TABLE:Ethernet4': 'down',
            }
        }
        setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns, oper_status_by_ns)

        result = invoke_labelport_status()

        assert result.exit_code == 0
        assert result.output == expected_labelport_output([
            [1, 'Ethernet0(UP)', 'Ethernet0(UP)', 'Ethernet0(UP)', 'Ethernet0(UP)'],
            [2, 'Ethernet4(DOWN)', 'Ethernet4(DOWN)', 'Ethernet4(DOWN)', 'Ethernet4(DOWN)'],
        ])

    def test_basic_multi_asic(self, monkeypatch):
        platform_data = {
            'number_of_lanes_per_asic': 4,
            'label_port_lanes_mapping': {
                '1': ['0', '4', '8', '12'],
                '2': ['1', '5', '9', '13'],
            }
        }
        port_tables_by_ns = {
            'asic0': {'Ethernet0': {'lanes': '0'}, 'Ethernet1': {'lanes': '1'}},
            'asic1': {'Ethernet512': {'lanes': '0'}, 'Ethernet513': {'lanes': '1'}},
            'asic2': {'Ethernet1024': {'lanes': '0'}, 'Ethernet1025': {'lanes': '1'}},
            'asic3': {'Ethernet1536': {'lanes': '0'}, 'Ethernet1537': {'lanes': '1'}},
        }
        oper_status_by_ns = {
            namespace: {f'PORT_TABLE:{port}': 'up' for port in port_table}
            for namespace, port_table in port_tables_by_ns.items()
        }
        setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns,
                                    oper_status_by_ns, multi_asic=True)

        result = invoke_labelport_status()

        assert result.exit_code == 0
        assert result.output == expected_labelport_output([
            [1, 'Ethernet0|asic0(UP)', 'Ethernet512|asic1(UP)', 'Ethernet1024|asic2(UP)',
             'Ethernet1536|asic3(UP)'],
            [2, 'Ethernet1|asic0(UP)', 'Ethernet513|asic1(UP)', 'Ethernet1025|asic2(UP)',
             'Ethernet1537|asic3(UP)'],
        ])

    def test_mixed_splits_lane_positions_and_fanout(self, monkeypatch):
        platform_data = {
            'label_port_lanes_mapping': {
                '1': ['0', '1', '2', '3'],
                '2': ['4', '5', '6', '7'],
            }
        }
        port_tables_by_ns = {
            '': {
                'Ethernet0': {'lanes': '0,1,2,3'},
                'Ethernet4': {'lanes': '4,5'},
                'Ethernet6': {'lanes': '6'},
                'Ethernet7': {'lanes': '7'},
            }
        }
        oper_status_by_ns = {
            '': {
                'PORT_TABLE:Ethernet0': 'up',
                'PORT_TABLE:Ethernet4': 'down',
                'PORT_TABLE:Ethernet6': 'up',
                'PORT_TABLE:Ethernet7': 'up',
            }
        }
        setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns, oper_status_by_ns)

        result = invoke_labelport_status()

        assert result.exit_code == 0
        assert result.output == expected_labelport_output([
            [1, 'Ethernet0(UP)', 'Ethernet0(UP)', 'Ethernet0(UP)', 'Ethernet0(UP)'],
            [2, 'Ethernet4(DOWN)', 'Ethernet4(DOWN)', 'Ethernet6(UP)', 'Ethernet7(UP)'],
        ])
        assert result.output.count('Ethernet0(UP)') == 4
        assert result.output.count('Ethernet4(DOWN)') == 2
        assert result.output.count('Ethernet6(UP)') == 1
        assert result.output.count('Ethernet7(UP)') == 1

    def test_platform_json_read_error(self, monkeypatch):
        setup_labelport_status_test(monkeypatch, None, {'': {}})

        result = invoke_labelport_status()

        assert result.exit_code != 0
        assert "No platform data found" in result.output

    def test_missing_labelport_lanes_mapping(self, monkeypatch):
        setup_labelport_status_test(monkeypatch, {}, {'': {}})

        result = invoke_labelport_status()

        assert result.exit_code != 0
        assert "No Label-port mapping found in platform data" in result.output

    def test_multi_asic_missing_number_of_lanes_per_asic(self, monkeypatch):
        platform_data = {
            'label_port_lanes_mapping': {
                '1': ['0', '4', '8', '12'],
            }
        }
        port_tables_by_ns = {
            'asic0': {'Ethernet0': {'lanes': '0'}},
            'asic1': {'Ethernet512': {'lanes': '0'}},
        }
        setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns, multi_asic=True)

        result = invoke_labelport_status()

        assert result.exit_code != 0
        assert "No number of lanes per ASIC found in platform data" in result.output

    def test_multi_asic_one_asic_down(self, monkeypatch):
        platform_data = {
            'number_of_lanes_per_asic': 4,
            'label_port_lanes_mapping': {
                '1': ['0', '4', '8', '12'],
                '2': ['1', '5', '9', '13'],
            }
        }
        port_tables_by_ns = {
            'asic0': {'Ethernet0': {'lanes': '0'}, 'Ethernet1': {'lanes': '1'}},
            'asic1': {},
            'asic2': {'Ethernet1024': {'lanes': '0'}, 'Ethernet1025': {'lanes': '1'}},
            'asic3': {'Ethernet1536': {'lanes': '0'}, 'Ethernet1537': {'lanes': '1'}},
        }
        oper_status_by_ns = {
            namespace: {f'PORT_TABLE:{port}': 'up' for port in port_table}
            for namespace, port_table in port_tables_by_ns.items()
        }
        setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns,
                                    oper_status_by_ns, multi_asic=True)

        result = invoke_labelport_status()

        assert result.exit_code == 0
        assert result.output == expected_labelport_output([
            [1, 'Ethernet0|asic0(UP)', '-', 'Ethernet1024|asic2(UP)', 'Ethernet1536|asic3(UP)'],
            [2, 'Ethernet1|asic0(UP)', '-', 'Ethernet1025|asic2(UP)', 'Ethernet1537|asic3(UP)'],
        ])

    def test_missing_oper_status_displays_down(self, monkeypatch):
        platform_data = {
            'label_port_lanes_mapping': {
                '1': ['0', '1', '2', '3'],
            }
        }
        port_tables_by_ns = {
            '': {
                'Ethernet0': {'lanes': '0,1,2,3'},
            }
        }
        setup_labelport_status_test(monkeypatch, platform_data, port_tables_by_ns)

        result = invoke_labelport_status()

        assert result.exit_code == 0
        assert result.output == expected_labelport_output([
            [1, 'Ethernet0(DOWN)', 'Ethernet0(DOWN)', 'Ethernet0(DOWN)', 'Ethernet0(DOWN)'],
        ])
