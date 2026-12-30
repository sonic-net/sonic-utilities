# SONiC Command Line Interface Guide

## Table of Contents

* [Document History](#document-history)
* [Introduction](#introduction)
* [Basic Tasks](#basic-tasks)
  * [SSH Login](#ssh-login)
  * [Show Management Interface](#show-management-interface)
  * [Configuring Management Interface](#configuring-management-interface)
* [Getting Help](#getting-help)
  * [Help for Config Commands](#help-for-config-commands)
  * [Help for Show Commands](#help-for-show-commands)
* [Basic Show Commands](#basic-show-commands)
  * [Show Versions](#show-versions)
  * [Show System Status](#show-system-status)
  * [Show Hardware Platform](#show-hardware-platform)
    * [Transceivers](#transceivers)
* [AAA & TACACS+](#aaa--tacacs)
  * [AAA](#aaa)
    * [AAA show commands](#aaa-show-commands)
    * [AAA config commands](#aaa-config-commands)
  * [TACACS+](#tacacs)
    * [TACACS+ show commands](#tacacs-show-commands)
    * [TACACS+ config commands](#tacacs-config-commands)
* [ACL](#acl)
  * [ACL show commands](#acl-show-commands)
  * [ACL config commands](#acl-config-commands)
* [ARP & NDP](#arp--ndp)
  * [ARP show commands](#arp-show-commands)
  * [NDP show commands](#ndp-show-commands)
  * [ARP clear commands](#arp-clear-commands)
  * [NDP clear commands](#ndp-clear-commands)
* [ASIC SDK health event](#asic-sdk-health-event)
  * [ASIC SDK health event config commands](#asic-sdk-health-event-config-commands)
  * [ASIC SDK health event show commands](#asic-sdk-health-event-show-commands)
  * [ASIC SDK health event clear commands](#asic-sdk-health-event-clear-commands)
* [BMC](#bmc)
  * [BMC config commands](#bmc-config-commands)
  * [BMC chassis module commands](#bmc-chassis-module-commands)
* [BFD](#bfd)
  * [BFD show commands](#bfd-show-commands)
* [BGP](#bgp)
  * [BGP show commands](#bgp-show-commands)
  * [BGP config commands](#bgp-config-commands)
* [Console](#console)
  * [Console show commands](#console-show-commands)
  * [Console config commands](#console-config-commands)
  * [Console connect commands](#console-connect-commands)
  * [Console clear commands](#console-clear-commands)
  * [Console mirror commands](#console-mirror-commands)
  * [DPU serial console utility](#dpu-serial-console-utility)
* [CRM](#crm)
  * [CRM show commands](#crm-show-commands)
* [CMIS firmware upgrade](#cmis-firmware-upgrade)
  * [CMIS firmware version show commands](#cmis-firmware-version-show-commands)
  * [CMIS firmware upgrade commands](#cmis-firmware-upgrade-commands)
  * [CMIS firmware target mode commands](#cmis-firmware-target-mode-commands)
* [CMIS debug](#cmis-debug)
* [CMIS debug loopback](#cmis-debug-loopback)
* [CMIS debug loopback-capability](#cmis-debug-loopback-capability)
* [CMIS debug loopback-status](#cmis-debug-loopback-status)
* [CMIS debug rx-output](#cmis-debug-rx-output)
* [CMIS debug tx-output](#cmis-debug-tx-output)
* [DHCP Relay](#dhcp-relay)
  * [DHCP Relay show commands](#dhcp-relay-show-commands)
  * [DHCP Relay clear commands](#dhcp-relay-clear-commands)
  * [DHCP Relay config commands](#dhcp-relay-config-commands)
* [DHCP Server](#dhcp-server)
  * [DHCP Server show commands](#dhcp-server-show-commands)
  * [DHCP Server config commands](#dhcp-server-config-commands)
* [Drop Counters](#drop-counters)
  * [Drop Counter show commands](#drop-counters-show-commands)
  * [Drop Counter config commands](#drop-counters-config-commands)
  * [Drop Counter clear commands](#drop-counters-clear-commands)
* [Dynamic Buffer Management](#dynamic-buffer-management)
  * [Configuration commands](#configuration-commands)
  * [Show commands](#show-commands)
* [ECN](#ecn)
  * [ECN show commands](#ecn-show-commands)
  * [ECN config commands](#ecn-config-commands)
* [EVPN-MH](#evpn-mh)
  * [EVPN-MH config commands](#evpn-mh-config-commands)
  * [EVPN-MH show commands](#evpn-mh-show-commands)
* [Fabric](#fabric)
  * [Fabric config commands](#fabric-config-commands)
* [Feature](#feature)
  * [Feature show commands](#feature-show-commands)
  * [Feature config commands](#feature-config-commands)
* [Fine Grained Next Hop Group (FGNHG)](#fine-grained-next-hop-group-fgnhg)
  * [FGNHG show commands](#fgnhg-show-commands)
* [Flow Counters](#flow-counters)
  * [Flow Counters show commands](#flow-counters-show-commands)
  * [Flow Counters clear commands](#flow-counters-clear-commands)
  * [Flow Counters config commands](#flow-counters-config-commands)
* [Gearbox](#gearbox)
  * [Gearbox show commands](#gearbox-show-commands)
* [Hash](#hash)
  * [Hash show commands](#hash-show-commands)
  * [Hash config commands](#hash-config-commands)
* [ICMP](#icmp)
  * [ICMP show commands](#icmp-show-commands)
  * [ICMP clear commands](#icmp-clear-commands)
* [Interfaces](#interfaces)
  * [Interface Show Commands](#interface-show-commands)
  * [Interface Config Commands](#interface-config-commands)
    * [IPv6 ND config commands](#ipv6-nd-config-commands)
* [Interface Naming Mode](#interface-naming-mode)
  * [Interface naming mode show commands](#interface-naming-mode-show-commands)
  * [Interface naming mode config commands](#interface-naming-mode-config-commands)
 * [Interface Vrf binding](#interface-vrf-binding)
  * [Interface vrf bind & unbind config commands](#interface-vrf-bind--unbind-config-commands)
  * [Interface vrf binding show commands](#interface-vrf-binding-show-commands)
* [IP / IPv6](#ip--ipv6)
  * [IP show commands](#ip-show-commands)
  * [IPv6 show commands](#ipv6-show-commands)
    * [IPv6 ND show commands](#ipv6-nd-show-commands)
* [IPv6 Link Local](#ipv6-link-local)
  * [IPv6 Link Local config commands](#ipv6-link-local-config-commands)
  * [IPv6 Link Local show commands](#ipv6-link-local-show-commands)
* [Kubernetes](#Kubernetes)
  * [Kubernetes show commands](#Kubernetes-show-commands)
  * [Kubernetes config commands](#Kubernetes-config-commands)
* [Linux Kernel Dump](#linux-kernel-dump)
  * [Linux Kernel Dump show commands](#Linux-Kernel-Dump-show-commands)
  * [Linux Kernel Dump config commands](#Linux-Kernel-Dump-config-commands)
* [LDAP](#LDAP)
  * [show LDAP global commands](#LDAP-global-show-commands)
  * [LDAP global config commands](#LDAP-global-config-commands)
  * [show LDAP server commands](#LDAP-server-show-commands)
  * [LDAP server config commands](#LDAP-server-config-commands)
* [LLR](#llr)
  * [LLR show commands](#llr-show-commands)
  * [LLR config commands](#llr-config-commands)
  * [LLR clear commands](#llr-clear-commands)
* [LLDP](#lldp)
  * [LLDP show commands](#lldp-show-commands)
* [Loading, Reloading And Saving Configuration](#loading-reloading-and-saving-configuration)
  * [Loading configuration from JSON file](#loading-configuration-from-json-file)
  * [Loading configuration from minigraph (XML) file](#loading-configuration-from-minigraph-xml-file)
  * [Reloading Configuration](#reloading-configuration)
  * [Loading Management Configuration](#loading-management-configuration)
  * [Saving Configuration to a File for Persistence](#saving-configuration-to-a-file-for-persistence)
 * [Loopback Interfaces](#loopback-interfaces)
  * [Loopback show commands](#loopback-show-commands)
  * [Loopback config commands](#loopback-config-commands)
* [VRF Configuration](#vrf-configuration)
  * [VRF show commands](#vrf-show-commands)
  * [VRF config commands](#vrf-config-commands)
* [Management VRF](#Management-VRF)
  * [Management VRF Show commands](#management-vrf-show-commands)
  * [Management VRF Config commands](#management-vrf-config-commands)
* [Mirroring](#mirroring)
  * [Mirroring Show commands](#mirroring-show-commands)
  * [Mirroring Config commands](#mirroring-config-commands)
* [Muxcable](#muxcable)
  * [Muxcable Show commands](#muxcable-show-commands)
  * [Muxcable Config commands](#muxcable-config-commands)
* [MMU](#mmu)
  * [MMU Show commands](#mmu-show-commands)
  * [NAT Config commands](#mmu-config-commands)
* [NAT](#nat)
  * [NAT Show commands](#nat-show-commands)
  * [NAT Config commands](#nat-config-commands)
  * [NAT Clear commands](#nat-clear-commands)
* [NTP](#ntp)
  * [NTP show commands](#ntp-show-commands)
  * [NTP config commands](#ntp-config-commands)
* [NVGRE](#nvgre)
  * [NVGRE show commands](#nvgre-show-commands)
  * [NVGRE config commands](#nvgre-config-commands)
* [Orchagent](#orchagent)
  * [Orchagent show commands](#orchagent-show-commands)
  * [Orchagent clear commands](#orchagent-clear-commands)
* [PBH](#pbh)
  * [PBH show commands](#pbh-show-commands)
  * [PBH config commands](#pbh-config-commands)
* [PFC Watchdog Commands](#pfc-watchdog-commands)
* [Platform Component Firmware](#platform-component-firmware)
  * [Platform Component Firmware show commands](#platform-component-firmware-show-commands)
  * [Platform Component Firmware config commands](#platform-component-firmware-config-commands)
  * [Platform Component Firmware vendor specific behaviour](#platform-component-firmware-vendor-specific-behaviour)
* [Platform Security UEFI](#platform-security-uefi)
  * [UEFI show commands](#uefi-show-commands)
  * [UEFI config commands](#uefi-config-commands)
* [Platform Specific Commands](#platform-specific-commands)
  * [Mellanox Platform Specific Commands](#mellanox-platform-specific-commands)
* [PINS](#pins-show commands)
* [PortChannels](#portchannels)
  * [PortChannel Show commands](#portchannel-show-commands)
  * [PortChannel Config commands](#portchannel-config-commands)
  * [Bridge-port protection](#bridge-port-protection)
* [Packet Trimming](#packet-trimming)
  * [Packet Trimming Show commands](#packet-trimming-show-commands)
  * [Packet Trimming Config commands](#packet-trimming-config-commands)
* [QoS](#qos)
  * [QoS Show commands](#qos-show-commands)
    * [PFC](#pfc)
    * [Queue And Priority-Group](#queue-and-priority-group)
    * [Buffer Pool](#buffer-pool)
  * [QoS config commands](#qos-config-commands)
* [Radius](#radius)
  * [Radius show commands](#show-radius-commands)
  * [Radius config commands](#Radius-config-commands)
* [SAG MAC](#sag-mac)
  * [SAG MAC config commands](#SAG-MAC-config-commands)
  * [SAG MAC show commands](#SAG-MAC-show-commands)
* [Switch](#switch)
  * [Switch Show commands](#switch-show-commands)
  * [Switch Clear commands](#switch-clear-commands)
* [sFlow](#sflow)
  * [sFlow Show commands](#sflow-show-commands)
  * [sFlow Config commands](#sflow-config-commands)
* [SED](#sed)
  * [SED Config commands](#sed-config-commands)
  * [SED Erase command](#sed-erase-command)
* [SNMP](#snmp)
  * [SNMP Show commands](#snmp-show-commands)
  * [SNMP Config commands](#snmp-config-commands)
* [Startup & Running Configuration](#startup--running-configuration)
  * [Startup Configuration](#startup-configuration)
  * [Running Configuration](#running-configuration)
* [Static routing](#static-routing)
* [Subinterfaces](#subinterfaces)
  * [Subinterfaces Show Commands](#subinterfaces-show-commands)
  * [Subinterfaces Config Commands](#subinterfaces-config-commands)
  * [Switchport Modes](#switchport-modes)
  * [Switchport Modes Config Commands](#switchportmodes-config-commands)
* [Syslog](#syslog)
  * [Syslog show commands](#syslog-show-commands)
  * [Syslog config commands](#syslog-config-commands)
* [System State](#system-state)
  * [Processes](#processes)
  * [Services & Memory](#services--memory)
* [System-Health](#System-Health)
* [VLAN & FDB](#vlan--fdb)
  * [VLAN](#vlan)
    * [VLAN show commands](#vlan-show-commands)
    * [VLAN Config commands](#vlan-config-commands)
  * [FDB](#fdb)
    * [FDB show commands](#fdb-show-commands)
    * [FDB config commands](#fdb-config-commands)
* [VxLAN & Vnet](#vxlan--vnet)
  * [VxLAN](#vxlan)
    * [VxLAN show commands](#vxlan-show-commands)
    * [VxLAN config commands](#vxlan-config-commands)
  * [Vnet](#vnet)
    * [Vnet show commands](#vnet-show-commands)
    * [Vnet config commands](#vnet-config-commands)
* [Warm Reboot](#warm-reboot)
* [Warm Restart](#warm-restart)
  * [Warm Restart show commands](#warm-restart-show-commands)
  * [Warm Restart Config commands](#warm-restart-config-commands)
* [Watermark](#watermark)
  * [Watermark Show commands](#watermark-show-commands)
  * [Watermark Config commands](#watermark-config-commands)
* [Software Installation and Management](#software-installation-and-management)
  * [SONiC Package Manager](#sonic-package-manager)
  * [SONiC Installer](#sonic-installer)
* [Troubleshooting Commands](#troubleshooting-commands)
  * [Debug Dumps](#debug-dumps)
  * [Event Driven Techsupport Invocation](#event-driven-techsupport-invocation)
* [Routing Stack](#routing-stack)
* [ZTP Configuration And Show Commands](#ztp-configuration-and-show-commands)
  * [ZTP show commands](#ztp-show-commands)
  * [ZTP configuration commands](#ztp-configuration-commands)
* [MACsec Commands](#macsec-commands)
  * [MACsec config command](#macsec-config-command)
  * [MACsec show command](#macsec-show-command)
  * [MACsec clear command](#macsec-clear-command)
* [SFP Utilities Commands](#sfp-utilities-commands)
  * [SFP Utilities show commands](#sfp-utilities-show-commands)
  * [SFP Utilities read command](#sfp-utilities-read-command)
  * [SFP Utilities write command](#sfp-utilities-write-command)
* [CPO Utilities Commands](#cpo-utilities-commands)
  * [CPO Utilities show commands](#cpo-utilities-show-commands)
  * [CPO Utilities config commands](#cpo-utilities-config-commands)
  * [CPO Utilities EEPROM commands](#cpo-utilities-eeprom-commands)
  * [CPO Utilities firmware commands](#cpo-utilities-firmware-commands)
* [Static DNS Commands](#static-dns-commands)
  * [Static DNS config command](#static-dns-config-command)
  * [Static DNS show command](#static-dns-show-command)
* [Wake-on-LAN Commands](#wake-on-lan-commands)
  * [Send Wake-on-LAN Magic Packet command](#send-wake-on-lan-magic-packet-command)
* [Banner Commands](#banner-commands)
  * [Banner config commands](#banner-config-commands)
  * [Banner show command](#banner-show-command)
* [Memory Statistics Commands](#memory-statistics-commands)
  * [Overview](#overview)
  * [Memory Statistics Config Commands](#memory-statistics-config-commands)
    * [Enable/Disable Memory Statistics Monitoring](#enabledisable-memory-statistics-monitoring)
    * [Set the Frequency of Memory Data Collection](#set-the-frequency-of-memory-data-collection)
    * [Adjust the Data Retention Period](#adjust-the-data-retention-period)
  * [Memory Statistics Show Commands](#memory-statistics-show-commands)
    * [Default Historical Memory Statistics](#default-historical-memory-statistics)
    * [Historical Memory Statistics for Last 10 Days](#historical-memory-statistics-for-last-10-days)
    * [Historical Memory Statistics for Last 100 Minutes](#historical-memory-statistics-for-last-100-minutes)
    * [Historical Memory Statistics for Last 3 Hours](#historical-memory-statistics-for-last-3-hours)
    * [Historical Memory Statistics for Specific Metric (Used Memory)](#historical-memory-statistics-for-specific-metric-used-memory)
    * [View Memory Statistics Configuration](#view-memory-statistics-configuration)
* [CoPP Commands](#copp-commands)
  * [Overview](#overview)
  * [CoPP show commands](#copp-show-commands)
## Document History

| Version | Modification Date | Details |
| --- | --- | --- |
| v13 | Nov-12-2026 | Add platform security UEFI show and config commands |
| v12 | Jul-16-2026 | Add console mirror commands |
| v11 | May-13-2026 | Add multi-ASIC namespace support for `config vrf` and `sonic-clear flowcnt-trap` |
| v10 | Mar-07-2026 | Update VxLAN and Vnet command reference for namespace-aware multi-ASIC behavior |
| v9 | Sep-19-2024 | Add DPU serial console utility |
| v8 | Oct-09-2023 | Add CMIS firmware upgrade commands |
| v7 | Jun-22-2023 | Add static DNS show and config commands |
| v6 | May-06-2021 | Add SNMP show and config commands |
| v5 | Nov-05-2020 | Add document for console commands |
| v4 | Oct-17-2019 | Unify usage statements and other formatting; Replace tabs with spaces; Modify heading sizes; Fix spelling, grammar and other errors; Fix organization of new commands |
| v3 | Jun-26-2019 | Update based on 201904 (build#19) release, "config interface" command changes related to interfacename order, FRR/Quagga show command changes, platform specific changes, ACL show changes and few formatting changes |
| v2 | Apr-22-2019 | CLI Guide for SONiC 201811 version (build#32) with complete "config" command set |
| v1 | Mar-23-2019 | Initial version of CLI Guide with minimal command set |

## Introduction
SONiC is an open source network operating system based on Linux that runs on switches from multiple vendors and ASICs. SONiC offers a full-suite of network functionality, like BGP and RDMA, that has been production-hardened in the data centers of some of the largest cloud-service providers. It offers teams the flexibility to create the network solutions they need while leveraging the collective strength of a large ecosystem and community.

SONiC software shall be loaded in these [supported devices](https://github.com/sonic-net/SONiC/wiki/Supported-Devices-and-Platforms) and this CLI guide shall be used to configure the devices as well as to display the configuration, state and status.

Follow the [Quick Start Guide](https://github.com/sonic-net/SONiC/wiki/Quick-Start) to boot the device in ONIE mode, install the SONiC software using the steps specified in the document and login to the device using the default username and password.

After logging into the device, SONiC software can be configured in following three methods.
  1. Command Line Interface (CLI)
  2. [config_db.json](https://github.com/sonic-net/SONiC/wiki/Configuration)
  3. [minigraph.xml](https://github.com/sonic-net/SONiC/wiki/Configuration-with-Minigraph-(~Sep-2017))

This document explains the first method and gives the complete list of commands that are supported in SONiC 201904 version (build#19).
All the configuration commands need root privileges to execute them. Note that show commands can be executed by all users without the root privileges.
Root privileges can be obtained either by using "sudo" keyword in front of all config commands, or by going to root prompt using "sudo -i".
Note that all commands are case sensitive.

- Example:
  ```
  admin@sonic:~$ sudo config aaa authentication login tacacs+

  OR

  admin@sonic:~$ sudo -i
  root@sonic:~#  config aaa authentication login tacacs+
  ```

Note that the command list given in this document is just a subset of all possible configurations in SONiC.
Please follow config_db.json based configuration for the complete list of configuration options.

**Scope of this Document**

It is assumed that all configuration commands start with the keyword “config” as prefix.
Any other scripts/utilities/commands  that need user configuration control are wrapped as sub-commands under the “config” command.
The direct scripts/utilities/commands (examples given below) that are not wrapped under the "config" command are not in the scope of this document.
  1. acl_loader – This script is already wrapped inside “config acl” command; i.e. any ACL configuration that user is allowed to do is already part of “config acl” command; users are not expected to use the acl_loader script directly and hence this document need not explain the “acl_loader” script.
  2. crm – this command is not explained in this document.
  3. sonic-clear, sfputil, etc., This document does not explain these scripts also.

Exception: the `crm show resources` command family is documented in the [CRM](#crm) section.

## Basic Tasks

This section covers the basic configurations related to the following:
  1. [SSH login](#SSH-Login)
  2. [Configuring the Management Interface](#Configuring-Management-Interface)

### SSH Login

All SONiC devices support both the serial console based login and the SSH based login by default.
The default credential (if not modified at image build time) for login is `admin/YourPaSsWoRd`.
In case of SSH login, users can login to the management interface (eth0) IP address after configuring the same using serial console.
Refer the following section for configuring the IP address for management interface.

- Example:
  ```
  At Console:
  Debian GNU/Linux 9 sonic ttyS1

  sonic login: admin
  Password: YourPaSsWoRd

  SSH from any remote server to sonic can be done by connecting to SONiC IP
  user@debug:~$ ssh admin@sonic_ip_address(or SONIC DNS Name)
  admin@sonic's password:
  ```

By default, login takes the user to the default prompt from which all the show commands can be executed.

Go Back To [Beginning of the document](#) or [Beginning of this section](#basic-tasks)

### Show Management Interface

Please check [show ip interfaces](#show-ip-interfaces)

### Configuring Management Interface

The management interface (eth0) in SONiC is configured (by default) to use DHCP client to get the IP address from the DHCP server. Connect the management interface to the same network in which your DHCP server is connected and get the IP address from DHCP server.
The IP address received from DHCP server can be verified using the `/sbin/ifconfig eth0` Linux command.

SONiC provides a CLI to configure the static IP for the management interface. There are few ways by which a static IP address can be configured for the management interface.
  1. Use the `config interface ip add eth0` command.
  - Example:
    ```
    admin@sonic:~$ sudo config interface ip add eth0 20.11.12.13/24 20.11.12.254
    ```
  2. Use config_db.json and configure the MGMT_INTERFACE key with the appropriate values. Refer [here](https://github.com/sonic-net/SONiC/wiki/Configuration#Management-Interface)
  3. Use minigraph.xml and configure "ManagementIPInterfaces" tag inside "DpgDesc" tag as given at the [page](https://github.com/sonic-net/SONiC/wiki/Configuration-with-Minigraph-(~Sep-2017))

Once the IP address is configured, the same can be verified using either `show management_interface address` command or the `/sbin/ifconfig eth0` linux command.
Users can SSH login to this management interface IP address from their management network.

- Example:
  ```
  admin@sonic:~$ /sbin/ifconfig eth0
  eth0: flags=4163<UP,BROADCAST,RUNNING,MULTICAST>  mtu 1500
        inet 10.11.11.13  netmask 255.255.255.0  broadcast 10.11.12.255
  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#basic-tasks)

## Getting Help

Subsections:
  1. [Help for Config Commands](#help-for-config-commands)
  2. [Help for Show Commands](#help-for-show-commands)
  3. [Show Versions](#Show-Versions)
  4. [Show System Status](#Show-System-Status)
  5. [Show Hardware Platform](#Show-Hardware-Platform)

### Help for Config Commands

All commands have in-built help that aids the user in understanding the command as well as the possible sub-commands and options.
"--help" can be used at any level of the command; i.e. it can be used at the command level, or sub-command level or at argument level. The in-built help will display the available possibilities corresponding to that particular command/sub-command.

**config --help**

This command lists all the possible configuration commands at the top level.

- Usage:
  ```
  config --help
  ```

- Example:
  ```
  admin@sonic:~$ config --help
  Usage: config [OPTIONS] COMMAND [ARGS]
  SONiC command line - 'config' command

  Options:
    --help  Show this message and exit.

  Commands:
    aaa                    AAA command line
    acl                    ACL-related configuration tasks
    bgp                    BGP-related configuration tasks
    ecn                    ECN-related configuration tasks
    feature                Modify configuration of features
    hostname               Change device hostname without impacting traffic
    interface              Interface-related configuration tasks
    interface_naming_mode  Modify interface naming mode for interacting...
    kubernetes             Kubernetes server related configuration
    load                   Import a previous saved config DB dump file.
    load_mgmt_config       Reconfigure hostname and mgmt interface based...
    load_minigraph         Reconfigure based on minigraph.
    loopback               Loopback-related configuration tasks.
    mirror_session
    nat                    NAT-related configuration tasks
    platform               Platform-related configuration tasks
    portchannel
    qos
    reload                 Clear current configuration and import a...
    route                  route-related configuration tasks
    save                   Export current config DB to a file on disk.
    tacacs                 TACACS+ server configuration
    vlan                   VLAN-related configuration tasks
    vrf                    VRF-related configuration tasks
    warm_restart           warm_restart-related configuration tasks
    watermark              Configure watermark
  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#getting-help)

### Help For Show Commands

**show help**

This command displays the full list of show commands available in the software; the output of each of those show commands can be used to analyze, debug or troubleshoot the network node.

- Usage:
  ```
  show (-?|-h|--help)
  ```

- Example:
  ```
  admin@sonic:~$ show -?
  Usage: show [OPTIONS] COMMAND [ARGS]...
    SONiC command line - 'show' command

  Options:
    -?, -h, --help  Show this message and exit.

  Commands:
    aaa                   Show AAA configuration
    acl                   Show ACL related information
    arp                   Show IP ARP table
    buffer_pool           Show details of the Buffer-pools
    clock                 Show date and time
    ecn                   Show ECN configuration
    environment           Show environmentals (voltages, fans, temps)
    feature               Show feature status
    icmp                  Show icmp-offload information
    interfaces            Show details of the network interfaces
    ip                    Show IP (IPv4) commands
    ipv6                  Show IPv6 commands
    kubernetes            Show kubernetes commands
    line                  Show all /dev/ttyUSB lines and their info
    lldp                  Show LLDP information
    logging               Show system log
    mac                   Show MAC (FDB) entries
    mirror_session        Show existing everflow sessions
    mmu                   Show mmu configuration
    muxcable              Show muxcable information
    nat                   Show details of the nat
    ndp                   Show IPv6 Neighbour table
    ntp                   Show NTP information
    pfc                   Show details of the priority-flow-control...
    platform              Show platform-specific hardware info
    priority-group        Show details of the PGs
    processes             Show process information
    queue                 Show details of the queues
    reboot-cause          Show cause of most recent reboot
    route-map             Show route-map
    runningconfiguration  Show current running configuration...
    services              Show all daemon services
    startupconfiguration  Show startup configuration information
    subinterfaces         Show details of the sub port interfaces
    system-memory         Show memory information
    tacacs                Show TACACS+ configuration
    techsupport           Gather information for troubleshooting
    uptime                Show system uptime
    users                 Show users
    version               Show version information
    vlan                  Show VLAN information
    vrf                   Show vrf config
    warm_restart          Show warm restart configuration and state
    watermark             Show details of watermark
  ```

The same syntax applies to all subgroups of `show` which themselves contain subcommands, and subcommands which accept options/arguments.

Some `show` commands that wrap FRR's CLI (currently `show ip route` and
`show ipv6 route`) provide enhanced help and TAB completion sourced live
from FRR. Their `-h`/`--help` output lists the subcommands FRR actually
supports, and shell TAB completion offers the same set as you type.

- Example:
  ```
  admin@sonic:~$ show interfaces -?

    Show details of the network interfaces

  Options:
    -?, -h, --help  Show this message and exit.

  Commands:
    counters       Show interface counters
    description    Show interface status, protocol and...
    fec            Show interface fec information
    link-training  Show interface link-training information
    naming_mode    Show interface naming_mode status
    neighbor       Show neighbor related information
    portchannel    Show PortChannel information
    status         Show Interface status information
    tpid           Show Interface tpid information
    transceiver    Show SFP Transceiver information
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#getting-help)

## Basic Show Commands

Subsections:
  1. [Show Versions](#Show-Versions)
  2. [Show System Status](#Show-System-Status)
  3. [Show Hardware Platform](#Show-Hardware-Platform)

### Show Versions

**show version**

This command displays software component versions of the currently running SONiC image. This includes the SONiC image version as well as Docker image versions.
This command displays relevant information as the SONiC and Linux kernel version being utilized, as well as the ID of the commit used to build the SONiC image. The second section of the output displays the various docker images and their associated IDs.

- Usage:
  ```
  show version
  ```

- Example:
  ```
  admin@sonic:~$ show version
  SONiC Software Version: SONiC.HEAD.32-21ea29a
  Distribution: Debian 9.8
  Kernel: 4.9.0-8-amd64
  Build commit: 21ea29a
  Build date: Fri Mar 22 01:55:48 UTC 2019
  Built by: johnar@jenkins-worker-4

  Platform: x86_64-mlnx_msn2700-r0
  HwSKU: Mellanox-SN2700
  ASIC: mellanox
  ASIC Count: 1
  Serial Number: MT1822K07815
  Model Number: MSN2700-CS2FO
  Hardware Rev: A1
  Uptime: 14:40:15 up 3 min,  1 user,  load average: 1.26, 1.45, 0.66
  Date: Fri 22 Mar 2019 14:40:15

  Docker images:
  REPOSITORY                 TAG                 IMAGE ID            SIZE
  docker-syncd-brcm          HEAD.32-21ea29a     434240daff6e        362MB
  docker-syncd-brcm          latest              434240daff6e        362MB
  docker-orchagent-brcm      HEAD.32-21ea29a     e4f9c4631025        287MB
  docker-orchagent-brcm      latest              e4f9c4631025        287MB
  docker-nat                 HEAD.32-21ea29a     46075edc1c69        305MB
  docker-nat                 latest              46075edc1c69        305MB
  docker-lldp-sv2            HEAD.32-21ea29a     9681bbfea3ac        275MB
  docker-lldp-sv2            latest              9681bbfea3ac        275MB
  docker-dhcp-relay          HEAD.32-21ea29a     2db34c7bc6f4        257MB
  docker-dhcp-relay          latest              2db34c7bc6f4        257MB
  docker-database            HEAD.32-21ea29a     badc6fc84cdb        256MB
  docker-database            latest              badc6fc84cdb        256MB
  docker-snmp-sv2            HEAD.32-21ea29a     e2776e2a30b7        295MB
  docker-snmp-sv2            latest              e2776e2a30b7        295MB
  docker-teamd               HEAD.32-21ea29a     caf957cd2ad1        275MB
  docker-teamd               latest              caf957cd2ad1        275MB
  docker-router-advertiser   HEAD.32-21ea29a     b1a62023958c        255MB
  docker-router-advertiser   latest              b1a62023958c        255MB
  docker-platform-monitor    HEAD.32-21ea29a     40b40a4b2164        287MB
  docker-platform-monitor    latest              40b40a4b2164        287MB
  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#basic-show-commands)


### Show System Status
This sub-section explains some set of sub-commands that are used to display the status of various parameters pertaining to the physical state of the network node.

**show clock**

This command displays the current date and time configured on the system

- Usage:
  ```
  show clock
  ```

- Example:
  ```
  admin@sonic:~$ show clock
  Mon Mar 25 20:25:16 UTC 2019
  ```

**config clock date**
	
This command will set the date-time of the systetm, given strings with date-time format <YYYY-MM-DD> <HH:MM:SS>

- Usage:
  ```
  config clock date <YYYY-MM-DD> <HH:MM:SS>
  ```

- Parameters:
  - _date_: valid date in format YYYY-MM-DD
  - _time_: valid time in format HH:MM:SS

- Example:
  ```
  admin@sonic:~$ config clock date 2023-04-10 13:54:36
  ```

**config clock timezone**
	
This command will set the timezone of the systetm, given a string of a valid timezone.

- Usage:
  ```
  config clock timezone <timezone>
  ```

- Parameters:
  - _timezone_: valid timezone to be configured
	
	
- Example:
  ```
  admin@sonic:~$ config clock timezone Africa/Accra

	
**show clock timezones**

This command Will display list of all valid timezones to be configured.

- Usage:
  ```
  show clock timezones
  ```

- Example:
  ```
  root@host:~$ show clock timezones
  Africa/Abidjan
  Africa/Accra
  Africa/Addis_Ababa
  Africa/Algiers
  Africa/Asmara
  ...
  ```

**show boot**

This command displays the current OS image, the image to be loaded on next reboot, and lists all the available images installed on the device

- Usage:
  ```
  show boot
  ```

- Example:
  ```
  admin@sonic:~$ show boot
  Current: SONiC-OS-20181130.31
  Next: SONiC-OS-20181130.31
  Available:
  SONiC-OS-20181130.31
  ```

**show environment**

This command displays the platform environmentals, such as voltages, temperatures and fan speeds

- Usage:
  ```
  show environment
  ```

- Example:
  ```
  admin@sonic:~$ show environment
  coretemp-isa-0000
  Adapter: ISA adapter
  Core 0:       +28.0 C  (high = +98.0 C, crit = +98.0 C)
  Core 1:       +28.0 C  (high = +98.0 C, crit = +98.0 C)
  Core 2:       +28.0 C  (high = +98.0 C, crit = +98.0 C)
  Core 3:       +28.0 C  (high = +98.0 C, crit = +98.0 C)
  SMF_Z9100_ON-isa-0000
  Adapter: ISA adapter
  CPU XP3R3V_EARLY:              +3.22 V
  <... few more things ...>

  Onboard Temperature Sensors:
  CPU:                             30 C
  BCM56960 (PSU side):             35 C
  <... few more things ...>

  Onboard Voltage Sensors:
    CPU XP3R3V_EARLY                 3.22 V
  <... few more things ...>

  Fan Trays:
  Fan Tray 1:
    Fan1 Speed:     6192 RPM
    Fan2 Speed:     6362 RPM
    Fan1 State:        Normal
    Fan2 State:        Normal
    Air Flow:            F2B
  <... few more things ...>

  PSUs:
    PSU 1:
      Input:           AC
  <... few more things ...>
  ```
NOTE: The show output has got lot of information; only the sample output is given in the above example.
Though the displayed output slightly differs from one platform to another platform, the overall content will be similar to the example mentioned above.

**show reboot-cause**

This command displays the cause of the previous reboot

- Usage:
  ```
  show reboot-cause
  ```

- Example:
  ### Shown below is the output of the CLI when executed on the NPU
  ```
  admin@sonic:~$ show reboot-cause
  User issued reboot command [User: admin, Time: Mon Mar 25 01:02:03 UTC 2019]
  ```
  ### Shown below is the output of the CLI when executed on the DPU
  ```
  admin@sonic:~$ show reboot-cause
  reboot
  ```
```
Note: The CLI extensions shown in this block are applicable only to smartswitch platforms. When these extensions are used on a regular switch the extension will be ignored and the output will be the same irrespective of the options.

CLI Extensions Applicable to Smartswtich
  - show reboot-cause all
  - show reboot-cause history all
  - show reboot-cause history DPUx
```
**show reboot-cause all**

This command displays the cause of the previous reboot for the Switch and the DPUs for which the midplane interfaces are up.

- Usage:
  ```
  show reboot-cause all
  ```

- Example:
  ### Shown below is the output of the CLI when executed on the NPU
  ```
  root@MtFuji:/home/cisco# show reboot-cause all
  Device    Name                 Cause         Time                             User
  --------  -------------------  ------------  -------------------------------  ------
  NPU       2025_01_21_09_01_11  Power Loss    N/A                              N/A
  DPU1      2025_01_21_09_03_43  Non-Hardware  Tue Jan 21 09:03:43 AM UTC 2025
  DPU0      2025_01_21_09_03_37  Non-Hardware  Tue Jan 21 09:03:37 AM UTC 2025

  ```
  ### Shown below is the output of the CLI when executed on the DPU
  ```
  root@sonic:/home/admin# show reboot-cause all
  Usage: show reboot-cause [OPTIONS] COMMAND [ARGS]...
  Try "show reboot-cause -h" for help.

  Error: No such command "all".
  ```
**show reboot-cause history**

This command displays the history of the previous reboots up to 10 entry

- Usage:
  ```
  show reboot-cause history
  ```

- Example:
  ### Shown below is the output of the CLI when executed on the NPU
  ```
  root@MtFuji:/home/cisco# show reboot-cause history
  Name                 Cause       Time    User    Comment
  -------------------  ----------  ------  ------  ----------------------------------------------------------------------------------
  2020_10_09_02_40_11  Power Loss  Fri Oct  9 02:40:11 UTC 2020     N/A     Unknown (First boot of SONiC version azure_cisco_master.308-dirty-20250120.220704)
  2020_10_09_01_56_59  reboot       Fri Oct  9 01:53:49 UTC 2020  admin
  ```
  ### Shown below is the output of the CLI when executed on the DPU
  ```
  root@sonic:/home/admin# show reboot-cause history
  Name                 Cause    Time                             User    Comment
  -------------------  -------  -------------------------------  ------  ---------
  2025_01_21_16_49_20  Unknown  N/A                              N/A     N/A
  2025_01_17_11_25_58  reboot   Fri Jan 17 11:23:24 AM UTC 2025  admin   N/A
  ```
**show reboot-cause history all**

This command displays the history of the previous reboots up to 10 entry of the Switch and the DPUs for which the midplane interfaces are up.

- Usage:
  ```
  show reboot-cause history all
  ```

- Example:
  ### Shown below is the output of the CLI when executed on the NPU
  ```
  root@MtFuji:~# show reboot-cause history all
  Device    Name                 Cause                                      Time                             User    Comment
  --------  -------------------  -----------------------------------------  -------------------------------  ------  -------
  NPU       2024_07_23_23_06_57  Kernel Panic                               Tue Jul 23 11:02:27 PM UTC 2024  N/A     N/A
  NPU       2024_07_23_11_21_32  Power Loss                                 N/A                              N/A     Unknown
  ```
  ### Shown below is the output of the CLI when executed on the DPU
  ```
  root@sonic:/home/admin# show reboot-cause history all
  Usage: show reboot-cause history [OPTIONS]
  Try "show reboot-cause history -h" for help.

  Error: Got unexpected extra argument (all)
  ```
**show reboot-cause history DPU1**

This command displays the history of the previous reboots up to 10 entry of DPU1. If DPU1 is powered down then there won't be any data in the DB and the "show reboot-cause history DPU1" output will be blank.

- Usage:
  ```
  show reboot-cause history DPU1
  ```

- Example:
  ### Shown below is the output of the CLI when executed on the NPU
  ```
  root@MtFuji:~# show reboot-cause history DPU1
  Device    Name    Cause                                      Time    User    Comment
  --------  ------  -----------------------------------------  ------  ------  ---------
  DPU1      DPU1    Software causes (Hardware watchdog reset)  N/A     N/A     N/A
  ```
  ### Shown below is the output of the CLI when executed on the DPU
  ```
  root@sonic:/home/admin# show reboot-cause history DPU1
  Usage: show reboot-cause history [OPTIONS]
  Try "show reboot-cause history -h" for help.

  Error: Got unexpected extra argument (DPU1)
  ```


**show uptime**

This command displays the current system uptime

- Usage:
  ```
  show uptime
  ```

- Example:
  ```
  admin@sonic:~$ show uptime
  up 2 days, 21 hours, 30 minutes
  ```

**show logging**

This command displays all the currently stored log messages.
All the latest processes and corresponding transactions are stored in the "syslog" file.
This file is saved in the path `/var/log` and can be viewed by giving the command ` sudo cat syslog` as this requires root login.

- Usage:
  ```
  show logging [(<process_name> [-l|--lines <number_of_lines>]) | (-f|--follow)]
  ```

- Example:
  ```
  admin@sonic:~$ show logging
  ```

It can be useful to pipe the output from `show logging` to the command `more` in order to examine one screenful of log messages at a time

- Example:
  ```
  admin@sonic:~$ show logging | more
  ```

Optionally, you can specify a process name in order to display only log messages mentioning that process

- Example:
  ```
  admin@sonic:~$ show logging sensord
  ```

Optionally, you can specify a number of lines to display using the `-l` or `--lines` option. Only the most recent N lines will be displayed. Also note that this option can be combined with a process name.

- Examples:
  ```
  admin@sonic:~$ show logging --lines 50
  ```
  ```
  admin@sonic:~$ show logging sensord --lines 50
  ```

Optionally, you can follow the log live as entries are written to it by specifying the `-f` or `--follow` flag

- Example:
  ```
  admin@sonic:~$ show logging --follow
  ```

**show users**

This command displays a list of users currently logged in to the device

- Usage:
  ```
  show users
  ```

- Examples:
  ```
  admin@sonic:~$ show users
  admin    pts/9        Mar 25 20:31 (100.127.20.23)

  admin@sonic:~$ show users
  admin    ttyS1        2019-03-25 20:31
  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#basic-show-commands)

### Show Hardware Platform

The information displayed in this set of commands partially overlaps with the one generated by “show envinronment” instruction. In this case though, the information is presented in a more succinct fashion. In the future these two CLI stanzas may end up getting combined.

**show platform summary**

This command displays a summary of the device's hardware platform

- Usage:
  ```
  show platform summary
  ```

- Example:
  ```
  admin@sonic:~$ show platform summary
  Platform: x86_64-mlnx_msn2700-r0
  HwSKU: Mellanox-SN2700
  ASIC: mellanox
  ASIC Count: 1
  Serial Number: MT1822K07815
  Model Number: MSN2700-CS2FO
  Hardware Rev: A1
  ```

**show platform syseeprom**

This command displays information stored on the system EEPROM.
Note that the output of this command is not the same for all vendor's platforms.
Couple of example outputs are given below.

- Usage:
  ```
  show platform syseeprom
  ```

- Example:
  ```
  admin@sonic:~$ show platform syseeprom
  lsTLV Name             Len Value
  -------------------- --- -----
  PPID                  20 XX-XXXXXX-00000-000-0000
  DPN Rev                3 XXX
  Service Tag            7 XXXXXXX
  Part Number           10 XXXXXX
  Part Number Rev        3 XXX
  Mfg Test Results       2 FF
  Card ID                2 0x0000
  Module ID              2 0
  Base MAC Address      12 FE:EC:BA:AB:CD:EF
  (checksum valid)
  ```

  ```
  admin@sonic:~$ show platform syseeprom
  TlvInfo Header:
    Id String:    TlvInfo
    Version:      1
    Total Length: 527
  TLV Name             Code Len Value
  ---- --- -----
  Product Name         0x21  64 MSN2700
  Part Number          0x22  20 MSN2700-CS2FO
  Serial Number        0x23  24 MT1822K07815
  Base MAC Address     0x24   6 50:6B:4B:8F:CE:40
  Manufacture Date     0x25  19 05/28/2018 23:56:02
  Device Version       0x26   1 16
  MAC Addresses        0x2A   2 128
  Manufacturer         0x2B   8 Mellanox
  Vendor Extension     0xFD  36
  Vendor Extension     0xFD 164
  Vendor Extension     0xFD  36
  Vendor Extension     0xFD  36
  Vendor Extension     0xFD  36
  Platform Name        0x28  18 x86_64-mlnx_x86-r0
  ONIE Version         0x29  21 2018.08-5.2.0006-9600
  CRC-32               0xFE   4 0x11C017E1

  (checksum valid)
  ```

**show platform ssdhealth**

This command displays health parameters of the device's SSD

- Usage:
  ```
  show platform ssdhealth [--vendor]
  ```

- Example:
  ```
  admin@sonic:~$ show platform ssdhealth
  Device Model : M.2 (S42) 3IE3
  Health       : 99.665%
  Temperature  : 30C
  ```

**show platform psustatus**

This command displays the status of the device's power supply units

- Usage:
  ```
  show platform psustatus
  ```

- Example:
  ```
  admin@sonic:~$ show platform psustatus
  PSU    Model          Serial        HW Rev      Voltage (V)    Current (A)    Power (W)  Status    LED
  -----  -------------  ------------  --------  -------------  -------------  -----------  --------  -----
  PSU 1  MTEF-PSF-AC-A  MT1621X15246  A3                11.97           4.56        54.56  OK        green
  PSU 2  MTEF-PSF-AC-A  MT1621X15247  A3                11.97           4.56        54.56  WARNING   green
  ```

**show platform fan**

This command displays the status of the device's fans

- Usage:
  ```
  show platform fan
  ```

- Example:
  ```
  admin@sonic:~$ show platform fan
          FAN     Speed    Direction    Presence    Status          Timestamp
  -----------  --------  -----------  ----------  --------  -----------------
         fan1       34%       intake     Present        OK  20200302 06:58:56
         fan2       43%       intake     Present        OK  20200302 06:58:56
         fan3       38%       intake     Present        OK  20200302 06:58:56
         fan4       49%       intake     Present        OK  20200302 06:58:57
         fan5       38%      exhaust     Present        OK  20200302 06:58:57
         fan6       48%      exhaust     Present        OK  20200302 06:58:57
         fan7       39%      exhaust     Present        OK  20200302 06:58:57
         fan8       48%      exhaust     Present        OK  20200302 06:58:57
  ```

**show platform temperature**

This command displays the status of the device's thermal sensors

- Usage:
  ```
  show platform temperature
  ```

- Example:
  ```
  admin@sonic:~$ show platform temperature
                    NAME    Temperature    High Th    Low Th    Crit High Th    Crit Low Th    Warning          Timestamp
  ----------------------  -------------  ---------  --------  --------------  -------------  ---------  -----------------
       Ambient ASIC Temp           37.0      100.0       N/A           120.0            N/A      False  20200302 06:58:57
   Ambient Fan Side Temp           28.5      100.0       N/A           120.0            N/A      False  20200302 06:58:57
  Ambient Port Side Temp           31.0      100.0       N/A           120.0            N/A      False  20200302 06:58:57
         CPU Core 0 Temp           36.0       87.0       N/A           105.0            N/A      False  20200302 06:59:57
         CPU Core 1 Temp           38.0       87.0       N/A           105.0            N/A      False  20200302 06:59:57
           CPU Pack Temp           38.0       87.0       N/A           105.0            N/A      False  20200302 06:59:57
              PSU-1 Temp           28.0      100.0       N/A           120.0            N/A      False  20200302 06:59:58
              PSU-2 Temp           28.0      100.0       N/A           120.0            N/A      False  20200302 06:59:58
      xSFP module 1 Temp           31.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 2 Temp           35.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 3 Temp           32.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 4 Temp           33.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 5 Temp           34.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 6 Temp           36.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 7 Temp           33.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 8 Temp           33.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
      xSFP module 9 Temp           32.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 10 Temp           38.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 11 Temp           38.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 12 Temp           39.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 13 Temp           35.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 14 Temp           37.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 15 Temp           36.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 16 Temp           36.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 17 Temp           32.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 18 Temp           34.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 19 Temp           30.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 20 Temp           31.5       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 21 Temp           34.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 22 Temp           34.4       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 23 Temp           34.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 24 Temp           35.6       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 25 Temp           38.0       70.0       N/A            90.0            N/A      False  20200302 06:59:57
     xSFP module 26 Temp           32.2       70.0       N/A            90.0            N/A      False  20200302 06:59:58
     xSFP module 27 Temp           39.0       70.0       N/A            90.0            N/A      False  20200302 06:59:58
     xSFP module 28 Temp           30.1       70.0       N/A            90.0            N/A      False  20200302 06:59:58
     xSFP module 29 Temp           32.0       70.0       N/A            90.0            N/A      False  20200302 06:59:58
     xSFP module 30 Temp           35.3       70.0       N/A            90.0            N/A      False  20200302 06:59:58
     xSFP module 31 Temp           31.0       70.0       N/A            90.0            N/A      False  20200302 06:59:58
     xSFP module 32 Temp           39.5       70.0       N/A            90.0            N/A      False  20200302 06:59:58
  ```

**show platform bmc os**

This command displays the BMC operating system (`openbmc` or `sonic`), as defined in
`bmc_os.json` in the HwSKU directory.

- Usage:
  ```
  show platform bmc os
  ```

- Example:
  ```
  admin@sonic:~$ show platform bmc os
  sonic
  ```

**show platform bmc summary**

This command displays BMC summary information including manufacturer, model, part number,
serial number, power state, and firmware version. Supported for both BMC OS types; when
BMC OS is `sonic`, `FirmwareVersion` is shown as `N/A` since it cannot be retrieved without
Redfish.

- Usage:
  ```
  show platform bmc summary [--json]
  ```

- Options:
  - `--json`: Output information in JSON format

- Example (OpenBMC):
  ```
  admin@sonic:~$ show platform bmc summary
  Manufacturer: ASPEED
  Model: P3809
  PartNumber: 123-12345-1234-AB1
  SerialNumber: 123456789
  PowerState: On
  FirmwareVersion: 1.0.0
  ```

- Example (SONiC BMC):
  ```
  admin@sonic:~$ show platform bmc summary
  Manufacturer: NVIDIA
  Model: P4102-A01
  PartNumber: 699-24102-0100-EB1
  SerialNumber: MT260560000K
  PowerState: On
  FirmwareVersion: N/A
  ```

- Example (JSON format):
  ```
  admin@sonic:~$ show platform bmc summary --json
  {
      "Manufacturer": "ASPEED",
      "Model": "P3809",
      "PartNumber": "123-12345-1234-AB1",
      "SerialNumber": "123456789",
      "PowerState": "On",
      "FirmwareVersion": "2.13.0"
  }
  ```

**show platform bmc eeprom**

This command displays BMC EEPROM information. When BMC OS is `openbmc`, fields come from
Redfish. When BMC OS is `sonic`, Manufacturer, Model, PartNumber, and SerialNumber are read
from the BMC remote STATE_DB; PowerState reflects the reachability of the BMC (`On` if it
responds to ping, `Off` otherwise).

- Usage:
  ```
  show platform bmc eeprom [--json]
  ```

- Options:
  - `--json`: Output information in JSON format

- Example (OpenBMC):
  ```
  admin@sonic:~$ show platform bmc eeprom
  Manufacturer: ASPEED
  Model: P3809
  PartNumber: 123-12345-1234-AB1
  PowerState: On
  SerialNumber: 123456789
  ```

- Example (SONiC BMC):
  ```
  admin@sonic:~$ show platform bmc eeprom
  Manufacturer: NVIDIA
  Model: P4102-A01
  PartNumber: 699-24102-0100-EB1
  PowerState: On
  SerialNumber: MT260560000K
  ```

- Example (JSON format):
  ```
  admin@sonic:~$ show platform bmc eeprom --json
  {
      "Manufacturer": "ASPEED",
      "Model": "P3809",
      "PartNumber": "123-12345-1234-AB1",
      "PowerState": "On",
      "SerialNumber": "123456789"
  }
  ```

#### Transceivers
Displays diagnostic monitoring information of the transceivers

**show interfaces transceiver**

This command displays information for all the interfaces for the transceiver requested or a specific interface if the optional "interface_name" is specified.

- Usage:
  ```
  show interfaces transceiver (eeprom [-d|--dom] | info | lpmode | presence | error-status [-hw|--fetch-from-hardware] | pm | status) [<interface_name>]
  ```

- Example (Decode and display information stored on the EEPROM of SFP transceiver connected to Ethernet0):
  ```
  admin@sonic:~$ show interfaces transceiver eeprom --dom Ethernet0
  Ethernet0: SFP detected
          Connector : No separable connector
          Encoding : Unspecified
          Extended Identifier : Unknown
          Extended RateSelect Compliance : QSFP+ Rate Select Version 1
          Identifier : QSFP+
          Length Cable Assembly(m) : 1
          Specification compliance :
                  10/40G Ethernet Compliance Code : 40GBASE-CR4
                  Fibre Channel Speed : 1200 Mbytes/Sec
                  Fibre Channel link length/Transmitter Technology : Electrical inter-enclosure (EL)
                  Fibre Channel transmission media : Twin Axial Pair (TW)
          Vendor Date Code(YYYY-MM-DD Lot) : 2015-10-31
          Vendor Name : XXXXX
          Vendor OUI : XX-XX-XX
          Vendor PN : 1111111111
          Vendor Rev :
          Vendor SN : 111111111
          ChannelMonitorValues:
                RX1Power: -1.1936dBm
                RX2Power: -1.1793dBm
                RX3Power: -0.9388dBm
                RX4Power: -1.0729dBm
                TX1Bias: 4.0140mA
                TX2Bias: 4.0140mA
                TX3Bias: 4.0140mA
                TX4Bias: 4.0140mA
          ModuleMonitorValues :
                  Temperature : 1.1111C
                  Vcc : 0.0000Volts
  ```

- Example (Decode and display information stored on the EEPROM of 400ZR QSFP+ transceiver connected to Ethernet0):
```
admin@sonic:~$ show interfaces transceiver eeprom --dom Ethernet0
Ethernet0: SFP EEPROM detected
        Active Firmware: X.X
        Active application selected code assigned to host lane 1: 1
        Active application selected code assigned to host lane 2: 1
        Active application selected code assigned to host lane 3: 1
        Active application selected code assigned to host lane 4: 1
        Active application selected code assigned to host lane 5: 1
        Active application selected code assigned to host lane 6: 1
        Active application selected code assigned to host lane 7: 1
        Active application selected code assigned to host lane 8: 1
        Application Advertisement: 400GAUI-8 C2M (Annex 120E) - Host Assign (0x1) - 400ZR, DWDM, amplified - Media Assign (0x1)
                                   100GAUI-2 C2M (Annex 135G) - Host Assign (0x55) - 400ZR, DWDM, amplified - Media Assign (0x1)
        CMIS Rev: 5.0
        Connector: LC
        Encoding: N/A
        Extended Identifier: Power Class 8 (18.0W Max)
        Extended RateSelect Compliance: N/A
        Host Lane Count: 8
        Identifier: QSFP-DD Double Density 8X Pluggable Transceiver
        Inactive Firmware: X.X
        Length Cable Assembly(m): 0.0
        Media Interface Technology: C-band tunable laser
        Media Lane Count: 1
        Module Hardware Rev: 0.0
        Nominal Bit Rate(100Mbs): N/A
        Specification compliance: sm_media_interface
        Supported Max Laser Frequency: 196100
        Supported Max TX Power: -8.5
        Supported Min Laser Frequency: 191300
        Supported Min TX Power: -14.0
        Vendor Date Code(YYYY-MM-DD Lot): 2024-01-20 
        Vendor Name: XXXX
        Vendor OUI: XXXX
        Vendor PN: XXXX
        Vendor Rev: XX
        Vendor SN: XXXX
        is_replaceable: True
        type_abbrv_name: QSFP-DD
        vdm_supported: True
        ChannelMonitorValues:
                RX1Power: -8.729dBm
                RX2Power: -infdBm
                RX3Power: -infdBm
                RX4Power: -infdBm
                RX5Power: -infdBm
                RX6Power: -infdBm
                RX7Power: -infdBm
                RX8Power: -infdBm
                TX1Bias: 208.0mA
                TX1Power: -8.492dBm
                TX2Bias: 0.0mA
                TX2Power: -infdBm
                TX3Bias: 0.0mA
                TX3Power: -infdBm
                TX4Bias: 0.0mA
                TX4Power: -infdBm
                TX5Bias: 0.0mA
                TX5Power: -infdBm
                TX6Bias: 0.0mA
                TX6Power: -infdBm
                TX7Bias: 0.0mA
                TX7Power: -infdBm
                TX8Bias: 0.0mA
                TX8Power: -infdBm
        ChannelThresholdValues:
                RxPowerHighAlarm  : 2.0dBm
                RxPowerHighWarning: 0.0dBm
                RxPowerLowAlarm   : -21.024dBm
                RxPowerLowWarning : -18.013dBm
                TxBiasHighAlarm   : 450.0mA
                TxBiasHighWarning : 420.0mA
                TxBiasLowAlarm    : 100.0mA
                TxBiasLowWarning  : 110.0mA
                TxPowerHighAlarm  : -5.0dBm
                TxPowerHighWarning: -6.0dBm
                TxPowerLowAlarm   : -16.99dBm
                TxPowerLowWarning : -16.003dBm
        ModuleMonitorValues:
                Requested Laser Frequency: 193100GHz
                Tx Frequency: 193100.0GHz
                Temperature: 51.055C
                Requested Tx Power: -8.5dBm
                Vcc: 3.331Volts
        ModuleThresholdValues:
                TempHighAlarm  : 80.0C
                TempHighWarning: 75.0C
                TempLowAlarm   : -5.0C
                TempLowWarning : 0.0C
                VccHighAlarm   : 3.465Volts
                VccHighWarning : 3.4Volts
                VccLowAlarm    : 3.1Volts
                VccLowWarning  : 3.15Volts
```

- Example (Decode and display information stored on the EEPROM of SFP transceiver connected to Ethernet16):
  ```
  admin@sonic:~$ show interfaces transceiver info Ethernet16
  Ethernet16: SFP EEPROM detected
          Active Firmware: 61.20
          Active application selected code assigned to host lane 1: 1
          Active application selected code assigned to host lane 2: 1
          Active application selected code assigned to host lane 3: 1
          Active application selected code assigned to host lane 4: 1
          Active application selected code assigned to host lane 5: 1
          Active application selected code assigned to host lane 6: 1
          Active application selected code assigned to host lane 7: 1
          Active application selected code assigned to host lane 8: 1
          Application Advertisement: 400GAUI-8 C2M (Annex 120E) - Host Assign (0x1) - 400ZR, DWDM, amplified - Media Assign (0x1)
                                    400GAUI-8 C2M (Annex 120E) - Host Assign (0x1) - 400ZR, Single Wavelength, Unamplified - Media Assign (0x1)
                                    100GAUI-2 C2M (Annex 135G) - Host Assign (0x55) - 400ZR, DWDM, amplified - Media Assign (0x1)
          CMIS Rev: 4.1
          Connector: LC
          Encoding: N/A
          Extended Identifier: Power Class 8 (20.0W Max)
          Extended RateSelect Compliance: N/A
          Host Lane Count: 8
          Identifier: QSFP-DD Double Density 8X Pluggable Transceiver
          Inactive Firmware: 61.20
          Length Cable Assembly(m): 0.0
          Media Interface Technology: 1550 nm DFB
          Media Lane Count: 1
          Module Hardware Rev: 49.49
          Nominal Bit Rate(100Mbs): 0
          Specification Compliance: sm_media_interface
          Supported Max Laser Frequency: 196100
          Supported Max TX Power: 4.0
          Supported Min Laser Frequency: 191300
          Supported Min TX Power: -22.9
          Vendor Date Code(YYYY-MM-DD Lot): 2020-21-02 17
          Vendor Name: Acacia Comm Inc.
          Vendor OUI: 7c-b2-5c
          Vendor PN: DP04QSDD-E20-00E
          Vendor Rev: 01
          Vendor SN: 210753986
  ```

- Example (Display status of low-power mode of SFP transceiver connected to Ethernet100):
  ```
  admin@sonic:~$ show interfaces transceiver lpmode Ethernet100
  Port         Low-power Mode
  -----------  ----------------
  Ethernet100  On
  ```


- Example (Display presence of SFP transceiver connected to Ethernet100):
  ```
  admin@sonic:~$ show interfaces transceiver presence Ethernet100
  Port         Presence
  -----------  ----------
  Ethernet100  Present
  ```

- Example (Display error status of SFP transceiver connected to Ethernet100):
  ```
  admin@sonic:~$ show interfaces transceiver error-status Ethernet100
  Port         Error Status
  -----------  --------------
  Ethernet100  OK
  ```

- Example (Display performance monitoring info of SFP transceiver connected to Ethernet100):
  ```
  admin@sonic:~$ show interfaces transceiver pm Ethernet100
  Ethernet100:
      Parameter        Unit    Min       Avg       Max       Threshold    Threshold    Threshold     Threshold    Threshold    Threshold
                                                             High         High         Crossing      Low          Low          Crossing
                                                             Alarm        Warning      Alert-High    Alarm        Warning      Alert-Low
      ---------------  ------  --------  --------  --------  -----------  -----------  ------------  -----------  -----------  -----------
      Tx Power         dBm     -8.22     -8.23     -8.24     -5.0         -6.0         False         -16.99       -16.003      False
      Rx Total Power   dBm     -10.61    -10.62    -10.62    2.0          0.0          False         -21.0        -18.0        False
      Rx Signal Power  dBm     -40.0     0.0       40.0      13.0         10.0         True          -18.0        -15.0        True
      CD-short link    ps/nm   0.0       0.0       0.0       1000.0       500.0        False         -1000.0      -500.0       False
      PDL              dB      0.5       0.6       0.6       4.0          4.0          False         0.0          0.0          False
      OSNR             dB      36.5      36.5      36.5      99.0         99.0         False         0.0          0.0          False
      eSNR             dB      30.5      30.5      30.5      99.0         99.0         False         0.0          0.0          False
      CFO              MHz     54.0      70.0      121.0     3800.0       3800.0       False         -3800.0      -3800.0      False
      DGD              ps      5.37      5.56      5.81      7.0          7.0          False         0.0          0.0          False
      SOPMD            ps^2    0.0       0.0       0.0       655.35       655.35       False         0.0          0.0          False
      SOP ROC          krad/s  1.0       1.0       2.0       N/A          N/A          N/A           N/A          N/A          N/A
      Pre-FEC BER      N/A     4.58E-04  4.66E-04  5.76E-04  1.25E-02     1.10E-02     0.0           0.0          0.0          0.0
      Post-FEC BER     N/A     0.0       0.0       0.0       1000.0       1.0          False         0.0          0.0          False
      EVM              %       100.0     100.0     100.0     N/A          N/A          N/A           N/A          N/A          N/A
  ```

- Example (Display status info of SFP transceiver connected to Ethernet100):
  ```
  admin@sonic:~$ show interfaces transceiver status Ethernet100
  Ethernet100:
          Tx fault flag on media lane 1: False
          Tx fault flag on media lane 2: False
          Tx fault flag on media lane 3: False
          Tx fault flag on media lane 4: False
          Tx fault flag on media lane 5: False
          Tx fault flag on media lane 6: False
          Tx fault flag on media lane 7: False
          Tx fault flag on media lane 8: False
          Rx loss of signal flag on media lane 1: False
          Rx loss of signal flag on media lane 2: False
          Rx loss of signal flag on media lane 3: False
          Rx loss of signal flag on media lane 4: False
          Rx loss of signal flag on media lane 5: False
          Rx loss of signal flag on media lane 6: False
          Rx loss of signal flag on media lane 7: False
          Rx loss of signal flag on media lane 8: False
          TX disable status on lane 1: False
          TX disable status on lane 2: False
          TX disable status on lane 3: False
          TX disable status on lane 4: False
          TX disable status on lane 5: False
          TX disable status on lane 6: False
          TX disable status on lane 7: False
          TX disable status on lane 8: False
          Disabled TX channels: 0
          Current module state: ModuleReady
          Reason of entering the module fault state: No Fault detected
          Datapath firmware fault: False
          Module firmware fault: False
          Module state changed: False
          Data path state indicator on host lane 1: DataPathActivated
          Data path state indicator on host lane 2: DataPathActivated
          Data path state indicator on host lane 3: DataPathActivated
          Data path state indicator on host lane 4: DataPathActivated
          Data path state indicator on host lane 5: DataPathActivated
          Data path state indicator on host lane 6: DataPathActivated
          Data path state indicator on host lane 7: DataPathActivated
          Data path state indicator on host lane 8: DataPathActivated
          Tx output status on media lane 1: False
          Tx output status on media lane 2: False
          Tx output status on media lane 3: False
          Tx output status on media lane 4: False
          Tx output status on media lane 5: False
          Tx output status on media lane 6: False
          Tx output status on media lane 7: False
          Tx output status on media lane 8: False
          Rx output status on host lane 1: True
          Rx output status on host lane 2: True
          Rx output status on host lane 3: True
          Rx output status on host lane 4: True
          Rx output status on host lane 5: True
          Rx output status on host lane 6: True
          Rx output status on host lane 7: True
          Rx output status on host lane 8: True
          Tx loss of signal flag on host lane 1: False
          Tx loss of signal flag on host lane 2: False
          Tx loss of signal flag on host lane 3: False
          Tx loss of signal flag on host lane 4: False
          Tx loss of signal flag on host lane 5: False
          Tx loss of signal flag on host lane 6: False
          Tx loss of signal flag on host lane 7: False
          Tx loss of signal flag on host lane 8: False
          Tx clock and data recovery loss of lock on host lane 1: False
          Tx clock and data recovery loss of lock on host lane 2: False
          Tx clock and data recovery loss of lock on host lane 3: False
          Tx clock and data recovery loss of lock on host lane 4: False
          Tx clock and data recovery loss of lock on host lane 5: False
          Tx clock and data recovery loss of lock on host lane 6: False
          Tx clock and data recovery loss of lock on host lane 7: False
          Tx clock and data recovery loss of lock on host lane 8: False
          Rx clock and data recovery loss of lock on media lane 1: False
          Rx clock and data recovery loss of lock on media lane 2: False
          Rx clock and data recovery loss of lock on media lane 3: False
          Rx clock and data recovery loss of lock on media lane 4: False
          Rx clock and data recovery loss of lock on media lane 5: False
          Rx clock and data recovery loss of lock on media lane 6: False
          Rx clock and data recovery loss of lock on media lane 7: False
          Rx clock and data recovery loss of lock on media lane 8: False
          Configuration status for the data path of host line 1: ConfigSuccess
          Configuration status for the data path of host line 2: ConfigSuccess
          Configuration status for the data path of host line 3: ConfigSuccess
          Configuration status for the data path of host line 4: ConfigSuccess
          Configuration status for the data path of host line 5: ConfigSuccess
          Configuration status for the data path of host line 6: ConfigSuccess
          Configuration status for the data path of host line 7: ConfigSuccess
          Configuration status for the data path of host line 8: ConfigSuccess
          Data path configuration updated on host lane 1: False
          Data path configuration updated on host lane 2: False
          Data path configuration updated on host lane 3: False
          Data path configuration updated on host lane 4: False
          Data path configuration updated on host lane 5: False
          Data path configuration updated on host lane 6: False
          Data path configuration updated on host lane 7: False
          Data path configuration updated on host lane 8: False
          Temperature high alarm flag: False
          Temperature high warning flag: False
          Temperature low warning flag: False
          Temperature low alarm flag: False
          Vcc high alarm flag: False
          Vcc high warning flag: False
          Vcc low warning flag: False
          Vcc low alarm flag: False
          Tx power high alarm flag on lane 1: False
          Tx power high alarm flag on lane 2: False
          Tx power high alarm flag on lane 3: False
          Tx power high alarm flag on lane 4: False
          Tx power high alarm flag on lane 5: False
          Tx power high alarm flag on lane 6: False
          Tx power high alarm flag on lane 7: False
          Tx power high alarm flag on lane 8: False
          Tx power high warning flag on lane 1: False
          Tx power high warning flag on lane 2: False
          Tx power high warning flag on lane 3: False
          Tx power high warning flag on lane 4: False
          Tx power high warning flag on lane 5: False
          Tx power high warning flag on lane 6: False
          Tx power high warning flag on lane 7: False
          Tx power high warning flag on lane 8: False
          Tx power low warning flag on lane 1: False
          Tx power low warning flag on lane 2: False
          Tx power low warning flag on lane 3: False
          Tx power low warning flag on lane 4: False
          Tx power low warning flag on lane 5: False
          Tx power low warning flag on lane 6: False
          Tx power low warning flag on lane 7: False
          Tx power low warning flag on lane 8: False
          Tx power low alarm flag on lane 1: False
          Tx power low alarm flag on lane 2: False
          Tx power low alarm flag on lane 3: False
          Tx power low alarm flag on lane 4: False
          Tx power low alarm flag on lane 5: False
          Tx power low alarm flag on lane 6: False
          Tx power low alarm flag on lane 7: False
          Tx power low alarm flag on lane 8: False
          Rx power high alarm flag on lane 1: False
          Rx power high alarm flag on lane 2: False
          Rx power high alarm flag on lane 3: False
          Rx power high alarm flag on lane 4: False
          Rx power high alarm flag on lane 5: False
          Rx power high alarm flag on lane 6: False
          Rx power high alarm flag on lane 7: False
          Rx power high alarm flag on lane 8: False
          Rx power high warning flag on lane 1: False
          Rx power high warning flag on lane 2: False
          Rx power high warning flag on lane 3: False
          Rx power high warning flag on lane 4: False
          Rx power high warning flag on lane 5: False
          Rx power high warning flag on lane 6: False
          Rx power high warning flag on lane 7: False
          Rx power high warning flag on lane 8: False
          Rx power low warning flag on lane 1: False
          Rx power low warning flag on lane 2: False
          Rx power low warning flag on lane 3: False
          Rx power low warning flag on lane 4: False
          Rx power low warning flag on lane 5: False
          Rx power low warning flag on lane 6: False
          Rx power low warning flag on lane 7: False
          Rx power low warning flag on lane 8: False
          Rx power low alarm flag on lane 1: False
          Rx power low alarm flag on lane 2: False
          Rx power low alarm flag on lane 3: False
          Rx power low alarm flag on lane 4: False
          Rx power low alarm flag on lane 5: False
          Rx power low alarm flag on lane 6: False
          Rx power low alarm flag on lane 7: False
          Rx power low alarm flag on lane 8: False
          Tx bias high alarm flag on lane 1: False
          Tx bias high alarm flag on lane 2: False
          Tx bias high alarm flag on lane 3: False
          Tx bias high alarm flag on lane 4: False
          Tx bias high alarm flag on lane 5: False
          Tx bias high alarm flag on lane 6: False
          Tx bias high alarm flag on lane 7: False
          Tx bias high alarm flag on lane 8: False
          Tx bias high warning flag on lane 1: False
          Tx bias high warning flag on lane 2: False
          Tx bias high warning flag on lane 3: False
          Tx bias high warning flag on lane 4: False
          Tx bias high warning flag on lane 5: False
          Tx bias high warning flag on lane 6: False
          Tx bias high warning flag on lane 7: False
          Tx bias high warning flag on lane 8: False
          Tx bias low warning flag on lane 1: False
          Tx bias low warning flag on lane 2: False
          Tx bias low warning flag on lane 3: False
          Tx bias low warning flag on lane 4: False
          Tx bias low warning flag on lane 5: False
          Tx bias low warning flag on lane 6: False
          Tx bias low warning flag on lane 7: False
          Tx bias low warning flag on lane 8: False
          Tx bias low alarm flag on lane 1: False
          Tx bias low alarm flag on lane 2: False
          Tx bias low alarm flag on lane 3: False
          Tx bias low alarm flag on lane 4: False
          Tx bias low alarm flag on lane 5: False
          Tx bias low alarm flag on lane 6: False
          Tx bias low alarm flag on lane 7: False
          Tx bias low alarm flag on lane 8: False
          Laser temperature high alarm flag: False
          Laser temperature high warning flag: False
          Laser temperature low warning flag: False
          Laser temperature low alarm flag: False
          Prefec ber high alarm flag: False
          Prefec ber high warning flag: False
          Prefec ber low warning flag: False
          Prefec ber low alarm flag: False
          Postfec ber high alarm flag: False
          Postfec ber high warning flag: False
          Postfec ber low warning flag: False
          Postfec ber low alarm flag: False
          Tuning in progress status: False
          Laser unlocked status: False
          Target output power out of range flag: False
          Fine tuning out of range flag: False
          Tuning not accepted flag: False
          Invalid channel number flag: False
          Tuning complete flag: False
          Bias xi high alarm flag: False
          Bias xi high warning flag: False
          Bias xi low warning flag: False
          Bias xi low alarm flag: False
          Bias xq high alarm flag: False
          Bias xq high warning flag: False
          Bias xq low warning flag: False
          Bias xq low alarm flag: False
          Bias xp high alarm flag: False
          Bias xp high warning flag: False
          Bias xp low warning flag: False
          Bias xp low alarm flag: False
          Bias yi high alarm flag: False
          Bias yi high warning flag: False
          Bias yi low warning flag: False
          Bias yi low alarm flag: False
          Bias yq high alarm flag: False
          Bias yq high warning flag: False
          Bias yq low warning flag: False
          Bias yq low alarm flag: False
          Bias yp high alarm flag: False
          Bias yp high warning flag: False
          Bias yp low warning flag: False
          Bias yp low alarm flag: False
          CD short high alarm flag: False
          CD short high warning flag: False
          CD short low warning flag: False
          CD short low alarm flag: False
          CD long high alarm flag: False
          CD long high warning flag: False
          CD long low warning flag: False
          CD long low alarm flag: False
          DGD high alarm flag: False
          DGD high warning flag: False
          DGD low warning flag: False
          DGD low alarm flag: False
          PDL high alarm flag: False
          PDL high warning flag: False
          PDL low warning flag: False
          PDL low alarm flag: False
          OSNR high alarm flag: False
          OSNR high warning flag: False
          OSNR low warning flag: False
          OSNR low alarm flag: False
          ESNR high alarm flag: False
          ESNR high warning flag: False
          ESNR low warning flag: False
          ESNR low alarm flag: False
          CFO high alarm flag: False
          CFO high warning flag: False
          CFO low warning flag: False
          CFO low alarm flag: False
          Txcurrpower high alarm flag: False
          Txcurrpower high warning flag: False
          Txcurrpower low warning flag: False
          Txcurrpower low alarm flag: False
          Rxtotpower high alarm flag: False
          Rxtotpower high warning flag: False
          Rxtotpower low warning flag: False
          Rxtotpower low alarm flag: False
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#basic-show-commands)

## AAA & TACACS+
This section captures the various show commands & configuration commands that are applicable for the AAA (Authentication, Authorization, and Accounting) module.
Admins can configure the type of authentication (local or remote tacacs based) required for the users and also the authentication failthrough and fallback options.
Following show command displays the current running configuration related to the AAA.

### AAA

#### AAA show commands

This command is used to view the Authentication, Authorization & Accounting settings that are configured in the network node.

**show aaa**

This command displays the AAA settings currently present in the network node

- Usage:
  ```
  show aaa
  ```

- Example:
   ```
   admin@sonic:~$ show aaa
   AAA authentication login local (default)
   AAA authentication failthrough True (default)
   AAA authentication fallback True (default)
   ```

#### AAA config commands

This sub-section explains all the possible CLI based configuration options for the AAA module. The list of commands/sub-commands possible for aaa is given below.

  Command: aaa authentication
    sub-commands:
      - aaa authentication failthrough
      - aaa authentication fallback
      - aaa authentication login

**aaa authentication failthrough**

This command is used to either enable or disable the failthrough option.
This command is useful when user has configured more than one tacacs+ server and when user has enabled tacacs+ authentication.
When authentication request to the first server fails, this configuration allows to continue the request to the next server.
When this configuration is enabled, authentication process continues through all servers configured.
When this is disabled and if the authentication request fails on first server, authentication process will stop and the login will be disallowed.


- Usage:
  ```
  config aaa authentication failthrough (enable | disable | default)
  ```

  - Parameters:
    - enable: This allows the AAA module to process with local authentication if remote authentication fails.
    - disable: This disallows the AAA module to proceed further if remote authentication fails.
    - default: This re-configures the default value, which is "enable".


- Example:
  ```
  admin@sonic:~$ sudo config aaa authentication failthrough enable
  ```
**aaa authentication fallback**

The command is not used at the moment.
When the tacacs+ authentication fails, it falls back to local authentication by default.

- Usage:
  ```
  config aaa authentication fallback (enable | disable | default)
  ```

- Example:
  ```
  admin@sonic:~$ sudo config aaa authentication fallback enable
  ```

**aaa authentication login**

This command is used to either configure whether AAA should use local database or remote tacacs+ database for user authentication.
By default, AAA uses local database for authentication. New users can be added/deleted using the linux commands (Note that the configuration done using linux commands are not preserved during reboot).
Admin can enable remote tacacs+ server based authentication by selecting the AUTH_PROTOCOL as tacacs+ in this command.
Admins need to configure the tacacs+ server accordingly and ensure that the connectivity to tacacas+ server is available via the management interface.
Once if the admins choose the remote authentication based on tacacs+ server, all user logins will be authenticated by the tacacs+ server.
If the authentication fails, AAA will check the "failthrough" configuration and authenticates the user based on local database if failthrough is enabled.

- Usage:
  ```
  config aaa authentication (tacacs+ | local | default)
  ```

  - Parameters:
    - tacacs+: Enables remote authentication based on tacacs+
    - local: Disables remote authentication and uses local authentication
    - default: Reset back to default value, which is only "local" authentication


- Example:
  ```
  admin@sonic:~$ sudo config aaa authentication login tacacs+
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#aaa--tacacs)

### TACACS+

#### TACACS+ show commands

**show tacacs**

This command displays the global configuration fields and the list of all tacacs servers and their correponding configurations.

- Usage:
  ```
  show tacacs
  ```

- Example:
  ```
  admin@sonic:~$ show tacacs
  TACPLUS global auth_type pap (default)
  TACPLUS global timeout 99
  TACPLUS global passkey <EMPTY_STRING> (default)
  TACPLUS global traceid_authorization False (default)

  TACPLUS_SERVER address 10.11.12.14
                         priority 9
                         tcp_port 50
                         auth_type mschap
                         timeout 10
                         passkey testing789

  TACPLUS_SERVER address 10.0.0.9
                         priority 1
                         tcp_port 49
  ```

#### TACACS+ config commands

This sub-section explains the command "config tacacs" and its sub-commands that are used to configure the following tacacs+ parameters.
Some of the parameters like authtype, passkey and timeout can be either configured at per server level or at global level (global value will be applied if there no server level configuration)

1) Add/Delete the tacacs+ server details.
2) authtype - global configuration that is applied to all servers if there is no server specific configuration.
3) default - reset the authtype, passkey, timeout or traceid-authorization to the default values.
4) passkey - global configuration that is applied to all servers if there is no server specific configuration.
5) timeout - global configuration that is applied to all servers if there is no server specific configuration.
6) traceid-authorization - control whether validated SSH_CLIENT_TRACEID values are sent in TACACS+ command authorization requests.

**config tacacs add**

This command is used to add a TACACS+ server to the tacacs server list.
Note that more than one tacacs+ (maximum of seven) can be added in the device.
When user tries to login, tacacs client shall contact the servers one by one.
When any server times out, device will try the next server one by one based on the priority value configured for that server.
When this command is executed, the configured tacacs+ server addresses are updated in /etc/pam.d/common-auth-sonic configuration file which is being used by tacacs service.

- Usage:
  ```
  config tacacs add <ip_address> [-t|--timeout <seconds>] [-k|--key <secret>] [-a|--type <type>] [-o|--port <port>] [-p|--pri <priority>] [-m|--use-mgmt-vrf]
  ```

  - Parameters:
    - ip_address: TACACS+ server IP address.
    - timeout: Transmission timeout interval in seconds, range 1 to 60, default 5
    - key: Shared secret
    - type: Authentication type, "chap" or "pap" or "mschap" or "login", default is "pap".
    - port: TCP port range is 1 to 65535, default 49
    - pri: Priority, priority range 1 to 64, default 1.
    - use-mgmt-vrf: This means that the server is part of Management vrf, default is "no vrf"


- Example:
  ```
  admin@sonic:~$ sudo config tacacs add 10.11.12.13 -t 10 -k testing789 -a mschap -o 50 -p 9
  ```

  - Example Server Configuration in /etc/pam.d/common-auth-sonic configuration file:
    ```
    auth    [success=done new_authtok_reqd=done default=ignore]     pam_tacplus.so server=10.11.12.14:50 secret=testing789 login=mschap timeout=10  try_first_pass
    auth    [success=done new_authtok_reqd=done default=ignore]     pam_tacplus.so server=10.11.12.24:50 secret=testing789 login=mschap timeout=987654321098765433211
    0987  try_first_pass
    auth    [success=done new_authtok_reqd=done default=ignore]     pam_tacplus.so server=10.0.0.9:49 secret= login=mschap timeout=5  try_first_pass
    auth    [success=done new_authtok_reqd=done default=ignore]     pam_tacplus.so server=10.0.0.8:49 secret= login=mschap timeout=5  try_first_pass
    auth    [success=done new_authtok_reqd=done default=ignore]     pam_tacplus.so server=10.11.12.13:50 secret=testing789 login=mschap timeout=10  try_first_pass
    auth    [success=1 default=ignore]      pam_unix.so nullok try_first_pass
    ```

    *NOTE: In the above example, the servers are stored (sorted) based on the priority value configured for the server.*

**config tacacs delete**

This command is used to delete the tacacs+ servers configured.

- Usage:
  ```
  config tacacs delete <ip_address>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config tacacs delete 10.11.12.13
  ```

**config tacacs authtype**

This command is used to modify the global value for the TACACS+ authtype.
When user has not configured server specific authtype, this global value shall be used for that server.

- Usage:
  ```
  config tacacs authtype (chap | pap | mschap | login)
  ```

- Example:
  ```
  admin@sonic:~$ sudo config tacacs authtype mschap
  ```

**config tacacs default**

This command is used to reset the global value for authtype, passkey, timeout or traceid-authorization to default value.
Default for authtype is "pap", default for passkey is EMPTY_STRING, default for timeout is 5 seconds and default for traceid-authorization is disabled.

- Usage:
  ```
  config tacacs default (authtype | passkey | timeout | traceid-authorization)
  ```

- Example (This will reset the global authtype back to the default value "pap"):
  ```
  admin@sonic:~$ sudo config tacacs default authtype
  ```

**config tacacs passkey**

This command is used to modify the global value for the TACACS+ passkey.
When user has not configured server specific passkey, this global value shall be used for that server.

- Usage:
  ```
  config tacacs passkey <pass_key>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config tacacs passkey testing123
  ```

**config tacacs timeout**

This command is used to modify the global value for the TACACS+ timeout.
When user has not configured server specific timeout, this global value shall be used for that server.


- Usage:
  ```
  config tacacs [default] timeout [<timeout_value_in_seconds>]
  ```

  - Options:
    - Valid values for timeout is 1 to 60 seconds.
    - When the optional keyword "default" is specified, timeout_value_in_seconds parameter wont be used; default value of 5 is used.
    - Configuration using the keyword "default" is introduced in 201904 release.

- Example: To configure non-default timeout value
  ```
  admin@sonic:~$ sudo config tacacs timeout 60
  ```

**config tacacs traceid-authorization**

This command controls whether validated `SSH_CLIENT_TRACEID` values are sent as the `traceid` attribute in TACACS+ command authorization requests. The feature is disabled by default.

- Usage:
  ```
  config tacacs traceid-authorization (enable | disable | default)
  config tacacs default traceid-authorization
  ```

  - Options:
    - `enable`: Send valid `SSH_CLIENT_TRACEID` values in TACACS+ command authorization requests.
    - `disable`: Explicitly disable sending `SSH_CLIENT_TRACEID` values.
    - `default`: Remove the explicit configuration and use the default value, which is disabled.

  The `config tacacs default traceid-authorization` command also restores the disabled default.

- Example:
  ```
  admin@sonic:~$ sudo config tacacs traceid-authorization enable
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#tacacs)



## ACL

This section explains the various show commands and configuration commands available for users.

### ACL show commands

**show acl table**

This command displays either all the ACL tables that are configured or only the specified "TABLE_NAME".
Output from the command displays the table name, type of the table, the list of interface(s) to which the table is bound and the description about the table.

- Usage:
  ```
  show acl table [<table_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show acl table
  Name      Type       Binding          Description      Stage
  --------  ---------  ---------------  ---------------- -------
  EVERFLOW  MIRROR     Ethernet16       EVERFLOW         ingress
                       Ethernet96
                       Ethernet108
                       Ethernet112
                       PortChannel0001
                       PortChannel0002
  SNMP_ACL  CTRLPLANE  SNMP             SNMP_ACL         ingress
  DT_ACL_T1 L3         Ethernet0        DATA_ACL_TABLE_1 egress
                       Ethernet4
                       Ethernet112
                       Ethernet116
  SSH_ONLY  CTRLPLANE  SSH              SSH_ONLY         ingress
  ```

**show acl rule**

This command displays all the ACL rules present in all the ACL tables or only the rules present in specified table "TABLE_NAME" or only the rule matching the RULE_ID option.
Output from the command gives the following information about the rules
1) Table name - ACL table name to which the rule belongs to.
2) Rule name - ACL rule name
3) Priority - Priority for this rule.
4) Action - Action to be performed if the packet matches with this ACL rule.

It can be:
- "DROP"/"FORWARD"("ACCEPT" for control plane ACL)
- "REDIRECT: redirect-object" for redirect rule, where "redirect-object" is either:
    -  physical interface name, e.g. "Ethernet10"
    -  port channel name, e.g. "PortChannel0002"
    -  next-hop IP address, e.g. "10.0.0.1"
    -  next-hop group set of IP addresses with comma separator, e.g. "10.0.0.1,10.0.0.3"
- "MIRROR INGRESS|EGRESS: session-name" for mirror rules, where "session-name" refers to mirror session

Users can choose to have a default permit rule or default deny rule. In case of default "deny all" rule, add the permitted rules on top of the deny rule. In case of the default "permit all" rule, users can add the deny rules on top of it. If users have not configured any rule, SONiC allows all traffic (which is "permit all").

5) Match  - The fields from the packet header that need to be matched against the same present in the incoming traffic.

- Usage:
  ```
  show acl rule [<table_name>] [<rule_id>]
  ```

- Example:
  ```
  admin@sonic:~$ show acl rule
  Table     Rule          Priority    Action                     Match
  --------  ------------  ----------  -------------------------  ----------------------------
  SNMP_ACL  RULE_1        9999        ACCEPT                     IP_PROTOCOL: 17
                                                                 SRC_IP: 1.1.1.1/32
  SSH_ONLY  RULE_2        9998        ACCEPT                     IP_PROTOCOL: 6
                                                                 SRC_IP: 1.1.1.1/32
  EVERFLOW  RULE_3        9997        MIRROR INGRESS: everflow0  SRC_IP: 20.0.0.2/32
  EVERFLOW  RULE_4        9996        MIRROR EGRESS : everflow1  L4_SRC_PORT: 4621
  DATAACL   RULE_5        9995        REDIRECT: Ethernet8        IP_PROTOCOL: 126
  DATAACL   RULE_6        9994        FORWARD                    L4_SRC_PORT: 179
  DATAACL   RULE_7        9993        FORWARD                    L4_DST_PORT: 179
  SNMP_ACL  DEFAULT_RULE  1           DROP                       ETHER_TYPE: 2048
  SSH_ONLY  DEFAULT_RULE  1           DROP                       ETHER_TYPE: 2048
  ```


### ACL config commands
This sub-section explains the list of configuration options available for ACL module.
Note that there is no direct command to add or delete or modify the ACL table and ACL rule.
Existing ACL tables and ACL rules can be updated by specifying the ACL rules in json file formats and configure those files using this CLI command.

**config acl update full**

This command is to update the rules in all the tables or in one specific table in full. If a table_name is provided, the operation will be restricted in the specified table. All existing rules in the specified table or all tables will be removed. New rules loaded from file will be installed. If the table_name is specified, only rules within that table will be removed and new rules in that table will be installed. If the table_name is not specified, all rules from all tables will be removed and only the rules present in the input file will be added.

The command does not modify anything in the list of acl tables. It modifies only the rules present in those pre-existing tables.

In order to create acl tables, either follow the config_db.json method or minigraph method to populate the list of ACL tables.

After creating tables, either the config_db.json method or the minigraph method or the CLI method (explained here) can be used to populate the rules in those ACL tables.

This command updates only the ACL rules and it does not disturb the ACL tables; i.e. the output of "show acl table" is not altered by using this command; only the output of "show acl rule" will be changed after this command.

When "--session_name" optional argument is specified, command sets the session_name for the ACL table with this mirror session name. It fails if the specified mirror session name does not exist.

When "--mirror_stage" optional argument is specified, command sets the mirror action to ingress/egress based on this parameter. By default command sets ingress mirror action in case argument is not specified.

When the optional argument "max_priority"  is specified, each rule’s priority is calculated by subtracting its “sequence_id” value from the “max_priority”. If this value is not passed, the default “max_priority” 10000 is used.

- Usage:
  ```
  config acl update full [--table_name <table_name>] [--session_name <session_name>] [--mirror_stage (ingress | egress)] [--max_priority <priority_value>] <acl_json_file_name>
  ```

  - Parameters:
    - table_name: Specify the name of the ACL table to load. Example: config acl update full "--table_name DT_ACL_T1  /etc/sonic/acl_table_1.json"
    - session_name: Specify the name of the ACL session to load. Example: config acl update full "--session_name mirror_ses1 /etc/sonic/acl_table_1.json"
    - priority_value: Specify the maximum priority to use when loading ACL rules. Example: config acl update full "--max-priority 100  /etc/sonic/acl_table_1.json"

    *NOTE 1: All these optional parameters should be inside double quotes. If none of the options are provided, double quotes are not required for specifying filename alone.*
    *NOTE 2: Any number of optional parameters can be configured in the same command.*

- Examples:
  ```
  admin@sonic:~$ sudo config acl update full /etc/sonic/acl_full_snmp_1_2_ssh_4.json
  admin@sonic:~$ sudo config acl update full "--table_name SNMP-ACL /etc/sonic/acl_full_snmp_1_2_ssh_4.json"
  admin@sonic:~$ sudo config acl update full "--session_name everflow0 /etc/sonic/acl_full_snmp_1_2_ssh_4.json"
  ```

  This command will remove all rules from all the ACL tables and insert all the rules present in this input file.
  Refer the example file [acl_full_snmp_1_2_ssh_4.json](#) that adds two rules for SNMP (Rule1 and Rule2) and one rule for SSH (Rule4)
  Refer an example for input file format [here](https://github.com/sonic-net/sonic-mgmt/blob/master/ansible/roles/test/files/helpers/config_service_acls.sh)
  Refer another example [here](https://github.com/sonic-net/sonic-mgmt/blob/master/ansible/roles/test/tasks/acl/acltb_test_rules_part_1.json)

**config acl update incremental**

This command is used to perform incremental update of ACL rule table. This command gets existing rules from Config DB and compares with rules specified in input file and performs corresponding modifications.

With respect to DATA ACLs, the command does not assume that new dataplane ACLs can be inserted in between by shifting existing ACLs in all ASICs. Therefore, this command performs a full update on dataplane ACLs.
With respect to control plane ACLs, this command performs an incremental update.
If we assume that "file1.json" is the already loaded ACL rules file and if "file2.json" is the input file that is passed as parameter for this command, the following requirements are valid for the input file.
1) First copy the file1.json to file2.json.
2) Remove the unwanted ACL rules from file2.json
3) Add the newly required ACL rules into file2.json.
4) Modify the existing ACL rules (that require changes) in file2.json.

NOTE: If any ACL rule that is already available in file1.json is required even after this command execution, such rules should remain unaltered in file2.json. Don't remove them.
Note that "incremental" is working like "full".

When "--session_name" optional argument is specified, command sets the session_name for the ACL table with this mirror session name. It fails if the specified mirror session name does not exist.

When "--mirror_stage" optional argument is specified, command sets the mirror action to ingress/egress based on this parameter. By default command sets ingress mirror action in case argument is not specified.

When the optional argument "max_priority"  is specified, each rule’s priority is calculated by subtracting its “sequence_id” value from the “max_priority”. If this value is not passed, the default “max_priority” 10000 is used.

- Usage:
  ```
  config acl update incremental [--session_name <session_name>] [--mirror_stage (ingress | egress)] [--max_priority <priority_value>] <acl_json_file_name>
  ```

  - Parameters:
    - table_name: Specify the name of the ACL table to load. Example: config acl update full "--table_name DT_ACL_T1  /etc/sonic/acl_table_1.json"
    - session_name: Specify the name of the ACL session to load. Example: config acl update full "--session_name mirror_ses1 /etc/sonic/acl_table_1.json"
    - priority_value: Specify the maximum priority to use when loading ACL rules. Example: config acl update full "--max-priority 100  /etc/sonic/acl_table_1.json"

    *NOTE 1: All these optional parameters should be inside double quotes. If none of the options are provided, double quotes are not required for specifying filename alone.*
    *NOTE 2: Any number of optional parameters can be configured in the same command.*

- Examples:
  ```
  admin@sonic:~$ sudo config acl update incremental /etc/sonic/acl_incremental_snmp_1_3_ssh_4.json
  ```
  ```
  admin@sonic:~$ sudo config acl update incremental "--session_name everflow0 /etc/sonic/acl_incremental_snmp_1_3_ssh_4.json"
  ```

  Refer the example file [acl_incremental_snmp_1_3_ssh_4.json](#) that adds two rules for SNMP (Rule1 and Rule3) and one rule for SSH (Rule4)
  When this "incremental" command is executed after "full" command, it has removed SNMP Rule2 and added SNMP Rule3 in the example.
  File "acl_full_snmp_1_2_ssh_4.json" has got SNMP Rule1, SNMP Rule2 and SSH Rule4.
  File "acl_incremental_snmp_1_3_ssh_4.json" has got SNMP Rule1, SNMP Rule3 and SSH Rule4.
  This file is created by copying the file "acl_full_snmp_1_2_ssh_4.json" to "acl_incremental_snmp_1_3_ssh_4.json" and then removing SNMP Rule2 and adding SNMP Rule3.

**config acl add table**

This command is used to create new ACL tables.

- Usage:
  ```
  config acl add table [OPTIONS] <table_name> <table_type> [-d <description>] [-p <ports>] [-s (ingress | egress)] [-n <namespace>]
  ```

- Parameters:
  - table_name: The name of the ACL table to create.
  - table_type: The type of ACL table to create (e.g. "L3", "L3V6", "L3V4V6", "MIRROR")
  - description: A description of the table for the user. (default is the table_name)
  - ports: A comma-separated list of ports/interfaces to add to the table. The behavior is as follows:
    - Physical ports will be bound as physical ports
    - Portchannels will be bound as portchannels - passing a portchannel member is invalid
    - VLANs will be expanded into their members (e.g. "Vlan1000" will become "Ethernet0,Ethernet2,Ethernet4...")
  - stage: The stage this ACL table will be applied to, either ingress or egress. (default is ingress)
  - namespace: Namespace name for multi-ASIC platforms. When specified, the table is created in that ASIC's config DB.

- Examples:
  ```
  admin@sonic:~$ sudo config acl add table EXAMPLE L3 -p Ethernet0,Ethernet4 -s ingress
  ```
  ```
  admin@sonic:~$ sudo config acl add table EXAMPLE_2 L3V6 -p Vlan1000,PortChannel0001,Ethernet128 -s egress
  ```
  ```
  admin@sonic:~$ sudo config acl add table EXAMPLE_ASIC0 L3 -p Ethernet0 -n asic0
  ```

**config acl remove table**

This command is used to remove an ACL table.

- Usage:
  ```
  config acl remove table <table_name> [-n <namespace>]
  ```

- Parameters:
  - table_name: The name of the ACL table to remove.
  - namespace: Namespace name for multi-ASIC platforms. When specified, the table is removed from that ASIC's config DB.

- Examples:
  ```
  admin@sonic:~$ sudo config acl remove table EXAMPLE
  ```
  ```
  admin@sonic:~$ sudo config acl remove table EXAMPLE_ASIC0 -n asic0
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#acl)

**aclshow**

This command is used to display: ACL rules, tables and their priority, ACL packets counters, and bytes counters

- Usage:
  ```
  aclshow [-h] [-a] [-c] [-r RULES] [-t TABLES] [-v] [-vv]
  ```

- Parameters:
  - -a, --all: Show all ACL counters
  - -c, --clear: Clear ACL counters statistics
  - -r RULES, --rules RULES: Show only specified ACL rules and their counters
  - -t TABLES, --tables TABLES: Show only specified ACL tables and their counters
  - -vv, --verbose: Verbose output

- Examples:
  ```
  admin@sonic:~$ sudo aclshow -a
  RULE NAME    TABLE NAME    PRIO    PACKETS COUNT    BYTES COUNT
  -----------  ------------  ------  ---------------  -------------
  RULE_1       DATAACL       9999    0                0
  RULE_2       DATAACL       9998    0                0
  RULE_1       SNMP_ACL      9999    N/A              N/A
  ```

  If the `PACKETS COUNT` and `BYTES COUNT` fields have the `N/A` value it means either that the ACL rule is invalid or it is a `control plane` ACL and those counters are created in Linux, not in SONiC `COUNTERS_DB` and the [iptables](https://linux.die.net/man/8/iptables) utility should be used to view those counters.

  If the `PACKETS COUNT` and `BYTES COUNT` fields have some numeric value it means that it is a SONiC ACL's and those counters are created in SONiC `COUNTERS_DB`.

## ASIC SDK health event

### ASIC SDK health event config commands

**config asic-sdk-health-event suppress **

This command is for a customer to configure the categories that he/she wants to suppress for a certain severity.

- Usage:
  ```
  config config asic-sdk-health-event suppress <severity> [--category-list <category-list>|<none>|<all>] [--max-events <max-events>]
  ```

  - Parameters:
    - severity: Specify the severity whose ASIC/SDK health events to be suppressed. It can be one of `fatal`, `warning`, and `notice`.
    - category-list: Specify the categories from which the ASIC/SDK health events to be suppressed. It is a list whose element is one of `software`, `firmware`, `cpu_hw`, `asic_hw` separated by a comma.
      If the category-list is `none`, none category is suppressed and all the categories will be notified for `severity`. In this case, it will not be stored in the CONFIG_DB.
      If the category-list is `all`, all the categories are suppressed and none category will be notified for `severity`.
    - max-events: Specify the maximum number of events of the severity to be stored in the STATE_DB.
      There is no limitation if the max-events is 0. In this case, it will not be stored in the CONFIG_DB.

- Examples:
  ```
  admin@sonic:~$ sudo config asic-sdk-health-event suppress fatal --category-list cpu_hw,software --max-events 10240
  ```

  This command will suppress ASIC/SDK health events whose severity is fatal and cagetory is cpu_hw or software. Maximum number of such events in the STATE_DB is 10240.

### ASIC SDK health event show commands

**show asic-sdk-health-event received**

This command displays the received ASIC/SDK health events.

- Usage:
  ```
  show asic-sdk-health-event received [-n <asicname>]
  ```

- Details:
  - show asic-sdk-health-event received: Display the ASIC/SDK health events received on all ASICs
  - show asic-sdk-health-event received -n asic0: Display all the ASIC/SDK health events received on asic0


- Example:
  ```
  admin@sonic:~$ show asic-sdk-health-event received
  Time                 Severity     Category   Description
  -------------------  -----------  ---------  -----------------
  2023-10-20 05:07:34  fatal        firmware   Command timeout
  2023-10-20 03:06:25  fatal        software   SDK daemon keep alive failed
  2023-10-20 05:07:34  fatal        asic_hw    Uncorrectable ECC error
  2023-10-20 01:58:43  notice       asic_hw    Correctable ECC error
  ```

- Example on a multi ASIC system:
  ```
  admin@sonic:~$ show asic-sdk-health-event received
  asic0:
  Time                 Severity     Category   Description
  -------------------  -----------  ---------  -----------------
  2023-10-20 05:07:34  fatal        firmware   Command timeout
  2023-10-20 03:06:25  fatal        software   SDK daemon keep alive failed
  asic1:
  Time                 Severity     Category   Description
  -------------------  -----------  ---------  -----------------
  2023-10-20 05:07:34  fatal        asic_hw    Uncorrectable ECC error
  2023-10-20 01:58:43  notice       asic_hw    Correctable ECC error
  ```

Optionally, you can specify the asic name in order to display the ASIC/SDK health events received on that particular ASIC on a multi ASIC system

- Example:
  ```
  admin@sonic:~$ show asic-sdk-health-event received -n asic1
  asic1:
  Time                 Severity     Category   Description
  -------------------  -----------  ---------  -----------------
  2023-10-20 05:07:34  fatal        firmware   Command timeout
  ```

**show asic-sdk-health-event suppress-configuration**

This command displays the suppressed category list and maximum number of events of ASIC/SDK health events.

- Usage:
  ```
  show asic-sdk-health-event suppressed-category-list [-n <asicname>]
  ```

- Details:
  - show asic-sdk-health-event suppress-configuration: Display the ASIC/SDK health event suppress category list and maximum number of events on all ASICs
  - show asic-sdk-health-event suppress-configuration -n asic0: Display all the ASIC/SDK health event suppress category list and maximum number of events on asic0


- Example:
  ```
  admin@sonic:~$ show asic-sdk-health-event suppress-configuration
  Severity    Suppressed category-list    Max events
  ----------  --------------------------  ------------
  fatal       software                    unlimited
  notice      none                        1024
  warning     firmware,asic_hw            10240
  ```

- Example on a multi ASIC system:
  ```
  admin@sonic:~$ show asic-sdk-health-event suppress-configuration
  asic0:
  Severity    Suppressed category-list    Max events
  ----------  --------------------------  ------------
  notice      none                        1024
  warning     firmware,asic_hw            10240
  asic1:
  Severity    Suppressed category-list    Max events
  ----------  --------------------------  ------------
  fatal       software                    unlimited
  ```

Optionally, you can specify the asic name in order to display the ASIC/SDK health event suppress category list on that particular ASIC on a multi ASIC system

- Example:
  ```
  admin@sonic:~$ show asic-sdk-health-event suppress-configuration -n asic1
  asic1:
  Severity    Suppressed category-list    Max events
  ----------  --------------------------  ------------
  fatal       software                    unlimited
  ```

### ASIC SDK health event clear commands

**sonic-clear asic-sdk-health-event**

This command clears all the received ASIC/SDK health events.

- Usage:
  ```
  sonic-clear asic-sdk-health-event [-n <asicname>]
  ```

- Details:
  - sonic-clear asic-sdk-health-event: Clear the ASIC/SDK health events received on all ASICs
  - sonic-clear asic-sdk-health-event -n asic0: Display all the ASIC/SDK health events received on asic0


- Example:
  ```
  admin@sonic:~$ sonic-clear asic-sdk-health-event
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#asic-sdk-health-event)

## ARP & NDP

### ARP show commands

**show arp**

This command displays the ARP entries in the device with following options.
1) Display the entire table.
2) Display the ARP entries learnt on a specific interface.
3) Display the ARP of a specific ip-address.
4) On multi-ASIC platforms, filter by namespace and display option (all or frontend interfaces).

- Usage:
  ```
  show arp [-if <interface_name>] [<ip_address>] [-n|--namespace <namespace>] [-d|--display all|frontend]
  ```

- Details:
  - show arp: Displays all entries
  - show arp -if <ifname>: Displays the ARP specific to the specified interface.
  - show arp <ip-address>: Displays the ARP specific to the specified ip-address.
  - -n, --namespace: (Multi-ASIC) Namespace name. Omit to show all namespaces.
  - -d, --display: (Multi-ASIC) all = all interfaces, frontend = external interfaces only.


- Example:
  ```
  admin@sonic:~$ show arp
   Address          MacAddress            Iface         Vlan
  -------------     -----------------     -------       ------
  192.168.1.183     88:5a:92:fb:bf:41     Ethernet44    -
  192.168.1.175     88:5a:92:fc:95:81     Ethernet28    -
  192.168.1.181     e4:c7:22:c1:07:7c     Ethernet40    -
  192.168.1.179     88:5a:92:de:a8:bc     Ethernet36    -
  192.168.1.118     00:1c:73:3c:de:43     Ethernet64    -
  192.168.1.11      00:1c:73:3c:e1:38     Ethernet88    -
  192.168.1.161     24:e9:b3:71:3a:01     Ethernet0     -
  192.168.1.189     24:e9:b3:9d:57:41     Ethernet56    -
  192.168.1.187     74:26:ac:8b:8f:c1     Ethernet52    -
  192.168.1.165     88:5a:92:de:a0:7c     Ethernet8     -

  Total number of entries 10
  ```

Optionally, you can specify the interface in order to display the ARPs learnt on that particular interface

- Example:
  ```
  admin@sonic:~$ show arp -if Ethernet40
  Address          MacAddress          Iface        Vlan
  -------------    -----------------   ----------   ------
  192.168.1.181    e4:c7:22:c1:07:7c   Ethernet40   -
  Total number of entries 1
  ```

Optionally, you can specify an IP address in order to display only that particular entry

- Example:
  ```
  admin@sonic:~$ show arp 192.168.1.181
  Address          MacAddress          Iface        Vlan
  -------------    -----------------   ----------   ------
  192.168.1.181    e4:c7:22:c1:07:7c   Ethernet40   -
  Total number of entries 1
  ```

### NDP show commands

**show ndp**

This command displays either all the IPv6 neighbor mac addresses, or for a particular IPv6 neighbor, or for all IPv6 neighbors reachable via a specific interface. On multi-ASIC platforms, supports namespace and display filters.

- Usage:
  ```
  show ndp [-if|--iface <interface_name>] [<ipv6_address>] [-n|--namespace <namespace>] [-d|--display all|frontend]
  ```

- Details:
  - -n, --namespace: (Multi-ASIC) Namespace name. Omit to show all namespaces.
  - -d, --display: (Multi-ASIC) all = all interfaces, frontend = external interfaces only.

- Example (show all IPv6 neighbors):
  ```
  admin@sonic:~$ show ndp
  Address                   MacAddress         Iface    Vlan    Status
  ------------------------  -----------------  -------  ------  ---------
  fe80::20c:29ff:feb8:b11e  00:0c:29:b8:b1:1e  eth0     -       REACHABLE
  fe80::20c:29ff:feb8:cff0  00:0c:29:b8:cf:f0  eth0     -       REACHABLE
  fe80::20c:29ff:fef9:324   00:0c:29:f9:03:24  eth0     -       REACHABLE
  Total number of entries 3
  ```

- Example (show specific IPv6 neighbor):
  ```
  admin@sonic:~$ show ndp fe80::20c:29ff:feb8:b11e
  Address                   MacAddress         Iface    Vlan    Status
  ------------------------  -----------------  -------  ------  ---------
  fe80::20c:29ff:feb8:b11e  00:0c:29:b8:b1:1e  eth0     -       REACHABLE
  Total number of entries 1
  ```

- Example (show IPv6 neighbors learned on a specific interface):
  ```
  admin@sonic:~$ show ndp -if eth0
  Address                   MacAddress         Iface    Vlan    Status
  ------------------------  -----------------  -------  ------  ---------
  fe80::20c:29ff:feb8:b11e  00:0c:29:b8:b1:1e  eth0     -       REACHABLE
  fe80::20c:29ff:feb8:cff0  00:0c:29:b8:cf:f0  eth0     -       REACHABLE
  fe80::20c:29ff:fef9:324   00:0c:29:f9:03:24  eth0     -       REACHABLE
  Total number of entries 3
  ```

### ARP clear commands

**sonic-clear arp**

This command clears the IP ARP table. On multi-ASIC platforms, namespace is required to target a specific ASIC.

- Usage:
  ```
  sonic-clear arp [<ip_address>] [-n|--namespace <namespace>]
  ```

- Details:
  - sonic-clear arp: Clears all ARP entries (single-ASIC) or requires -n on multi-ASIC.
  - sonic-clear arp <ip_address>: Clears the ARP entry for the given IP.
  - -n, --namespace: (Multi-ASIC, required) Namespace name (e.g. asic0).

### NDP clear commands

**sonic-clear ndp**

This command clears the IPv6 NDP table. On multi-ASIC platforms, namespace is required to target a specific ASIC.

- Usage:
  ```
  sonic-clear ndp [<ipv6_address>] [-n|--namespace <namespace>]
  ```

- Details:
  - sonic-clear ndp: Clears all NDP entries (single-ASIC) or requires -n on multi-ASIC.
  - sonic-clear ndp <ipv6_address>: Clears the NDP entry for the given IPv6 address.
  - -n, --namespace: (Multi-ASIC, required) Namespace name (e.g. asic0).

Go Back To [Beginning of the document](#) or [Beginning of this section](#arp--ndp)

## BMC

On Switch-Host platforms, the BMC peer on the USB/BMC link may run OpenBMC (Redfish) or
SONiC-on-BMC (Redis). The type is defined per HwSKU by the `os` field (`openbmc` or
`sonic`) in `bmc_os.json` in the HwSKU directory
(`/usr/share/sonic/device/<platform>/<hwsku>/bmc_os.json`). When the file is missing or
invalid, the default is `sonic`. To change the BMC OS, edit this file. Use
`show platform bmc os` to display the current value.

All BMC commands are supported only when run on the Switch-Host (not on the BMC
itself). OpenBMC-only commands (Redfish session management: `reset-root-password`,
`open-session`, `close-session`) additionally require `os` to be `openbmc`.
`show platform bmc eeprom` and `show platform bmc summary` work for both: OpenBMC returns full Redfish
EEPROM fields and firmware version; SONiC BMC returns Manufacturer, Model, PartNumber, and
SerialNumber from remote STATE_DB, with PowerState derived from BMC reachability (ping) and
FirmwareVersion shown as `N/A`.

### BMC config commands

**config bmc open-session**

This command opens a session with the BMC and returns session credentials. Supported only
when BMC OS is `openbmc`.

- Usage:
  ```
  config bmc open-session
  ```

- Example:
  ```
  admin@sonic:~$ sudo config bmc open-session
  Session ID: qL8mAGlFvw
  Token: ndCMbgPVd3d1LpRXXkTJ
  ```

**config bmc close-session**

This command closes a BMC session using the provided session ID. Supported only when BMC
OS is `openbmc`.

- Usage:
  ```
  config bmc close-session --session-id <session_id>
  ```

- Options:
  - `-s, --session-id`: Session ID to close (required)

- Example:
  ```
  admin@sonic:~$ sudo config bmc close-session --session-id qL8mAGlFvw
  Session closed successfully
  ```

**config bmc reset-root-password**

This command resets the BMC root password to default. Supported only when BMC OS is
`openbmc`.

- Usage:
  ```
  config bmc reset-root-password
  ```

- Example:
  ```
  admin@sonic:~$ sudo config bmc reset-root-password
  BMC root password reset successful
  ```

### BMC chassis module commands

**config chassis modules shutdown-timeout**

Set the switch-host graceful shutdown timeout in seconds. The default is 120; 0 skips the graceful wait and requests forced power-off. Existing configured values are preserved. The command accepts nonnegative integers without an upper limit and checks nothing against the switch host, so the value has to be qualified against the host's budget by the platform owner:

- Too low, and every shutdown is recorded `SUCCESS_FORCED` with reason `deadline` even when the host finished its teardown. The timeout must cover the request, the host's measured pre-shutdown time and the status polling. To keep a failed host check reported as `check_failed` rather than `deadline`, it must also cover the host's `switch_host_halt_services_timeout`, a switch-host `platform.json` key with no CLI that defaults to 60 seconds.
- Too high, and the host watchdog armed by `reboot -p` (at least 180 seconds) can fire before the BMC removes power. The timeout plus polling and power-off latency must stay inside the watchdog, and the timeout must stay below the reboot backend's 260-second wait.

Requalify both values whenever either changes. The reason behind a forced result is `op_reason` in STATE_DB `HOST_STATE|switch-host` and in the `OP_DONE` syslog line from `bmcctld`.

- Usage:
  ```bash
  config chassis modules shutdown-timeout SWITCH-HOST <seconds>
  ```

To restart the switch host, shut it down and then start it again:

```bash
config chassis modules shutdown SWITCH-HOST
config chassis modules startup SWITCH-HOST
```

The second command may be written while the shutdown is still in flight: it
is queued and runs once the shutdown has completed. The `OP_DONE` syslog line
from `bmcctld` reports each step's result.

Go Back To [Beginning of the document](#) or [Beginning of this section](#bmc)

## BFD

### BFD show commands

**show bfd summary**

This command displays the state and key parameters of all BFD sessions.

- Usage:
  ```
  show bfd summary [-n <namespace>]
  ```
- Example:
  ```
  >> show bfd summary
  Total number of BFD sessions: 3
  Peer Addr    Interface    Vrf      State    Type          Local Addr      TX Interval    RX Interval    Multiplier  Multihop
  -----------  -----------  -------  -------  ------------  ------------  -------------  -------------  ------------  ----------
  10.0.1.1     default      default  DOWN     async_active  10.0.0.1                300            500             3  true
  10.0.2.1     Ethernet12   default  UP       async_active  10.0.0.1                200            600             3  false
  2000::10:1   default      default  UP       async_active  2000::1                 100            700             3  false
  ```

**show bfd peer**

This command displays the state and key parameters of all BFD sessions that match an IP address.

- Usage:
  ```
  show bfd peer <peer-ip> [-n <namespace>]
  ```
- Example:
  ```
  >> show bfd peer 10.0.1.1
  Total number of BFD sessions for peer IP 10.0.1.1: 1
  Peer Addr    Interface    Vrf      State    Type          Local Addr      TX Interval    RX Interval    Multiplier  Multihop
  -----------  -----------  -------  -------  ------------  ------------  -------------  -------------  ------------  ----------
  10.0.1.1     default      default  DOWN     async_active  10.0.0.1                300            500             3  true
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#bfd)

## BGP

This section explains the BGP show and configuration commands supported by SONiC's FRR routing stack.

### BGP show commands


**show ip bgp summary**

This command displays the summary of all configured IPv4 BGP neighbors and their states.

- Usage:

  ```
  show ip bgp summary
  ```

- Example:
  ```
  admin@sonic:~$ show ip bgp summary

  IPv4 Unicast Summary:
  BGP router identifier 10.1.0.32, local AS number 65100 vrf-id 0
  BGP table version 6465
  RIB entries 12807, using 2001 KiB of memory
  Peers 4, using 83 KiB of memory
  Peer groups 2, using 128 bytes of memory

  Neighbor        V         AS MsgRcvd MsgSent   TblVer  InQ OutQ  Up/Down State/PfxRcd NeighborName
  10.0.0.57       4      64600    3995    4001        0    0    0 00:39:32         6400 Lab-T1-01
  10.0.0.59       4      64600    3995    3998        0    0    0 00:39:32         6400 Lab-T1-02
  10.0.0.61       4      64600    3995    4001        0    0    0 00:39:32         6400 Lab-T1-03
  10.0.0.63       4      64600    3995    3998        0    0    0 00:39:32         6400 NotAvailable

  Total number of neighbors 4
  ```
**show ip bgp neighbors**

This command displays IPv4 BGP neighbor details when no optional argument is specified.

When an optional IPv4 address or configured interface name is specified, it displays detailed information about that neighbor. Interface names identify unnumbered neighbors and must preserve the case of the configured key, for example `Ethernet16`.

Command has got additional optional arguments to display only the advertised routes, or the received routes, or all routes.

Use `show ipv6 bgp neighbors <ipv6-address>` to display details for an IPv6 neighbor.


- Usage:

  ```
  show ip bgp neighbors [(<ipv4-address> | <interface-name>) [advertised-routes | received-routes | routes]]
  ```

Interface-based examples:

```
show ip bgp neighbors Ethernet16
show ip bgp neighbors Ethernet16 advertised-routes
show ip bgp vrf Vrf-red neighbors Ethernet16 routes
```

- Example:
  ```
  admin@sonic:~$ show ip bgp neighbors
  BGP neighbor is 10.0.0.57, remote AS 64600, local AS 65100, external link
  Description: ARISTA01T1
  BGP version 4, remote router ID 100.1.0.29, local router ID 10.1.0.32
  BGP state = Established, up for 00:42:15
  Last read 00:00:00, Last write 00:00:03
  Hold time is 10, keepalive interval is 3 seconds
  Configured hold time is 10, keepalive interval is 3 seconds
  Neighbor capabilities:
    4 Byte AS: advertised and received
    AddPath:
      IPv4 Unicast: RX advertised IPv4 Unicast and received
    Route refresh: advertised and received(new)
    Address Family IPv4 Unicast: advertised and received
    Hostname Capability: advertised (name: sonic-z9264f-9251,domain name: n/a) not received
    Graceful Restart Capabilty: advertised and received
      Remote Restart timer is 300 seconds
      Address families by peer:
        none
  Graceful restart information:
    End-of-RIB send: IPv4 Unicast
    End-of-RIB received: IPv4 Unicast
  Message statistics:
    Inq depth is 0
    Outq depth is 0
                         Sent       Rcvd
    Opens:                  2          1
    Notifications:          2          0
    Updates:             3206       3202
    Keepalives:           845        847
    Route Refresh:          0          0
    Capability:             0          0
    Total:               4055       4050
  Minimum time between advertisement runs is 0 seconds

  For address family: IPv4 Unicast
   Update group 1, subgroup 1
   Packet Queue length 0
   Inbound soft reconfiguration allowed
   Community attribute sent to this neighbor(all)
   6400 accepted prefixes

   Connections established 1; dropped 0
   Last reset 00:42:37, due to NOTIFICATION sent (Cease/Connection collision resolution)
   Local host: 10.0.0.56, Local port: 179
   Foreign host: 10.0.0.57, Foreign port: 46419
   Nexthop: 10.0.0.56
   Nexthop global: fc00::71
   Nexthop local: fe80::2204:fff:fe36:9449
   BGP connection: shared network
   BGP Connect Retry Timer in Seconds: 120
   Read thread: on  Write thread: on
  ```

Optionally, you can specify an IPv4 address or configured interface name to display only that particular neighbor. In this mode, you can optionally specify whether you want to display all routes advertised to the specified neighbor, all routes received from the specified neighbor or all routes (received and accepted) from the specified neighbor.

- Example:
  ```
  admin@sonic:~$ show ip bgp neighbors 10.0.0.57

  admin@sonic:~$ show ip bgp neighbors 10.0.0.57 advertised-routes

  admin@sonic:~$ show ip bgp neighbors 10.0.0.57 received-routes

  admin@sonic:~$ show ip bgp neighbors 10.0.0.57 routes
  ```

**show ip bgp network [[<ipv4-address>|<ipv4-prefix>] [(bestpath | multipath | longer-prefixes | json)]]**

This command displays all the details of IPv4 Border Gateway Protocol (BGP) prefixes.

- Usage:


  ```
  show ip bgp network [[<ipv4-address>|<ipv4-prefix>] [(bestpath | multipath | longer-prefixes | json)]]
  ```

- Example:

  NOTE: The "longer-prefixes" option is only available when a network prefix with a "/" notation is used.

  ```
  admin@sonic:~$ show ip bgp network

  admin@sonic:~$ show ip bgp network 10.1.0.32 bestpath

  admin@sonic:~$ show ip bgp network 10.1.0.32 multipath

  admin@sonic:~$ show ip bgp network 10.1.0.32 json

  admin@sonic:~$ show ip bgp network 10.1.0.32/32 bestpath

  admin@sonic:~$ show ip bgp network 10.1.0.32/32 multipath

  admin@sonic:~$ show ip bgp network 10.1.0.32/32 json

  admin@sonic:~$ show ip bgp network 10.1.0.32/32 longer-prefixes
  ```

**show ipv6 bgp summary**

This command displays the summary of all IPv6 bgp neighbors that are configured and the corresponding states.

- Usage:

  ```
  show ipv6 bgp summary
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 bgp summary
  BGP router identifier 10.1.0.32, local AS number 65100 vrf-id 0
  BGP table version 12803
  RIB entries 12805, using 2001 KiB of memory
  Peers 4, using 83 KiB of memory
  Peer groups 2, using 128 bytes of memory

  Neighbor        V         AS MsgRcvd MsgSent   TblVer  InQ OutQ  Up/Down State/PfxRcd NeighborName
  fc00::72        4      64600    3995    5208        0    0    0 00:39:30         6400 Lab-T1-01
  fc00::76        4      64600    3994    5208        0    0    0 00:39:30         6400 Lab-T1-02
  fc00::7a        4      64600    3993    5208        0    0    0 00:39:30         6400 Lab-T1-03
  fc00::7e        4      64600    3993    5208        0    0    0 00:39:30         6400 Lab-T1-04

  Total number of neighbors 4
  ```
**show ipv6 bgp neighbors**

This command displays IPv6 BGP neighbor information. A neighbor can be selected by IPv6 address or by the case-sensitive configured interface name of an unnumbered neighbor. Options are available to display advertised routes, received routes, or routes. The interface must be a configured BGP neighbor; arbitrary interface names are not accepted.


- Usage:

  ```
  show ipv6 bgp neighbors [(<ipv6-address> | <interface-name>) [advertised-routes | received-routes | routes]]
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 bgp neighbors fc00::72 advertised-routes

  admin@sonic:~$ show ipv6 bgp neighbors fc00::72 received-routes

  admin@sonic:~$ show ipv6 bgp neighbors fc00::72 routes
  ```

Interface-based examples:

```
show ipv6 bgp neighbors Ethernet16
show ipv6 bgp neighbors Ethernet16 advertised-routes
show ipv6 bgp vrf Vrf-red neighbors Ethernet16 routes
```

**show ipv6 bgp network [[<ipv6-address>|<ipv6-prefix>] [(bestpath | multipath | longer-prefixes | json)]]

This command displays all the details of IPv6 Border Gateway Protocol (BGP) prefixes.

- Usage:


  ```
  show ipv6 bgp network [[<ipv6-address>|<ipv6-prefix>] [(bestpath | multipath | longer-prefixes | json)]]
  ```

- Example:

  NOTE: The "longer-prefixes" option is only available when a network prefix with a "/" notation is used.

  ```
  admin@sonic:~$ show ipv6 bgp network

  admin@sonic:~$ show ipv6 bgp network fc00::72 bestpath

  admin@sonic:~$ show ipv6 bgp network fc00::72 multipath

  admin@sonic:~$ show ipv6 bgp network fc00::72 json

  admin@sonic:~$ show ipv6 bgp network fc00::72/64 bestpath

  admin@sonic:~$ show ipv6 bgp network fc00::72/64 multipath

  admin@sonic:~$ show ipv6 bgp network fc00::72/64 json

  admin@sonic:~$ show ipv6 bgp network fc00::72/64 longer-prefixes
  ```




**show route-map**

This command displays the routing policy that takes precedence over the other route processes that are configured.

- Usage:
  ```
  show route-map
  ```

- Example:
  ```
  admin@sonic:~$ show route-map
  ZEBRA:
  route-map RM_SET_SRC, permit, sequence 10
    Match clauses:
    Set clauses:
      src 10.12.0.102
    Call clause:
    Action:
      Exit routemap
  ZEBRA:
  route-map RM_SET_SRC6, permit, sequence 10
    Match clauses:
    Set clauses:
      src fc00:1::102
    Call clause:
    Action:
      Exit routemap
  BGP:
  route-map FROM_BGP_SPEAKER_V4, permit, sequence 10
    Match clauses:
    Set clauses:
    Call clause:
    Action:
      Exit routemap
  BGP:
  route-map TO_BGP_SPEAKER_V4, deny, sequence 10
    Match clauses:
    Set clauses:
    Call clause:
    Action:
      Exit routemap
  BGP:
  route-map ISOLATE, permit, sequence 10
    Match clauses:
    Set clauses:
      as-path prepend 65000
    Call clause:
    Action:
      Exit routemap
  ```

**show suppress-fib-pending**

This command is used to show the status of suppress pending FIB feature.
When enabled, BGP will not advertise routes which aren't yet offloaded.

- Usage:
  ```
  show suppress-fib-pending
  ```

- Examples:
  ```
  admin@sonic:~$ show suppress-fib-pending
  Enabled
  ```
  ```
  admin@sonic:~$ show suppress-fib-pending
  Disabled
  ```

**show bgp device-global**

This command displays BGP device global configuration.

- Usage:
  ```bash
  show bgp device-global
  ```

- Options:
  - _-j,--json_: display in JSON format

- Example:
  ```bash
  admin@sonic:~$ show bgp device-global
  TSA      W-ECMP
  -------  -------
  enabled  enabled
  ```

**show ip bgp aggregate-address**

This command displays configured IPv4 BGP aggregate addresses from the CONFIG_DB.

- Usage:
  ```
  show ip bgp aggregate-address
  ```

- Example:
  ```
  admin@sonic:~$ show ip bgp aggregate-address
  Flags: A - As Set, B - BBR Required, S - Summary Only

  Prefix          State    Option Flags    Aggregate Address Prefix List    Contributing Address Prefix List
  --------------  -------  --------------  -------------------------------  ----------------------------------
  10.0.0.0/24     N/A      A,B,S
  192.168.0.0/24  Active   B               AGG_ROUTES_V4                    AGG_CONTRIBUTING_ROUTES_V4
  ```

**show ipv6 bgp aggregate-address**

This command displays configured IPv6 BGP aggregate addresses from the CONFIG_DB.

- Usage:
  ```
  show ipv6 bgp aggregate-address
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 bgp aggregate-address
  Flags: A - As Set, B - BBR Required, S - Summary Only

  Prefix       State    Option Flags    Aggregate Address Prefix List    Contributing Address Prefix List
  -----------  -------  --------------  -------------------------------  ----------------------------------
  fc00:1::/64  Active   A               AGG_ROUTES_V6                    AGG_CONTRIBUTING_ROUTES_V6
  fc00:3::/64  N/A      B,S
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#bgp)

### BGP config commands

This sub-section explains the list of configuration options available for BGP module for both IPv4 and IPv6 BGP neighbors.

**config bgp shutdown all**

This command is used to shutdown all the BGP IPv4 & IPv6 sessions.
When the session is shutdown using this command, BGP state in "show ip bgp summary" is displayed as "Idle (Admin)"

- Usage:
  ```
  config bgp shutdown all
  ```

- Example:
  ```
  admin@sonic:~$ sudo config bgp shutdown all
  ```

**config bgp shutdown neighbor**

This command shuts down a BGP session by the neighbor's IP address, interface name (for an unnumbered neighbor), or hostname. The dedicated interface lookup is case-sensitive and checks both the neighbor key and the corresponding `INTERFACE`, `PORTCHANNEL_INTERFACE`, `VLAN_INTERFACE`, or `VLAN_SUB_INTERFACE` table. If it does not match, the existing lowercase neighbor-key and hostname lookups are retained. Hostname lookup still applies to all neighbors with that name.

- Usage:
  ```
  sudo config bgp shutdown neighbor (<ip_address> | <interface_name> | <hostname>)
  ```

- Examples:
  ```
  admin@sonic:~$ sudo config bgp shutdown neighbor 192.168.1.124
  ```
  ```
  admin@sonic:~$ sudo config bgp shutdown neighbor SONIC02SPINE
  ```
  ```
  admin@sonic:~$ sudo config bgp shutdown neighbor Ethernet16
  ```


**config bgp startup all**

This command is used to start up all the IPv4 & IPv6 BGP neighbors

- Usage:
  ```
  config bgp startup all
  ```

- Example:
  ```
  admin@sonic:~$ sudo config bgp startup all
  ```


**config bgp startup neighbor**

This command starts up a BGP session by the neighbor's IP address, interface name (for an unnumbered neighbor), or hostname. The dedicated interface lookup is case-sensitive and checks both the neighbor key and the corresponding `INTERFACE`, `PORTCHANNEL_INTERFACE`, `VLAN_INTERFACE`, or `VLAN_SUB_INTERFACE` table. If it does not match, the existing lowercase neighbor-key and hostname lookups are retained. Hostname lookup still applies to all neighbors with that name.

- Usage:
  ```
  config bgp startup neighbor (<ip-address> | <interface_name> | <hostname>)
  ```

- Examples:
  ```
  admin@sonic:~$ sudo config bgp startup neighbor 192.168.1.124
  ```
  ```
  admin@sonic:~$ sudo config bgp startup neighbor SONIC02SPINE
  ```
  ```
  admin@sonic:~$ sudo config bgp startup neighbor Ethernet16
  ```


**config bgp remove neighbor**

This command is used to remove particular BGP neighbor configuration using the IP address, interface name (for an unnumbered neighbor), or hostname.

- Usage:
  ```
  config bgp remove neighbor <neighbor_ip_or_hostname>
  ```

- Examples:
  ```
  admin@sonic:~$ sudo config bgp remove neighbor 192.168.1.124
  ```
  ```
  admin@sonic:~$ sudo config bgp remove neighbor 2603:10b0:b0f:346::4a
  ```
  ```
  admin@sonic:~$ sudo config bgp remove neighbor SONIC02SPINE
  ```
  ```
  admin@sonic:~$ sudo config bgp remove neighbor Ethernet16
  ```

**config suppress-fib-pending**

This command is used to enable or disable announcements of routes not yet installed in the HW.
Once enabled, BGP will not advertise routes which aren't yet offloaded.

- Usage:
  ```
  config suppress-fib-pending <enabled|disabled>
  ```

- Examples:
  ```
  admin@sonic:~$ sudo config suppress-fib-pending enabled
  ```
  ```
  admin@sonic:~$ sudo config suppress-fib-pending disabled 
  ```

**config bgp device-global tsa/w-ecmp**

This command is used to manage BGP device global configuration.

Feature list:
1. TSA - Traffic-Shift-Away
2. W-ECMP - Weighted-Cost Multi-Path

- Usage:
  ```bash
  config bgp device-global tsa <enabled|disabled>
  config bgp device-global w-ecmp <enabled|disabled>
  ```

- Examples:
  ```bash
  admin@sonic:~$ config bgp device-global tsa enabled
  admin@sonic:~$ config bgp device-global w-ecmp enabled
  ```

**config bgp aggregate-address add**

This command adds a BGP aggregate address entry to the CONFIG_DB.

- Usage:
  ```
  config bgp aggregate-address add <ip-prefix> [--bbr-required] [--summary-only] [--as-set]
      [--aggregate-address-prefix-list <name>] [--contributing-address-prefix-list <name>]
  ```

- Options:
  - _--bbr-required_: set if BBR is required for generating aggregate address
  - _--summary-only_: only advertise the summary of aggregate address
  - _--as-set_: include the AS set when advertising the aggregated address
  - _--aggregate-address-prefix-list_: prefix list to match aggregated address
  - _--contributing-address-prefix-list_: prefix list to filter contributing addresses

- Examples:
  ```
  admin@sonic:~$ sudo config bgp aggregate-address add 192.168.0.0/24 --bbr-required --summary-only
  ```
  ```
  admin@sonic:~$ sudo config bgp aggregate-address add fc00:1::/64 --as-set --aggregate-address-prefix-list AGG_ROUTES_V6 --contributing-address-prefix-list AGG_CONTRIBUTING_ROUTES_V6
  ```

**config bgp aggregate-address remove**

This command removes a BGP aggregate address entry from the CONFIG_DB.

- Usage:
  ```
  config bgp aggregate-address remove <ip-prefix>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config bgp aggregate-address remove 192.168.0.0/24
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#bgp)

## Console

This section explains all Console show commands and configuration options that are supported in SONiC.

All commands are used only when SONiC is used as console switch.

All commands under this section are not applicable when SONiC used as regular switch.

### Console show commands

**show line**

This command displays serial port or a virtual network connection status.
Session ownership comes from the running terminal processes. When Redis protection is enabled for STATE_DB, console display commands run by ordinary users leave the saved session state alone.

- Usage:
  ```
  show line (-b|--breif)
  ```

- Example:
  ```
  admin@sonic:~$ show line
    Line    Baud    Flow Control    PID    Start Time    Device
  ------  ------  --------------  -----  ------------  --------
       1    9600         Enabled      -             -   switch1
       2       -        Disabled      -             -
       3       -        Disabled      -             -
       4       -        Disabled      -             -
       5       -        Disabled      -             -
  ```

Optionally, you can display configured console ports only by specifying the `-b` or `--breif` flag.

- Example:
  ```
  admin@sonic:~$ show line -b
    Line    Baud    Flow Control    PID    Start Time    Device
  ------  ------  --------------  -----  ------------  --------
       1    9600         Enabled      -             -   switch1
  ```

### Console config commands

This sub-section explains the list of configuration options available for console management module.

**config console enable**

This command is used to enable SONiC console switch feature.

- Usage:
  ```
  config console enable
  ```

- Example:
  ```
  admin@sonic:~$ sudo config console enable
  ```

**config console disable**

This command is used to disable SONiC console switch feature.

- Usage:
  ```
  config console disable
  ```

- Example:
  ```
  admin@sonic:~$ sudo config console disable
  ```

**config console add**

This command is used to add a console port setting.

- Usage:
  ```
  config console add <port_name> [--baud|-b <baud_rate>] [--flowcontrol|-f] [--devicename|-d <remote_device>]
  ```

- Example:
  ```
  admin@sonic:~$ config console add 1 --baud 9600 --devicename switch1
  ```

**config console del**

This command is used to remove a console port setting.

- Usage:
  ```
  config console del <port_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config console del 1
  ```

**config console remote_device**

This command is used to update the remote device name for a console port.

- Usage:
  ```
  config console remote_device <port_name> <remote_device>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config console remote_device 1 switch1
  ```

**config console baud**

This command is used to update the baud rate for a console port.

- Usage:
  ```
  config console baud <port_name> <baud_rate>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config console baud 1 9600
  ```

**config console flow_control**

This command is used to enable or disable flow control feature for a console port.

- Usage:
  ```
  config console flow_control {enable|disable} <port_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config console flow_control enable 1
  ```

### Console connect commands

**connect line**

This command allows user to connect to a remote device via console line with an interactive cli.

- Usage:
  ```
  connect line <target> (-d|--devicename)
  ```

By default, the target is `port_name`.

- Example:
  ```
  admin@sonic:~$ connect line 1
  Successful connection to line 1
  Press ^A ^X to disconnect
  ```

Optionally, you can connect with a remote device name by specifying the `-d` or `--devicename` flag.

- Example:
  ```
  admin@sonic:~$ connect line --devicename switch1
  Successful connection to line 1
  Press ^A ^X to disconnect
  ```

**connect device**

This command allows user to connect to a remote device via console line with an interactive cli.

- Usage:
  ```
  connect device <devicename>
  ```

The command is same with `connect line --devicename <devicename>`

- Example:
  ```
  admin@sonic:~$ connect line 1
  Successful connection to line 1
  Press ^A ^X to disconnect
  ```

Console sessions run under the calling user. At start and exit, the session wrapper
uses `sudo -n consutil refresh-state <line>` to save the state of that configured
numeric line. This internal command requires root and reads the process state itself.

### Console clear commands

**sonic-clear line**

This command allows user to connect to a remote device via console line with an interactive cli.

- Usage:
  ```
  sonc-clear line <target> (-d|--devicename)
  ```

By default, the target is `port_name`.

- Example:
  ```
  admin@sonic:~$ sonic-clear line 1
  ```

Optionally, you can clear with a remote device name by specifying the `-d` or `--devicename` flag.

- Example:
  ```
  admin@sonic:~$ sonic-clear --devicename switch1
  ```

### Console mirror commands

The `consutil mirror` commands manage console traffic recording sessions without
interrupting an active interactive console connection. Starting, stopping,
updating, and showing mirror sessions require root privileges.

By default, `<target>` is interpreted as a console line number. Specify `-d` or
`--devicename` to interpret it as the configured remote device name instead.

**consutil mirror start**

This command starts a mirror recording session for a console line. Only one
mirror session can be active for a line at a time.

- Usage:
  ```
  consutil mirror start <target> [-d|--devicename] [--direction {rx|tx|both}] [--timeout <duration>] [--max-file-size <MB>]
  ```

The recording direction defaults to `both`. The timeout must be a positive
integer followed by `s`, `m`, `h`, or `d` and defaults to `24h`. The maximum
file size is a positive integer in MB and defaults to `64`; when the limit is
reached, recording continues in a new part file.

- Example:
  ```
  admin@sonic:~$ sudo consutil mirror start 1 --direction both
  Started mirror on line [1]
  Recording file: /var/log/sonic/console-mirror/line1/console-mirror-line1-both-20260613T141200Z-part0001.log
  Auto-stop timeout: 24h
  Remaining: 24h
  ```

The target can also be selected by remote device name, and the recording
timeout and part size can be overridden:

- Example:
  ```
  admin@sonic:~$ sudo consutil mirror start switch1 --devicename --direction rx --timeout 2h --max-file-size 128
  Started mirror on line [1]
  Recording file: /var/log/sonic/console-mirror/line1/console-mirror-line1-rx-20260613T141200Z-part0001.log
  Auto-stop timeout: 2h
  Remaining: 2h
  ```

**consutil mirror stop**

This command stops an active mirror session. By default, all recording part
files are retained.

- Usage:
  ```
  consutil mirror stop <target> [-d|--devicename] [-a|--archive]
  ```

- Example:
  ```
  admin@sonic:~$ sudo consutil mirror stop 1
  Stopped mirror on line [1]
  Recording files retained with prefix:
  /var/log/sonic/console-mirror/line1/console-mirror-line1-both-20260613T141200Z
  ```

Specify `-a` or `--archive` to package all part files into a ZIP archive. Source
log files are removed only after packaging completes successfully. After the
initial packaging response, the CLI waits up to 10 minutes for the final
response.

- Example:
  ```
  admin@sonic:~$ sudo consutil mirror stop 1 --archive
  Stopped mirror on line [1]; packaging recording
  Expected archive: /var/log/sonic/console-mirror/line1/console-mirror-line1-both-20260613T141200Z.zip
  Waiting for packaging to complete...

  Recording archive: /var/log/sonic/console-mirror/line1/console-mirror-line1-both-20260613T141200Z.zip
  ```

**consutil mirror timeout**

This command replaces the timeout of an active mirror session. The remaining
time is reset from the moment the command is processed.

- Usage:
  ```
  consutil mirror timeout <target> <duration> [-d|--devicename]
  ```

- Example:
  ```
  admin@sonic:~$ sudo consutil mirror timeout 1 2h
  Updated mirror timeout on line [1]
  Timeout: 2h
  Remaining: 2h
  ```

**consutil mirror show**

This command displays the mirror status for one console line. If `<target>` is
omitted, it displays the status of all configured console lines.

- Usage:
  ```
  consutil mirror show [<target>] [-d|--devicename]
  ```

- Example:
  ```
  admin@sonic:~$ sudo consutil mirror show
    Line  State    Start Time            Direction    Timeout    Remaining    File
  ------  -------  --------------------  -----------  ---------  -----------  -------------------------------------------------------------------------------------------
       1  active   2026-06-13T14:12:00Z  both         24h        12h15m       /var/log/sonic/console-mirror/line1/console-mirror-line1-both-20260613T141200Z-part0001.log
       2  idle     -                     -            -          -            -
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#console)

### DPU serial console utility

**dpu-tty.py**

This command allows user to connect to a DPU serial console via TTY device with
interactive CLI program: picocom. The configuration is from platform.json. The
utility works only on smart switch that provides DPU UART connections through
/dev/ttyS* devices.

- Usage:
  ```
  dpu-tty.py (-n|--name) <DPU_NAME> [(-b|-baud) <BAUD_RATE>] [(-t|-tty) <TTY>]
  ```

- Example:
  ```
  root@MtFuji:/home/cisco# dpu-tty.py -n dpu0
  picocom v3.1

  port is        : /dev/ttyS4
  flowcontrol    : none
  baudrate is    : 115200
  parity is      : none
  databits are   : 8
  stopbits are   : 1
  escape is      : C-a
  local echo is  : no
  noinit is      : no
  noreset is     : no
  hangup is      : no
  nolock is      : no
  send_cmd is    : sz -vv
  receive_cmd is : rz -vv -E
  imap is        : 
  omap is        : 
  emap is        : crcrlf,delbs,
  logfile is     : none
  initstring     : none
  exit_after is  : not set
  exit is        : no

  Type [C-a] [C-h] to see available commands
  Terminal ready

  sonic login: admin
  Password: 
  Linux sonic 6.1.0-11-2-arm64 #1 SMP Debian 6.1.38-4 (2023-08-08) aarch64
  You are on
    ____   ___  _   _ _  ____
   / ___| / _ \| \ | (_)/ ___|
   \___ \| | | |  \| | | |
    ___) | |_| | |\  | | |___
   |____/ \___/|_| \_|_|\____|

  -- Software for Open Networking in the Cloud --

  Unauthorized access and/or use are prohibited.
  All access and/or use are subject to monitoring.

  Help:    https://sonic-net.github.io/SONiC/

  Last login: Mon Sep  9 21:39:44 UTC 2024 on ttyS0
  admin@sonic:~$ 
  Terminating...
  Thanks for using picocom
  root@MtFuji:/home/cisco#
  ```

Optionally, user may overwrite baud rate for experiment.

- Example:
  ```
  root@MtFuji:/home/cisco# dpu-tty.py -n dpu1 -b 9600
  ```

Optionally, user may overwrite TTY device for experiment.

- Example:
  ```
  root@MtFuji:/home/cisco# dpu-tty.py -n dpu2 -t ttyS4
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#console)

## CRM

### CRM show commands

**crm show resources**

This command displays CRM resource usage and availability counters.

- Usage:
  ```
  crm show resources [-n <namespace>] all
  crm show resources [-n <namespace>] acl {group|table}
  crm show resources [-n <namespace>] {fdb|ipmc|snat|dnat|srv6-nexthop|srv6-my-sid-entry}
  crm show resources [-n <namespace>] ipv4 {route|neighbor|nexthop}
  crm show resources [-n <namespace>] ipv6 {route|neighbor|nexthop}
  crm show resources [-n <namespace>] mpls {inseg|nexthop}
  crm show resources [-n <namespace>] nexthop group {member|object}
  ```

- Details:
  - On a single-ASIC system, run the command without `-n`.
  - On a multi-ASIC system, if `-n` or `--namespace` is not specified, the command applies to all namespaces and prints a separate section for each ASIC namespace.
  - On a multi-ASIC system, `-n` or `--namespace` accepts one namespace name such as `asic0`, `asic1`, `asic2`, or `asic3`.
  - Place `-n` or `--namespace` immediately after `crm show resources`, for example `crm show resources -n asic0 ipv4 route`.
  - Some resources may display `CRM counters are not ready` until the counters have been populated after the CRM polling interval.

- Examples:
  ```
  admin@sonic:~$ crm show resources all
  ```

  ```
  admin@sonic:~$ crm show resources ipv4 route
  ```

  ```
  admin@sonic:~$ crm show resources acl group
  ```

  ```
  admin@sonic:~$ crm show resources nexthop group member
  ```

  ```
  admin@sonic:~$ crm show resources -n asic0 all
  ```

  ```
  admin@sonic:~$ crm show resources -n asic1 ipv4 route
  ```

- Example on a multi-ASIC system when namespace is not specified:
  ```
  admin@sonic:~$ crm show resources ipv4 route

  ASIC0

  Resource Name      Used Count    Available Count
  ---------------  ------------  -----------------
  ipv4_route                  1             202434


  ASIC1

  Resource Name      Used Count    Available Count
  ---------------  ------------  -----------------
  ipv4_route                  1             202434
  ```

- Example on a multi-ASIC system for a specific namespace:
  ```
  admin@sonic:~$ crm show resources -n asic0 ipv4 route

  ASIC0

  Resource Name      Used Count    Available Count
  ---------------  ------------  -----------------
  ipv4_route                  1             202434
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#crm)

## CMIS firmware upgrade

### CMIS firmware version show commands

The sfputil command shows the current major and minor versions of active/inactive firmware, running Image details. The output may vary based on the single vs dual bank supported modules.

**sfputil show fwversion**

- Usage:
  ```
  sfputil show fwversion PORT_NAME
  ```

- Example:
  ```
  admin@sonic:~$ sfputil show fwversion Ethernet180
  Image A Version: 0.3.5
  Image B Version: 0.3.5
  Factory Image Version: 0.0.0
  Running Image: A
  Committed Image: A
  Active Firmware: 0.3.5
  Inactive Firmware: 0.3.5
  ```

**sfputil firmware show**

Alias of `sfputil show fwversion`. Usage and output are identical to `sfputil show fwversion` above.

- Usage:
  ```
  sfputil firmware show PORT_NAME
  ```

### CMIS firmware upgrade commands

The sfputil commands are used to download/upgrade firmware on transciver modules. The download/upgrade actually happens using set of CMIS CDB commands. The module may replace the exisiting image or copy into the inactive bank of the module. The host issues a download complete CDB command when the entire firmware image has been written to LPL or EPL pages. Each steps can be verified using `sfputil show fwversion PORT_NAME` (or its alias `sfputil firmware show PORT_NAME`).

**sfputil firmware download**

This command is used for downloading firmware tp upgrade the transciever module.

- Usage:
  ```
  sfputil firmware download PORT_NAME FILE_PATH
  ```

- Example:
  ```
  admin@sonic:~$ sfputil firmware download Ethernet180 AEC_Camano_YCable__0.3.6_20230905.bin
  CDB: Starting firmware download
  Downloading ...  [####################################]  100%
  CDB: firmware download complete
  Firmware download complete success
  Total download Time: 0:01:55.731397

  admin@sonic:~$ sfputil show fwversion Ethernet180
  Image A Version: 0.3.5
  Image B Version: 0.3.6
  Factory Image Version: 0.0.0
  Running Image: A
  Committed Image: A
  Active Firmware: 0.3.5
  Inactive Firmware: 0.3.6
  ```
**sfputil firmware run**

This command is used to start and run a downloaded image. This command transfers control from the currently running firmware to a new firmware. 

- Usage:
  ```
  sfputil firmware run PORT_NAME
  ```

- Example:
  ```
  admin@sonic:~$ sfputil firmware run Ethernet180
  Running firmware: Non-hitless Reset to Inactive Image
  Firmware run in mode=0 success

  admin@sonic:~$ sfputil show fwversion Ethernet180
  Image A Version: 0.3.5
  Image B Version: 0.3.6
  Factory Image Version: 0.0.0
  Running Image: B
  Committed Image: A
  Active Firmware: 0.3.6
  Inactive Firmware: 0.3.5
  ```

**sfputil firmware commit**

This command to commit the running image so that the module will boot from it on future boots. 

- Usage:
  ```
  sfputil firmware commit PORT_NAME
  ```

- Example:
  ```
  admin@sonic:~$ sfputil firmware commit Ethernet180
  Firmware commit successful

  admin@sonic:~$ sfputil show fwversion Ethernet180
  Image A Version: 0.3.5
  Image B Version: 0.3.6
  Factory Image Version: 0.0.0
  Running Image: B
  Committed Image: B
  Active Firmware: 0.3.6
  Inactive Firmware: 0.3.5
  ```

### CMIS firmware target mode commands

This command is vendor-specific and supported on the modules to set the target mode to perform remote firmware upgrades. The target modes can be set as 0 (local- E0), 1 (remote end E1), or 2 (remote end E2). Depending on the mode set, the remote or local end will respond to CDB/I2C commands from host's E0 end. After setting the target mode, we can use **sfputil** firmware upgrade commands, will be executed on the module for which target mode is set.

Example of the module supporting target mode

![RMT_UPGRD](https://github.com/AnoopKamath/sonic-utilities_remote_upgrade/assets/115578705/c3b0bb62-eb14-4b05-b0a8-96b8c082455a)

**sfputil firmware target**

- Usage:
  ```
  sfputil firmware target [OPTIONS] PORT_NAME TARGET

  Select target end for firmware download
  0-(local)

  1-(remote-A)

  2-(remote-B)
  ```

- Example:
  ```
  admin@sonic:~$ sfputil firmware target Ethernet180 1
  Target Mode set to 1
  ```

## CMIS debug

### CMIS debug loopback

This command is the standard CMIS diagnostic control used for troubleshooting link and performance issues between the host switch and transceiver module.

**sfputil debug loopback**

- Usage:
  ```
  sfputil debug loopback PORT_NAME LOOPBACK_MODE <enable/disable>

  Valid values for loopback mode
  host-side-input: host side input loopback mode
  host-side-output: host side output loopback mode
  media-side-input: media side input loopback mode
  media-side-output: media side output loopback mode
  ```

- Example:
  ```
  admin@sonic:~$ sfputil debug loopback Ethernet88 host-side-input enable
  admin@sonic:~$ sfputil debug loopback Ethernet88 media-side-output disable
  ```

### CMIS debug loopback-capability

This command displays the loopback modes advertised as supported by the CMIS module. If no port is specified, it prints capability for all ports that support loopback.

**sfputil debug loopback-capability**

- Usage:
  ```
  sfputil debug loopback-capability [PORT_NAME]
  ```

- Example:
  ```
  admin@sonic:~$ sfputil debug loopback-capability Ethernet88
  Ethernet88: loopback capability:
    host_side_input_loopback_supported: True
    host_side_output_loopback_supported: True
    media_side_input_loopback_supported: False
    media_side_output_loopback_supported: False

  admin@sonic:~$ sfputil debug loopback-capability
  Ethernet0: loopback capability:
    host_side_input_loopback_supported: True
    host_side_output_loopback_supported: True
    media_side_input_loopback_supported: False
    media_side_output_loopback_supported: False
  Ethernet4: loopback capability:
    ...
  ```

### CMIS debug loopback-status

This command displays the current loopback enablement state for each loopback mode on the CMIS module. If no port is specified, it prints status for all ports that support loopback. For host-side it prints per lane.

**sfputil debug loopback-status**

- Usage:
  ```
  sfputil debug loopback-status [PORT_NAME]
  ```

- Example:
  ```
  admin@sonic:~$ sfputil debug loopback-status Ethernet88
  Ethernet88: loopback status:
    host-side-input:   [True, False, False, False, False, False, False, False]
    host-side-output:  [False, False, False, False, False, False, False, False]
    media-side-input:  False
    media-side-output: False

  admin@sonic:~$ sfputil debug loopback-status
  Ethernet0: loopback status:
    host-side-input:   [False, False, False, False, False, False, False, False]
    host-side-output:  [False, False, False, False, False, False, False, False]
    media-side-input:  False
    media-side-output: False
  Ethernet4: loopback status:
    ...
  ```

### CMIS debug rx-output

The command disables RX input by muting the optical receiver on the module, preventing it from detecting incoming signals.

**sfputil debug rx-ouput**

- Usage:
  ```
  sfputil debug rx-output PORT_NAME <enable/disable>

  ```

- Example:
  ```
  admin@sonic:~$ sfputil debug rx-output Ethernet88 enable
  admin@sonic:~$ sfputil debug rx-output Ethernet88 disable
  ```

### CMIS debug tx-output

The command disables TX output by turning off the laser on the module, effectively blocking the optical signal.

**sfputil debug tx-ouput**

- Usage:
  ```
  sfputil debug tx-output PORT_NAME <enable/disable>

  ```

- Example:
  ```
  admin@sonic:~$ sfputil debug tx-output Ethernet88 enable
  ```

## DHCP Relay

### DHCP Relay show commands

This sub-section of commands is used to show the DHCP Relay IP address(es) in a VLAN interface and show dhcpv6_relay counter of a VLAN.

**show dhcp_relay ipv4 helper**

This command is used to show ipv4 dhcp_relay helper. By default it shows the configuration used by the running DHCPv4 relay; `--relay-type legacy` shows the `VLAN` table and `--relay-type sonic` shows the `DHCPV4_RELAY` table.

- Usage:
  ```
  show dhcp_relay ipv4 helper [--relay-type legacy|sonic]
  ```

- Example:
  ```
  admin@sonic:~$ show dhcp_relay ipv4 helper
  +-------------+----------------------+
  |   Interface |   DHCP Relay Address |
  +=============+======================+
  |   Vlan1000  |        192.0.0.1     |
  |             |        192.0.0.2     |
  |             |        192.0.0.3     |
  |             |        192.0.0.4     |
  +-------------+----------------------+
  ```  
**show dhcp_relay ipv6 destination**

This command is used to show ipv6 dhcp_relay destination. By default it shows the `DHCP_RELAY` table used by the DHCPv6 relay; `--relay-type legacy` shows the legacy `VLAN` table field.

- Usage:
  ```
  show dhcp_relay ipv6 destination [--relay-type legacy|sonic]
  ```

- Example:
  ```
  admin@sonic:~$ show dhcp_relay ipv6 destination
  +-------------+---------------------+
  |  Interface  |  DHCP Relay Address |
  +=============+=====================+
  |  Vlan1000   |       fc02:2000::1  |
  |             |       fc02:2000::2  |
  |             |       fc02:2000::3  |
  |             |       fc02:2000::4  |
  +-------------+---------------------+
  ```

**show dhcp_relay ipv6 counters**

This command is used to show ipv6 dhcp_relay counters.

- Usage:
  ```
  show dhcp_relay ipv6 counters
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-clear dhcp_relay counters
         Message Type    Vlan1000
  -------------------  ----------
              Unknown           0
              Solicit           0
            Advertise           0
              Request           5
              Confirm           0
                Renew           0
               Rebind           0
                Reply           0
              Release           0
              Decline           0
          Reconfigure           0
  Information-Request           0
        Relay-Forward           0
          Relay-Reply           0
            Malformed           0
  ```

**show dhcp_relay ipv4 counters**

This command is used to show ipv4 dhcp_relay counters

- Usage:
```
show dhcp_relay ipv4 counters [--dir (TX|RX)] [--type <type>] [<vlan_interface>]
Options:
  --dir [TX|RX]
  --type [Unknown|Discover|Offer|Request|Decline|Ack|Nak|Release|Inform|Bootp]
```

- Example:
```
admin@sonic:~$ show dhcp_relay ipv4 counters Vlan1000 --type Discover
+---------------------+-----------+----+----+
| Vlan1000 (Discover) | Intf Type | TX | RX |
+---------------------+-----------+----+----+
| Vlan1000            | VLAN      | 0  | 0  |
| eth0                | MGMT      | 0  | 0  |
| Ethernet0           | Downlink  | 0  | 0  |
| Ethernet1           | Downlink  | 0  | 0  |
| Ethernet2           | Downlink  | 0  | 0  |
| Ethernet3           | Downlink  | 0  | 0  |
| Ethernet4           | Downlink  | 0  | 0  |
| PortChannel101      | Uplink    | 0  | 0  |
| PortChannel103      | Uplink    | 0  | 0  |
| PortChannel105      | Uplink    | 0  | 0  |
| PortChannel106      | Uplink    | 0  | 0  |
+---------------------+-----------+----+----+


admin@sonic:~$ show dhcp_relay ipv4 counters Vlan1000 --dir RX
+----------------+-----------+---------+----------+-------+---------+---------+-----+-----+---------+--------+-------+
| Vlan1000 (RX)  | Intf Type | Unknown | Discover | Offer | Request | Decline | Ack | Nak | Release | Inform | Bootp |
+----------------+-----------+---------+----------+-------+---------+---------+-----+-----+---------+--------+-------+
| Vlan1000       | VLAN      | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| eth0           | MGMT      | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| Ethernet0      | Downlink  | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| Ethernet1      | Downlink  | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| Ethernet2      | Downlink  | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| PortChannel101 | Uplink    | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| PortChannel103 | Uplink    | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| PortChannel105 | Uplink    | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
| PortChannel106 | Uplink    | 0       | 0        | 0     | 0       | 0       | 0   | 0   | 0       | 0      | 0     |
+----------------+-----------+---------+----------+-------+---------+---------+-----+-----+---------+--------+-------+
```

### DHCP Relay clear commands

This sub-section of commands is used to clear the DHCP Relay counters.

**sonic-clear dhcp_relay ipv6 counters**

This command is used to clear ipv6 dhcp_relay counters.

- Usage:
  ```
  sonic-clear dhcp_relay ipv6 counters [-i <interface>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-clear dhcp_relay ipv6 counters
  ```

**sonic-clear dhcp_relay ipv4 counters**

This command is used to clear ipv4 dhcp_relay counters.

- Usage:
  ```
  sonic-clear dhcp_relay ipv4s counter [-i <interface>] [--dir (TX|RX)] [--type <type>]
  Options:
    -i, --interface TEXT
    --dir [TX|RX]
    --type [Unknown|Discover|Offer|Request|Decline|Ack|Nak|Release|Inform|Bootp]
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-clear dhcp_relay ipv4 counters
  Clear DHCPv4 relay counter done
  ```

### DHCP Relay config commands

This sub-section of commands is used to add or remove the DHCP Relay Destination IP address(es) for a VLAN interface.

DHCP relay servers can be configured in two places: the legacy configuration in the `VLAN` table (`dhcp_servers`, `dhcpv6_servers`), and the SONiC relay configuration in the `DHCPV4_RELAY` and `DHCP_RELAY` tables. The DHCPv4 relay that runs is selected by `has_sonic_dhcpv4_relay` in `DEVICE_METADATA`; the DHCPv6 relay always uses `DHCP_RELAY`. By default the commands below change the configuration used by the running relay. `--relay-type legacy` or `--relay-type sonic` selects the configuration explicitly, for example to remove legacy servers left behind after enabling the SONiC DHCPv4 relay. A change to the configuration that the running relay does not use is saved without restarting the DHCP relay service, and the command says that it has no effect.

Adding legacy servers requires an IP address of the same family on the VLAN, and adding SONiC relay servers requires the VLAN. Parameters of the SONiC DHCPv4 relay, such as `--source-interface` or `--server-vrf`, cannot be used for the legacy configuration, that is with `--relay-type legacy`, or by default while the legacy DHCPv4 relay runs. IPv4 relay configuration cannot be changed while the `dhcp_server` feature is enabled.

- Example (remove legacy DHCPv4 servers while the SONiC DHCPv4 relay runs):
  ```
  admin@sonic:~$ sudo config vlan dhcp_relay del 1000 192.0.0.1 --relay-type legacy
  Removed DHCP relay destination addresses ('192.0.0.1',) from Vlan1000
  Legacy DHCPv4 Relay feature is not enabled, config is updated but has no effect until it is enabled
  ```

**config vlan dhcp_relay add**

This command is used to add a DHCP Relay Destination IP address or multiple IP addresses to a VLAN.  Note that more than one DHCP Relay Destination IP address can be added on a VLAN interface.

- Usage:
  ```
  config vlan dhcp_relay add <vlan_id> <dhcp_relay_destination_ips> [--relay-type legacy|sonic]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config vlan dhcp_relay add 1000 7.7.7.7
  Added DHCP relay destination address ['7.7.7.7'] to Vlan1000
  Restarting DHCP relay service...
  ```
  ```
  admin@sonic:~$ sudo config vlan dhcp_relay add 1000 7.7.7.7 1.1.1.1
  Added DHCP relay destination address ['7.7.7.7', '1.1.1.1'] to Vlan1000
  Restarting DHCP relay service...
  ```

**config vlan dhcp_relay delete**

This command is used to delete a configured DHCP Relay Destination IP address or multiple IP addresses from a VLAN interface.

- Usage:
  ```
  config vlan dhcp_relay del <vlan-id> <dhcp_relay_destination_ips> [--relay-type legacy|sonic]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config vlan dhcp_relay del 1000 7.7.7.7
  Removed DHCP relay destination address 7.7.7.7 from Vlan1000
  Restarting DHCP relay service...
  ```
  ```
  admin@sonic:~$ sudo config vlan dhcp_relay del 1000 7.7.7.7 1.1.1.1
  Removed DHCP relay destination address ('7.7.7.7', '1.1.1.1') from Vlan1000
  Restarting DHCP relay service...
  ```

**config dhcp_relay ipv4 helper add/update/del**

This command is used to add or delete IPv4 DHCP Relay helper addresses to a VLAN. Note that more than one DHCP Relay helper addresses can be operated on a VLAN interface. `update` adds servers to a VLAN that already has DHCPv4 relay configuration; for the SONiC DHCPv4 relay it can also change its parameters, such as `--source-interface`.

- Usage:
  ```
  config dhcp_relay ipv4 helper (add | update | del) <vlan_id> <dhcp_helper_ips> [--relay-type legacy|sonic]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config dhcp_relay ipv4 helper add 1000 7.7.7.7
  Added DHCP relay address [7.7.7.7] to Vlan1000
  Restarting DHCP relay service...
  ```

  ```
  admin@sonic:~$ sudo config dhcp_relay ipv4 helper add 1000 7.7.7.7 1.1.1.1
  Added DHCP relay address [7.7.7.7, 1.1.1.1] to Vlan1000
  Restarting DHCP relay service...
  ```

  ```
  admin@sonic:~$ sudo config dhcp_relay ipv4 helper del 1000 7.7.7.7
  Removed DHCP relay address [7.7.7.7] from Vlan1000
  Restarting DHCP relay service...
  ```

  ```
  admin@sonic:~$ sudo config dhcp_relay ipv4 helper del 1000 7.7.7.7 1.1.1.1
  Removed DHCP relay address [7.7.7.7, 1.1.1.1] from Vlan1000
  Restarting DHCP relay service...
  ```

**config dhcp_relay ipv6 destination add/del**

This command is used to add or del IPv6 DHCP Relay destination addresses to a VLAN. Note that more than one DHCP Relay Destination addresses can be operated on a VLAN interface.

- Usage:
  ```
  config dhcp_relay ipv6 destination (add | del) <vlan_id> <dhcp_destination_ips> [--relay-type legacy|sonic]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config dhcp_relay ipv6 destination add 1000 fc02:2000::1
  Added DHCP relay address [fc02:2000::1] to Vlan1000
  Restarting DHCP relay service...
  ```

  ```
  admin@sonic:~$ sudo config dhcp_relay ipv6 destination add 1000 fc02:2000::1 fc02:2000::2
  Added DHCP relay address [fc02:2000::1, fc02:2000::2] to Vlan1000
  Restarting DHCP relay service...
  ```

  ```
  admin@sonic:~$ sudo config dhcp_relay ipv6 destination del 1000 fc02:2000::1
  Removed DHCP relay address [fc02:2000::1] from Vlan1000
  Restarting DHCP relay service...
  ```

  ```
  admin@sonic:~$ sudo config dhcp_relay ipv6 destination del 1000 fc02:2000::1 fc02:2000::2
  Removed DHCP relay address [fc02:2000::1, fc02:2000::2] from Vlan1000
  Restarting DHCP relay service...
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#dhcp-relay)

## DHCP Server
### DHCP Server show commands
This sub-section of commands is used to show the DHCP Server configuratoin and status
**show dhcp_server info**

This command is used to show dhcp_server config.
- Usage
  ```
  show dhcp_server ipv4 info [--with_customize_option] [<dhcp_interface>]
  ```

- Example
  ```
  show dhcp_server ipv4 info Vlan1000
  +-------------+--------+-------------+---------------+-----------------+---------+
  | Interface   | Mode   | Gateway     | Netmask       |   Lease Time(s) | State   |
  +=============+========+=============+===============+=================+=========+
  | Vlan1000    | PORT   | 192.168.0.1 | 255.255.255.0 |             900 | enabled |
  +-------------+--------+-------------+---------------+-----------------+---------+

  show dhcp_server ipv4 info --with_customized_options Vlan1000
  +-------------+--------+-------------+---------------+-----------------+---------+----------------------+
  | Interface   | Mode   | Gateway     | Netmask       |   Lease Time(s) | State   | Customized Options   |
  +=============+========+=============+===============+=================+=========+======================+
  | Vlan1000    | PORT   | 192.168.0.1 | 255.255.255.0 |             900 | enabled | option_1             |
  +-------------+--------+-------------+---------------+-----------------+---------+----------------------+

  show dhcp_server ipv4 info
  +-------------+--------+-------------+---------------+-----------------+----------+
  | Interface   | Mode   | Gateway     | Netmask       |   Lease Time(s) | State    |
  +=============+========+=============+===============+=================+==========+
  | Vlan1000    | PORT   | 192.168.0.1 | 255.255.255.0 |             900 | enabled  |
  +-------------+--------+-------------+---------------+-----------------+----------+
  | Vlan2000    | PORT   | 192.168.0.1 | 255.255.255.0 |             300 | disabled |
  +-------------+--------+-------------+---------------+-----------------+----------+
  ```

**show dhcp_server range**

This command is used to show dhcp_server ip range.
- Usage
  ```
  show dhcp_server ipv4 range [<range_name>]
  ```

- Example
  ```
  show dhcp_server ipv4 range range_1
  +---------+-------------+--------------+------------+
  | Range   | IP Start    | IP End       |   IP Count |
  +=========+=============+==============+============+
  | range_1 | 192.168.0.5 | 192.168.0.10 |          6 |
  +---------+-------------+--------------+------------+

  show dhcp_server ipv4 range 
  +---------+-------------+--------------+------------+
  | Range   | IP Start    | IP End       |   IP Count |
  +=========+=============+==============+============+
  | range_2 | 192.168.0.2 | 192.168.0.25 |         24 |
  +---------+-------------+--------------+------------+
  | range_1 | 192.168.0.2 | 192.168.0.2  |          1 |
  +---------+-------------+--------------+------------+
  | range1  | 192.168.1.2 | 192.168.1.2  |          1 |
  +---------+-------------+--------------+------------+
  ```

**show dhcp_server option**

This command is used to show dhcp_server customized option.

- Usage
  ```
  show dhcp_server ipv4 option [<option_name>]
  ```

- Example
  ```
  show dhcp_server ipv4 option option_1
  +---------------+-------------+---------+--------+
  | Option Name   |   Option ID | Value   | Type   |
  +===============+=============+=========+========+
  | option_1      |         223 | host_1  | string |
  +---------------+-------------+---------+--------+

  show dhcp_server ipv4 option
  +---------------+-------------+---------+--------+
  | Option Name   |   Option ID | Value   | Type   |
  +===============+=============+=========+========+
  | option_1      |         223 | host_1  | string |
  +---------------+-------------+---------+--------+
  | option2       |         222 | 123     | string |
  +---------------+-------------+---------+--------+
  ```

**show dhcp_server lease**

This command is used to show dhcp_server lease.
- Usage
  ```
  show dhcp_server ipv4 lease [<dhcp_interface>]
  ```

- Example
  ```
  show dhcp_server ipv4 lease
  +--------------------+-------------------+-------------+---------------------+---------------------+
  | Interface          | MAC Address       | IP          | Lease Start         | Lease End           |
  +====================+===================+=============+=====================+=====================+
  | Vlan1000|Ethernet5 | 10:70:fd:b6:10:05 | 192.168.0.8 | 2025-08-19 04:11:39 | 2025-08-19 04:26:39 |
  +--------------------+-------------------+-------------+---------------------+---------------------+

  show dhcp_server ipv4 lease Vlan1000
  +--------------------+-------------------+-------------+---------------------+---------------------+
  | Interface          | MAC Address       | IP          | Lease Start         | Lease End           |
  +====================+===================+=============+=====================+=====================+
  | Vlan1000|Ethernet5 | 10:70:fd:b6:10:05 | 192.168.0.8 | 2025-08-19 04:11:39 | 2025-08-19 04:26:39 |
  +--------------------+-------------------+-------------+---------------------+---------------------+
  ```

**show dhcp_server port**

This command is used to show dhcp_server port binding.
- Usage
  ```
  show dhcp_server ipv4 port [<dhcp_interface>]
  ```

- Example
  ```
  show dhcp_server ipv4 port Vlan1000
  +---------------------+--------------+
  | Interface           | Bind         |
  +=====================+==============+
  | Vlan1000|Ethernet25 | 192.168.0.28 |
  +---------------------+--------------+
  | Vlan1000|Ethernet38 | 192.168.0.41 |
  +---------------------+--------------+
  | Vlan1000|Ethernet7  | 192.168.0.10 |
  +---------------------+--------------+
  | Vlan1000|Ethernet10 | 192.168.0.13 |
  +---------------------+--------------+
  | Vlan1000|Ethernet27 | 192.168.0.30 |
  +---------------------+--------------+
  ```

### DHCP Server config commands

This sub-section of commands is used to add or remove the DHCP Server related configuration

**config dhcp_server add**

This command is used to add dhcp_server for DHCP interface.

- Usage
  ```
  config dhcp_server ipv4 add --mode <mode> [--dup_gw_nm] [--lease_time <lease_time>] [--gateway <gateway>] [--netmask <netmask>] <dhcp_interface>

  Options:
     mode: Specify mode of assign IP, currently only support 'PORT'. [required]
     lease_time: Time that the client can lease IP once. [not required, default value is 900(s)]
     dup_gw_nm: Indicate whether to use gateway and netmask of server interface. [not required if gateway and netmask is given]
     gateway: Gateway of DHCP server. [ignored if dup_gw_nm is given]
     netmask: Netmask of DHCP server. [ignored if dup_gw_nm is given]
  ```

- Example
  ```
  config dhcp_server ipv4 add --mode PORT --dup_gw_nm --lease_time 300 Vlan1000
  config dhcp_server ipv4 add --mode PORT --lease_time 300 --gateway 192.168.0.1 --netmask 255.255.255.0 Vlan1000
  ```

**config dhcp_server del**

This command is used to delete all dhcp_server config for DHCP interface, to be clarify that delete a `enable` dhcp_server is not allowed.
- Usage
  ```
  config dhcp_server ipv4 del <dhcp_interface>
  ```

- Example
  ```
  config dhcp_server ipv4 del Vlan1000
  ```

**config dhcp_server enable/disable**

This command is used to enable or disable dhcp_server for DHCP interface, this state is set to `disable` by default while adding a new dhcp_server.
- Usage
  ```
  config dhcp_server ipv4 (enable | disable) <dhcp_interface>
  ```

- Example
  ```
  config dhcp_server ipv4 enable Vlan1000
  ```


**config dhcp_server update**

This command is used to update dhcp_server config.
- Usage
  ```
  config dhcp_server ipv4 update --mode <mode> [--dup_gw_nm] [--lease_time <lease_time>] [--gateway <gateway>] [--netmask <netmask>] <dhcp_interface>
  ```

- Example
  ```
  config dhcp_server ipv4 update --mode PORT --dup_gw_nm --lease_time 300 Vlan1000
  ```

**config dhcp_server range add/del/update**

This command is used to config ip range.
- Usage
  ```
  # <ip_end> is not required, if not given, means ip_end is equal to ip_start
  config dhcp_server ipv4 range add <range_name> <ip_start> [<ip_end>]
  config dhcp_server ipv4 range update <range_name> <ip_start> [<ip_end>]
  config dhcp_server ipv4 range del <range_name>
  ```

- Example
  ```
  config dhcp_server ipv4 range add range1 192.168.0.1

  config dhcp_server ipv4 range update range1 192.168.0.2

  config dhcp_server ipv4 range del range1
  ```

**config dhcp_server bind/unbind**

This command is used to config dhcp ip per interface.
- Usage
  ```
  config dhcp_server ipv4 bind <vlan_interface> <interface> (--range <ip_range_list> | <ip_list>)
  config dhcp_server ipv4 unbind <vlan_interface> <interface> (--range <ip_range_list> | <ip_list> | all)
  ```

- Example
  ```
  config dhcp_server ipv4 bind Vlan1000 Ethernet1 --range range1
  config dhcp_server ipv4 bind Vlan2000 Ethernet0 192.168.1.5,192.168.1.6
  config dhcp_server ipv4 unbind Vlan2000 Ethernet1 --range range1
  config dhcp_server ipv4 unbind Vlan2000 Ethernet0 192.168.1.5,192.168.1.6
  ```

**config dhcp_server option add**

This command is used to add dhcp option.
Type field can refer to [Customize DHCP Packet Options](#customize-dhcp-packet-options).

- Usage
  ```
  config dhcp_server ipv4 option add <option_name> <option_id> [<type>] <value>
  ```

- Example
  ```
  config dhcp_server ipv4 option add option_1 223 string host_1
  ```

**config dhcp_server option del**

This command is used to del dhcp option.

- Usage
  ```
  config dhcp_server ipv4 option del <option_name>
  ```

- Example
  ```
  config dhcp_server ipv4 option del option_1
  ```

**config dhcp_server option bind**

This command is used to bind dhcp option per dhcp interface.
- Usage
  ```
  config dhcp_server ipv4 option bind <dhcp_interface> <option_list>
  ```

- Example
  ```
  config dhcp_server ipv4 option bind Vlan1000 option_1
  ```

**config dhcp_server option unbind**

This command is used to unbind dhcp option.
- Usage
  ```
  config dhcp_server ipv4 option unbind <dhcp_interface> (--all | <option_name>)
  ```

- Exampe
  ```
  config dhcp_server ipv4 option unbind Vlan1000 --all

  config dhcp_server ipv4 option unbind Vlan1000 option_1
  ```

## Drop Counters

This section explains all the Configurable Drop Counters show commands and configuration options that are supported in SONiC.

### Drop Counters show commands

**show dropcounters capabilities**

This command is used to show the drop counter capabilities that are available on this device. It displays the total number of drop counters that can be configured on this device as well as the drop reasons that can be configured for the counters.

- Usage:
  ```
  show dropcounters capabilities
  ```

- Examples:
  ```
  admin@sonic:~$ show dropcounters capabilities
  Counter Type            Total
  --------------------  -------
  PORT_INGRESS_DROPS          3
  SWITCH_EGRESS_DROPS         2

  PORT_INGRESS_DROPS:
        L2_ANY
        SMAC_MULTICAST
        SMAC_EQUALS_DMAC
        INGRESS_VLAN_FILTER
        EXCEEDS_L2_MTU
        SIP_CLASS_E
        SIP_LINK_LOCAL
        DIP_LINK_LOCAL
        UNRESOLVED_NEXT_HOP
        DECAP_ERROR

  SWITCH_EGRESS_DROPS:
        L2_ANY
        L3_ANY
        A_CUSTOM_REASON
  ```

**show dropcounters configuration**

This command is used to show the current running configuration of the drop counters on this device.

- Usage:
  ```
  show dropcounters configuration [-g <group name>]
  ```

- Examples:
  ```
  admin@sonic:~$ show dropcounters configuration
  Counter   Alias     Group  Type                 Reasons              Description
  --------  --------  -----  ------------------   -------------------  --------------
  DEBUG_0   RX_LEGIT  LEGIT  PORT_INGRESS_DROPS   SMAC_EQUALS_DMAC     Legitimate port-level RX pipeline drops
                                                  INGRESS_VLAN_FILTER
  DEBUG_1   TX_LEGIT  None   SWITCH_EGRESS_DROPS  EGRESS_VLAN_FILTER   Legitimate switch-level TX pipeline drops

  admin@sonic:~$ show dropcounters configuration -g LEGIT
  Counter   Alias     Group  Type                 Reasons              Description
  --------  --------  -----  ------------------   -------------------  --------------
  DEBUG_0   RX_LEGIT  LEGIT  PORT_INGRESS_DROPS   SMAC_EQUALS_DMAC     Legitimate port-level RX pipeline drops
                                                  INGRESS_VLAN_FILTER
  ```

**show dropcounters counts**

This command is used to show the current statistics for the configured drop counters. Standard drop counters are displayed as well for convenience.

Because clear (see below) is handled on a per-user basis different users may see different drop counts.

- Usage:
  ```
  show dropcounters counts [-g <group name>] [-t <counter type>]
  ```

- Example:
  ```
  admin@sonic:~$ show dropcounters counts
      IFACE    STATE    RX_ERR    RX_DROPS    TX_ERR    TX_DROPS   RX_LEGIT
  ---------  -------  --------  ----------  --------  ----------  ---------
  Ethernet0        U        10         100         0           0         20
  Ethernet4        U         0        1000         0           0        100
  Ethernet8        U       100          10         0           0          0

  DEVICE  TX_LEGIT
  ------  --------
  sonic       1000

  admin@sonic:~$ show dropcounters counts -g LEGIT
      IFACE    STATE    RX_ERR    RX_DROPS    TX_ERR    TX_DROPS   RX_LEGIT
  ---------  -------  --------  ----------  --------  ----------  ---------
  Ethernet0        U        10         100         0           0         20
  Ethernet4        U         0        1000         0           0        100
  Ethernet8        U       100          10         0           0          0

  admin@sonic:~$ show dropcounters counts -t SWITCH_EGRESS_DROPS
  DEVICE  TX_LEGIT
  ------  --------
  sonic       1000
  ```

### Drop Counters config commands

**config dropcounters install**

This command is used to initialize a new drop counter. The user must specify a name, type, and initial list of drop reasons.

This command will fail if the given name is already in use, if the type of counter is not supported, or if any of the specified drop reasons are not supported. It will also fail if all available counters are already in use on the device.

- Usage:
  ```
  config dropcounters install <counter name> <counter type> <reasons list> [-d <description>] [-g <group>] [-a <alias>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config dropcounters install DEBUG_2 PORT_INGRESS_DROPS [EXCEEDS_L2_MTU,DECAP_ERROR] -d "More port ingress drops" -g BAD -a BAD_DROPS
  ```

**config dropcounters add_reasons**

This command is used to add drop reasons to an already initialized counter.

This command will fail if any of the specified drop reasons are not supported.

- Usage:
  ```
  config dropcounters add_reasons <counter name> <reasons list>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config dropcounters add_reasons DEBUG_2 [SIP_CLASS_E]
  ```

**config dropcounters remove_reasons**

This command is used to remove drop reasons from an already initialized counter.

- Usage:
  ```
  config dropcounters remove_reasons <counter name> <reasons list>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config dropcounters remove_reasons DEBUG_2 [SIP_CLASS_E]
  ```

**config dropcounters delete**

This command is used to delete a drop counter.

- Usage:
  ```
  config dropcounters delete <counter name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config dropcounters delete DEBUG_2
  ```

### Drop Counters clear commands

**sonic-clear dropcounters**

This comnmand is used to clear drop counters. This is done on a per-user basis.

- Usage:
  ```
  sonic-clear dropcounters
  ```

- Example:
  ```
  admin@sonic:~$ sonic-clear dropcounters
  Cleared drop counters
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#drop-counters)

## Dynamic Buffer Management

This section explains all the show and configuration commands regarding the dynamic buffer management.

Dynamic buffer management is responsible for calculating buffer size according to the ports' configured speed and administrative state. In order to enable dynamic buffer management feature, the ports' speed must be configured. For this please refer [Interface naming mode config commands](#interface-naming-mode-config-commands)

### Configuration commands

**configure shared headroom pool**

This command is used to configure the shared headroom pool. The shared headroom pool can be enabled in the following ways:

- Configure the over subscribe ratio. In this case, the size of shared headroom pool is calculated as the accumulative xoff of all of the lossless PG divided by the over subscribe ratio.
- Configure the size.

In case both of the above parameters have been configured, the `size` will take effect. To disable shared headroom pool, configure both parameters to zero.

- Usage:

  ```
  config buffer shared-headroom-pool over-subscribe-ratio <over-subscribe-ratio>
  config buffer shared-headroom-pool size <size>
  ```

  The range of over-subscribe-ratio is from 1 to number of ports inclusive.

- Example:

  ```
  admin@sonic:~$ sudo config shared-headroom-pool over-subscribe-ratio 2
  admin@sonic:~$ sudo config shared-headroom-pool size 1024000
  ```

**configure a lossless buffer profile**

This command is used to configure a lossless buffer profile.

- Usage:

  ```
  config buffer profile add <profile_name> --xon <xon_threshold> --xoff <xoff_threshold> [-size <size>] [-dynamic_th <dynamic_th_value>] [-pool <ingress_lossless_pool_name>]
  config buffer profile set <profile_name> --xon <xon_threshold> --xoff <xoff_threshold> [-size <size>] [-dynamic_th <dynamic_th_value>] [-pool <ingress_lossless_pool_name>]
  config buffer profile remove <profile_name>
  ```

  All the parameters are devided to two groups, one for headroom and one for dynamic_th. For any command at lease one group of parameters should be provided.
  For headroom parameters:

  - `xon` is madantory.
  - If shared headroom pool is disabled:
    - At lease one of `xoff` and `size` should be provided and the other will be optional and conducted via the formula `xon + xoff = size`.
    - `xon` + `xoff` <= `size`; For Mellanox platform xon + xoff == size
  - If shared headroom pool is enabled:
    - `xoff` should be provided.
    - `size` = `xoff` if it is not provided.

  If only headroom parameters are provided, the `dynamic_th` will be taken from `CONFIG_DB.DEFAULT_LOSSLESS_BUFFER_PARAMETER.default_dynamic_th`.

  If only dynamic_th parameter is provided, the `headroom_type` will be set as `dynamic` and `xon`, `xoff` and `size` won't be set. This is only used for non default dynamic_th. In this case, the profile won't be deployed to ASIC directly. It can be configured to a lossless PG and then a dynamic profile will be generated based on the port's speed, cable length, and MTU and deployed to the ASIC.

  The subcommand `add` is designed for adding a new buffer profile to the system.

  The subcommand `set` is designed for modifying an existing buffer profile in the system.
  For a profile with dynamically calculated headroom information, only `dynamic_th` can be modified.

  The subcommand `remove` is designed for removing an existing buffer profile from the system. When removing a profile, it shouldn't be referenced by any entry in `CONFIG_DB.BUFFER_PG`.

- Example:

  ```
  admin@sonic:~$ sudo config buffer profile add profile1 --xon 18432 --xoff 18432
  admin@sonic:~$ sudo config buffer profile remove profile1
  ```

**config interface cable_length**

This command is used to configure the length of the cable connected to a port. The cable_length is in unit of meters and must be suffixed with "m".

- Usage:

  ```
  config interface cable_length <interface_name> <cable_length>
  ```

- Example:

  ```
  admin@sonic:~$ sudo config interface cable_length Ethernet0 40m
  ```

**config interface buffer priority-group lossless**

This command is used to configure the priority groups on which lossless traffic runs.

- Usage:

  ```
  config interface buffer priority-group lossless add <interface_name> <pg_map> [profile]
  config interface buffer priority-group lossless set <interface_name> <pg_map> [profile]
  config interface buffer priority-group lossless remove <interface_name> [<pg_map>]
  ```

  The <pg_map> can be in one of the following two forms:

  - For a range of priorities, the lower bound and upper bound connected by a dash, like `3-4`
  - For a single priority, the number, like `6`

  The `pg-map` represents the map of priorities for lossless traffic. It should be a string and in form of a bit map like `3-4`. The `-` connects the lower bound and upper bound of a range of priorities.

  The subcommand `add` is designed for adding a new lossless PG on top of current PGs. The new PG range must be disjoint with all existing PGs.

  For example, currently the PG range 3-4 exist on port Ethernet4, to add PG range 4-5 will fail because it isn't disjoint with 3-4. To add PG range 5-6 will succeed. After that both range 3-4 and 5-6 will work as lossless PG.

  The `override-profile` parameter is optional. When provided, it represents the predefined buffer profile for headroom override.

  The subcommand `set` is designed for modifying an existing PG from dynamic calculation to headroom override or vice versa. The `pg-map` must be an existing PG.

  The subcommand `remove` is designed for removing an existing PG. The option `pg-map` must be an existing PG. All lossless PGs will be removed in case no `pg-map` provided.

- Example:

  To configure lossless_pg on a port:

  ```
  admin@sonic:~$ sudo config interface buffer priority-group lossless add Ethernet0 3-4
  ```

  To change the profile used for lossless_pg on a port:

  ```
  admin@sonic:~$ sudo config interface buffer priority-group lossless set Ethernet0 3-4 new-profile
  ```

  To remove one lossless priority from a port:

  ```
  admin@sonic:~$ sudo config interface buffer priority-group lossless remove Ethernet0 6
  ```

  To remove all lossless priorities from a port:

  ```
  admin@sonic:~$ sudo config interface buffer priority-group lossless remove Ethernet0
  ```

**config interface buffer queue**

This command is used to configure the buffer profiles for queues.

- Usage:

  ```
  config interface buffer queue add <interface_name> <queue_map> <profile>
  config interface buffer queue set <interface_name> <queue_map> <profile>
  config interface buffer queue remove <interface_name> <queue_map>
  ```

  The <queue_map> represents the map of queues. It can be in one of the following two forms:

  - For a range of priorities, the lower bound and upper bound connected by a dash, like `3-4`
  - For a single priority, the number, like `6`

  The subcommand `add` is designed for adding a buffer profile for a group of queues. The new queue range must be disjoint with all queues with buffer profile configured.

  For example, currently the buffer profile configured on queue 3-4 on port Ethernet4, to configure buffer profile on queue 4-5 will fail because it isn't disjoint with 3-4. To configure it on range 5-6 will succeed.

  The `profile` parameter represents a predefined egress buffer profile to be configured on the queues.

  The subcommand `set` is designed for modifying an existing group of queues.

  The subcommand `remove` is designed for removing buffer profile on an existing group of queues.

- Example:

  To configure buffer profiles for queues on a port:

  ```
  admin@sonic:~$ sudo config interface buffer queue add Ethernet0 3-4 egress_lossless_profile
  ```

  To change the profile used for queues on a port:

  ```
  admin@sonic:~$ sudo config interface buffer queue set Ethernet0 3-4 new-profile
  ```

  To remove a group of queues from a port:

  ```
  admin@sonic:~$ sudo config interface buffer queue remove Ethernet0 3-4
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#dynamic-buffer-management)

### Show commands

**show buffer information**

This command is used to display the status of buffer pools and profiles currently deployed to the ASIC.

- Usage:

  ```
  show buffer information
  ```

- Example:

  ```
  admin@sonic:~$ show buffer information
  Pool: ingress_lossless_pool
  ----  --------
  type  ingress
  mode  dynamic
  size  17170432
  ----  --------

  Pool: egress_lossless_pool
  ----  --------
  type  egress
  mode  dynamic
  size  34340822
  ----  --------

  Pool: ingress_lossy_pool
  ----  --------
  type  ingress
  mode  dynamic
  size  17170432
  ----  --------

  Pool: egress_lossy_pool
  ----  --------
  type  egress
  mode  dynamic
  size  17170432
  ----  --------

  Profile: pg_lossless_100000_5m_profile
  ----------  -----------------------------------
  xon         18432
  dynamic_th  0
  xoff        18432
  pool        [BUFFER_POOL:ingress_lossless_pool]
  size        36864
  ----------  -----------------------------------

  Profile: q_lossy_profile
  ----------  -------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL:egress_lossy_pool]
  size        0
  ----------  -------------------------------

  Profile: egress_lossy_profile
  ----------  -------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL:egress_lossy_pool]
  size        4096
  ----------  -------------------------------

  Profile: egress_lossless_profile
  ----------  ----------------------------------
  dynamic_th  7
  pool        [BUFFER_POOL:egress_lossless_pool]
  size        0
  ----------  ----------------------------------

  Profile: ingress_lossless_profile
  ----------  -----------------------------------
  dynamic_th  0
  pool        [BUFFER_POOL:ingress_lossless_pool]
  size        0
  ----------  -----------------------------------

  Profile: pg_lossless_100000_79m_profile
  ----------  -----------------------------------
  xon         18432
  dynamic_th  0
  xoff        60416
  pool        [BUFFER_POOL:ingress_lossless_pool]
  size        78848
  ----------  -----------------------------------

  Profile: pg_lossless_100000_40m_profile
  ----------  -----------------------------------
  xon         18432
  dynamic_th  0
  xoff        38912
  pool        [BUFFER_POOL:ingress_lossless_pool]
  size        57344
  ----------  -----------------------------------

  Profile: ingress_lossy_profile
  ----------  --------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL:ingress_lossy_pool]
  size        0
  ----------  --------------------------------
  ```

**show buffer configuration**

This command is used to display the status of buffer pools and profiles currently configured.

- Usage:

  ```
  show buffer configuration
  ```

- Example:

  ```
  admin@sonic:~$ show buffer configuration
  Lossless traffic pattern:
  --------------------  -
  default_dynamic_th    0
  over_subscribe_ratio  0
  --------------------  -

  Pool: ingress_lossless_pool
  ----  --------
  type  ingress
  mode  dynamic
  ----  --------

  Pool: egress_lossless_pool
  ----  --------
  type  egress
  mode  dynamic
  size  34340822
  ----  --------

  Pool: ingress_lossy_pool
  ----  --------
  type  ingress
  mode  dynamic
  ----  --------

  Pool: egress_lossy_pool
  ----  --------
  type  egress
  mode  dynamic
  ----  --------

  Profile: q_lossy_profile
  ----------  -------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL:egress_lossy_pool]
  size        0
  ----------  -------------------------------

  Profile: egress_lossy_profile
  ----------  -------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL:egress_lossy_pool]
  size        4096
  ----------  -------------------------------

  Profile: egress_lossless_profile
  ----------  ----------------------------------
  dynamic_th  7
  pool        [BUFFER_POOL:egress_lossless_pool]
  size        0
  ----------  ----------------------------------

  Profile: ingress_lossless_profile
  ----------  -----------------------------------
  dynamic_th  0
  pool        [BUFFER_POOL:ingress_lossless_pool]
  size        0
  ----------  -----------------------------------

  Profile: ingress_lossy_profile
  ----------  --------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL:ingress_lossy_pool]
  size        0
  ----------  --------------------------------
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#dynamic-buffer-management)

## ECN

This section explains all the Explicit Congestion Notification (ECN) show commands and ECN configuation options that are supported in SONiC.

### ECN show commands
This sub-section contains the show commands that are supported in ECN.

**show ecn**

This command displays all the WRED profiles that are configured in the device.

- Usage:
  ```
  show ecn
  ```

- Example:
  ```
  admin@sonic:~$ show ecn
  Profile: **AZURE_LOSSLESS**
  -----------------------  -------
  red_max_threshold        2097152
  red_drop_probability     5
  yellow_max_threshold     2097152
  ecn                      ecn_all
  green_min_threshold      1048576
  red_min_threshold        1048576
  wred_yellow_enable       true
  yellow_min_threshold     1048576
  green_max_threshold      2097152
  green_drop_probability   5
  wred_green_enable        true
  yellow_drop_probability  5
  wred_red_enable          true
  -----------------------  -------

  Profile: **wredprofileabcd**
  -----------------  ---
  red_max_threshold  100
  -----------------  ---
  ```

### ECN config commands

This sub-section contains the configuration commands that can configure the WRED profiles.

**config ecn**

This command configures the possible fields in a particular WRED profile that is specified using "-profile <profilename>" argument.
The list of the WRED profile fields that are configurable is listed in the below "Usage".

- Usage:
  ```
  config ecn -profile <profile_name> [-rmax <red_threshold_max>] [-rmin <red_threshold_min>] [-ymax <yellow_threshold_max>] [-ymin <yellow_threshold_min>] [-gmax <green_threshold_max>] [-gmin <green_threshold_min>] [-v|--verbose]
  ```

  - Parameters:
    - profile_name          Profile name
    - red_threshold_max     Set red max threshold
    - red_threshold_min     Set red min threshold
    - yellow_threshold_max  Set yellow max threshold
    - yellow_threshold_min  Set yellow min threshold
    - green_threshold_max   Set green max threshold
    - green_threshold_min   Set green min threshold

- Example (Configures the "red max threshold" for the WRED profile name "wredprofileabcd". It will create the WRED profile if it does not exist.):
  ```
  admin@sonic:~$ sudo config ecn -profile wredprofileabcd -rmax 100
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#ecn)

## EVPN-MH

This section explains all the Ethernet VPN Multi-Homing (EVPN-MH) commands that are supported in SONiC.

### EVPN-MH config commands

**config evpn-mh startup-delay <startup_delay>**

This command configures the EVPN-MH startup delay in seconds.

- Usage:
  ```
  config evpn-mh startup-delay <startup_delay>
  ```

- Parameters:
  - _startup_delay_: delay in seconds. Valid values are 0-3600.

- Example:
  ```
  admin@sonic:~$ sudo config evpn-mh startup-delay 300
  ```

**config evpn-mh mac-holdtime <mac_holdtime>**

This command configures the EVPN-MH MAC hold time in seconds.

- Usage:
  ```
  config evpn-mh mac-holdtime <mac_holdtime>
  ```

- Parameters:
  - _mac_holdtime_: hold time in seconds. Valid values are 0-86400.

- Example:
  ```
  admin@sonic:~$ sudo config evpn-mh mac-holdtime 1080
  ```

**config evpn-mh neigh-holdtime <neigh_holdtime>**

This command configures the EVPN-MH neighbor hold time in seconds.

- Usage:
  ```
  config evpn-mh neigh-holdtime <neigh_holdtime>
  ```

- Parameters:
  - _neigh_holdtime_: hold time in seconds. Valid values are 0-86400.

- Example:
  ```
  admin@sonic:~$ sudo config evpn-mh neigh-holdtime 1080
  ```

**config interface evpn-esi add <interface_name> <esi_type>**
**config interface evpn-esi del <interface_name>**

These commands configure or remove an EVPN Ethernet Segment on an interface.

- Usage:
  ```
  config interface evpn-esi add <interface_name> <esi_type>
  config interface evpn-esi del <interface_name>
  ```

- Parameters:
  - _interface_name_: PortChannel interface name.
  - _esi_type_: `auto-system-mac` or a type-0 operator-configured ESI in `XX:XX:XX:XX:XX:XX:XX:XX:XX:XX` format.

- Example:
  ```
  admin@sonic:~$ sudo config interface evpn-esi add PortChannel01 auto-system-mac
  admin@sonic:~$ sudo config interface evpn-esi add PortChannel02 00:01:02:03:04:05:06:07:08:09
  admin@sonic:~$ sudo config interface evpn-esi del PortChannel01
  ```

**config interface evpn-df-pref <interface_name> <df_pref>**

This command configures the EVPN Ethernet Segment designated-forwarder preference for an interface.

- Usage:
  ```
  config interface evpn-df-pref <interface_name> <df_pref>
  ```

- Parameters:
  - _interface_name_: PortChannel interface name.
  - _df_pref_: designated-forwarder preference. Valid values are 1-65535.

- Example:
  ```
  admin@sonic:~$ sudo config interface evpn-df-pref PortChannel01 32767
  ```

### EVPN-MH show commands

**show evpn**

This command displays EVPN information from BGP.

- Usage:
  ```
  show evpn
  ```

- Example:
  ```
  admin@sonic:~$ show evpn
  ```

**show evpn es [<esi>]**

This command displays EVPN Ethernet Segment information. An optional ESI filters the output to one Ethernet Segment.

- Usage:
  ```
  show evpn es [<esi>]
  ```

- Parameters:
  - _esi_: optional ESI in `XX:XX:XX:XX:XX:XX:XX:XX:XX:XX` format.

- Example:
  ```
  admin@sonic:~$ show evpn es
  admin@sonic:~$ show evpn es 00:01:02:03:04:05:06:07:08:09
  ```

**show evpn es-evi [<vni>|detail]**

This command displays Ethernet Segment per-EVI information.

- Usage:
  ```
  show evpn es-evi [<vni>|detail]
  ```

- Parameters:
  - _vni_: optional VXLAN Network Identifier. Valid values are 1-16777215.
  - _detail_: display detailed Ethernet Segment per-EVI information.

- Example:
  ```
  admin@sonic:~$ show evpn es-evi
  admin@sonic:~$ show evpn es-evi 100
  admin@sonic:~$ show evpn es-evi detail
  ```

**show evpn l2-nh**

This command displays EVPN Layer 2 nexthops.

- Usage:
  ```
  show evpn l2-nh
  ```

- Example:
  ```
  admin@sonic:~$ show evpn l2-nh
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#evpn-mh)

## Fabric

This section explains all Fabric commands that are supported in SONiC.

### Fabric config commands

**config fabric port isolate <portId>**
**config fabric port unisolate <portId>**

The above two commands can be used to manually isolate and unisolate a fabric link.

- Usage:
  ```
  config fabric port isolate [OPTIONS] <portid>
  config fabric port unisolate [OPTIONS] <portid>
  ```

- Example:
  ```
  admin@sonic:~$ config fabric port isolate 0 -n asic0
  admin@sonic:~$ config fabric port unisolate 0 -n asic0
  ```

**config fabric port monitor error threshold <crcCells> <rxCells>**

This command sets a fabric link monitoring error threshold

- Usage:
  ```
  config fabric port monitor error threshold [OPTIONS] <crcCells> <rxCells>
  ```

- Example:
  ```
  admin@sonic:~$ config fabric port monitor error threshold 2 61035156 -n asic0
  ```

**config fabric port monitor poll threshold isolation <pollnumber>**

This command sets the number of consecutive polls in which the threshold needs to be detected to isolate a link

- Usage:
  ```
  config fabric port monitor poll threshold isolation [OPTIONS] <pollCount>
  ```

- Example:
  ```
  admin@sonic:~$ config fabric port monitor poll threshold isolation 2 -n asic0
  ```

**config fabric port monitor poll threshold recovery <pollnumber>**

This command sets the number of consecutive polls in which no error is detected to unisolate a link

- Usage:
  ```
  config fabric port monitor poll threshold recovery [OPTIONS] <pollCount>
  ```

- Example:
  ```
  admin@sonic:~$ config fabric port monitor poll threshold recovery 5 -n asic0
  ```

**config fabric port monitor state <enable/disable>**

This command sets the monitor state in CONFIG_DB to enable/disable the fabric monitor feature.

- Usage:
  ```
  config fabric port monitor state [OPTIONS] <state>
  ```

- Example:
  ```
  admin@sonic:~$ config fabric port monitor state enable
  admin@sonic:~$ config fabric port monitor state disable
  ```

## Feature

SONiC includes a capability in which Feature state can be enabled/disabled
which will make corresponding feature docker container to start/stop.

Also SONiC provide capability in which Feature docker container can be automatically shut
down and restarted if one of critical processes running in the container exits
unexpectedly. Restarting the entire feature container ensures that configuration is
reloaded and all processes in the feature container get restarted, thus increasing the
likelihood of entering a healthy state.

### Feature show commands

**show feature config**

Shows the config of given feature or all if no feature is given. The "fallback" is shown only if configured. The fallback defaults to "true" when not configured.

- Usage:
  ```
  show feature config [<feature name>]
  ```

- Example:
  ```
  admin@sonic:~$ show feature config
  Feature         State     AutoRestart    Owner    fallback
  --------------  --------  -------------  -------  ----------
  bgp             enabled   enabled        local
  database        enabled   disabled       local
  dhcp_relay      enabled   enabled        kube
  gnmi            enabled   enabled        kube
  lldp            enabled   enabled        kube     true
  mgmt-framework  enabled   enabled        local
  nat             disabled  enabled        local
  pmon            enabled   enabled        kube
  radv            enabled   enabled        kube
  sflow           disabled  enabled        local
  snmp            enabled   enabled        kube
  swss            enabled   enabled        local
  syncd           enabled   enabled        local
  teamd           enabled   enabled        local
  ```

**show feature status**

Shows the status of given feature or all if no feature is given. The "fallback" defaults to "true" when not configured.
The subset of features are configurable for remote management and only those report additional data.

- Usage:
  ```
  show feature status [<feature name>]
  ```

- Example:
  ```
  admin@sonic:~$ show feature status
  Feature         State     AutoRestart    SystemState    UpdateTime           ContainerId    ContainerVersion    SetOwner    CurrentOwner    RemoteState
  --------------  --------  -------------  -------------  -------------------  -------------  ------------------  ----------  --------------  -------------
  bgp             enabled   enabled        up                                                                     local       local           none
  database        enabled   disabled                                                                              local
  dhcp_relay      enabled   enabled        up             2020-11-15 18:21:09  249e70102f55   20201230.100        kube        local
  gnmi            enabled   enabled        down           2020-11-15 18:24:59                 20201230.100        kube        none
  lldp            enabled   enabled        up             2020-11-15 18:21:09  779c2d55ee12   20201230.100        kube        local
  mgmt-framework  enabled   enabled        up                                                                     local       local           none
  nat             disabled  enabled                                                                               local
  pmon            enabled   enabled        up             2020-11-15 18:20:27  a2b9ffa8aba3   20201230.100        kube        local
  radv            enabled   enabled        up             2020-11-15 18:21:05  d8ff27dcfe46   20201230.100        kube        local
  sflow           disabled  enabled                                                                               local
  snmp            enabled   enabled        up             2020-11-15 18:25:51  8b7d5529e306   20201230.111        kube        kube            running
  swss            enabled   enabled        up                                                                     local       local           none
  syncd           enabled   enabled        up                                                                     local       local           none
  teamd           enabled   enabled        up                                                                     local       local           none
  ```

**config feature owner**

Configures the owner for a feature as "local" or  "kube". The "local" implies starting the feature container from local image. The "kube" implies that kubernetes server is made eligible to deploy the feature. The deployment of a feature by kubernetes is conditional based on many factors like, whether the kube server is configured or not, connected-to-kube-server or not and if that master has manifest for this feature for this switch or not and more. At some point in future, the deployment *could* happen and till that point the feature can run from local image, called "fallback". The fallback is allowed by default and it could be toggled to "not allowed". When fallback is not allowed, the feature would run only upon deployment by kubernetes master.

- Usage:
  ```
  config feature owner [<feature name>] [local/kube]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config feature owner snmp kube
  ```

**config feature fallback**

Features configured for "kube" deployment could be allowed to fallback to using local image, until the point of successful kube deployment. The fallback is allowed by default.

- Usage:
  ```
  config feature fallback [<feature name>] [on/off]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config feature fallback snmp on
  ```

**show feature autorestart**

This command will display the status of auto-restart for feature container.

- Usage:
  ```
  show feature autorestart [<feature_name>]
  admin@sonic:~$ show feature autorestart
  Feature     AutoRestart
  ----------  --------------
  bgp         enabled
  database    always_enabled
  dhcp_relay  enabled
  gnmi        enabled
  lldp        enabled
  pmon        enabled
  radv        enabled
  snmp        enabled
  swss        enabled
  syncd       enabled
  teamd       enabled
  ```

Optionally, you can specify a feature name in order to display
status for that feature

### Feature config commands

**config feature state <feature_name> <state>**

This command will configure the state for a specific feature.

- Usage:
  ```
  config feature state <feature_name> (enabled | disabled)
  admin@sonic:~$ sudo config feature state bgp disabled
  ```

To make the command wait until the corresponding feature container stops(starts) use ```--block``` options:

- Usage:
    ```
    admin@sonic:~$ config feature state bgp enabled --block
    ```

**config feature autorestart <feature_name> <autorestart_status>**

This command will configure the status of auto-restart for a specific feature container.

- Usage:
  ```
  config feature autorestart <feature_name> (enabled | disabled)
  admin@sonic:~$ sudo config feature autorestart bgp disabled
  ```
NOTE: If the existing state or auto-restart value for a feature is "always_enabled" then config
commands are don't care and will not update state/auto-restart value.

Go Back To [Beginning of the document](#) or [Beginning of this section](#feature)

## Fine Grained Next Hop Group (FGNHG)

This section explains the show commands for Fine Grained Next Hop Groups (FGNHG). FGNHG provides consistent hashing by maintaining a stable mapping between hash buckets and next hops, including for prefixes installed in user-defined VRFs/VNETs.

### FGNHG show commands

**show fgnhg active-hops**

This command displays the currently active next hops for each FGNHG-managed prefix. Without arguments, all entries are shown. Optional positional arguments allow filtering by NHG name, or by VRF/VNET and prefix.

- Usage:
  ```
  show fgnhg active-hops [<nhg> | <vrf> <prefix>]
  ```

  - With no arguments, all active next hops for every FGNHG prefix are listed.
  - With one argument (`<nhg>`), output is filtered to the next hops belonging to the specified FG NHG alias.
  - With two arguments (`<vrf> <prefix>`), output is filtered to the entry for the given VRF/VNET and prefix. Use `default` for the default VRF.

- Examples:

  ```
  admin@sonic:~$ show fgnhg active-hops
  VNET/VRF    FG NHG Prefix    Active Next Hops
  ----------  ---------------  ------------------
  default     100.50.25.12/32  200.200.200.4
                               200.200.200.5
  Vnet1       10.0.0.1/32      200.200.200.4
                               200.200.200.5
  default     fc:5::/128       200:200:200:200::4
                               200:200:200:200::5

  admin@sonic:~$ show fgnhg active-hops fgnhg_v4
  VNET/VRF    FG NHG Prefix    Active Next Hops
  ----------  ---------------  ----------------
  default     100.50.25.12/32  200.200.200.4
                               200.200.200.5

  admin@sonic:~$ show fgnhg active-hops Vnet1 10.0.0.1/32
  VNET/VRF    FG NHG Prefix    Active Next Hops
  ----------  ---------------  ----------------
  Vnet1       10.0.0.1/32      200.200.200.4
                               200.200.200.5

  admin@sonic:~$ show fgnhg active-hops default 100.50.25.12/32
  VNET/VRF    FG NHG Prefix    Active Next Hops
  ----------  ---------------  ----------------
  default     100.50.25.12/32  200.200.200.4
                               200.200.200.5
  ```

**show fgnhg hash-view**

This command displays the per-next-hop hash bucket assignment for each FGNHG-managed prefix. The same filtering options as `active-hops` are supported.

- Usage:
  ```
  show fgnhg hash-view [<nhg> | <vrf> <prefix>]
  ```

  - With no arguments, hash bucket assignments for every FGNHG prefix are listed.
  - With one argument (`<nhg>`), output is filtered to the buckets belonging to the specified FG NHG alias.
  - With two arguments (`<vrf> <prefix>`), output is filtered to the entry for the given VRF/VNET and prefix. Use `default` for the default VRF.

- Examples:

  ```
  admin@sonic:~$ show fgnhg hash-view
  VNET/VRF    FG NHG Prefix    Next Hop            Hash buckets
  ----------  ---------------  ------------------  ------------------------------
  default     100.50.25.12/32  200.200.200.4       0   1   2   3   4   5   6   7
  default     100.50.25.12/32  200.200.200.5       8   9   10  11  12  13  14  15
  Vnet1       10.0.0.1/32      200.200.200.4       0   1   2   3
  Vnet1       10.0.0.1/32      200.200.200.5       4   5   6   7
  default     fc:5::/128       200:200:200:200::4  0   1   2   3   4   5   6   7
  default     fc:5::/128       200:200:200:200::5  8   9   10  11  12  13  14  15

  admin@sonic:~$ show fgnhg hash-view Vnet1 10.0.0.1/32
  VNET/VRF    FG NHG Prefix    Next Hop       Hash buckets
  ----------  ---------------  -------------  --------------
  Vnet1       10.0.0.1/32      200.200.200.4  0   1   2   3
  Vnet1       10.0.0.1/32      200.200.200.5  4   5   6   7
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#fine-grained-next-hop-group-fgnhg)

## Flow Counters

This section explains all the Flow Counters show commands, clear commands and config commands that are supported in SONiC. Flow counters are usually used for debugging, troubleshooting and performance enhancement processes. Flow counters supports case like:

  - Host interface traps (number of received traps per Trap ID)
  - Routes matching the configured prefix pattern (number of hits and number of bytes)

### Flow Counters show commands

**show flowcnt-trap stats**

This command is used to show the current statistics for the registered host interface traps.

Because clear (see below) is handled on a per-user basis different users may see different counts.

- Usage:
  ```
  show flowcnt-trap stats
  ```

- Example:
  ```
  admin@sonic:~$ show flowcnt-trap stats
  Trap Name    Packets    Bytes      PPS
  ---------  ---------  -------  -------
       dhcp        100    2,000  50.25/s

  For multi-ASIC:
  admin@sonic:~$ show flowcnt-trap stats
  ASIC ID    Trap Name    Packets    Bytes      PPS
  -------  -----------  ---------  -------  -------
    asic0         dhcp        100    2,000  50.25/s
    asic1         dhcp        200    3,000  45.25/s
  ```

**show flowcnt-route stats**

This command is used to show the current statistics for route flow patterns.

Because clear (see below) is handled on a per-user basis different users may see different counts.

- Usage:
  ```
  show flowcnt-route stats
  show flowcnt-route stats pattern <route_pattern> [--vrf <vrf>]
  show flowcnt-route stats route <route_prefix> [--vrf <vrf>]
  ```

- Example:
  ```
  admin@sonic:~$ show flowcnt-route stats
  Route pattern       VRF               Matched routes           Packets          Bytes
  --------------------------------------------------------------------------------------
  3.3.0.0/16          default           3.3.1.0/24               100              4543
                                        3.3.2.3/32               3443             929229
                                        3.3.0.0/16               0                0
  2000::/64           default           2000::1/128              100              4543
  ```

The "pattern" subcommand is used to display the route flow counter statistics by route pattern.

- Example:
  ```
  admin@sonic:~$ show flowcnt-route stats pattern 3.3.0.0/16
  Route pattern       VRF               Matched routes           Packets          Bytes
  --------------------------------------------------------------------------------------
  3.3.0.0/16          default           3.3.1.0/24               100              4543
                                        3.3.2.3/32               3443             929229
                                        3.3.0.0/16               0                0
  ```

The "route" subcommand is used to display the route flow counter statistics by route prefix.
  ```
  admin@sonic:~$ show flowcnt-route stats route 3.3.3.2/32 --vrf Vrf_1
  Route                     VRF              Route Pattern           Packets          Bytes
  -----------------------------------------------------------------------------------------
  3.3.3.2/32                Vrf_1            3.3.0.0/16              100              4543
  ```

### Flow Counters clear commands

**sonic-clear flowcnt-trap**

This command is used to clear the current statistics for the registered host interface traps. This is done on a per-user basis. On multi-ASIC platforms, an optional namespace can be supplied to clear counters for a specific ASIC; when omitted, counters are cleared across all ASIC namespaces.

- Usage:
  ```
  sonic-clear flowcnt-trap [-n|--namespace <namespace>]
  ```

- Details:
  - -n, --namespace: Namespace name (e.g. asic0). On multi-ASIC platforms, omit this option to target all ASIC namespaces; on single-ASIC platforms, the default namespace is used.

- Example:
  ```
  admin@sonic:~$ sonic-clear flowcnt-trap
  Trap Flow Counters were successfully cleared
  ```

- Example (multi-ASIC):
  ```
  admin@sonic:~$ sonic-clear flowcnt-trap -n asic0
  Trap Flow Counters were successfully cleared
  ```

**sonic-clear flowcnt-route**

This command is used to clear the current statistics for the route flow counter. This is done on a per-user basis.

- Usage:
  ```
  sonic-clear flowcnt-route
  sonic-clear flowcnt-route pattern <route_pattern> [--vrf <vrf>]
  sonic-clear flowcnt-route route <prefix> [--vrf <vrf>]
  ```

- Example:
  ```
  admin@sonic:~$ sonic-clear flowcnt-route
  Route Flow Counters were successfully cleared
  ```

The "pattern" subcommand is used to clear the route flow counter statistics by route pattern.

- Example:
  ```
  admin@sonic:~$ sonic-clear flowcnt-route pattern 3.3.0.0/16 --vrf Vrf_1
  Flow Counters of all routes matching the configured route pattern were successfully cleared
  ```

The "route" subcommand is used to clear the route flow counter statistics by route prefix.

- Example:
  ```
  admin@sonic:~$ sonic-clear flowcnt-route route 3.3.3.2/32 --vrf Vrf_1
  Flow Counters of the specified route were successfully cleared
  ```

### Flow Counters config commands

**config flowcnt-route pattern add**

This command is used to add or update the route pattern which is used by route flow counter to match route entries.

- Usage:
  ```
  config flowcnt-route pattern add <prefix> [--vrf <vrf>] [--max <max_match_count>]
  ```

- Example:
  ```
  admin@sonic:~$ config flowcnt-route pattern add 2.2.0.0/16 --vrf Vrf_1 --max 50
  ```

**config flowcnt-route pattern remove**

This command is used to remove the route pattern which is used by route flow counter to match route entries.

- Usage:
  ```
  config flowcnt-route pattern remove <prefix> [--vrf <vrf>]
  ```

- Example:
  ```
  admin@sonic:~$ config flowcnt-route pattern remove 2.2.0.0/16 --vrf Vrf_1
  ```


Go Back To [Beginning of the document](#) or [Beginning of this section](#flow-counters)
## Gearbox

This section explains all the Gearbox PHY show commands that are supported in SONiC.

### Gearbox show commands
This sub-section contains the show commands that are supported for gearbox phy.

**show gearbox interfaces status**

This command displays information about the gearbox phy interface lanes, speeds and status. Data is displayed for both MAC side and line side of the gearbox phy

- Usage:
  ```
  show gearbox [-n <namespace>] interfaces status
  ```

- Example:

  ```
  home/admin# show gearbox interfaces status
    PHY Id    Interface    MAC Lanes    MAC Lane Speed    PHY Lanes    PHY Lane Speed    Line Lanes    Line Lane Speed    Oper    Admin
  --------  -----------  -----------  ----------------  -----------  ----------------  ------------  -----------------  ------  -------
        1    Ethernet0  25,26,27,28               10G      200,201               20G           206                40G      up       up
        1    Ethernet4  29,30,31,32               10G      202,203               20G           207                40G      up       up
        1    Ethernet8  33,34,35,36               10G      204,205               20G           208                40G      up       up

  ```

**show gearbox phys status**

This command displays basic information about the gearbox phys configured on the switch.

- Usage:
  ```
  show gearbox [-n <namespace>] phys status
  ```

- Example:

  ```
  /home/admin# show gearbox phys status
    PHY Id     Name    Firmware
  --------  -------  ----------
        1  sesto-1        v0.1

  ```

**show gearbox interfaces fec-stats**

This command displays FEC statistics for gearbox interfaces from the GB_COUNTERS_DB. Statistics are shown separately for each port's system side and line side. An optional port name argument filters output to a single port.

`sonic-clear counters` saves a baseline for both sides of each gearbox port.
`FEC_CORR`, `FEC_UNCORR`, and `FEC_SYMBOL_ERR` show counts since the same user's
last clear. `FEC_MAX_T` is derived from histogram bins that counted codewords
since that clear, when histogram data is available. `FEC_PRE_BER_MAX` restarts
from the next polling interval; the current `FEC_PRE_BER` and `FEC_POST_BER`
rates are unaffected.

- Usage:
  ```
  show gearbox [-n <namespace>] interfaces fec-stats [<port_name>]
  ```

- Example (all ports):

  ```
  /home/admin# show gearbox interfaces fec-stats
  GB IFACE           STATE    FEC_CORR    FEC_UNCORR    FEC_SYMBOL_ERR    FEC_PRE_BER    FEC_POST_BER    FEC_PRE_BER_MAX    FEC_MAX_T
  ---------------  -------  ----------  ------------  ----------------  -------------  --------------  -----------------  -----------
  Ethernet0 Line         U           0             0                 0      6.05e-10        0.00e+00                N/A            3
  Ethernet0 System       U           0             0                 0      6.05e-10        0.00e+00                N/A            2
  Ethernet4 Line         U           0             0                 0      6.05e-10        0.00e+00                N/A            1
  Ethernet4 System       U           0             0                 0      6.05e-10        0.00e+00                N/A            2

  ```

- Example (single port):

  ```
  /home/admin# show gearbox interfaces fec-stats Ethernet0
  GB IFACE           STATE    FEC_CORR    FEC_UNCORR    FEC_SYMBOL_ERR    FEC_PRE_BER    FEC_POST_BER    FEC_PRE_BER_MAX    FEC_MAX_T
  ---------------  -------  ----------  ------------  ----------------  -------------  --------------  -----------------  -----------
  Ethernet0 Line         U           0             0                 0      6.05e-10        0.00e+00                N/A           -1
  Ethernet0 System       U           0             0                 0      6.05e-10        0.00e+00                N/A           -1

  ```

  STATE legend: U = Up, D = Down, N/A = Unknown

**show gearbox interfaces fec-histogram**

This command displays the FEC codeword error histogram for gearbox interfaces. Histogram bins (BIN0–BIN15) count codewords with a given number of symbol errors. An optional port name argument filters output to a single port.

The histogram shows codewords since the same user's last `sonic-clear counters`.
Before a baseline is saved, it displays the cumulative counters.

- Usage:
  ```
  show gearbox [-n <namespace>] interfaces fec-histogram [<port_name>]
  ```

- Example (single port):

  ```
  /home/admin# show gearbox interfaces fec-histogram Ethernet0

  Ethernet0 Line
  Symbol Errors Per Codeword    Codewords
  --------------------------  -----------
  BIN0                              12345
  BIN1                                  1
  BIN2                                  0
  ...
  BIN15                                 0

  Ethernet0 System
  Symbol Errors Per Codeword    Codewords
  --------------------------  -----------
  BIN0                              12355
  BIN1                                  0
  BIN2                                  0
  ...
  BIN15                                 0

  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#gearbox)


## Update Device Hostname Configuration Commands

This sub-section of commands is used to change device hostname without traffic being impacted.

**config hostname**

This command is used to change device hostname without traffic being impacted.

- Usage:
  ```
  config hostname <new_hostname>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config hostname CSW06
  Please note loaded setting will be lost after system reboot. To preserve setting, run `config save`.
  ```

## Hash

This section explains the various show and configuration commands available for user.

### Hash Show Commands

This subsection explains how to display switch hash configuration.

**show switch-hash global**

This command displays switch hash global configuration.

- Usage:
  ```bash
  show switch-hash global [--json]
  show switch-hash -n <namespace> global [--json]
  ```

- Options:
  - _-j,--json_: display in JSON format
  - _-n,--namespace_: namespace name on multi-ASIC systems. Omit it to display all namespaces.

- Note:
  - On multi-ASIC systems, place _-n,--namespace_ before the sub-command. Without it, output is grouped by namespace.
  - With _--json_ and no namespace on multi-ASIC systems, output is printed as one JSON block per namespace rather than a single JSON document.

- Example:
  ```bash
  admin@sonic:~$ show switch-hash global
  +--------+-------------------------------------+
  | Hash   | Configuration                       |
  +========+=====================================+
  | ECMP   | +-------------------+-------------+ |
  |        | | Hash Field        | Algorithm   | |
  |        | |-------------------+-------------| |
  |        | | DST_MAC           | CRC         | |
  |        | | SRC_MAC           |             | |
  |        | | ETHERTYPE         |             | |
  |        | | IP_PROTOCOL       |             | |
  |        | | DST_IP            |             | |
  |        | | SRC_IP            |             | |
  |        | | L4_DST_PORT       |             | |
  |        | | L4_SRC_PORT       |             | |
  |        | | INNER_DST_MAC     |             | |
  |        | | INNER_SRC_MAC     |             | |
  |        | | INNER_ETHERTYPE   |             | |
  |        | | INNER_IP_PROTOCOL |             | |
  |        | | INNER_DST_IP      |             | |
  |        | | INNER_SRC_IP      |             | |
  |        | | INNER_L4_DST_PORT |             | |
  |        | | INNER_L4_SRC_PORT |             | |
  |        | | IPV6_FLOW_LABEL   |             | |
  |        | +-------------------+-------------+ |
  +--------+-------------------------------------+
  | LAG    | +-------------------+-------------+ |
  |        | | Hash Field        | Algorithm   | |
  |        | |-------------------+-------------| |
  |        | | DST_MAC           | CRC         | |
  |        | | SRC_MAC           |             | |
  |        | | ETHERTYPE         |             | |
  |        | | IP_PROTOCOL       |             | |
  |        | | DST_IP            |             | |
  |        | | SRC_IP            |             | |
  |        | | L4_DST_PORT       |             | |
  |        | | L4_SRC_PORT       |             | |
  |        | | INNER_DST_MAC     |             | |
  |        | | INNER_SRC_MAC     |             | |
  |        | | INNER_ETHERTYPE   |             | |
  |        | | INNER_IP_PROTOCOL |             | |
  |        | | INNER_DST_IP      |             | |
  |        | | INNER_SRC_IP      |             | |
  |        | | INNER_L4_DST_PORT |             | |
  |        | | INNER_L4_SRC_PORT |             | |
  |        | | IPV6_FLOW_LABEL   |             | |
  |        | +-------------------+-------------+ |
  +--------+-------------------------------------+
  ```

- Multi-ASIC Example:
  ```bash
  admin@sonic:~$ show switch-hash -n asic0 global
  +--------+--------------------------------+
  | Hash   | Configuration                  |
  +========+================================+
  | ECMP   | +--------------+-------------+ |
  |        | | Hash Field   | Algorithm   | |
  |        | |--------------+-------------| |
  |        | | SRC_IP       | CRC         | |
  |        | | DST_IP       |             | |
  |        | +--------------+-------------+ |
  +--------+--------------------------------+
  | LAG    | +--------------+-------------+ |
  |        | | Hash Field   | Algorithm   | |
  |        | |--------------+-------------| |
  |        | | SRC_MAC      | XOR         | |
  |        | | DST_MAC      |             | |
  |        | +--------------+-------------+ |
  +--------+--------------------------------+
  ```

**show switch-hash capabilities**

This command displays switch hash capabilities.

- Usage:
  ```bash
  show switch-hash capabilities [--json]
  show switch-hash -n <namespace> capabilities [--json]
  ```

- Options:
  - _-j,--json_: display in JSON format
  - _-n,--namespace_: namespace name on multi-ASIC systems. Omit it to display all namespaces.

- Note:
  - Supported hash fields and algorithms are platform dependent. Use this command to see valid values for the target namespace before configuring switch hash.
  - On multi-ASIC systems, place _-n,--namespace_ before the sub-command.
  - On multi-ASIC systems, use _-n,--namespace_ with _--json_ if you need one JSON object for a single namespace.

- Example:
  ```bash
  admin@sonic:~$ show switch-hash capabilities
  +--------+-------------------------------------+
  | Hash   | Capabilities                        |
  +========+=====================================+
  | ECMP   | +-------------------+-------------+ |
  |        | | Hash Field        | Algorithm   | |
  |        | |-------------------+-------------| |
  |        | | IN_PORT           | CRC         | |
  |        | | DST_MAC           | XOR         | |
  |        | | SRC_MAC           | RANDOM      | |
  |        | | ETHERTYPE         | CRC_32LO    | |
  |        | | VLAN_ID           | CRC_32HI    | |
  |        | | IP_PROTOCOL       | CRC_CCITT   | |
  |        | | DST_IP            | CRC_XOR     | |
  |        | | SRC_IP            |             | |
  |        | | L4_DST_PORT       |             | |
  |        | | L4_SRC_PORT       |             | |
  |        | | INNER_DST_MAC     |             | |
  |        | | INNER_SRC_MAC     |             | |
  |        | | INNER_ETHERTYPE   |             | |
  |        | | INNER_IP_PROTOCOL |             | |
  |        | | INNER_DST_IP      |             | |
  |        | | INNER_SRC_IP      |             | |
  |        | | INNER_L4_DST_PORT |             | |
  |        | | INNER_L4_SRC_PORT |             | |
  |        | | IPV6_FLOW_LABEL   |             | |
  |        | +-------------------+-------------+ |
  +--------+-------------------------------------+
  | LAG    | +-------------------+-------------+ |
  |        | | Hash Field        | Algorithm   | |
  |        | |-------------------+-------------| |
  |        | | IN_PORT           | CRC         | |
  |        | | DST_MAC           | XOR         | |
  |        | | SRC_MAC           | RANDOM      | |
  |        | | ETHERTYPE         | CRC_32LO    | |
  |        | | VLAN_ID           | CRC_32HI    | |
  |        | | IP_PROTOCOL       | CRC_CCITT   | |
  |        | | DST_IP            | CRC_XOR     | |
  |        | | SRC_IP            |             | |
  |        | | L4_DST_PORT       |             | |
  |        | | L4_SRC_PORT       |             | |
  |        | | INNER_DST_MAC     |             | |
  |        | | INNER_SRC_MAC     |             | |
  |        | | INNER_ETHERTYPE   |             | |
  |        | | INNER_IP_PROTOCOL |             | |
  |        | | INNER_DST_IP      |             | |
  |        | | INNER_SRC_IP      |             | |
  |        | | INNER_L4_DST_PORT |             | |
  |        | | INNER_L4_SRC_PORT |             | |
  |        | | IPV6_FLOW_LABEL   |             | |
  |        | +-------------------+-------------+ |
  +--------+-------------------------------------+
  ```

- Multi-ASIC Examples:
  ```bash
  admin@sonic:~$ show switch-hash -n asic0 capabilities --json
  admin@sonic:~$ show switch-hash capabilities
  ```

### Hash Config Commands

This subsection explains how to configure switch hash.

**config switch-hash global ecmp/lag hash**

This command is used to manage switch hash global configuration.

- Usage:
  ```bash
  config switch-hash global ecmp-hash <hash_field_list>
  config switch-hash global lag-hash <hash_field_list>
  config switch-hash global -n <namespace> ecmp-hash <hash_field_list>
  config switch-hash global -n <namespace> lag-hash <hash_field_list>
  ```

- Parameters:
  - _hash_field_list_: hash fields for hashing packets going through ECMP/LAG
  - _-n,--namespace_: namespace name. Required on multi-ASIC systems.

- Note:
  - On multi-ASIC systems, place _-n,--namespace_ before _ecmp-hash_ or _lag-hash_.
  - Use _show switch-hash capabilities_ or _show switch-hash -n <namespace> capabilities_ to see supported values for the target namespace.

- Examples:
  ```bash
  admin@sonic:~$ config switch-hash global ecmp-hash \
  'DST_MAC' \
  'SRC_MAC' \
  'ETHERTYPE' \
  'IP_PROTOCOL' \
  'DST_IP' \
  'SRC_IP' \
  'L4_DST_PORT' \
  'L4_SRC_PORT' \
  'INNER_DST_MAC' \
  'INNER_SRC_MAC' \
  'INNER_ETHERTYPE' \
  'INNER_IP_PROTOCOL' \
  'INNER_DST_IP' \
  'INNER_SRC_IP' \
  'INNER_L4_DST_PORT' \
  'INNER_L4_SRC_PORT' \
  'IPV6_FLOW_LABEL'
  admin@sonic:~$ config switch-hash global lag-hash \
  'DST_MAC' \
  'SRC_MAC' \
  'ETHERTYPE' \
  'IP_PROTOCOL' \
  'DST_IP' \
  'SRC_IP' \
  'L4_DST_PORT' \
  'L4_SRC_PORT' \
  'INNER_DST_MAC' \
  'INNER_SRC_MAC' \
  'INNER_ETHERTYPE' \
  'INNER_IP_PROTOCOL' \
  'INNER_DST_IP' \
  'INNER_SRC_IP' \
  'INNER_L4_DST_PORT' \
  'INNER_L4_SRC_PORT' \
  'IPV6_FLOW_LABEL'
  ```

- Multi-ASIC Examples:
  ```bash
  admin@sonic:~$ config switch-hash global -n asic0 ecmp-hash SRC_IP DST_IP
  admin@sonic:~$ config switch-hash global -n asic0 lag-hash SRC_MAC DST_MAC
  ```

**config switch-hash global ecmp/lag hash algorithm**

This command is used to manage switch hash algorithm global configuration.

- Usage:
  ```bash
  config switch-hash global ecmp-hash-algorithm <hash_algorithm>
  config switch-hash global lag-hash-algorithm <hash_algorithm>
  config switch-hash global -n <namespace> ecmp-hash-algorithm <hash_algorithm>
  config switch-hash global -n <namespace> lag-hash-algorithm <hash_algorithm>
  ```

- Parameters:
  - _hash_algorithm_: hash algorithm for hashing packets going through ECMP/LAG
  - _-n,--namespace_: namespace name. Required on multi-ASIC systems.

- Note:
  - On multi-ASIC systems, place _-n,--namespace_ before _ecmp-hash-algorithm_ or _lag-hash-algorithm_.
  - Supported values depend on the target platform. Use _show switch-hash capabilities_ or _show switch-hash -n <namespace> capabilities_ to see supported values for the target namespace.

- Examples:
  ```bash
  admin@sonic:~$ config switch-hash global ecmp-hash-algorithm 'CRC'
  admin@sonic:~$ config switch-hash global lag-hash-algorithm 'CRC'
  ```

- Multi-ASIC Examples:
  ```bash
  admin@sonic:~$ config switch-hash global -n asic0 ecmp-hash-algorithm CRC
  admin@sonic:~$ config switch-hash global -n asic0 lag-hash-algorithm XOR
  ```

## Fast Link-Up

This section documents the commands to configure and display the Fast Link-Up feature.

### Fast Link-Up Show Commands

**show switch-fast-linkup global**

Display switch Fast Link-Up global configuration.

- Usage:
  ```bash
  show switch-fast-linkup global [--json]
  ```

- Examples:
  ```bash
  admin@sonic:~$ show switch-fast-linkup global
  Field          Value
  -------------  -----
  polling_time   60
  guard_time     10
  ber_threshold  12
  ```

**show interfaces fast-linkup status**

Display per-interface Fast Link-Up mode.

- Usage:
  ```bash
  show interfaces fast-linkup status
  ```

- Example:
  ```bash
  admin@sonic:~$ show interfaces fast-linkup status
  Interface    fast_linkup
  -----------  -----------
  Ethernet0    true
  Ethernet4    false
  ```

### Fast Link-Up Config Commands

**config switch-fast-linkup global**

Configure the switch Fast Link-Up global parameters.

- Usage:
  ```bash
  config switch-fast-linkup global [--polling-time <sec>] [--guard-time <sec>] [--ber <exp>]
  ```

- Parameters:
  - _polling-time_: time in seconds to attempt fast link-up (uint16).
  - _guard-time_: time in seconds link must stay up with low BER to keep fast link-up (uint8).
  - _ber_: BER threshold exponent (uint8). Example: 12 means 1e-12.

- Validation:
  - Reads `SWITCH_CAPABILITY|switch` from STATE_DB. Fails if `FAST_LINKUP_CAPABLE != true`.
  - If ranges are present, rejects out-of-range `polling_time`/`guard_time`.

- Examples:
  ```bash
  admin@sonic:~$ config switch-fast-linkup global --polling-time 60 --guard-time 10 --ber 12
  ```

**config interface fast-linkup**

Enable/disable Fast Link-Up per interface.

- Usage:
  ```bash
  config interface fast-linkup <interface_name> <enabled|disabled>
  ```

- Behavior:
  - Writes `PORT|<interface_name>:fast_linkup` as `true` (enabled) or `false` (disabled).

- Examples:
  ```bash
  admin@sonic:~$ config interface fast-linkup Ethernet0 enabled
  admin@sonic:~$ config interface fast-linkup Ethernet4 disabled
  ```

## ICMP

This section explains the show commands available for ICMP offload sessions and counters.

### ICMP show commands

**show icmp sessions**

This command displays ICMP echo session information from `STATE_DB`.

- Usage:
  ```bash
  show icmp sessions [<key>]
  ```

  - `<key>` format: `scope:port:guid:mode` (for example, `default:Ethernet0:0x4eb39592:RX`).
  - `|` separators are accepted as input for compatibility.

- Example:
  ```bash
  admin@sonic:~$ show icmp sessions
  Key                                    Dst IP          Tx Interval    Rx Interval  HW lookup    Cookie      State
  -------------------------------------  ------------  -------------  -------------  -----------  ----------  -------
  default|Ethernet0|0x4eb39592|RX        192.168.0.3               0            300  false        0x58767e7a  Up
  default|Ethernet8|0x69f578f5|NORMAL    192.168.0.5             100            300  false        0x58767e7a  Up
  ```

**show icmp summary**

This command displays aggregate ICMP echo session counts.

- Usage:
  ```bash
  show icmp summary
  ```

- Example:
  ```bash
  admin@sonic:~$ show icmp summary
  Total Sessions: 4
  Up sessions: 3
  RX sessions: 1
  ```

**show icmp stats**

This command displays per-session ICMP echo counters from `COUNTERS_DB`.
The output includes receive/transmit packet and byte counters. In native mode, byte counters are shown as `N/A`.

- Usage:
  ```bash
  show icmp stats [<key>] [-c|--clear]
  ```

  - Without `<key>`, all sessions with counters are displayed.
  - With `<key>`, only the selected session is displayed.
  - `-c`/`--clear` snapshots current counters as a local baseline. Subsequent `show icmp stats` output is shown as deltas from that baseline.
  - `show icmp stats -c` is equivalent to `sonic-clear icmp counters`.

- Example:
  ```bash
  admin@sonic:~$ show icmp stats default:Ethernet0:0x4eb39592:RX
  Key                              State      RX Pkts    RX Bytes    TX Pkts    TX Bytes
  -------------------------------  -------  ---------  ----------  ---------  ----------
  default:Ethernet0:0x4eb39592:RX  Up            1234      188802          0           0
  ```

### ICMP clear commands

**sonic-clear icmp counters**

This command snapshots current ICMP echo session counters as the new baseline.
Subsequent `show icmp stats` output is displayed as deltas from this baseline.
Hardware counters in `COUNTERS_DB` are not reset.

- Usage:
  ```bash
  sonic-clear icmp counters
  ```

- Example:
  ```bash
  admin@sonic:~$ sonic-clear icmp counters
  Cleared ICMP echo session counter baseline at 2026-06-16 10:00:00
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#icmp)

## Interfaces

### Interface Show Commands

This sub-section lists all the possible show commands for the interfaces available in the device. Following example gives the list of possible shows on interfaces.
Subsequent pages explain each of these commands in detail.

- Example:
  ```
  admin@sonic:~$ show interfaces -?

  Show details of the network interfaces

  Options:
    -?, -h, --help  Show this message and exit.

  Commands:
  autoneg      Show interface autoneg information
  breakout     Show Breakout Mode information by interfaces
  counters     Show interface counters
  description  Show interface status, protocol and...
  mpls         Show Interface MPLS status
  naming_mode  Show interface naming_mode status
  neighbor     Show neighbor related information
  portchannel  Show PortChannel information
  status       Show Interface status information
  switchport   Show Interface switchport information
  tpid         Show Interface tpid information
  transceiver  Show SFP Transceiver information
  label-port   Show label-port mapping information
  ```

**show interfaces autoneg**

This show command displays the port auto negotiation status for all interfaces i.e. interface name, auto negotiation mode, speed, advertised speeds, interface type, advertised interface types, operational status, admin status. For a single interface, provide the interface name with the sub-command.

- Usage:
  ```
  show interfaces autoneg status
  show interfaces autoneg status <interface_name>
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces autoneg status
    Interface    Auto-Neg Mode    Speed    Adv Speeds    Type    Adv Types    Oper    Admin
  -----------  ---------------  -------  ------------  ------  -----------  ------  -------
    Ethernet0          enabled      25G       10G,25G      CR       CR,CR4      up       up
    Ethernet4         disabled     100G           all     CR4          all      up       up

  admin@sonic:~$ show interfaces autoneg status Ethernet8
    Interface    Auto-Neg Mode    Speed    Adv Speeds    Type    Adv Types    Oper    Admin
  -----------  ---------------  -------  ------------  ------  -----------  ------  -------
    Ethernet8         disabled     100G           N/A     CR4          N/A      up       up
  ```

**show interfaces breakout (Versions >= 202006)**

This show command displays the port capability for all interfaces i.e. index, lanes, default_brkout_mode, breakout_modes(i.e. available breakout modes) and brkout_mode (i.e. current breakout mode). To display current breakout mode, "current-mode" subcommand can be used.For a single interface, provide the interface name with the sub-command.

- Usage:
  ```
  show interfaces breakout
  show interfaces breakout current-mode
  show interfaces breakout current-mode <interface_name>
  ```

- Example:
  ```
  admin@lnos-x1-a-fab01:~$ show interfaces  breakout
  {
      "Ethernet0": {
          "index": "1,1,1,1",
          "default_brkout_mode": "1x100G[40G]",
          "child ports": "Ethernet0",
          "child port speed": "100G",
          "breakout_modes": "1x100G[40G],2x50G,4x25G[10G]",
          "Current Breakout Mode": "1x100G[40G]",
          "lanes": "65,66,67,68",
          "alias_at_lanes": "Eth1/1, Eth1/2, Eth1/3, Eth1/4"
      },... continue
  }
  ```
The "current-mode" subcommand is used to display current breakout mode for all interfaces.
  ```
  admin@lnos-x1-a-fab01:~$ show interfaces  breakout current-mode
  +-------------+-------------------------+
  | Interface   | Current Breakout Mode   |
  +=============+=========================+
  | Ethernet0   | 4x25G[10G]              |
  +-------------+-------------------------+
  | Ethernet4   | 4x25G[10G]              |
  +-------------+-------------------------+
  | Ethernet8   | 4x25G[10G]              |
  +-------------+-------------------------+
  | Ethernet12  | 4x25G[10G]              |
  +-------------+-------------------------+

  admin@lnos-x1-a-fab01:~$ show interfaces  breakout current-mode Ethernet0
  +-------------+-------------------------+
  | Interface   | Current Breakout Mode   |
  +=============+=========================+
  | Ethernet0   | 4x25G[10G]              |
  +-------------+-------------------------+
  ```

**show interfaces counters**

This show command displays packet counters for all interfaces(except the "show interface detailed" command) since the last time the counters were cleared. To display l3 counters "rif" subcommand can be used. There is no facility to display counters for one specific l2 interface. For l3 interfaces a single interface output mode is present.  Optional argument "-a" provides two additional columns - RX-PPS and TX_PPS. 
Optional argument "-p" specify a period (in seconds) with which to gather counters over. To display the detailed per-interface counters "detailed <interface-name>" subcommand can be used.

- Usage:
  ```
  show interfaces counters [-a|--printall] [-p|--period <period>]
  show interfaces counters errors
  show interfaces counters rates
  show interfaces counters rif [-p|--period <period>] [-i <interface_name>]
  show interfaces counters fec-histogram <interface_name>
  show interfaces counters fec-stats
  show interfaces counters detailed <interface_name>
  show interfaces counters trim [interface_name] [-p|--period <sec>] [-j|--json]
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces counters
        IFACE    STATE            RX_OK       RX_BPS    RX_UTIL    RX_ERR    RX_DRP    RX_OVR            TX_OK       TX_BPS    TX_UTIL    TX_ERR    TX_DRP    TX_OVR
  -----------  -------  ---------------  -----------  ---------  --------  --------  --------  ---------------  -----------  ---------  --------  --------  --------
    Ethernet0        U  471,729,839,997  653.87 MB/s     12.77%         0    18,682         0  409,682,385,925  556.84 MB/s     10.88%         0         0         0
    Ethernet4        U  453,838,006,636  632.97 MB/s     12.36%         0     1,636         0  388,299,875,056  529.34 MB/s     10.34%         0         0         0
    Ethernet8        U  549,034,764,539  761.15 MB/s     14.87%         0    18,274         0  457,603,227,659  615.20 MB/s     12.02%         0         0         0
   Ethernet12        U  458,052,204,029  636.84 MB/s     12.44%         0    17,614         0  388,341,776,615  527.37 MB/s     10.30%         0         0         0
   Ethernet16        U   16,679,692,972   13.83 MB/s      0.27%         0    17,605         0   18,206,586,265   17.51 MB/s      0.34%         0         0         0
   Ethernet20        U   47,983,339,172   35.89 MB/s      0.70%         0     2,174         0   58,986,354,359   51.83 MB/s      1.01%         0         0         0
   Ethernet24        U   33,543,533,441   36.59 MB/s      0.71%         0     1,613         0   43,066,076,370   49.92 MB/s      0.97%         0         0         0

  admin@sonic:~$ show interfaces counters -i Ethernet4,Ethernet12-16
        IFACE    STATE            RX_OK       RX_BPS    RX_UTIL    RX_ERR    RX_DRP    RX_OVR            TX_OK       TX_BPS    TX_UTIL    TX_ERR    TX_DRP    TX_OVR
  -----------  -------  ---------------  -----------  ---------  --------  --------  --------  ---------------  -----------  ---------  --------  --------  --------
    Ethernet4        U  453,838,006,636  632.97 MB/s     12.36%         0     1,636         0  388,299,875,056  529.34 MB/s     10.34%         0         0         0
   Ethernet12        U  458,052,204,029  636.84 MB/s     12.44%         0    17,614         0  388,341,776,615  527.37 MB/s     10.30%         0         0         0
   Ethernet16        U   16,679,692,972   13.83 MB/s      0.27%         0    17,605         0   18,206,586,265   17.51 MB/s      0.34%         0         0         0
  ```

The "errors" subcommand is used to display the interface errors.

- Example:
  ```
  admin@str-s6000-acs-11:~$ show interface counters errors
      IFACE    STATE    RX_ERR    RX_DRP    RX_OVR    TX_ERR    TX_DRP    TX_OVR
  -----------  -------  --------  --------  --------  --------  --------  --------
    Ethernet0        U         0         4         0         0         0         0
    Ethernet4        U         0         0         0         0         0         0
    Ethernet8        U         0         1         0         0         0         0
   Ethernet12        U         0         0         0         0         0         0
   ```

The "rates" subcommand is used to disply only the interface rates.

- Example:
  ```
  admin@str-s6000-acs-11:/usr/bin$ show int counters rates
      IFACE    STATE    RX_OK    RX_BPS    RX_PPS    RX_UTIL    TX_OK    TX_BPS    TX_PPS    TX_UTIL
  -----------  -------  -------  --------  --------  ---------  -------  --------  --------  ---------
    Ethernet0        U   467510       N/A       N/A        N/A   466488       N/A       N/A        N/A
    Ethernet4        U   469679       N/A       N/A        N/A   469245       N/A       N/A        N/A
    Ethernet8        U   466660       N/A       N/A        N/A   465982       N/A       N/A        N/A
   Ethernet12        U   466579       N/A       N/A        N/A   466318       N/A       N/A        N/A
   ```


The "rif" subcommand is used to display l3 interface counters. Layer 3 interfaces include router interfaces, portchannels and vlan interfaces.

- Example:

  ```
    admin@sonic:~$ show interfaces counters rif
            IFACE    RX_OK      RX_BPS    RX_PPS    RX_ERR    TX_OK    TX_BPS    TX_PPS    TX_ERR
  ---------------  -------  ----------  --------  --------  -------  --------  --------  --------
  PortChannel0001   62,668  107.81 B/s    1.34/s         3        6  0.02 B/s    0.00/s         0
  PortChannel0002   62,645  107.77 B/s    1.34/s         3        2  0.01 B/s    0.00/s         0
  PortChannel0003   62,481  107.56 B/s    1.34/s         3        3  0.01 B/s    0.00/s         0
  PortChannel0004   62,732  107.88 B/s    1.34/s         2        3  0.01 B/s    0.00/s         0
        Vlan1000        0    0.00 B/s    0.00/s         0        0  0.00 B/s    0.00/s         0
  ```


Optionally, you can specify a layer 3 interface name to display the counters in single interface mode.

- Example:

  ```
    admin@sonic:~$ show interfaces counters rif PortChannel0001
    PortChannel0001
    ---------------

            RX:
                  3269 packets
                778494 bytesq
                    3 error packets
                  292 error bytes
            TX:
                    0 packets
                    0 bytes
                    0 error packets
                    0 error bytes
  ```


Optionally, you can specify a period (in seconds) with which to gather counters over. Note that this function will take `<period>` seconds to execute.

- Example:

  ```
    admin@sonic:~$ show interfaces counters -p 5
          IFACE    STATE    RX_OK       RX_BPS    RX_UTIL    RX_ERR    RX_DRP    RX_OVR    TX_OK       TX_BPS    TX_UTIL    TX_ERR    TX_DRP    TX_OVR
    -----------  -------  -------  -----------  ---------  --------  --------  --------  -------  -----------  ---------  --------  --------  --------
    Ethernet0         U      515   59.14 KB/s      0.00%         0         0         0    1,305  127.60 KB/s      0.00%         0         0         0
    Ethernet4         U      305   26.54 KB/s      0.00%         0         0         0      279   39.12 KB/s      0.00%         0         0         0
    Ethernet8         U      437   42.96 KB/s      0.00%         0         0         0      182   18.37 KB/s      0.00%         0         0         0
    Ethernet12        U      284   40.79 KB/s      0.00%         0         0         0      160   13.03 KB/s      0.00%         0         0         0
    Ethernet16        U      377   32.64 KB/s      0.00%         0         0         0      214   18.01 KB/s      0.00%         0         0         0
    Ethernet20        U      284   36.81 KB/s      0.00%         0         0         0      138  8758.25 B/s      0.00%         0         0         0
    Ethernet24        U      173   16.09 KB/s      0.00%         0         0         0      169   11.39 KB/s      0.00%         0         0         0
  ```

The "detailed" subcommand is used to display more detailed interface counters. Along with tx/rx counters, it also displays the WRED drop counters that are supported on the platform.

- Example:
  ```
    admin@sonic:~$ show interfaces counters detailed Ethernet8
    Packets Received 64 Octets..................... 0
    Packets Received 65-127 Octets................. 0
    Packets Received 128-255 Octets................ 0
    Packets Received 256-511 Octets................ 0
    Packets Received 512-1023 Octets............... 0
    Packets Received 1024-1518 Octets.............. 0
    Packets Received 1519-2047 Octets.............. 0
    Packets Received 2048-4095 Octets.............. 0
    Packets Received 4096-9216 Octets.............. 0
    Packets Received 9217-16383 Octets............. 0

    Total Packets Received Without Errors.......... 0
    Unicast Packets Received....................... 0
    Multicast Packets Received..................... 0
    Broadcast Packets Received..................... 0

    Jabbers Received............................... N/A
    Fragments Received............................. N/A
    Undersize Received............................. 0
    Overruns Received.............................. 0

    Packets Transmitted 64 Octets.................. 0
    Packets Transmitted 65-127 Octets.............. 0
    Packets Transmitted 128-255 Octets............. 0
    Packets Transmitted 256-511 Octets............. 0
    Packets Transmitted 512-1023 Octets............ 0
    Packets Transmitted 1024-1518 Octets........... 0
    Packets Transmitted 1519-2047 Octets........... 0
    Packets Transmitted 2048-4095 Octets........... 0
    Packets Transmitted 4096-9216 Octets........... 0
    Packets Transmitted 9217-16383 Octets.......... 0

    Total Packets Transmitted Successfully......... 0
    Unicast Packets Transmitted.................... 0
    Multicast Packets Transmitted.................. 0
    Broadcast Packets Transmitted.................. 0

    WRED Green Dropped Packets..................... 0
    WRED Yellow Dropped Packets.................... 0
    WRED Red Dropped Packets....................... 0
    WRED Total Dropped Packets..................... 0

    Trimmed Packets................................ 0
    Trimmed Sent Packets........................... 0
    Trimmed Dropped Packets........................ 0

    Time Since Counters Last Cleared............... None
  ```

- NOTE: "Overruns Received" counts packets the port dropped on ingress because no buffer was available (`SAI_PORT_STAT_IN_DROPPED_PKTS`). It is polled by the `PORT_BUFFER_DROP` flex counter group, every 60 seconds by default (see `counterpoll port-buffer-drop`), so it can lag behind the other counters. It shows N/A on platforms that don't support this counter.

- NOTE: Interface counters can be cleared by the user with the following command:

  ```
  admin@sonic:~$ sonic-clear counters
  ```

  On multi-ASIC platforms, this clears interface counters, FEC histogram
  baselines, and FEC_PRE_BER_MAX on all ASICs, including internal ports.
  Use `-n` or `--namespace` to clear only one ASIC:

  ```
  admin@sonic:~$ sonic-clear counters --namespace asic0
  ```

  A namespace-specific clear preserves the counter baselines and FEC_PRE_BER_MAX
  for other ASICs. The displayed last cached time records the most
  recent clear operation in the shared cache.

  This also saves separate system-side and line-side gearbox FEC baselines for
  `show gearbox ... interfaces fec-stats` and `fec-histogram`, and resets
  `FEC_PRE_BER_MAX` in GB_COUNTERS_DB for the selected ASICs. Cumulative hardware
  and Redis counters continue counting. Display baselines are per user; the
  running maximum reset affects all users. Gearbox baselines use the latest
  published counters, so errors not yet published at clear time can appear
  after the next polling update.

- NOTE: Layer 3 interface counters can be cleared by the user with the following command:

  ```
  admin@sonic:~$ sonic-clear rifcounters
  ```

The "fec-histogram" subcommand is used to display the fec histogram for the port.

When data is transmitted, it's broken down into units called codewords. FEC algorithms add extra data to each codeword that can be used to detect and correct errors in transmission.
In a FEC histogram, "bins" represent ranges of errors or specific categories of errors. For instance, Bin0 might represent codewords with no errors, while Bin1 could represent codewords with a single bit error, and so on. The histogram shows how many codewords fell into each bin. A high number in the higher bins might indicate a problem with the transmission link, such as signal degradation.

- Example:
  ```
  admin@str-s6000-acs-11:/usr/bin$ show interfaces counters fec-histogram Ethernet0
  Symbol Errors Per Codeword      Codewords
  ----------------------------  -----------
  BIN0                              1000000
  BIN1                               900000
  BIN2                               800000
  BIN3                               700000
  BIN4                               600000
  BIN5                               500000
  BIN6                               400000
  BIN7                               300000
  BIN8                                    0
  BIN9                                    0
  BIN10                                   0
  BIN11                                   0
  BIN12                                   0
  BIN13                                   0
  BIN14                                   0
  BIN15                                   0
  ```

  After `sonic-clear counters`, the codewords are shown relative to the time of the clear, and the output is preceded by a `Last cached time was ...` line.

The "fec-stats" subcommand is used to disply the interface fec related statistic.

- Example:
  ```
  admin@ctd615:~$ show interfaces counters fec-stats
        IFACE    STATE    FEC_CORR    FEC_UNCORR    FEC_SYMBOL_ERR    FEC_PRE_BER    FEC_POST_BER    FEC_PRE_BER_MAX    FLR(O)    FLR(P) (Accuracy)    FEC_MAX_T
  -----------  -------  ----------  ------------  ----------------  -------------  --------------    ---------------  --------  -------------------  -----------
   Ethernet0        U           0             0                 0        1.48e-20        0.00e+00           1.78e-16  4.31e-10       7.81e-10 (89%)      2.34e-05
   Ethernet8        U           0             0                 0        1.98e-19        0.00e+00           1.67e-14         0       4.81e-10 (84%)      1.87e-05
  Ethernet16        U           0             0                 0        1.77e-20        0.00e+00           1.37e-13  1.24e-10       6.03e-09 (79%)      3.12e-05
  ```

  FEC_MAX_T - Is the maximum NON-ZERO FEC histogram BIN (starting from Bin0). -1 indicates the value is invalid (For eg during link down)

- NOTE: `sonic-clear counters` affects the FEC statistics as follows:
  - FEC_CORR, FEC_UNCORR and FEC_SYMBOL_ERR are shown relative to the time of the clear, like the other interface counters.
  - FEC_MAX_T is computed from the FEC histogram BINs that counted codewords since the clear (-1 if none did). With `-p <period>` it is computed over the period instead.
  - FEC_PRE_BER_MAX is a running maximum, so it is reset in COUNTERS_DB and starts tracking again from the next polling interval. Like `sonic-clear ... watermark`, this reset is global and is seen by all users. It is not reset when counters are saved under a tag (`portstat -c -t <tag>`).
  - FEC_PRE_BER, FEC_POST_BER, FLR(O) and FLR(P) are computed over the most recent polling interval and are not affected.

For debugging link related issues where you need to clear the FEC histogram and monitor the link again, use the following command

- Example (for all ports):
  ```
  root@sonic:~# portstat -fh 
  Last cached time was 2025-10-02T16:43:57.934081
        IFACE           BIN0        BIN1       BIN2    BIN3    BIN4    BIN5    BIN6    BIN7    BIN8    BIN9    BIN10    BIN11    BIN12    BIN13    BIN14    BIN15
  -----------  -------------  ----------  ---------  ------  ------  ------  ------  ------  ------  ------  -------  -------  -------  -------  -------  -------
    Ethernet0  4,374,661,575         340          1       0       0       0       0       0       0       0        0        0        0        0        0        0
    Ethernet8  4,374,590,263       8,069          9       0       0       0       0       0       0       0        0        0        0        0        0        0
   Ethernet16  4,374,660,911       3,187          4       0       0       0       0       0       0       0        0        0        0        0        0        0
   Ethernet24  4,374,594,305      57,484        502       0       0       0       0       0       0       0        0        0        0        0        0        0
   Ethernet32  4,374,649,615         116          0       0       0       0       0       0       0       0        0        0        0        0        0        0
   Ethernet40  4,374,650,913       1,212          1       0       0       0       0       0       0       0        0        0        0        0        0        0
  ```

 - Example (for a particular port):
  ```
  root@sonic:~# portstat -fh -i Ethernet504
  Last cached time was 2025-10-02T16:43:57.934081
  Symbol Errors Per Codeword      Codewords
  ----------------------------  -----------
  BIN0                            624891017
  BIN1                                13331
  BIN2                                  172
  BIN3                                    0
  BIN4                                    0
  BIN5                                    0
  BIN6                                    0
  BIN7                                    0
  BIN8                                    0
  BIN9                                    0
  BIN10                                   0
  BIN11                                   0
  BIN12                                   0
  BIN13                                   0
  BIN14                                   0
  BIN15                                   0
  ```

  To clear the FEC histogram use `sonic-clear counters` (or `portstat -c`). NOTE: This will clear all interface counters.

The "trim" subcommand is used to display the interface packet trimming related statistic.

- Example:
  ```
  admin@sonic:~$ show interfaces counters trim
       IFACE    STATE    TRIM_PKTS    TRIM_TX_PKTS    TRIM_DRP_PKTS
  ----------  -------  -----------  --------------  ---------------
   Ethernet0        U            0               0                0
   Ethernet8        U          100             100                0
  Ethernet16        U          200             100              100
  ```

**show interfaces description**

This command displays the key fields of the interfaces such as Operational Status, Administrative Status, Alias and Description.

- Usage:
  ```
  show interfaces description [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces description
  Interface    Oper    Admin            Alias           Description
  -----------  ------  -------  ---------------  --------------------
  Ethernet0    down       up   hundredGigE1/1  T0-1:hundredGigE1/30
  Ethernet4    down       up   hundredGigE1/2  T0-2:hundredGigE1/30
  Ethernet8    down     down   hundredGigE1/3        hundredGigE1/3
  Ethernet12   down     down   hundredGigE1/4        hundredGigE1/4
  ```

- Example (to only display the description for interface Ethernet4):

  ```
  admin@sonic:~$ show interfaces description Ethernet4
  Interface    Oper    Admin           Alias           Description
  -----------  ------  -------  --------------  --------------------
  Ethernet4    down       up  hundredGigE1/2  T0-2:hundredGigE1/30
  ```

**show interfaces fec status (Versions >= 202311)**

This command is to display the FEC status of the selected interfaces. If **interface_name** is not specicied, this command shows the FEC status of all interfaces.

- Usage:
  ```
  show interfaces fec status [<interface_name>]
  ```

- Example:  
```
  admin@sonic:~$ show interfaces fec status
  Interface    FEC Oper    FEC Admin
  -----------  ----------  -----------
  Ethernet0         N/A           rs
 Ethernet32         N/A           rs
 Ethernet36         N/A          N/A
Ethernet112         N/A           rs
Ethernet116         N/A           rs
Ethernet120         N/A           rs
Ethernet124          rs         auto
```

**show interfaces link-training (Versions >= 202211)**

This command is to display the link-training status of the selected interfaces. If **interface_name** is not specicied, this command shows the link-training status of all interfaces.

- Usage:
  ```
  show interfaces link-training status [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces link-training status
    Interface      LT Oper    LT Admin    Oper    Admin
  -----------  -----------  ----------  ------  -------
    Ethernet0      trained          on      up       up
    Ethernet8      trained          on      up       up
   Ethernet16          off         off    down       up
   Ethernet24  not trained          on    down       up
   Ethernet32          off         off    down       up
  ```

- Example (to only display the link-training status of interface Ethernet8):
  ```
  admin@sonic:~$ show interfaces link-training status Ethernet8
    Interface      LT Oper    LT Admin    Oper    Admin
  -----------  -----------  ----------  ------  -------
    Ethernet8      trained          on      up       up
  ```

**show interfaces phy**

This command displays Layer 1 physical layer (PHY) diagnostics for interfaces.

The command has two subcommands:
- `phy-signal` - Displays boolean link/signal status indicators (quick health check)
- `phy-serdes` - Displays analog/digital signal quality metrics (deeper diagnostics)

At least one option must be specified for each subcommand.

**Status Options:**

| Option | SAI Attribute | Description |
|--------|---------------|-------------|
| `rxsig` | `SAI_PORT_ATTR_RX_SIGNAL_DETECT` | RX signal detect per lane |
| `feclock` | `SAI_PORT_ATTR_FEC_ALIGNMENT_LOCK` | FEC alignment lock per lane |
| `rxpcs` | `SAI_PORT_ATTR_PCS_RX_LINK_STATUS` | PCS RX link status |
| `rxlock` | `SAI_PORT_ATTR_RX_LOCK_STATUS` | RX lock status per lane |

**Serdes Options:**

| Option | SAI Attribute | Description |
|--------|---------------|-------------|
| `snr` | `SAI_PORT_ATTR_RX_SNR` | RX Signal-to-Noise Ratio (dB) per lane |
| `txfir` | `SAI_PORT_SERDES_ATTR_TX_FIR_TAPS_LIST` | TX FIR tap values per lane |
| `rxffe` | `SAI_PORT_SERDES_ATTR_RX_FFE_TAPS_LIST` | RX FFE tap values per lane |
| `rxdfe` | `SAI_PORT_SERDES_ATTR_RX_DFE_TAPS_LIST` | RX DFE tap values per lane |
| `rxvga` | `SAI_PORT_SERDES_ATTR_RX_VGA` | RX VGA values per lane |

**Status Output Legend:**
- `T` = True (signal detected / locked)
- `F` = False (no signal / not locked)
- `*` suffix = Value changed since last poll (e.g., `T*` means it became True recently)

- Usage:
  ```
  show interfaces phy-signal <interface_name> [rxsig] [feclock] [rxpcs] [rxlock]
  show interfaces phy-serdes <interface_name> [snr] [txfir] [rxffe] [rxdfe] [rxvga]
  ```

- Example (status with RX signal detect and FEC alignment lock):
  ```
  admin@sonic:~$ show interfaces phy-signal Ethernet0 rxsig
  Interface: Ethernet0
  ================================================================================
    RX Signal Detect:   Current State     Changes        Last Changes (UTC)
    ------------------------------------------------------------------------------
    Lane0:              T*                2              2026-05-01 11:07:01
    Lane1:              T                 0              Never
    Lane2:              T                 0              Never
    Lane3:              T                 0              Never
    Lane4:              F                 1              2026-05-01 00:10:11
    Lane5:              T                 0              Never
    Lane6:              T                 0              Never
    Lane7:              F                 0              Never
  ```

  ```
  admin@sonic:~$ show interfaces phy-signal Ethernet0 feclock
  Interface: Ethernet0
  ================================================================================
    FEC Alignment Lock:   Current State     Changes      Last Changes (UTC)
    ------------------------------------------------------------------------------
    Lane0:                T                 2            2026-05-01 11:07:01
    Lane1:                T                 0            Never
    Lane2:                T                 0            Never
    Lane3:                T                 0            Never
    Lane4:                F*                1            2026-05-01 00:10:11
    Lane5:                T                 0            Never
    Lane6:                T                 0            Never
    Lane7:                F                 0            Never
  

- Example (PHY serdes SNR):
  ```
  admin@sonic:~$ show interfaces phy-serdes Ethernet0 snr
  Interface: Ethernet0
  ================================================================================
    RX SNR (dB):
    ------------------------------------------------------------------------------
    Lane:       0      1      2      3     4     5     6      7
    SNR:        15.2   14.8   15.1   14.9  12.1  5.5  6.7     22.0
  ```

- Example (PHY serdes TX FIR and RX VGA):
  ```
  admin@sonic:~$ show interfaces phy-serdes Ethernet0 txfir
  Interface: Ethernet0
  ================================================================================
    TX FIR Taps:
    ------------------------------------------------------------------------------
    Lane   Tap0   Tap1   Tap2   Tap3   Tap4   Tap5   Tap6
    ----   ----   ----   ----   ----   -----  -----  -----
    0      -3     8      -22    95     -9     -10    1
    1      -1     5      -28    102    -13    -14    0
    2      -4     7      -24    98     -10    -11    2
    3      -2     9      -30    105    -12    -15    -1
    4      -5     6      -20    92     -8     -9     3
    5      -1     4      -25    99     -14    -13    0
    6      -3     10     -27    103    -11    -16    1
    7      -2     5      -23    97     -10    -12    -2
  ```

  ```
  admin@sonic:~$ show interfaces phy-serdes Ethernet0 rxvga
  Interface: Ethernet0
  ================================================================================
    RX VGA:
    ------------------------------------------------------------------------------
    Lane:       0      1      2      3     4     5     6      7
    VGA:        27     28     40     38    31    33    34     29
  ```

- Example (serdes with RX FFE and RX DFE taps):

  > **Note:** The number of taps will vary from serdes to serdes.

  ```
  admin@sonic:~$ show interfaces phy-serdes Ethernet0 rxffe
  Interface: Ethernet0
  ================================================================================
    RX FFE Taps:
    ------------------------------------------------------------------------------
    Lane   Tap0   Tap1   Tap2   Tap3   Tap4   Tap5
    ----   ----   ----   ----   ----   ----   ----
    0      5      -12    8      -3     1      0
    1      5      -11    8      -3     1      0
    2      5      -12    8      -3     1      0
    3      5      -11    8      -3     1      0


  admin@sonic:~$ show interfaces phy-serdes Ethernet0 rxdfe
  Interface: Ethernet0
  ================================================================================
    RX DFE Taps:
    ------------------------------------------------------------------------------
    Lane   Tap0   Tap1   Tap2   Tap3   Tap4
    ----   ----   ----   ----   ----   ----
    0      15     -8     4      -2     1
    1      14     -7     4      -2     1
    2      15     -8     4      -2     1
    3      14     -8     4      -2     1
  ```

**show interfaces flap**

The show interfaces flap command provides detailed insights into interface events, including the timestamp of the last link down event and the total flap count (number of times the link has gone up and down). This helps in diagnosing stability and connectivity issues.

- Usage:
  ```
  show interfaces flap [OPTIONS] [<interfacename>]
  
  Options:
  -d, --display [all|frontend]   Show internal interfaces  [default: frontend]
  -n, --namespace <namespace>    Namespace name or all
  -?, -h, --help                 Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ show interfaces flap
  Interface      Flap Count  Admin    Oper    Link Down TimeStamp(UTC)    Link Up TimeStamp(UTC)
  -----------  ------------  -------  ------  --------------------------  ------------------------
  Ethernet0            4097  Up       Up      Sat Feb 21 11:00:41 2026    Sat Feb 21 11:00:59 2026
  Ethernet8            4035  Up       Up      Sat Feb 21 11:00:41 2026    Sat Feb 21 11:00:59 2026
  Ethernet16           4015  Up       Up      Sat Feb 21 11:01:23 2026    Sat Feb 21 11:01:41 2026
  ```
- Example (to display interface on multi-ASIC platform):
  ```
  admin@sonic:~$ show interfaces flap Ethernet0
  Interface      Flap Count  Admin    Oper    Link Down TimeStamp(UTC)    Link Up TimeStamp(UTC)
  -----------  ------------  -------  ------  --------------------------  ------------------------
  Ethernet0            4097  Up       Up      Sat Feb 21 11:00:41 2026    Sat Feb 21 11:00:59 2026
  ```
- Example (to display interfaces for specific ASIC on multi-ASIC platform):
  ```
  admin@sonic:~$ show interfaces flap -n asic1
  Interface      Flap Count  Admin    Oper    Link Down TimeStamp(UTC)    Link Up TimeStamp(UTC)
  -----------  ------------  -------  ------  --------------------------  ------------------------
  Ethernet144            10  Up       Down    Wed Feb 18 20:55:09 2026    Wed Feb 18 20:53:02 2026
  Ethernet152            14  Up       Down    Wed Feb 18 21:01:39 2026    Wed Feb 18 21:00:32 2026
  Ethernet160            10  Up       Down    Wed Feb 18 21:04:36 2026    Wed Feb 18 21:01:58 2026
  ```

**show interfaces errors**

The show interface errors command provides detailed statistics and error counters for MAC-level operations on an interface. It displays the status of various operational parameters, error counts, and timestamps for when these errors occurred.

- Usage:
  ```
  show interfaces errors [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces errors Ethernet4
  Port Errors                        Count           Last timestamp(UTC)
  ---------------------------------- -----           -------------------
  oper_error_status                  5442            2024-11-02 04:00:05
  mac_local_fault                    2               2024-11-02 04:00:05
  fec_sync_loss                      2               2024-11-02 04:00:05
  fec_alignment_loss                 2               2024-11-02 04:00:05
  high_ser_error                     2               2024-11-02 04:00:05
  high ber_error                     2               2024-11-02 04:00:05
  data_unit_crc_error                2               2024-11-02 04:00:05
  data_unit_misalignment_error       2               2024-11-02 04:00:05
  signal_local_error                 2               2024-11-02 04:00:05
  mac_remote_fault                   2               2024-11-02 04:00:50
  crc_rate                           2               2024-11-02 04:00:50
  data_unit_size                     2               2024-11-02 04:00:50
  code_group_error                   0               Never
  no_rx_reachability                 0               Never
  ```


**show interfaces mpls**

This command is used to display the configured MPLS state for the list of configured parent interfaces. Subinterfaces are not listed by this command.

- Usage:
  ```
  show interfaces mpls [<interface_name>] [-d <display>] [-n <namespace>]
  ```

- Options:
  - _-d,--display_: Show interfaces (all | frontend). Default is all on single-ASIC and frontend on multi-ASIC.
  - _-n,--namespace_: Specify one namespace on multi-ASIC systems. Omit `-n` to query all applicable namespaces.

- Example:
  ```
  admin@sonic:~$ show interfaces mpls
  Interface    MPLS State
  -----------  ------------
  Ethernet0    disable
  Ethernet4    enable
  Ethernet8    enable
  Ethernet12   disable
  Ethernet16   disable
  Ethernet20   disable
  ```

- Example (to only display the MPLS state for interface Ethernet4):
  ```
  admin@sonic:~$ show interfaces mpls Ethernet4
  Interface    MPLS State
  -----------  ------------
  Ethernet4    enable
  ```

- Example (Multi-ASIC, show MPLS state for a specific namespace):
  ```
  admin@sonic:~$ show interfaces mpls -n asic0
  Interface    MPLS State
  -----------  ------------
  Ethernet0    disable
  Ethernet4    enable
  ```

**show interfaces loopback-action**

This command displays the configured loopback action

- Usage:
  ```
  show ip interfaces loopback-action
  ```

- Example:
  ```
  root@sonic:~# show ip interfaces loopback-action
  Interface     Action
  ------------  ----------
  Ethernet232   drop
  Vlan100       forward
  ```


**show interfaces tpid**

This command displays the key fields of the interfaces such as Operational Status, Administrative Status, Alias and TPID.

- Usage:
  ```
  show interfaces tpid [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces tpid
        Interface            Alias    Oper    Admin    TPID
  ---------------  ---------------  ------  -------  ------
        Ethernet0   fortyGigE1/1/1      up       up  0x8100
        Ethernet1   fortyGigE1/1/2      up       up  0x8100
        Ethernet2   fortyGigE1/1/3    down     down  0x8100
        Ethernet3   fortyGigE1/1/4    down     down  0x8100
        Ethernet4   fortyGigE1/1/5      up       up  0x8100
        Ethernet5   fortyGigE1/1/6      up       up  0x8100
        Ethernet6   fortyGigE1/1/7      up       up  0x9200
        Ethernet7   fortyGigE1/1/8      up       up  0x88A8
        Ethernet8   fortyGigE1/1/9      up       up  0x8100
        ...
       Ethernet63  fortyGigE1/4/16    down     down  0x8100
  PortChannel0001              N/A      up       up  0x8100
  PortChannel0002              N/A      up       up  0x8100
  PortChannel0003              N/A      up       up  0x8100
  PortChannel0004              N/A      up       up  0x8100
  admin@sonic:~$
  ```

- Example (to only display the TPID for interface Ethernet6):

  ```
  admin@sonic:~$ show interfaces tpid Ethernet6
    Interface           Alias    Oper    Admin    TPID
  -----------  --------------  ------  -------  ------
    Ethernet6  fortyGigE1/1/7      up       up  0x9200
  admin@sonic:~$
  ```

**show interfaces naming_mode**

Refer sub-section [Interface-Naming-Mode](#Interface-Naming-Mode)


**show interfaces neighbor**

This command is used to display the list of expected neighbors for all interfaces (or for a particular interface) that is configured.

- Usage:
  ```
  show interfaces neighbor expected [<interface_name>] -n [<namespace>]
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces neighbor expected
  LocalPort    Neighbor    NeighborPort    NeighborLoopback    NeighborMgmt    NeighborType
  -----------  ----------  --------------  ------------------  --------------  --------------
  Ethernet112  ARISTA01T1  Ethernet1       None                10.16.205.100   ToRRouter
  Ethernet116  ARISTA02T1  Ethernet1       None                10.16.205.101   SpineRouter
  Ethernet120  ARISTA03T1  Ethernet1       None                10.16.205.102   LeafRouter
  Ethernet124  ARISTA04T1  Ethernet1       None                10.16.205.103   LeafRouter
  ```

**show interfaces portchannel**

This command displays information regarding port-channel interfaces

- Usage:
  ```
  show interfaces portchannel
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces portchannel
  Flags: A - active, I - inactive, Up - up, Dw - Down, N/A - not available, S - selected, D - deselected
    No.  Team Dev       Protocol     Ports
  -----  -------------  -----------  ---------------------------
     24  PortChannel24  LACP(A)(Up)  Ethernet28(S) Ethernet24(S)
     48  PortChannel48  LACP(A)(Up)  Ethernet52(S) Ethernet48(S)
     40  PortChannel40  LACP(A)(Up)  Ethernet44(S) Ethernet40(S)
      0  PortChannel0   LACP(A)(Up)  Ethernet0(S) Ethernet4(S)
      8  PortChannel8   LACP(A)(Up)  Ethernet8(S) Ethernet12(S)
  ```

**show interface status**

This command displays some more fields such as Lanes, Speed, MTU, Type, Asymmetric PFC status and also the operational and administrative status of the interfaces

- Usage:
  ```
  show interfaces status [<interface_name>] [-l <location>]
  ```

On a chassis-packet supervisor, the default frontend view displays line-card
interfaces using the normal display filtering. Use `-d all` to include the
supervisor's internal interfaces. Use `-l SUPERVISOR` or the matching
`-l SUPERVISOR<n>` name to select the local supervisor, `-l LINE-CARD<n>` for
one line card, or `-l all` for all chassis locations. A numbered supervisor
location that does not match the local supervisor is rejected.
Aggregate output labels each section with its chassis location. When internal
interfaces are filtered from a supervisor view, the command prints a reminder
to use `-d all`. Other supervisor and non-supervisor platforms retain their
existing behavior.

- Example (show interface status of all interfaces):
  ```
  admin@sonic:~$ show interfaces status
  Interface            Lanes    Speed    MTU            Alias    Oper    Admin    Type    Asym PFC
  -----------  ---------------  -------  -----  ---------------  ------  -------  ------  ----------
  Ethernet0      49,50,51,52     100G   9100   hundredGigE1/1    down       up     N/A         off
  Ethernet4      53,54,55,56     100G   9100   hundredGigE1/2    down       up     N/A         off
  Ethernet8      57,58,59,60     100G   9100   hundredGigE1/3    down     down     N/A         off
  <contiues to display all the interfaces>
  ```

- Example (to only display the status for interface Ethernet0):
  ```
  admin@sonic:~$ show interface status Ethernet0
  Interface     Lanes    Speed    MTU            Alias    Oper    Admin
  -----------  --------  -------  -----   --------------  ------  -------
  Ethernet0   101,102      40G   9100   fortyGigE1/1/1      up       up
  ```

- Example (to only display the status for range of interfaces):
  ```
  admin@sonic:~$ show interfaces status Ethernet8,Ethernet168-180
  Interface              Lanes    Speed    MTU            Alias     Oper    Admin    Type   Asym PFC
  -----------  -----------------  -------  -----  ---------------  ------  -------  ------  ----------
    Ethernet8      49,50,51,52     100G    9100    hundredGigE3     down     down     N/A         N/A
  Ethernet168       9,10,11,12     100G    9100    hundredGigE43    down     down     N/A         N/A
  Ethernet172      13,14,15,16     100G    9100    hundredGigE44    down     down     N/A         N/A
  Ethernet176  109,110,111,112     100G    9100    hundredGigE45    down     down     N/A         N/A
  Ethernet180  105,106,107,108     100G    9100    hundredGigE46    down     down     N/A         N/A
  ```


**show interface switchport status**

This command displays switchport modes status of the interfaces

- Usage:
  ```
  show interfaces switchport status
  ```

- Example (show interface switchport status of all interfaces):
  ```
  admin@sonic:~$ show interfaces switchport status
  Interface     Mode                   
  -----------  --------          
  Ethernet0     access                  
  Ethernet4     trunk                 
  Ethernet8     routed          
  <contiues to display all the interfaces>
  ```

**show interface switchport config**

This command displays switchport modes configuration of the interfaces

- Usage:
  ```
  show interfaces switchport config
  ```

- Example (show interface switchport config of all interfaces):
  ```
  admin@sonic:~$ show interfaces switchport config
  Interface     Mode        Untagged   Tagged              
  -----------  --------     --------   -------     
  Ethernet0     access      2             
  Ethernet4     trunk       3          4,5,6      
  Ethernet8     routed          
  <contiues to display all the interfaces>
  ```


For details please refer [Switchport Mode HLD](https://github.com/sonic-net/SONiC/pull/912/files#diff-03597c34684d527192f76a6e975792fcfc83f54e20dde63f159399232d148397) to know more about th
is command.



**show interfaces transceiver**

This command is already explained [here](#Transceivers)

**show interfaces label-port status**

This command displays a standardized mapping of front-panel label ports to SONiC interface names, their lanes, and operational status under the current breakout configuration. Each table cell shows the mapped interface name and status for the corresponding lane (for example, `Ethernet0(UP)`). On multi-ASIC systems, the interface name also includes the ASIC namespace (for example, `Ethernet0|asic0(UP)`).

The purpose of this command is to correlate the fibers of a passive connector (such as MPO or MMC) with the SONiC ports wired through that connector, and to report the status of each one. In this context a label port identifies the panel position where such a connector is plugged in, and its lanes are the fibers inside it. Each lane column corresponds to a fiber of the connector, so the table tells which interface a given fiber carries, and the operational status of the port.

- Usage:
  ```
  show interfaces label-port status
  ```

- Example (single-ASIC, 2 x 4x breakout):
  ```
  admin@sonic:~$ show interfaces label-port status
  +--------------+-----------------+-----------------+-----------------+-----------------+
  |   Label Port | Lane 1          | Lane 2          | Lane 3          | Lane 4          |
  +==============+=================+=================+=================+=================+
  |            1 | Ethernet0(UP)   | Ethernet0(UP)   | Ethernet0(UP)   | Ethernet0(UP)   |
  |            2 | Ethernet4(UP)   | Ethernet4(UP)   | Ethernet4(UP)   | Ethernet4(UP)   |
  |            3 | Ethernet8(UP)   | Ethernet8(UP)   | Ethernet8(UP)   | Ethernet8(UP)   |
  |          ... | ...             | ...             | ...             | ...             |
  |          128 | Ethernet508(UP) | Ethernet508(UP) | Ethernet508(DOWN) | Ethernet508(UP) |
  +--------------+-----------------+-----------------+-----------------+-----------------+
  ```

- Example (single-ASIC, 4 x 2x breakout):
  ```
  admin@sonic:~$ show interfaces label-port status
  +--------------+-----------------+-----------------+------------------+------------------+
  |   Label Port | Lane 1          | Lane 2          | Lane 3           | Lane 4           |
  +==============+=================+=================+==================+==================+
  |            1 | Ethernet0(UP)   | Ethernet0(UP)   | Ethernet2(UP)    | Ethernet2(UP)    |
  |            2 | Ethernet4(UP)   | Ethernet4(UP)   | Ethernet6(UP)    | Ethernet6(UP)    |
  |            3 | Ethernet8(UP)   | Ethernet8(UP)   | Ethernet10(UP)   | Ethernet10(UP)   |
  |          ... | ...             | ...             | ...              | ...              |
  |          128 | Ethernet508(UP) | Ethernet508(UP) | Ethernet510(DOWN) | Ethernet510(UP)   |
  +--------------+-----------------+-----------------+------------------+------------------+
  ```

- Example (multi-ASIC):
  ```
  admin@sonic:~$ show interfaces label-port status
  +--------------+---------------------+-----------------------+------------------------+------------------------+
  |   Label Port | Lane 1              | Lane 2                | Lane 3                 | Lane 4                 |
  +==============+=====================+=======================+========================+========================+
  |            1 | Ethernet0|asic0(UP) | Ethernet512|asic1(UP) | Ethernet1024|asic2(UP) | Ethernet1536|asic3(UP) |
  |            2 | Ethernet1|asic0(UP) | Ethernet513|asic1(UP) | Ethernet1025|asic2(UP) | Ethernet1537|asic3(UP) |
  |            3 | Ethernet2|asic0(UP) | Ethernet514|asic1(UP) | Ethernet1026|asic2(UP) | Ethernet1538|asic3(UP) |
  |          ... | ...                 | ...                   | ...                    | ...                    |
  |          512 | Ethernet511|asic0(UP) | Ethernet1023|asic1(UP) | Ethernet1535|asic2(DOWN) | Ethernet2047|asic3(UP) |
  +--------------+---------------------+-----------------------+------------------------+------------------------+
  ```

- Platform requirements (`platform.json`):

  All supported platforms must define `label_port_lanes_mapping`:

  - **Key**: label-port identifier (string), for example `"1"`, `"2"`.
  - **Value**: list of global lane numbers (strings), for example `["0", "1", "2", "3"]`.

  Multi-ASIC platforms must also define `number_of_lanes_per_asic`. This value is used to compute global lane offsets:

  `global_lane = local_lane + (asic_index x number_of_lanes_per_asic)`

  Single-ASIC example:
  ```json
  "label_port_lanes_mapping": {
     "1": ["0", "1", "2", "3"],
     "2": ["4", "5", "6", "7"],
     ...
     "127": ["504", "505", "506", "507"],
     "128": ["508", "509", "510", "511"]
  }
  ```

  Multi-ASIC example:
  ```json
  "number_of_lanes_per_asic": "512",
  "label_port_lanes_mapping": {
     "1": ["0", "512", "1024", "1536"],
     "2": ["1", "513", "1025", "1537"],
     ...
     "511": ["510", "1022", "1534", "2046"],
     "512": ["511", "1023", "1535", "2047"]
  }
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#interfaces)

### Interface Config Commands
This sub-section explains the following list of configuration on the interfaces.
1) ip - To add or remove IP address for the interface
2) pfc - to set the PFC configuration for the interface
3) shutdown - to administratively shut down the interface
4) speed - to set the interface speed
5) startup - to bring up the administratively shutdown interface
6) breakout - to set interface breakout mode
7) autoneg - to set interface auto negotiation mode
8) advertised-speeds - to set interface advertised speeds
9) advertised-types - to set interface advertised types
10) type - to set interface type
11) mpls - To add or remove MPLS operation for the interface
12) loopback-action - to set action for packet that ingress and gets routed on the same IP interface
13) link-training - to set interface link-training mode
14) ipv6 nd - to configure IPv6 Neighbor Discovery / Router Advertisement options on routed Ethernet, PortChannel, and VLAN interfaces

From 201904 release onwards, the “config interface” command syntax is changed and the format is as follows:

- config interface interface_subcommand <interface_name>
i.e Interface name comes after the subcommand
- Ex: config interface startup Ethernet63

The syntax for all such interface_subcommands are given below under each command

NOTE: In older versions of SONiC until 201811 release, the command syntax was `config interface <interface_name> interface_subcommand`


**config interface ip add <interface_name> <ip_addr> [default_gw] (Versions >= 201904)**

**config interface <interface_name> ip add <ip_addr> (Versions <= 201811)**

This command is used for adding the IP address for an interface.
IP address for either physical interface or for portchannel or for VLAN interface or for Loopback interface can be configured using this command.
While configuring the IP address for the management interface "eth0", users can provide the default gateway IP address as an optional parameter from release 201911.


- Usage:

  *Versions >= 201904*
  ```
  config interface ip add <interface_name> <ip_addr>
  ```
  *Versions <= 201811*
  ```
  config interface <interface_name> ip add <ip_addr>
  ```

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface ip add Ethernet63 10.11.12.13/24
  admin@sonic:~$ sudo config interface ip add eth0 20.11.12.13/24 20.11.12.254
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface Ethernet63 ip add 10.11.12.13/24
  ```

VLAN interface names take the form of `vlan<vlan_id>`. E.g., VLAN 100 will be named `vlan100`

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface ip add Vlan100 10.11.12.13/24
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface vlan100 ip add 10.11.12.13/24
  ```


**config interface ip remove <interface_name> <ip_addr> (Versions >= 201904)**

**config interface <interface_name> ip remove <ip_addr> (Versions <= 201811)**

- Usage:

  *Versions >= 201904*
  ```
  config interface ip remove <interface_name> <ip_addr>
  ```
  *Versions <= 201811*
  ```
  config interface ip remove <interface_name> <ip_addr>
  ```

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface ip remove Ethernet63 10.11.12.13/24
  admin@sonic:~$ sudo config interface ip remove eth0 20.11.12.13/24
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface Ethernet63 ip remove 10.11.12.13/24
  ```

VLAN interface names take the form of `vlan<vlan_id>`. E.g., VLAN 100 will be named `vlan100`

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface ip remove vlan100 10.11.12.13/24
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface vlan100 ip remove 10.11.12.13/24
  ```

A VLAN cannot be left without an IPv4 address while it has legacy DHCPv4 servers (`VLAN` `dhcp_servers`), or without an IPv6 address while it has legacy DHCPv6 servers (`VLAN` `dhcpv6_servers`). Remove them first with `config vlan dhcp_relay del <vlan_id> <servers> --relay-type legacy`. The same check applies to `config interface vrf bind/unbind`, `config vrf del` and `config vnet del`, which remove all IP addresses of the affected VLANs. Servers in `DHCPV4_RELAY` and `DHCP_RELAY` do not block the removal. Removing the last IP address of a loopback interface that is not bound to a VRF also deletes the loopback interface, so it fails while a `DHCPV4_RELAY` entry uses it as `source_interface`.

**config interface pfc priority <interface_name> <priority> (on | off)**

This command is used to set PFC on a given priority of a given interface to either "on" or "off". Once it is successfully configured, it will show current losses priorities on the given interface. Otherwise, it will show error information

- Example:
  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface pfc priority Ethernet0 3 off

  Interface      Lossless priorities
  -----------  ---------------------
  Ethernet0                        4

  admin@sonic:~$ sudo config interface pfc priority Ethernet0 8 off
  Usage: pfc config priority [OPTIONS] STATUS INTERFACE PRIORITY

  Error: Invalid value for "priority": invalid choice: 8. (choose from 0, 1, 2, 3, 4, 5, 6, 7)

  admin@sonic:~$ sudo config interface pfc priority Ethernet101 3 off
  Cannot find interface Ethernet101

  admin@sonic:~$ sudo config interface pfc priority Ethernet0 3 on

  Interface    Lossless priorities
  -----------  ---------------------
  Ethernet0    3,4
  ```

**config interface pfc asymmetric <interface_name> (Versions >= 201904)**

**config interface <interface_name> pfc asymmetric (Versions <= 201811)**

This command is used for setting the asymmetric PFC for an interface to either "on" or "off". Once if it is configured, use "show interfaces status" to check the same.

- Usage:

  *Versions >= 201904*
  ```
  config interface pfc asymmetric <interface_name> on/off (for 201904+ version)
  ```
  *Versions <= 201811*
  ```
  config interface <interface_name> pfc asymmetric on/off (for 201811- version)
  ```

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface pfc asymmetric Ethernet60 on
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface Ethernet60 pfc asymmetric on
  ```

**config interface shutdown <interface_name> (Versions >= 201904)**

**config interface <interface_name> shutdown (Versions <= 201811)**

This command is used to administratively shut down either the Physical interface or port channel interface. Once if it is configured, use "show interfaces status" to check the same.

- Usage:

  *Versions >= 201904*
  ```
  config interface shutdown <interface_name> (for 201904+ version)
  ```
  *Versions <= 201811*
  ```
  config interface <interface_name> shutdown (for 201811- version)
  ```

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface shutdown Ethernet63
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface Ethernet63 shutdown
  ```

  shutdown multiple interfaces
  ```
  admin@sonic:~$ sudo config interface shutdown Ethernet8,Ethernet16-20,Ethernet32
  ```

**config interface startup <interface_name> (Versions >= 201904)**

**config interface <interface_name> startup (Versions <= 201811)**

This command is used for administratively bringing up the Physical interface or port channel interface.Once if it is configured, use "show interfaces status" to check the same.

- Usage:

  *Versions >= 201904*
  ```
  config interface startup <interface_name> (for 201904+ version)
  ```
  *Versions <= 201811*
  ```
  config interface <interface_name> startup (for 201811- version)
  ```

- Example:

  *Versions >= 201904*
  ```
  admin@sonic:~$ sudo config interface startup Ethernet63
  ```
  *Versions <= 201811*
  ```
  admin@sonic:~$ sudo config interface Ethernet63 startup
  ```

  startup multiple interfaces
  ```
  admin@sonic:~$ sudo config interface startup Ethernet8,Ethernet16-20,Ethernet32
  ```

**config interface <interface_name> speed (Versions >= 202006)**

Dynamic breakout feature is supported in SONiC from 202006 version.
User can configure any speed specified under "breakout_modes" keys for the parent interface in the platform-specific port configuration file (i.e. platform.json).

For example for a breakout mode of 2x50G[25G,10G] the default speed is 50G but the interface also supports 25G and 10G.

Refer [DPB HLD DOC](https://github.com/sonic-net/SONiC/blob/master/doc/dynamic-port-breakout/sonic-dynamic-port-breakout-HLD.md#cli-design) to know more about this command.

**config interface speed <interface_name> (Versions >= 201904)**

**config interface <interface_name> speed (Versions <= 201811)**

This command is used to configure the speed for the Physical interface. Use the value 40000 for setting it to 40G and 100000 for 100G. Users need to know the device to configure it properly.

- Usage:

  *Versions >= 201904*
  ```
  config interface speed <interface_name> <speed_value>
  ```
  *Versions <= 201811*
  ```
  config interface <interface_name> speed <speed_value>
  ```

- Example (Versions >= 201904):
  ```
  admin@sonic:~$ sudo config interface speed Ethernet63 40000
  ```

- Example (Versions <= 201811):
  ```
  admin@sonic:~$ sudo config interface Ethernet63 speed 40000

  ```

**config interface transceiver lpmode**

This command is used to enable or disable low-power mode for an SFP transceiver

- Usage:

  ```
  config interface transceiver lpmode <interface_name> (enable | disable)
  ```

- Examples:

  ```
  user@sonic~$ sudo config interface transceiver lpmode Ethernet0 enable
  Enabling low-power mode for port Ethernet0...  OK

  user@sonic~$ sudo config interface transceiver lpmode Ethernet0 disable
  Disabling low-power mode for port Ethernet0...  OK
  ```

**config interface transceiver frequency**

This command is used to set the coherent module laser frequency

- Usage:
  ```
  config interface transceiver frequency <interface_name> <frequency_value>
  ```

- Examples:
  ```
  user@sonic:~# config interface transceiver frequency Ethernet0 196100
  Setting laser frequency to 196100 GHz on port Ethernet0
  ```

**config interface transceiver tx_power**

This command is used to set the coherent module tx power

- Usage:
  ```
  config interface transceiver tx_power <interface_name> <tx_power_value>
  ```

- Examples:
  ```
  user@sonic:~# config interface transceiver tx_power Ethernet0 -- -10.0
  Setting target Tx output power to -10.0 dBm on port Ethernet0
  ```

**config interface transceiver reset**

This command is used to reset an SFP transceiver

- Usage:

  ```
  config interface transceiver reset <interface_name>
  ```

- Examples:

  ```
  user@sonic~$ sudo config interface transceiver reset Ethernet0
  Resetting port Ethernet0...  OK
  ```

**config interface transceiver dom**

This command is used to configure the Digital Optical Monitoring (DOM) for an interface.

- Usage:
  ```
  config interface transceiver dom <interface_name> (enable | disable)
  ```

- Examples:
  ```
  user@sonic~$ sudo config interface transceiver dom Ethernet0 enable

  user@sonic~$ sudo config interface transceiver dom Ethernet0 disable
  ```

**config interface mtu <interface_name> (Versions >= 201904)**

This command is used to configure the mtu for the Physical interface. Use the value 1500 for setting max transfer unit size to 1500 bytes.

- Usage:

  *Versions >= 201904*
  ```
  config interface mtu <interface_name> <mtu_value>
  ```

- Example (Versions >= 201904):
  ```
  admin@sonic:~$ sudo config interface mtu Ethernet64 1500
  ```

**config interface tpid <interface_name> (Versions >= 202106)**

This command is used to configure the TPID for the Physical/PortChannel interface. default is 0x8100. Other allowed values if supported by HW SKU (0x9100, 0x9200, 0x88A8).

- Usage:

  *Versions >= 202106*
  ```
  config interface tpid <interface_name> <tpid_value>
  ```

- Example (Versions >= 202106):
  ```
  admin@sonic:~$ sudo config interface tpid Ethernet64 0x9200
  ```

**config interface breakout (Versions >= 202006)**

This command is used to set active breakout mode available for user-specified interface based on the platform-specific port configuration file(i.e. platform.json)
and the current mode set for the interface.

Based on the platform.json and the current mode set in interface, this command acts on setting breakout mode for the interface.

Double tab i.e. <tab><tab> to see the available breakout option customized for each interface provided by the user.

- Usage:
  ```
  sudo config interface breakout  --help
  Usage: config interface breakout [OPTIONS] <interface_name> MODE

    Set interface breakout mode

    Options:
      -f, --force-remove-dependencies
                                      Clear all depenedecies internally first.
      -l, --load-predefined-config    load predefied user configuration (alias,
                                      lanes, speed etc) first.
      -y, --yes
      -v, --verbose                   Enable verbose output
      -?, -h, --help                  Show this message and exit.
  ```
- Example :
  ```
  admin@sonic:~$ sudo config interface breakout  Ethernet0 <tab><tab>
  <tab provides option for breakout mode>
  1x100G[40G]  2x50G        4x25G[10G]
  ```

  This command also provides  "--force-remove-dependencies/-f" option to CLI, which will automatically determine and remove the configuration dependencies using Yang models.

  ```
  admin@sonic:~$ sudo config interface breakout  Ethernet0 4x25G[10G] -f -l -v -y
  ```

For details please refer [DPB HLD DOC](https://github.com/sonic-net/SONiC/blob/master/doc/dynamic-port-breakout/sonic-dynamic-port-breakout-HLD.md#cli-design) to know more about this command.

**config interface autoneg <interface_name> (Versions >= 202106)**

This command is used to set port auto negotiation mode.

- Usage:
  ```
  sudo config interface autoneg --help
  Usage: config interface autoneg [OPTIONS] <interface_name> <mode>

    Set interface auto negotiation mode

  Options:
    -v, --verbose   Enable verbose output
    -h, -?, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface autoneg Ethernet0 enabled

  admin@sonic:~$ sudo config interface autoneg Ethernet0 disabled
  ```

**config interface advertised-speeds <interface_name> (Versions >= 202106)**

This command is used to set port advertised speed.

- Usage:
  ```
  sudo config interface advertised-speeds --help
  Usage: config interface advertised-speeds [OPTIONS] <interface_name> <speed_list>

    Set interface advertised speeds

  Options:
    -v, --verbose   Enable verbose output
    -h, -?, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface advertised-speeds Ethernet0 all

  admin@sonic:~$ sudo config interface advertised-speeds Ethernet0 50000,100000
  ```

**config interface advertised-types <interface_name> (Versions >= 202106)**

This command is used to set port advertised interface types.

- Usage:
  ```
  sudo config interface advertised-types --help
  Usage: config interface advertised-types [OPTIONS] <interface_name> <interface_type_list>

    Set interface advertised types

  Options:
    -v, --verbose   Enable verbose output
    -h, -?, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface advertised-types Ethernet0 all

  admin@sonic:~$ sudo config interface advertised-types Ethernet0 CR,CR4
  ```

**config interface type <interface_name> (Versions >= 202106)**

This command is used to set port interface type.

- Usage:
  ```
  sudo config interface type --help
  Usage: config interface type [OPTIONS] <interface_name> <interface_type_value>

    Set interface type

  Options:
    -v, --verbose   Enable verbose output
    -h, -?, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface type Ethernet0 CR4
  ```

**config interface cable_length (Versions >= 202006)**

This command is used to configure the length of the cable connected to a port. The cable_length is in unit of meters and must be suffixed with "m".

For details please refer [dynamic buffer management](#dynamic-buffer-management)

**config interface lossless_pg (Versions >= 202006)**

This command is used to configure the priority groups on which lossless traffic runs.

For details please refer [dynamic buffer management](#dynamic-buffer-management)

**config interface headroom_override (Versions >= 202006)**

This command is used to configure a static buffer profile on a port's lossless priorities. There shouldn't be any `lossless_pg` configured on the port when configuring `headroom_override`. The port's headroom won't be updated after `headroom_override` has been configured on the port.

For details please refer [dynamic buffer management](#dynamic-buffer-management)

**config interface mpls add <interface_name> (Versions >= 202106)**

This command is used for adding MPLS operation on the interface.
MPLS operation for either physical, portchannel, or VLAN interface can be configured using this command.


- Usage:
  ```
  sudo config interface mpls add --help
  Usage: config interface mpls add [OPTIONS] <interface_name>

    Add MPLS operation on the interface

  Options:
    -?, -h, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface mpls add Ethernet4
  ```

**config interface mpls remove <interface_name> (Versions >= 202106)**

This command is used for removing MPLS operation on the interface.
MPLS operation for either physical, portchannel, or VLAN interface can be configured using this command.

- Usage:
  ```
  sudo config interface mpls remove --help
  Usage: config interface mpls remove [OPTIONS] <interface_name>

    Remove MPLS operation from the interface

  Options:
    -?, -h, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface mpls remove Ethernet4
  ```

**config interface ip loopback-action <interface_name> <action> (Versions >= 202205)**

This command is used for setting the action being taken on packets that ingress and get routed on the same IP interface.
Loopback action can be set on IP interface from type physical, portchannel, VLAN interface and VLAN subinterface.
Loopback action can be drop or forward.

- Usage:
  ```
  config interface ip loopback-action --help
  Usage: config interface ip loopback-action [OPTIONS] <interface_name> <action>

    Set IP interface loopback action

  Options:
    -?, -h, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ config interface ip loopback-action Ethernet0 drop
  admin@sonic:~$ config interface ip loopback-action Ethernet0 forward

  ```

**config interface link-training <interface_name> (Versions >= 202211)**

This command is used for setting link-training mode of a interface.

- Usage:
  ```
  sudo config interface link-training --help
  Usage: config interface link-training [OPTIONS] <interface_name> <mode>

    Set interface link-training mode

  Options:
    -v, --verbose   Enable verbose output
    -h, -?, --help  Show this message and exit.
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface link-training Ethernet0 on
  admin@sonic:~$ sudo config interface link-training Ethernet0 off
  ```

#### IPv6 ND config commands

These commands configure IPv6 Neighbor Discovery Router Advertisement (RA) options on a routed L3 interface (Ethernet, PortChannel, VLAN, or VLAN subinterface). ND is not allowed on VLAN members, PortChannel members, or ports/portchannels in access or trunk mode. These restrictions apply to the parent port or PortChannel only; a VLAN subinterface (for example `Ethernet0.10` or `Po0001.10`) is already an L3 interface and can be configured as long as it exists in `VLAN_SUB_INTERFACE`.

Scalar options are stored on the parent `INTERFACE`, `PORTCHANNEL_INTERFACE`, `VLAN_INTERFACE`, or `VLAN_SUB_INTERFACE` row. Advertised prefixes are stored in `INTERFACE_ND_PREFIX`, `PORTCHANNEL_INTERFACE_ND_PREFIX`, `VLAN_INTERFACE_ND_PREFIX`, or `VLAN_SUB_INTERFACE_ND_PREFIX` and do not require the prefix to be an assigned interface address.

For optional numeric, preference, and boolean arguments, omit the value to clear the setting and restore the default. Boolean flag commands take `enable` or `disable`.

`config vlan del` and `config portchannel del` remove any IPv6 ND prefixes and scalar ND RA settings on that VLAN or PortChannel, even if the delete then fails for another reason (members, IP addresses, or other L3 fields). `config subinterface del` also removes ND prefixes and scalar ND RA settings on that VLAN subinterface. VRF bind, unbind, and VRF/VNET delete also clear ND on the affected interface, including VLAN subinterfaces. Removing the last IP address fails if ND prefixes are still configured; clear those prefixes first (`config interface ipv6 nd prefix del`). Removing the last IP keeps the L3 parent row when scalar ND RA fields remain. Disabling `use-link-local-only` leaves ND prefixes and scalar ND RA settings in place. Clearing ND on a VLAN subinterface does not delete the subinterface row.

**config interface ipv6 nd reachable-time <interface_name> [<reachable_time>]**

Configure the IPv6 ND reachable time advertised in RAs, in milliseconds (1-3600000). Omit `<reachable_time>` to clear.

- Usage:
  ```
  config interface ipv6 nd reachable-time <interface_name> [<reachable_time>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd reachable-time Ethernet0 5000
  admin@sonic:~$ sudo config interface ipv6 nd reachable-time Ethernet0
  ```

**config interface ipv6 nd managed-config-flag <interface_name> [<enable|disable>]**

Set the RA managed address configuration (M) flag. Omit `<enable|disable>` to clear.

- Usage:
  ```
  config interface ipv6 nd managed-config-flag <interface_name> [<enable|disable>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd managed-config-flag Ethernet0 enable
  admin@sonic:~$ sudo config interface ipv6 nd managed-config-flag Ethernet0
  ```

**config interface ipv6 nd other-config-flag <interface_name> [<enable|disable>]**

Set the RA other configuration (O) flag. Omit `<enable|disable>` to clear.

- Usage:
  ```
  config interface ipv6 nd other-config-flag <interface_name> [<enable|disable>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd other-config-flag Vlan1000 enable
  admin@sonic:~$ sudo config interface ipv6 nd other-config-flag Vlan1000
  ```

**config interface ipv6 nd ra-interval <interface_name> [<interval>]**

Configure the RA interval in seconds (1-1800). This is mutually exclusive with `ra-interval-msec`; configuring one form clears the other. RFC 4861 requires RA lifetime to be 0 or at least this interval. Omit `<interval>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-interval <interface_name> [<interval>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-interval Ethernet0 600
  ```

**config interface ipv6 nd ra-interval-msec <interface_name> [<interval_msec>]**

Configure the RA interval in milliseconds (70-1800000). Mutually exclusive with `ra-interval`. Omit `<interval_msec>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-interval-msec <interface_name> [<interval_msec>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-interval-msec Ethernet0 1500
  ```

**config interface ipv6 nd ra-lifetime <interface_name> [<lifetime>]**

Configure the RA router lifetime in seconds (0-9000). `0` means the router is not a default gateway. The value must be 0 or greater than or equal to the configured RA interval. Omit `<lifetime>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-lifetime <interface_name> [<lifetime>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-lifetime Ethernet0 1800
  ```

**config interface ipv6 nd ra-hop-limit <interface_name> [<hop_limit>]**

Configure the RA current hop limit (0-255). Omit `<hop_limit>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-hop-limit <interface_name> [<hop_limit>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-hop-limit Ethernet0 64
  ```

**config interface ipv6 nd ra-retrans-interval <interface_name> [<retrans_interval>]**

Configure the Neighbor Solicitation retransmit interval advertised in RAs, in milliseconds (0-4294967295). Omit `<retrans_interval>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-retrans-interval <interface_name> [<retrans_interval>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-retrans-interval Ethernet0 1000
  ```

**config interface ipv6 nd ra-router-preference <interface_name> [<high|medium|low>]**

Configure the RA default router preference. Omit the preference to clear.

- Usage:
  ```
  config interface ipv6 nd ra-router-preference <interface_name> [<high|medium|low>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-router-preference Ethernet0 high
  admin@sonic:~$ sudo config interface ipv6 nd ra-router-preference Ethernet0
  ```

**config interface ipv6 nd ra-mtu <interface_name> [<mtu>]**

Configure the RA MTU option (1-65535). Omit `<mtu>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-mtu <interface_name> [<mtu>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-mtu Ethernet0 9100
  ```

**config interface ipv6 nd ra-adv-interval-option <interface_name> [<enable|disable>]**

Include the Advertisement Interval option in Router Advertisements. Omit `<enable|disable>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-adv-interval-option <interface_name> [<enable|disable>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-adv-interval-option Ethernet0 enable
  admin@sonic:~$ sudo config interface ipv6 nd ra-adv-interval-option Ethernet0
  ```

**config interface ipv6 nd ra-fast-retrans <interface_name> [<enable|disable>]**

Enable or disable fast retransmit of Router Advertisements. Omit `<enable|disable>` to clear.

- Usage:
  ```
  config interface ipv6 nd ra-fast-retrans <interface_name> [<enable|disable>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd ra-fast-retrans Ethernet0 disable
  admin@sonic:~$ sudo config interface ipv6 nd ra-fast-retrans Ethernet0
  ```

**config interface ipv6 nd suppress-ra <interface_name> [<enable|disable>]**

Enable or disable suppression of IPv6 Router Advertisements. Omit `<enable|disable>` to clear.

- Usage:
  ```
  config interface ipv6 nd suppress-ra <interface_name> [<enable|disable>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd suppress-ra Ethernet0 enable
  admin@sonic:~$ sudo config interface ipv6 nd suppress-ra Ethernet0 disable
  admin@sonic:~$ sudo config interface ipv6 nd suppress-ra Ethernet0
  ```

**config interface ipv6 nd prefix add <interface_name> <ipv6_prefix> [options]**

Add or modify an IPv6 prefix advertised in Router Advertisements. A prefix-only add (no options) is valid and advertises with FRR defaults. Valid and preferred lifetimes must be configured together (on this command or already present on the prefix), and preferred lifetime cannot exceed valid lifetime. `--no-advertise` cannot be combined with the other prefix options.

- Usage:
  ```
  config interface ipv6 nd prefix add <interface_name> <ipv6_prefix>
      [--no-advertise]
      [--valid-lifetime <seconds>]
      [--preferred-lifetime <seconds>]
      [--router-address | --no-router-address]
      [--off-link | --on-link]
      [--no-autoconfig | --autoconfig]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd prefix add Ethernet0 2001:db8::/64
  admin@sonic:~$ sudo config interface ipv6 nd prefix add Ethernet0 2001:db8::/64 --valid-lifetime 3600 --preferred-lifetime 1800 --off-link --no-autoconfig
  admin@sonic:~$ sudo config interface ipv6 nd prefix add Vlan1000 2001:db8:1::/64 --no-advertise
  ```

**config interface ipv6 nd prefix del <interface_name> <ipv6_prefix>**

Remove an IPv6 prefix from Router Advertisements. Fails if the prefix is not configured on the interface.

- Usage:
  ```
  config interface ipv6 nd prefix del <interface_name> <ipv6_prefix>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 nd prefix del Ethernet0 2001:db8::/64
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#interfaces)

## Interface Naming Mode

### Interface naming mode show commands
This command displays the current interface naming mode. Interface naming mode originally set to 'default'. Interfaces are referenced by default SONiC interface names.
Users can change the naming_mode using "config interface_naming_mode" command.

**show interfaces naming_mode**

This command displays the current interface naming mode

- Usage:
  ```
  show interfaces naming_mode
  ```

- Examples:
  ```
  admin@sonic:~$ show interfaces naming_mode
  default
  ```

  - "default" naming mode will display all SONiC interface names in 'show' commands and accept SONiC interface names as parameters in 'config commands

  ```
  admin@sonic:~$ show interfaces naming_mode
  alias
  ```

  - "alias" naming mode will display all hardware vendor interface aliases in 'show' commands and accept hardware vendor interface aliases as parameters in 'config commands


### Interface naming mode config commands

**config interface_naming_ mode**

This command is used to change the interface naming mode.
Users can select between default mode (SONiC interface names) or alias mode (Hardware vendor names).
The user must log out and log back in for changes to take effect. Note that the newly-applied interface mode will affect all interface-related show/config commands.


*NOTE: Some platforms do not support alias mapping. In such cases, this command is not applicable. Such platforms always use the same SONiC interface names.*

- Usage:
  ```
  config interface_naming_mode (default | alias)
  ```

  - Interface naming mode is originally set to 'default'. Interfaces are referenced by default SONiC interface names:

- Example:
  ```
  admin@sonic:~$ show interfaces naming_mode
  default

  admin@sonic:~$ show interface status Ethernet0
    Interface     Lanes    Speed    MTU            Alias    Oper    Admin
  -----------  --------  -------  -----   --------------  ------  -------
    Ethernet0   101,102      40G   9100   fortyGigE1/1/1      up       up

  admin@sonic:~$ sudo config interface_naming_mode alias
  Please logout and log back in for changes take effect.
  ```

  - After user logs out and logs back in again, interfaces will then referenced by hardware vendor aliases:

  ```
  admin@sonic:~$ show interfaces naming_mode
  alias

  admin@sonic:~$ sudo config interface fortyGigE1/1/1 shutdown
  admin@sonic:~$ show interface status fortyGigE1/1/1
    Interface     Lanes    Speed    MTU            Alias    Oper    Admin
  -----------  --------  -------  -----   --------------  ------  -------
    Ethernet0   101,102      40G   9100   fortyGigE1/1/1    down     down
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#interface-naming-mode)

## Interface Vrf binding

### Interface vrf bind & unbind config commands

**config interface vrf bind**

This command is used to bind a interface to a vrf as well as vnet.
By default, all L3 interfaces will be in default vrf. Above vrf bind command will let users bind interface to a vrf/vnet.

- Usage:
  ```
  config interface vrf bind <interface_name> <vrf_name>
  ```

**config interface vrf unbind**

This command is used to ubind a interface from a vrf/vnet.
This will move the interface to default vrf/vnet.

- Usage:
  ```
  config interface vrf unbind <interface_name>
  ```

### Interface vrf binding show commands

To display interface vrf binding information, user can use show vrf command. Please refer sub-section [Vrf-show-command](#vrf-show-commands).

Go Back To [Beginning of the document](#) or [Beginning of this section](#interface-vrf-binding)

## IP / IPv6

### IP show commands

This sub-section explains the various IP protocol specific show commands that are used to display the following.
1) routes
2) bgp details - Explained in the [bgp section](#bgp)
3) IP interfaces
4) prefix-list
5) protocol

#### show ip route

This command displays either all the route entries from the routing table or a specific route.

`show ip route --help` (or `show ip route -?`) lists the available
subcommands sourced live from FRR (e.g. `bgp`, `connected`, `static`,
`summary`, `vrf`, etc.). Shell TAB completion offers the same set as
you type, including for nested subcommands like `show ip route vrf <TAB>`.

- Usage:
  ```
  show ip route [<vrf-name>] [<ip_address>]
  ```

- Example:
  ```
  admin@sonic:~$ show ip route
  Codes: K - kernel route, C - connected, S - static, R - RIP,
         O - OSPF, I - IS-IS, B - BGP, P - PIM, A - Babel,
         > - selected route, * - FIB route
  S>* 0.0.0.0/0 [200/0] via 10.11.162.254, eth0
  C>* 1.1.0.0/16 is directly connected, Vlan100
  C>* 10.1.1.0/31 is directly connected, Ethernet112
  C>* 10.1.1.2/31 is directly connected, Ethernet116
  C>* 10.11.162.0/24 is directly connected, eth0
  C>* 127.0.0.0/8 is directly connected, lo
  C>* 240.127.1.0/24 is directly connected, docker0
  ```

  - Optionally, you can specify an IP address in order to display only routes to that particular IP address

- Example:
  ```
  admin@sonic:~$ show ip route 10.1.1.0
  Routing entry for 10.1.1.0/31
    Known via "connected", distance 0, metric 0, best
    * directly connected, Ethernet112
  ```

  - Vrf-name can also be specified to get IPv4 routes programmed in the vrf.

  - Example:
     ```
     admin@sonic:~$ show ip route vrf Vrf-red
       Codes: K - kernel route, C - connected, S - static, R - RIP,
       O - OSPF, I - IS-IS, B - BGP, E - EIGRP, N - NHRP,
       T - Table, v - VNC, V - VNC-Direct, A - Babel, D - SHARP,
       F - PBR, f - OpenFabric,
       > - selected route, * - FIB route
       VRF Vrf-red:
       C>*  11.1.1.1/32 is directly connected, Loopback11, 21:50:47
       C>*  100.1.1.0/24 is directly connected, Vlan100, 03w1d06h

     admin@sonic:~$ show ip route vrf Vrf-red 11.1.1.1/32
       Routing entry for 11.1.1.1/32
       Known via "connected", distance 0, metric 0, vrf Vrf-red, best
       Last update 21:57:53 ago
       * directly connected, Loopback11
   ```

#### show ip interfaces

This command displays the details about all the Layer3 IP interfaces in the device for which IP address has been assigned.
The type of interfaces include the following.
1) Front panel physical ports.
2) PortChannel.
3) VLAN interface.
4) Loopback interfaces
5) docker interface and
6) management interface

- Usage:
  ```
  show ip interfaces
  ```

- Example:
  ```
  admin@sonic:~$ show ip interfaces
  Interface       Master          IPv4 address/mask     Admin/Oper      BGP Neighbor     Neighbor IP     Flags
  -------------   ------------    ------------------    --------------  -------------    -------------   -------
  Loopback0                       1.0.0.1/32            up/up           N/A              N/A
  Loopback11      Vrf-red         11.1.1.1/32           up/up           N/A              N/A
  Loopback100     Vrf-blue        100.0.0.1/32          up/up           N/A              N/A
  PortChannel01                   10.0.0.56/31          up/down         DEVICE1          10.0.0.57
  PortChannel02                   10.0.0.58/31          up/down         DEVICE2          10.0.0.59
  PortChannel03                   10.0.0.60/31          up/down         DEVICE3          10.0.0.61
  PortChannel04                   10.0.0.62/31          up/down         DEVICE4          10.0.0.63
  Vlan100         Vrf-red         1001.1.1/24           up/up           N/A              N/A
  Vlan1000                        192.168.0.1/27        up/up           N/A              N/A
  docker0                         240.127.1.1/24        up/down         N/A              N/A
  eth0                            10.3.147.252/23       up/up           N/A              N/A
  lo                              127.0.0.1/8           up/up           N/A              N/A
  ```

#### show ip protocol

This command displays the route-map that is configured for the routing protocol.
See the [FRR Command Reference](https://buildmedia.readthedocs.org/media/pdf/frrouting/latest/frrouting.pdf) for more information about this command.

- Usage:
  ```
  show ip protocol
  ```

- Example:
  ```
  admin@sonic:~$ show ip protocol
  Protocol    : route-map
  ------------------------
  system      : none
  kernel      : none
  connected   : none
  static      : none
  rip         : none
  ripng       : none
  ospf        : none
  ospf6       : none
  isis        : none
  bgp         : RM_SET_SRC
  pim         : none
  hsls        : none
  olsr        : none
  babel       : none
  any         : none
  ```

### IPv6 show commands

This sub-section explains the various IPv6 protocol specific show commands that are used to display the following.
1) routes
2) IPv6 bgp details - Explained in the [bgp section](#bgp)
3) IP interfaces
4) protocol
5) IPv6 ND / Router Advertisement configuration

**show ipv6 route**

This command displays either all the IPv6 route entries from the routing table or a specific IPv6 route.

`show ipv6 route --help` (or `show ipv6 route -?`) lists the available
subcommands sourced live from FRR. Shell TAB completion offers the same
set as you type, including for nested subcommands like
`show ipv6 route vrf <TAB>`.

- Usage:
  ```
  show ipv6 route [<vrf-name>] [<ipv6_address>]
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 route
  Codes: K - kernel route, C - connected, S - static, R - RIPng,
         O - OSPFv6, I - IS-IS, B - BGP, A - Babel,
         > - selected route, * - FIB route

  C>* ::1/128 is directly connected, lo
  C>* 2018:2001::/126 is directly connected, Ethernet112
  C>* 2018:2002::/126 is directly connected, Ethernet116
  C>* fc00:1::32/128 is directly connected, lo
  C>* fc00:1::102/128 is directly connected, lo
  C>* fc00:2::102/128 is directly connected, eth0
  C * fe80::/64 is directly connected, Vlan100
  C * fe80::/64 is directly connected, Ethernet112
  C * fe80::/64 is directly connected, Ethernet116
  C * fe80::/64 is directly connected, Bridge
  C * fe80::/64 is directly connected, PortChannel0011
  C>* fe80::/64 is directly connected, eth0
  ```
 - Optionally, you can specify an IPv6 address in order to display only routes to that particular IPv6 address


- Example:
  ```
  admin@sonic:~$ show ipv6 route  fc00:1::32
  Routing entry for fc00:1::32/128
    Known via "connected", distance 0, metric 0, best
    * directly connected, lo
  ```

 Vrf-name can also be specified to get IPv6 routes programmed in the vrf.

  - Example:
     ```
     admin@sonic:~$ show ipv6 route vrf Vrf-red
       Codes: K - kernel route, C - connected, S - static, R - RIP,
       O - OSPF, I - IS-IS, B - BGP, E - EIGRP, N - NHRP,
       T - Table, v - VNC, V - VNC-Direct, A - Babel, D - SHARP,
       F - PBR, f - OpenFabric,
       > - selected route, * - FIB route
       VRF Vrf-red:
            C>*  1100::1/128 is directly connected, Loopback11, 21:50:47
            C>*  100::/112 is directly connected, Vlan100, 03w1d06h
            C>*  fe80::/64 is directly connected, Loopback11, 21:50:47
            C>*  fe80::/64 is directly connected, Vlan100, 03w1d06h

      admin@sonic:~$ show ipv6 route vrf Vrf-red 1100::1/128
        Routing entry for 1100::1/128
        Known via "connected", distance 0, metric 0, vrf Vrf-red, best
        Last update 21:57:53 ago
        * directly connected, Loopback11
     ```

**show ipv6 interfaces**

This command displays the details about all the Layer3 IPv6 interfaces in the device for which IPv6 address has been assigned.
The type of interfaces include the following.
1) Front panel physical ports.
2) PortChannel.
3) VLAN interface.
4) Loopback interfaces
5) management interface

- Usage:
  ```
  show ipv6 interfaces
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 interfaces
  Interface        Master     IPv6 address/mask                          Admin/Oper    BGP Neighbor    Neighbor IP
  -----------      --------   ----------------------------------------   ------------  --------------  -------------
  Bridge                      fe80::7c45:1dff:fe08:cdd%Bridge/64         up/up         N/A             N/A
  Loopback11       Vrf-red    1100::1/128                                up/up
  PortChannel01               fc00::71/126                               up/down       DEVICE1         fc00::72
  PortChannel02               fc00::75/126                               up/down       DEVICE2         fc00::76
  PortChannel03               fc00::79/126                               up/down       DEVICE3         fc00::7a
  PortChannel04               fc00::7d/126                               up/down       DEVICE4         fc00::7e
  Vlan100          Vrf-red    100::1/112                                 up/up         N/A             N/A
                              fe80::eef4:bbff:fefe:880a%Vlan100/64
  eth0                        fe80::eef4:bbff:fefe:880a%eth0/64          up/up         N/A             N/A
  lo                          fc00:1::32/128                             up/up         N/A             N/A
  ```

#### IPv6 ND show commands

**show ipv6 nd interfaces [<interface_name>]**

This command displays IPv6 Neighbor Discovery / Router Advertisement scalar configuration per routed interface (Ethernet, PortChannel, VLAN, or VLAN subinterface). If `<interface_name>` is omitted, all interfaces with ND RA fields configured are shown. Prefix rows are not included; use `show ipv6 nd prefix` for those.

- Usage:
  ```
  show ipv6 nd interfaces [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 nd interfaces
  Interface    Reachable Time (ms)    RA Interval (s)    RA Interval (ms)    RA Lifetime (s)    RA Hop Limit    Retrans Interval (ms)    Router Preference    MTU    Managed Flag    Other Flag    Adv Interval Option    Fast Retrans    Suppress RA
  -----------  ---------------------  -----------------  ------------------  -----------------  --------------  -----------------------  -------------------  -----  --------------  ------------  ---------------------  --------------  -----------
  Ethernet0    5000                   600                                    1800               64                                                               true            false         true                   false           false
  ```

  ```
  admin@sonic:~$ show ipv6 nd interfaces Ethernet0
  Interface    Reachable Time (ms)    RA Interval (s)    RA Interval (ms)    RA Lifetime (s)    RA Hop Limit    Retrans Interval (ms)    Router Preference    MTU    Managed Flag    Other Flag    Adv Interval Option    Fast Retrans    Suppress RA
  -----------  ---------------------  -----------------  ------------------  -----------------  --------------  -----------------------  -------------------  -----  --------------  ------------  ---------------------  --------------  -----------
  Ethernet0    5000                   600                                    1800               64                                                               true            false         true                   false           false
  ```

**show ipv6 nd prefix [<interface_name>]**

This command displays IPv6 prefixes configured for Router Advertisements, including keys-only prefixes that advertise with FRR defaults. If `<interface_name>` is omitted, prefixes on all interfaces are shown.

- Usage:
  ```
  show ipv6 nd prefix [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 nd prefix
  Interface    Prefix           No Advertise    Valid Lifetime (s)    Preferred Lifetime (s)    Router Address    Off-Link    No Autoconfig
  -----------  ---------------  --------------  --------------------  ------------------------  ----------------  ----------  --------------
  Ethernet0    2001:db8::/64                    3600                  1800                                        true        true
  Vlan1000     2001:db8:1::/64  true
  ```

**show ipv6 protocol**

This command displays the route-map that is configured for the IPv6 routing protocol.
See the [FRR Command Reference](https://buildmedia.readthedocs.org/media/pdf/frrouting/latest/frrouting.pdf) for more information about this command.


- Usage:
  ```
  show ipv6 protocol
  ```

- Example:
  ```
  admin@sonic:~$ show ipv6 protocol
  Protocol    : route-map
  ------------------------
  system      : none
  kernel      : none
  connected   : none
  static      : none
  rip         : none
  ripng       : none
  ospf        : none
  ospf6       : none
  isis        : none
  bgp         : RM_SET_SRC6
  pim         : none
  hsls        : none
  olsr        : none
  babel       : none
  any         : none
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#ip--ipv6)

## IPv6 Link Local

### IPv6 Link Local config commands

This section explains all the commands that are supported in SONiC to configure IPv6 Link-local.

**config interface ipv6 enable use-link-local-only <interface_name>**

This command enables user to enable an interface to forward L3 traffic with out configuring an address. This command creates the routing interface based on the auto generated IPv6 link-local address. This command can be used even if an address is configured on the interface.

- Usage:
  ```
  config interface ipv6 enable use-link-local-only <interface_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 enable use-link-local-only Vlan206
  admin@sonic:~$ sudo config interface ipv6 enable use-link-local-only PortChannel007
  admin@sonic:~$ sudo config interface ipv6 enable use-link-local-only Ethernet52
  ```

**config interface ipv6 disable use-link-local-only <interface_name>**

This command enables user to disable use-link-local-only configuration on an interface. IPv6 ND prefixes and scalar ND RA settings on the interface are left in place.

- Usage:
  ```
  config interface ipv6 disable use-link-local-only <interface_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config interface ipv6 disable use-link-local-only Vlan206
  admin@sonic:~$ sudo config interface ipv6 disable use-link-local-only PortChannel007
  admin@sonic:~$ sudo config interface ipv6 disable use-link-local-only Ethernet52
  ```

**config ipv6 enable link-local**

This command enables user to enable use-link-local-only command on all the interfaces globally.

- Usage:
  ```
  sudo config ipv6 enable link-local
  ```

- Example:
  ```
  admin@sonic:~$ sudo config ipv6 enable link-local
  ```

**config ipv6 disable link-local**

This command enables user to disable use-link-local-only command on all the interfaces globally.

- Usage:
  ```
  sudo config ipv6 disable link-local
  ```

- Example:
  ```
  admin@sonic:~$ sudo config ipv6 disable link-local
  ```

### IPv6 Link Local show commands

**show ipv6 link-local-mode**

This command displays the link local mode of all the interfaces.

- Usage:
  ```
  show ipv6 link-local-mode
  ```

- Example:
  ```
  root@sonic:/home/admin# show ipv6 link-local-mode
  +------------------+----------+
  | Interface Name   | Mode     |
  +==================+==========+
  | Ethernet16       | Disabled |
  +------------------+----------+
  | Ethernet18       | Enabled  |
  +------------------+----------+
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#ipv6-link-local)

## Kubernetes

### Kubernetes show commands

**show kubernetes server config**

This command displays the kubernetes server configuration, if any, else would report as not configured.

- Usage:
  ```
  show kubernetes server config
  ```

- Example:
  ```
  admin@sonic:~$ show kubernetes server config
  ip           port    insecure    disable
  -----------  ------  ----------  ---------
  10.3.157.24  6443    True        False
  ```

**show kubernetes server status**

This command displays the kubernetes server status.

- Usage:
  ```
  show kubernetes server status
  ```

- Example:
  ```
  admin@sonic:~$ show kubernetes server status
  ip           port    connected    update-time
  -----------  ------  -----------  -------------------
  10.3.157.24  6443    true         2020-11-15 18:25:05
  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#Kubernetes)

## LDAP

### show LDAP global commands

This command displays the global LDAP configuration that includes the following parameters: base_dn, bind_password, bind_timeout, version, port, timeout.

- Usage:
  ```
  show ldap global
  ```
- Example:

  ```
  admin@sonic:~$ show ldap global
  		base-dn        Ldap user base dn <string>
  		bind-dn        LDAP global bind dn <string>
  		bind-password  Shared secret used for encrypting the communication <password>
  		bind-timeout   Ldap bind timeout <0-120>
  		port           TCP port to communicate with LDAP server <1-65535>
  		timeout        Ldap timeout duration in sec <1-60>
  		version        Ldap version <1-3>

  ```

### LDAP global config commands

These commands are used to configure the LDAP global parameters

 - Usage:
  ```
  config ldap global
  ```
- Example:
  ```
  admin@sonic:~$ config ldap global

  host 		 <ADDRESS> --prio <1 - 8>
  base-dn        Ldap user base dn <string>
  bind-dn        LDAP global bind dn <string>
  bind-password  Shared secret used for encrypting the communication <password>
  bind-timeout   Ldap bind timeout <0-120>
  port           TCP port to communicate with LDAP server <1-65535>
  timeout        Ldap timeout duration in sec <1-60>
  version        Ldap version <1-3>
  ```

### show LDAP server commands

This command displays the global LDAP configuration that includes the following parameters: base_dn, bind_password, bind_timeout, version, port, timeout.

- Usage:
  ```
  show ldap-server
  ```
- Example:

  ```
  admin@sonic:~$ show ldap-server
  		hostname        Ldap hostname or IP of the configured LDAP server
  		priority        priority for the relevant LDAP server <1-8>
  ```

### LDAP server config commands

These commands are used to manage the LDAP servers in the system, they are created in correspondance to the global config parameters mentioned earlier.

 - Usage:
  ```
  config ldap-server
  ```
- Example:
  ```
  admin@sonic:~$ config ldap-server

  add 		 Add a new LDAP server <ip> --priority <1-8>
  delete         Delete an existing LDAP server from the list <ip> --priority <1-8>
  update         Update and existing LDAP server

Go Back To [Beginning of the document](#) or [Beginning of this section](#LDAP)
  
## Linux Kernel Dump

This section demonstrates the show commands and configuration commands of Linux kernel dump mechanism in SONiC.

### Linux Kernel Dump show commands

**show kdump config**

This command shows the configuration of Linux kernel dump.

- Usage:
  ```
  show kdump config
  ```

- Example:
  ```
  admin@sonic:$ show kdump config
  Kdump administrative mode: Disabled
  Kdump operational mode: Unready
  Kdump memory researvation: 0M-2G:256M,2G-4G:320M,4G-8G:384M,8G-:448M
  Maximum number of Kdump files: 3
  ```

**show kdump files**

This command shows the Linux kernel core dump files and dmesg files which are
generated by kernel dump tool.

- Usage:
  ```
  show kdump files
  ```

- Example:
  ```
  admin@sonic:~$ show kdump files
            Kernel core dump files 		        Kernel dmesg files
  ------------------------------------------ ------------------------------------------
  /var/crash/202106242344/kdump.202106242344 /var/crash/202106242344/dmesg.202106242344
  /var/crash/202106242337/kdump.202106242337 /var/crash/202106242337/dmesg.202106242337
  ```

**show kdump logging <file_name> <num_of_lines>**

By default, this command will show the last 10 lines of latest dmesg file.
This command can also accept a specific file name and number of lines as arguments.

- Usage:
  ```
  show kdump logging
  ```

- Example:
  ```
  admin@sonic:~$ show kdump logging
  [ 157.642053] RSP: 002b:00007fff1beee708 EFLAGS: 00000246 ORIG_RAX: 0000000000000001
  [ 157.732635] RAX: ffffffffffffffda RBX: 0000000000000002 RCX: 00007fc3887d4504
  [ 157.818015] RDX: 0000000000000002 RSI: 000055d388eceb40 RDI: 0000000000000001
  [ 157.903401] RBP: 000055d388eceb40 R08: 000000000000000a R09: 00007fc3888255f0
  [ 157.988784] R10: 000000000000000a R11: 0000000000000246 R12: 00007fc3888a6760
  [ 158.074166] R13: 0000000000000002 R14: 00007fc3888a1760 R15: 0000000000000002
  [ 158.159553] Modules linked in: nft_chain_route_ipv6(E) nft_chain_route_ipv4(E) xt_TCPMSS(E) dummy(E) team_mode_loadbalance(E) team(E) sx_bfd(OE) sx_netdev(OE) psample(E) sx_core(OE) 8021q(E) garp(E) mrp(E) mst_pciconf(OE) mst_pci(OE) xt_hl(E) xt_tcpudp(E) ip6_tables(E) nft_compat(E) nft_chain_nat_ipv4(E) nf_nat_ipv4(E) nft_counter(E) xt_conntrack(E) nf_nat(E) jc42(E) nf_conntrack_netlink(E) nf_conntrack(E) nf_defrag_ipv6(E) nf_defrag_ipv4(E) libcrc32c(E) xfrm_user(E) xfrm_algo(E) mlxsw_minimal(E) mlxsw_i2c(E) i2c_mux_reg(E) i2c_mux(E) i2c_mlxcpld(E) leds_mlxreg(E) mlxreg_io(E) mlxreg_hotplug(E) mei_wdt(E) evdev(E) intel_rapl(E) x86_pkg_temp_thermal(E) intel_powerclamp(E) kvm_intel(E) mlx_platform(E) kvm(E) irqbypass(E) crct10dif_pclmul(E) crc32_pclmul(E) ghash_clmulni_intel(E) intel_cstate(E) intel_uncore(E)
  [ 159.016731] intel_rapl_perf(E) pcspkr(E) sg(E) iTCO_wdt(E) iTCO_vendor_support(E) mei_me(E) mei(E) bonding(E) pcc_cpufreq(E) video(E) button(E) ebt_vlan(E) ebtable_broute(E) bridge(E) stp(E) llc(E) ebtable_nat(E) ebtable_filter(E) ebtables(E) nf_tables(E) nfnetlink(E) xdpe12284(E) at24(E) ledtrig_timer(E) tmp102(E) lm75(E) drm(E) coretemp(E) max1363(E) industrialio_triggered_buffer(E) kfifo_buf(E) industrialio(E) tps53679(E) fuse(E) pmbus(E) pmbus_core(E) i2c_dev(E) configfs(E) ip_tables(E) x_tables(E) autofs4(E) loop(E) ext4(E) crc16(E) mbcache(E) jbd2(E) crc32c_generic(E) fscrypto(E) ecb(E) crypto_simd(E) cryptd(E) glue_helper(E) aes_x86_64(E) nvme(E) nvme_core(E) nls_utf8(E) nls_cp437(E) nls_ascii(E) vfat(E) fat(E) overlay(E) squashfs(E) zstd_decompress(E) xxhash(E) sd_mod(E) gpio_ich(E) ahci(E)
  [ 159.864532] libahci(E) mlxsw_core(E) devlink(E) ehci_pci(E) ehci_hcd(E) crc32c_intel(E) libata(E) i2c_i801(E) scsi_mod(E) usbcore(E) usb_common(E) lpc_ich(E) mfd_core(E) e1000e(E) fan(E) thermal(E)
  [ 160.075846] CR2: 0000000000000000
  ```
You can specify a file name in order to show its
last 10 lines.

- Example:
  ```
  admin@sonic:~$ show kdump logging dmesg.202106242337
  [ 654.120195] RSP: 002b:00007ffe697690f8 EFLAGS: 00000246 ORIG_RAX: 0000000000000001
  [ 654.210778] RAX: ffffffffffffffda RBX: 0000000000000002 RCX: 00007fcfca27b504
  [ 654.296157] RDX: 0000000000000002 RSI: 000055a6e4d1b3f0 RDI: 0000000000000001
  [ 654.381543] RBP: 000055a6e4d1b3f0 R08: 000000000000000a R09: 00007fcfca2cc5f0
  [ 654.466925] R10: 000000000000000a R11: 0000000000000246 R12: 00007fcfca34d760
  [ 654.552310] R13: 0000000000000002 R14: 00007fcfca348760 R15: 0000000000000002
  [ 654.637694] Modules linked in: binfmt_misc(E) nft_chain_route_ipv6(E) nft_chain_route_ipv4(E) xt_TCPMSS(E) dummy(E) team_mode_loadbalance(E) team(E) sx_bfd(OE) sx_netdev(OE) psample(E) sx_core(OE) 8021q(E) garp(E) mrp(E) mst_pciconf(OE) mst_pci(OE) xt_hl(E) xt_tcpudp(E) ip6_tables(E) nft_chain_nat_ipv4(E) nf_nat_ipv4(E) nft_compat(E) nft_counter(E) xt_conntrack(E) nf_nat(E) jc42(E) nf_conntrack_netlink(E) nf_conntrack(E) nf_defrag_ipv6(E) nf_defrag_ipv4(E) libcrc32c(E) xfrm_user(E) xfrm_algo(E) mlxsw_minimal(E) mlxsw_i2c(E) i2c_mux_reg(E) i2c_mux(E) mlxreg_hotplug(E) mlxreg_io(E) i2c_mlxcpld(E) leds_mlxreg(E) mei_wdt(E) evdev(E) intel_rapl(E) x86_pkg_temp_thermal(E) intel_powerclamp(E) kvm_intel(E) kvm(E) mlx_platform(E) irqbypass(E) crct10dif_pclmul(E) crc32_pclmul(E) ghash_clmulni_intel(E) intel_cstate(E)
  [ 655.493833] intel_uncore(E) intel_rapl_perf(E) pcspkr(E) sg(E) iTCO_wdt(E) iTCO_vendor_support(E) mei_me(E) mei(E) bonding(E) video(E) button(E) pcc_cpufreq(E) ebt_vlan(E) ebtable_broute(E) bridge(E) stp(E) llc(E) ebtable_nat(E) ebtable_filter(E) ebtables(E) nf_tables(E) nfnetlink(E) xdpe12284(E) at24(E) ledtrig_timer(E) tmp102(E) drm(E) lm75(E) coretemp(E) max1363(E) industrialio_triggered_buffer(E) kfifo_buf(E) industrialio(E) fuse(E) tps53679(E) pmbus(E) pmbus_core(E) i2c_dev(E) configfs(E) ip_tables(E) x_tables(E) autofs4(E) loop(E) ext4(E) crc16(E) mbcache(E) jbd2(E) crc32c_generic(E) fscrypto(E) ecb(E) crypto_simd(E) cryptd(E) glue_helper(E) aes_x86_64(E) nvme(E) nvme_core(E) nls_utf8(E) nls_cp437(E) nls_ascii(E) vfat(E) fat(E) overlay(E) squashfs(E) zstd_decompress(E) xxhash(E) sd_mod(E)
  [ 656.337476] gpio_ich(E) ahci(E) mlxsw_core(E) libahci(E) devlink(E) crc32c_intel(E) libata(E) i2c_i801(E) scsi_mod(E) lpc_ich(E) mfd_core(E) ehci_pci(E) ehci_hcd(E) usbcore(E) e1000e(E) usb_common(E) fan(E) thermal(E)
  [ 656.569590] CR2: 0000000000000000
  ```
You can also specify a file name and number of lines in order to show the
last number of lines.

- Example:
  ```
  admin@sonic:~$ show kdump logging dmesg.202106242337 -l 20
  [ 653.525427] __handle_sysrq.cold.9+0x45/0xf2
  [ 653.576487] write_sysrq_trigger+0x2b/0x30
  [ 653.625472] proc_reg_write+0x39/0x60
  [ 653.669252] vfs_write+0xa5/0x1a0
  [ 653.708881] ksys_write+0x57/0xd0
  [ 653.748501] do_syscall_64+0x53/0x110
  [ 653.792287] entry_SYSCALL_64_after_hwframe+0x44/0xa9
  [ 653.852707] RIP: 0033:0x7fcfca27b504
  [ 653.895452] Code: 00 f7 d8 64 89 02 48 c7 c0 ff ff ff ff eb b3 0f 1f 80 00 00 00 00 48 8d 05 f9 61 0d 00 8b 00 85 c0 75 13 b8 01 00 00 00 0f 05 <48> 3d 00 f0 ff ff 77 54 c3 0f 1f 00 41 54 49 89 d4 55 48 89 f5 53
  [ 654.120195] RSP: 002b:00007ffe697690f8 EFLAGS: 00000246 ORIG_RAX: 0000000000000001
  [ 654.210778] RAX: ffffffffffffffda RBX: 0000000000000002 RCX: 00007fcfca27b504
  [ 654.296157] RDX: 0000000000000002 RSI: 000055a6e4d1b3f0 RDI: 0000000000000001
  [ 654.381543] RBP: 000055a6e4d1b3f0 R08: 000000000000000a R09: 00007fcfca2cc5f0
  [ 654.466925] R10: 000000000000000a R11: 0000000000000246 R12: 00007fcfca34d760
  [ 654.552310] R13: 0000000000000002 R14: 00007fcfca348760 R15: 0000000000000002
  [ 654.637694] Modules linked in: binfmt_misc(E) nft_chain_route_ipv6(E) nft_chain_route_ipv4(E) xt_TCPMSS(E) dummy(E) team_mode_loadbalance(E) team(E) sx_bfd(OE) sx_netdev(OE) psample(E) sx_core(OE) 8021q(E) garp(E) mrp(E) mst_pciconf(OE) mst_pci(OE) xt_hl(E) xt_tcpudp(E) ip6_tables(E) nft_chain_nat_ipv4(E) nf_nat_ipv4(E) nft_compat(E) nft_counter(E) xt_conntrack(E) nf_nat(E) jc42(E) nf_conntrack_netlink(E) nf_conntrack(E) nf_defrag_ipv6(E) nf_defrag_ipv4(E) libcrc32c(E) xfrm_user(E) xfrm_algo(E) mlxsw_minimal(E) mlxsw_i2c(E) i2c_mux_reg(E) i2c_mux(E) mlxreg_hotplug(E) mlxreg_io(E) i2c_mlxcpld(E) leds_mlxreg(E) mei_wdt(E) evdev(E) intel_rapl(E) x86_pkg_temp_thermal(E) intel_powerclamp(E) kvm_intel(E) kvm(E) mlx_platform(E) irqbypass(E) crct10dif_pclmul(E) crc32_pclmul(E) ghash_clmulni_intel(E) intel_cstate(E)
  [ 655.493833] intel_uncore(E) intel_rapl_perf(E) pcspkr(E) sg(E) iTCO_wdt(E) iTCO_vendor_support(E) mei_me(E) mei(E) bonding(E) video(E) button(E) pcc_cpufreq(E) ebt_vlan(E) ebtable_broute(E) bridge(E) stp(E) llc(E) ebtable_nat(E) ebtable_filter(E) ebtables(E) nf_tables(E) nfnetlink(E) xdpe12284(E) at24(E) ledtrig_timer(E) tmp102(E) drm(E) lm75(E) coretemp(E) max1363(E) industrialio_triggered_buffer(E) kfifo_buf(E) industrialio(E) fuse(E) tps53679(E) pmbus(E) pmbus_core(E) i2c_dev(E) configfs(E) ip_tables(E) x_tables(E) autofs4(E) loop(E) ext4(E) crc16(E) mbcache(E) jbd2(E) crc32c_generic(E) fscrypto(E) ecb(E) crypto_simd(E) cryptd(E) glue_helper(E) aes_x86_64(E) nvme(E) nvme_core(E) nls_utf8(E) nls_cp437(E) nls_ascii(E) vfat(E) fat(E) overlay(E) squashfs(E) zstd_decompress(E) xxhash(E) sd_mod(E)
  [ 656.337476] gpio_ich(E) ahci(E) mlxsw_core(E) libahci(E) devlink(E) crc32c_intel(E) libata(E) i2c_i801(E) scsi_mod(E) lpc_ich(E) mfd_core(E) ehci_pci(E) ehci_hcd(E) usbcore(E) e1000e(E) usb_common(E) fan(E) thermal(E)
  [ 656.569590] CR2: 0000000000000000
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#linux-kernel-dump)

### Linux Kernel Dump config commands

**config kdump**

Administrative state of kdump is stored in ConfigDB.

The variable USE_KDUMP in the file /etc/default/kdump-tools is set to 0 to disable kdump, and set to 1 to enable kdump.

Since this command might require changing the kernel parameters to specify the amount of memory reserved for the capture kernel (the kernel parameters which are exported through /proc/cmdline), a reboot is necessary. The command displays a message showing that kdump functionality will be either enabled or disabled following the next reboot.

- Usage:
  ```
  admin@sonic:~$ config kdump

  Commands:
    disable    Disable the KDUMP mechanism
    enable     Enable the KDUMP mechanism
    memory     Configure the memory for KDUMP mechanism
    num_dumps  Configure the maximum dump files of KDUMP mechanism

  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#linux-kernel-dump)

## LLR

This section explains the show, configuration and clear commands for LLR (Link Layer Retry). LLR enables local retransmission of lost frames at the data link layer to reduce reliance on higher-layer recovery.

All LLR configuration commands check LLR capability in STATE_DB. If the switch does not support LLR, commands are rejected with an error message.

### LLR show commands

**show llr interface**

This command displays LLR interface configuration from APPL_DB. Optionally specify an interface name to filter.

- Usage:
  ```
  show llr interface [<interface-name>]
  ```

- Example:
  ```
  admin@sonic:~$ show llr interface

  LLR Interface Configuration
  ----------------------------

  PORT          LLR Mode    LLR Local    LLR Remote    LLR Profile
  ----------    --------    ----------   -----------   ------------------------------
  Ethernet0     static      enabled      enabled       llr_800000_40m_profile
  Ethernet4     static      enabled      disabled      llr_400000_5m_profile
  ```

**show llr profile**

This command displays LLR profile configuration from APPL_DB. Optionally specify a profile name to filter.

- Usage:
  ```
  show llr profile [<profile-name>]
  ```

- Example:
  ```
  admin@sonic:~$ show llr profile llr_800000_40m_profile
  +---------------------------------------+--------------+
  | LLR Profile: llr_800000_40m_profile                  |
  +=======================================+==============+
  | Maximum Outstanding Frames            | 264          |
  +---------------------------------------+--------------+
  | Maximum Outstanding Bytes             | 135000       |
  +---------------------------------------+--------------+
  | Maximum Replay Count                  | 3            |
  +---------------------------------------+--------------+
  | Maximum Replay Timer(ns)              | 5000         |
  +---------------------------------------+--------------+
  | PCS Lost Status Timeout(ns)           | 50000        |
  +---------------------------------------+--------------+
  | Data Age Timeout(ns)                  | 20000        |
  +---------------------------------------+--------------+
  | CTLOS Spacing Bytes                   | 2048         |
  +---------------------------------------+--------------+
  | Init Action                           | best_effort  |
  +---------------------------------------+--------------+
  | Flush Action                          | best_effort  |
  +---------------------------------------+--------------+
  ```

**show llr counters**

This command displays LLR counter statistics (summary view). Use `-i` to filter by interface.

- Usage:
  ```
  show llr counters [-i <interface-name>]
  ```

- Example:
  ```
  admin@sonic:~$ show llr counters -i Ethernet0

  Port Rx    STATUS   RX_INIT  RX_INIT_ECHO    RX_ACK     RX_NACK      RX_OK      RX_BAD        RX_POISONED    RX_REPLAY
  ---------  -------  -------  ------------    ------     -------      -----      ------        -----------    ---------
  Ethernet0  Enable         1             1     15000           0      35000         0                  0            0

  Port Tx    STATUS   TX_INIT  TX_INIT_ECHO    TX_ACK     TX_NACK      TX_OK      TX_DISCARD    TX_POISONED    TX_REPLAY
  ---------  -------  -------  ------------    ------     -------      -----      ----------    -----------    ---------
  Ethernet0  Enable         1             1     15000           0      35000           0              0            0
  ```

**show llr counters detailed**

This command displays detailed LLR counter statistics per port, including all RX/TX counters. Optionally specify an interface name.

- Usage:
  ```
  show llr counters detailed [<interface-name>]
  ```

- Example:
  ```
  admin@sonic:~$ show llr counters detailed Ethernet0

  LLR Counters - Ethernet0
  -----------------------
  LLR_INIT      CtrlOS Transmitted ............................. 1
  LLR_INIT_ECHO CtrlOS Transmitted ............................. 1
  LLR_ACK       CtrlOS Transmitted ............................. 35000
  LLR_NACK      CtrlOS Transmitted ............................. 0

  LLR Frames Transmitted OK .................................... 35000
  LLR Frames Transmitted as poisoned ........................... 0
  LLR Frames Discarded at Transmit ............................. 0
  LLR Tx Replay Triggered Count ................................ 0

  LLR_INIT      CtrlOS Received ................................ 1
  LLR_INIT_ECHO CtrlOS Received ................................ 1
  LLR_ACK       CtrlOS Received ................................ 15000
  LLR_NACK      CtrlOS Received ................................ 0
  LLR_ACK/NACK  CtrlOS Received with SeqNum error .............. 0

  LLR Frames Received OK ....................................... 35000
  LLR Frames Received as Poisoned .............................. 0
  LLR Frames Received as Bad ................................... 0
  LLR Rx Replay Detect Count ................................... 0

  LLR Frames Received OK with expected seq num ................. 0
  LLR Frames Received Poisoned with expected seq num ........... 0
  LLR Frames Received Bad with expected seq num ................ 0

  LLR Frames Received with Unexpected seq num .................. 0
  LLR Frames Received with Duplicate seq num ................... 0
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#llr)

### LLR config commands

**config llr interface mode**

This command configures the LLR mode on a per-port basis.

- Usage:
  ```
  config llr interface mode <interface-name> <static>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config llr interface mode Ethernet0 static
  ```

**config llr interface local**

This command enables or disables LLR local (reception) on an interface. Only applicable when the port's LLR mode is `static`.

- Usage:
  ```
  config llr interface local <interface-name> {enabled|disabled}
  ```

- Example:
  ```
  admin@sonic:~$ sudo config llr interface local Ethernet0 enabled
  ```

**config llr interface remote**

This command enables or disables LLR remote (transmission) on an interface. Only applicable when the port's LLR mode is `static`.

- Usage:
  ```
  config llr interface remote <interface-name> {enabled|disabled}
  ```

- Example:
  ```
  admin@sonic:~$ sudo config llr interface remote Ethernet0 enabled
  ```

**counterpoll llr**

These commands enable, disable, or set the polling interval for LLR counters.

- Usage:
  ```
  counterpoll llr enable
  counterpoll llr disable
  counterpoll llr interval <milliseconds>
  ```

- Example:
  ```
  admin@sonic:~$ sudo counterpoll llr enable
  admin@sonic:~$ sudo counterpoll llr interval 1000
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#llr)

### LLR clear commands

**sonic-clear llr counters**

This command clears LLR counter statistics for all ports or a specific interface.

- Usage:
  ```
  sonic-clear llr counters
  sonic-clear llr counters interface <interface-name>
  ```

- Example:
  ```
  admin@sonic:~$ sonic-clear llr counters
  LLR counters cleared.
  admin@sonic:~$ sonic-clear llr counters interface Ethernet0
  LLR counters cleared for Ethernet0.
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#llr)

## LLDP

### LLDP show commands

**show lldp table**

This command displays the brief summary of all LLDP neighbors.

- Usage:
  ```
  show lldp table
  ```

- Example:
  ```
  admin@sonic:~$ show lldp table
  Capability codes: (R) Router, (B) Bridge, (O) Other
  LocalPort    RemoteDevice       RemotePortID         Capability    RemotePortDescr
  -----------  -----------------  -------------------  ------------  --------------------
  Ethernet112  T1-1               hundredGigE1/2       BR            T0-2:hundredGigE1/29
  Ethernet116  T1-2               hundredGigE1/2       BR            T0-2:hundredGigE1/30
  eth0         swtor-b2lab2-1610  GigabitEthernet 0/2  OBR
  --------------------------------------------------
  Total entries displayed:  3
  ```

**show lldp neighbors**

This command displays more details about all LLDP neighbors or only the neighbors connected to a specific interface.

- Usage:
  ```
  show lldp neighbors <interface_name>
  ```

- Example1: To display all neighbors in all interfaces
  ```
  admin@sonic:~$ show lldp neighbors
  -------------------------------------------------------------------------------
  LLDP neighbors:
  -------------------------------------------------------------------------------
  Interface:    eth0, via: LLDP, RID: 1, Time: 0 day, 12:21:21
    Chassis:
      ChassisID:    mac 00:01:e8:81:e3:45
      SysName:      swtor-b2lab2-1610
      SysDescr:     Dell Force10 Networks Real Time Operating System Software. Dell Force10 Operating System Version: 1.0. Dell Force10 Application Software Version: 8.3.3.10d. Copyright (c) 1999-2012 by Dell Inc. All Rights Reserved.Build Time: Tue Sep 22 11:21:54 PDT 2015
      TTL:          20
      Capability:   Repeater, on
      Capability:   Bridge, on
      Capability:   Router, on
    Port:
      PortID:       ifname GigabitEthernet 0/2
    VLAN:         162, pvid: yes
  -------------------------------------------------------------------------------
  Interface:    Ethernet116, via: LLDP, RID: 3, Time: 0 day, 12:20:49
    Chassis:
      ChassisID:    mac 4c:76:25:e7:f0:c0
      SysName:      T1-2
      SysDescr:     Debian GNU/Linux 8 (jessie) Linux 4.9.0-8-amd64 #1 SMP Debian 4.9.110-3+deb9u6 (2015-12-19) x86_64
      TTL:          120
      MgmtIP:       10.11.162.40
      Capability:   Bridge, on
      Capability:   Router, on
      Capability:   Wlan, off
      Capability:   Station, off
    Port:
      PortID:       local hundredGigE1/2
      PortDescr:    T0-2:hundredGigE1/30
  -------------------------------------------------------------------------------
  ```

Optionally, you can specify an interface name in order to display only that particular interface

- Example2:
  ```
  admin@sonic:~$ show lldp neighbors Ethernet112
  show lldp neighbors Ethernet112
  -------------------------------------------------------------------------------
  LLDP neighbors:
  -------------------------------------------------------------------------------
  Interface:    Ethernet112, via: LLDP, RID: 2, Time: 0 day, 19:24:17
    Chassis:
      ChassisID:    mac 4c:76:25:e5:e6:c0
      SysName:      T1-1
      SysDescr:     Debian GNU/Linux 8 (jessie) Linux 4.9.0-8-amd64 #1 SMP Debian 4.9.110-3+deb9u6 (2015-12-19) x86_64
      TTL:          120
      MgmtIP:       10.11.162.41
      Capability:   Bridge, on
      Capability:   Router, on
      Capability:   Wlan, off
      Capability:   Station, off
    Port:
      PortID:       local hundredGigE1/2
      PortDescr:    T0-2:hundredGigE1/29
  -------------------------------------------------------------------------------
  ```
Go Back To [Beginning of the document](#) or [Beginning of this section](#lldp)


## Loading, Reloading And Saving Configuration

This section explains the commands that are used to load the configuration from either the ConfigDB or from the minigraph.

### Loading configuration from JSON file

**config load**

This command is used to load the configuration from a JSON file like the file which SONiC saves its configuration to, `/etc/sonic/config_db.json`
This command loads the configuration from the input file (if user specifies this optional filename, it will use that input file. Otherwise, it will use the default `/etc/sonic/config_db.json` file as the input file) into CONFIG_DB.
The configuration present in the input file is applied on top of the already running configuration.
This command does not flush the config DB before loading the new configuration (i.e., If the configuration present in the input file is same as the current running configuration, nothing happens)
If the config present in the input file is not present in running configuration, it will be added.
If the config present in the input file differs (when key matches) from that of the running configuration, it will be modified as per the new values for those keys.

When user specifies the optional argument "-y" or "--yes", this command forces the loading without prompting the user for confirmation.
If the argument is not specified, it prompts the user to confirm whether user really wants to load this configuration file.

- Usage:
  ```
  config load [-y|--yes] [<filename>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config load
  Load config from the file /etc/sonic/config_db.json? [y/N]: y
  Running command: /usr/local/bin/sonic-cfggen -j /etc/sonic/config_db.json --write-to-db
  ```

### Loading configuration from minigraph (XML) file

**config load_minigraph**

This command is used to load the configuration from /etc/sonic/minigraph.xml.
When users do not want to use configuration from config_db.json, they can copy the minigraph.xml configuration file to the device and load it using this command.
This command restarts various services running in the device and it takes some time to complete the command.

NOTE: If the user had logged in using SSH, users might get disconnected and some configuration failures might happen which might be hard to recover. Users need to reconnect their SSH sessions after configuring the management IP address. It is recommended to execute this command from console port
NOTE: Management interface IP address and default route (or specific route) may require reconfiguration in case if those parameters are not part of the minigraph.xml.

When user specifies the optional argument "-y" or "--yes", this command forces the loading without prompting the user for confirmation.
If the argument is not specified, it prompts the user to confirm whether user really wants to load this configuration file.

When user specifies the optional argument "-n" or "--no-service-restart", this command loads the configuration without restarting dependent services
running on the device. One use case for this option is during boot time when config-setup service loads minigraph configuration and there is no services
running on the device.

When user specifies the optional argument "-t" or "--traffic-shift-away", this command executes TSA command at the end to ensure the device remains in maintenance after loading minigraph.

- Usage:
  ```
  config load_minigraph [-y|--yes] [-n|--no-service-restart] [-t|--traffic-shift-away]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config load_minigraph
  Reload config from minigraph? [y/N]: y
  Running command: /usr/local/bin/sonic-cfggen -j /etc/sonic/config_db.json --write-to-db
  ```

### Reloading Configuration

**config reload**

This command is used to clear current configuration and import new configurationn from the input file or from /etc/sonic/config_db.json.
This command shall stop all services before clearing the configuration and it then restarts those services.

This command restarts various services running in the device and it takes some time to complete the command.
NOTE: If the user had logged in using SSH, users **might get disconnected** depending upon the new management IP address. Users need to reconnect their SSH sessions.
In general, it is recommended to execute this command from console port after disconnecting all SSH sessions to the device.
When users to do “config reload” the newly loaded config may have management IP address, or it may not have management IP address.
If mgmtIP is there in the newly loaded config file, that mgmtIP might be same as previously configured value or it might be different.
This difference in mgmtIP address values results in following possible behaviours.

Case1: Previously configured mgmtIP is same as newly loaded mgmtIP. The SSH session may not be affected at all, but it’s possible that there will be a brief interruption in the SSH session. But, assuming the client’s timeout value isn’t on the order of a couple of seconds, the session would most likely just resume again as soon as the interface is reconfigured and up with the same IP.
Case2: Previously configured mgmtIP is different from newly loaded mgmtIP. Users will lose their SSH connections.
Case3: Newly loaded config does not have any mgmtIP. Users will lose their SSH connections.

NOTE: Management interface IP address and default route (or specific route) may require reconfiguration in case if those parameters are not part of the minigraph.xml.

When user specifies the optional argument "-y" or "--yes", this command forces the loading without prompting the user for confirmation.
If the argument is not specified, it prompts the user to confirm whether user really wants to load this configuration file.

When user specifies the optional argument "-n" or "--no-service-restart", this command clear and loads the configuration without restarting dependent services
running on the device. One use case for this option is during boot time when config-setup service loads existing old configuration and there is no services
running on the device.

When user specifies the optional argument "-f" or "--force", this command ignores the system sanity checks. By default a list of sanity checks are performed and if one of the checks fail, the command will not execute. The sanity checks include ensuring the system status is not starting, all the essential services are up and swss is in ready state.

- Usage:
  ```
  config reload [-y|--yes] [-l|--load-sysinfo] [<filename>] [-n|--no-service-restart] [-f|--force]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config reload
  Clear current config and reload config from the file /etc/sonic/config_db.json? [y/N]: y
  Running command: systemctl stop dhcp_relay
  Running command: systemctl stop swss
  Running command: systemctl stop snmp
  Warning: Stopping snmp.service, but it can still be activated by:
    snmp.timer
  Running command: systemctl stop lldp
  Running command: systemctl stop pmon
  Running command: systemctl stop bgp
  Running command: systemctl stop teamd
  Running command: /usr/local/bin/sonic-cfggen -H -k Force10-Z9100-C32 --write-to-db
  Running command: /usr/local/bin/sonic-cfggen -j /etc/sonic/config_db.json --write-to-db
  Running command: systemctl restart hostname-config
  Running command: systemctl restart interfaces-config
  Timeout, server 10.11.162.42 not responding.
  ```
  When some sanity checks fail below error messages can be seen
  ```
  admin@sonic:~$ sudo config reload -y
  System is not up. Retry later or use -f to avoid system checks
  ```
  ```
  admin@sonic:~$ sudo config reload -y
  Relevant services are not up. Retry later or use -f to avoid system checks
  ```
  ```
  admin@sonic:~$ sudo config reload -y
  SwSS container is not ready. Retry later or use -f to avoid system checks
  ```


### Rendering CBF configuration

`config cbf reload --dry_run <filename>` renders the CBF configuration to a file
without clearing the live `DSCP_TO_FC_MAP` and `EXP_TO_FC_MAP` tables. On a
multi-ASIC device, the command appends the ASIC ID to each output filename.

### Loading Management Configuration

**config load_mgmt_config**

This command is used to reconfigure hostname and mgmt interface based on device description file.
This command either uses the optional file specified as arguement or looks for the file "/etc/sonic/device_desc.xml".
If the file does not exist or if the file does not have valid fields for "hostname" and "ManagementAddress" (or "ManagementAddressV6"), it fails.

When user specifies the optional argument "-y" or "--yes", this command forces the loading without prompting the user for confirmation.
If the argument is not specified, it prompts the user to confirm whether user really wants to load this configuration file.

- Usage:
  ```
  config load_mgmt_config [-y|--yes] [<filename>]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config load_mgmt_config
  Reload config from minigraph? [y/N]: y
  Running command: /usr/local/bin/sonic-cfggen -M /etc/sonic/device_desc.xml --write-to-db
  ```


### Saving Configuration to a File for Persistence

**config save**

This command is to save the config DB configuration into the user-specified filename or into the default /etc/sonic/config_db.json. This saves the configuration into the disk which is available even after reboots.
Saved file can be transferred to remote machines for debugging. If users wants to load the configuration from this new file at any point of time, they can use "config load" command and provide this newly generated file as input. If users wants this newly generated file to be used during reboot, they need to copy this file to /etc/sonic/config_db.json.

- Usage:
  ```
  config save [-y|--yes] [<filename>]
  ```

- Example (Save configuration to /etc/sonic/config_db.json):
  ```
  admin@sonic:~$ sudo config save -y
  ```

- Example (Save configuration to a specified file):
  ```
  admin@sonic:~$ sudo config save -y /etc/sonic/config2.json
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#loading-reloading-and-saving-configuration)

## Loopback Interfaces

### Loopback show commands

Please check [show ip interfaces](#show-ip-interfaces)

### Loopback config commands

This sub-section explains how to create and delete loopback interfaces.

**config interface loopback**

This command is used to add or delete loopback interfaces.
It is recommended to use loopback names in the format "Loopbackxxx", where "xxx" is number of 1 to 3 digits. Ex: "Loopback11".

A loopback interface cannot be deleted while a `DHCPV4_RELAY` entry uses it as `source_interface`; the error names the command to run first. The same applies to the commands that delete it as a side effect: removing its last IP address while it is not bound to a VRF, `config interface vrf unbind`, and `config vrf del` or `config vnet del` for the VRF or VNET it is bound to.

- Usage:
  ```
  config loopback (add | del) <loopback_name>
  ```

- Example (Create the loopback with name "Loopback11"):
  ```
  admin@sonic:~$ sudo config loopback add Loopback11
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#loopback-interfaces)

## VRF Configuration

### VRF show commands

**show vrf**

This command displays all vrfs configured on the system along with interface binding to the vrf.
If vrf-name is also provided as part of the command, if the vrf is created it will display all interfaces binding to the vrf, if vrf is not created, the command will exit with a failure code and an error message.

- Usage:
  ```
  show vrf [<vrf_name>]
  ```

- Example:
  ````
     admin@sonic:~$ show vrf
     VRF        Interfaces
     -------    ------------
     default    Vlan20
     Vrf-red    Vlan100
                Loopback11
                Eth0.100
     Vrf-blue   Loopback100
                Loopback102
                Ethernet0.10
                PortChannel101
  ````

### VRF config commands

The `config vrf` command group accepts an optional `-n|--namespace` option that targets a specific ASIC's CONFIG_DB on multi-ASIC platforms. For data-VRF subcommands (`add <Vrf-*>`, `del <Vrf-*>`, `add_vrf_vni_map`, `del_vrf_vni_map`) the option is required on multi-ASIC platforms. The management-VRF subcommands (`add mgmt`/`del mgmt`) operate on the host/global CONFIG_DB and reject `-n` with an error.

- Usage:
  ```
  config vrf [-n|--namespace <namespace>] <subcommand> ...
  ```

- Details:
  - -n, --namespace: (Multi-ASIC) Namespace name (e.g. asic0). Required for data-VRF subcommands on multi-ASIC platforms; not applicable to `add mgmt`/`del mgmt`.

**config vrf add**

This command creates vrf in SONiC system with provided vrf-name.

- Usage:
  ```
  config vrf [-n|--namespace <namespace>] add <vrf-name>
  ```
Note: vrf-name should always start with keyword "Vrf"

- Example (multi-ASIC):
  ```
  admin@sonic:~$ sudo config vrf -n asic0 add Vrf-red
  ```

**config vrf del <vrf-name>**

This command deletes vrf with name vrf-name.

A VRF cannot be deleted while a `DHCPV4_RELAY` entry uses it as `server_vrf`, or uses a loopback interface bound to it as `source_interface`. Deleting a VRF also removes the IP addresses of the VLANs bound to it, so it fails while such a VLAN has legacy DHCP servers (see `config interface ip remove`). The error names the command to run first.

- Usage:
  ```
  config vrf [-n|--namespace <namespace>] del <vrf-name>
  ```

- Example (multi-ASIC):
  ```
  admin@sonic:~$ sudo config vrf -n asic0 del Vrf-red
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#vrf-configuration)

## Management VRF

### Management VRF Show commands

**show mgmt-vrf**

This command displays whether the management VRF is enabled or disabled. It also displays the details about the the links (eth0, mgmt, lo-m) that are related to management VRF.

- Usage:
  ```
  show mgmt-vrf
  ```

- Example:
  ```
    admin@sonic:~$ show mgmt-vrf

    ManagementVRF : Enabled

    Management VRF interfaces in Linux:
    348: mgmt: <NOARP,MASTER,UP,LOWER_UP> mtu 65536 qdisc noqueue state UP mode DEFAULT group default qlen 1000
        link/ether f2:2a:d9:bc:e8:f0 brd ff:ff:ff:ff:ff:ff
    2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc mq master mgmt state UP mode DEFAULT group default qlen 1000
        link/ether 4c:76:25:f4:f9:f3 brd ff:ff:ff:ff:ff:ff
    350: lo-m: <BROADCAST,NOARP,UP,LOWER_UP> mtu 1500 qdisc noqueue master mgmt state UNKNOWN mode DEFAULT group default qlen 1000
        link/ether b2:4c:c6:f3:e9:92 brd ff:ff:ff:ff:ff:ff

    NOTE: The management interface "eth0" shows the "master" as "mgmt" since it is part of management VRF.
  ```

**show mgmt-vrf routes**

This command displays the routes that are present in the routing table 6000 that is meant for management VRF.

- Usage:
  ```
  show mgmt-vrf routes
  ```

- Example:
  ```
    admin@sonic:~$ show mgmt-vrf routes

    Routes in Management VRF Routing Table:
    default via 10.16.210.254 dev eth0 metric 201
    broadcast 10.16.210.0 dev eth0 proto kernel scope link src 10.16.210.75
    10.16.210.0/24 dev eth0 proto kernel scope link src 10.16.210.75
    local 10.16.210.75 dev eth0 proto kernel scope host src 10.16.210.75
    broadcast 10.16.210.255 dev eth0 proto kernel scope link src 10.16.210.75
    broadcast 127.0.0.0 dev lo-m proto kernel scope link src 127.0.0.1
    127.0.0.0/8 dev lo-m proto kernel scope link src 127.0.0.1
    local 127.0.0.1 dev lo-m proto kernel scope host src 127.0.0.1
    broadcast 127.255.255.255 dev lo-m proto kernel scope link src 127.0.0.1
  ```

**show management_interface address**

This command displays the IP address(es) configured for the management interface "eth0" and the management network default gateway.

- Usage:
  ```
  show management_interface address
  ```

- Example:
  ```
    admin@sonic:~$ show management_interface address
    Management IP address = 10.16.210.75/24
    Management NetWork Default Gateway = 10.16.210.254
    Management IP address = FC00:2::32/64
    Management Network Default Gateway = fc00:2::1
  ```

**show snmpagentaddress**

This command displays the configured SNMP agent IP addresses.

- Usage:
  ```
  show snmpagentaddress
  ```

- Example:
  ```
    admin@sonic:~$ show snmpagentaddress
    ListenIP      ListenPort  ListenVrf
    ----------  ------------  -----------
    1.2.3.4              787  mgmt
  ```

**show snmptrap**

This command displays the configured SNMP Trap server IP addresses.

- Usage:
  ```
  show snmptrap
  ```

- Example:
  ```
    admin@sonic:~$ show snmptrap
      Version  TrapReceiverIP      Port  VRF    Community
    ---------  ----------------  ------  -----  -----------
            2  31.31.31.31          456  mgmt   public
  ```

### Management VRF Config commands

**config vrf add mgmt**

This command enables the management VRF in the system. This command restarts the "interfaces-config" service which in turn regenerates the /etc/network/interfaces file and restarts the "networking" service. This creates a new interface and l3mdev CGROUP with the name as "mgmt" and enslaves the management interface "eth0" into this master interface "mgmt". Note that the VRFName "mgmt" (or "management") is reserved for management VRF. i.e. Data VRFs should not use these reserved VRF names.

The management VRF is host-level state stored in the global CONFIG_DB, so the `-n|--namespace` option is not applicable; supplying it returns an error.

- Usage:
  ```
  config vrf add mgmt
  ```

- Example:
  ```
  admin@sonic:~$ sudo config vrf add mgmt
  ```

**config vrf del mgmt**

This command disables the management VRF in the system. This command restarts the "interfaces-config" service which in turn regenerates the /etc/network/interfaces file and restarts the "networking" service. This deletes the interface "mgmt" and deletes the l3mdev CGROUP named "mgmt" and puts back the management interface "eth0" into the default VRF. Note that the VRFName "mgmt" (or "management") is reserved for management VRF. i.e. Data VRFs should not use these reserved VRF names.

The management VRF is host-level state stored in the global CONFIG_DB, so the `-n|--namespace` option is not applicable; supplying it returns an error.

- Usage:
  ```
  config vrf del mgmt
  ```

- Example:
  ```
  admin@sonic:~$ sudo config vrf del mgmt
  ```

**config snmpagentaddress add**

This command adds the SNMP agent IP address on which the SNMP agent is expected to listen. When SNMP agent is expected to work as part of management VRF, users should specify the optional vrf_name parameter as "mgmt". This configuration goes into snmpd.conf that is used by SNMP agent. SNMP service is restarted to make this configuration effective in SNMP agent.

- Usage:
  ```
  config snmpagentaddress add [-p <port_num>] [-v <vrf_name>] agentip
  ```

- Example:
  ```
   admin@sonic:~$ sudo config snmpagentaddress add -v mgmt -p 123 21.22.13.14

  Note: For this example, configuration goes into /etc/snmp/snmpd.conf inside snmp docker as follows. When "-v" parameter is not used, the additional "%" in the following line will not be present.

   agentAddress 21.22.13.14:123%mgmt
  ```

**config snmpagentaddress del**

This command deletes the SNMP agent IP address on which the SNMP agent is expected to listen. When users had added the agent IP as part of "mgmt" VRF, users should specify the optional vrf_name parameter as "mgmt" while deleting as well. This configuration is removed from snmpd.conf that is used by SNMP agent. SNMP service is restarted to make this configuration effective in SNMP agent.

- Usage:
  ```
  config snmpagentaddress del [-p <port_num>] [-v <vrf_name>] agentip
  ```

- Example:
  ```
   admin@sonic:~$ sudo config snmpagentaddress del -v mgmt -p 123 21.22.13.14

  ```

**config snmptrap modify**

This command modifies the SNMP trap server IP address to which the SNMP agent is expected to send the traps. Users can configure one server IP addrss for each SNMP version to send the traps. When SNMP agent is expected to send traps as part of management VRF, users should specify the optional vrf_name parameter as "mgmt". This configuration goes into snmpd.conf that is used by SNMP agent. SNMP service is restarted to make this configuration effective in SNMP agent.

- Usage:
  ```
  config snmptrap modify <snmp_version> [-p <port_num>] [-v <vrf_name>] [-c <community>] trapserverip
  ```

- Example:
  ```
   admin@sonic:~$ sudo config snmptrap modify 2 -p 456 -v mgmt 21.21.21.21

   For this example, configuration goes into /etc/snmp/snmpd.conf inside snmp docker as follows. When "-v" parameter is not used, the additional "%" in the following line will not be present. In case of SNMPv1, "trapsink" will be updated, in case of v2, "trap2sink" will be updated and in case of v3, "informsink" will be updated.

   trap2sink 31.31.31.31:456%mgmt public

  ```

**config snmptrap del**

This command deletes the SNMP Trap server IP address to which SNMP agent is expected to send TRAPs. When users had added the trap server IP as part of "mgmt" VRF, users should specify the optional vrf_name parameter as "mgmt" while deleting as well. This configuration is removed from snmpd.conf that is used by SNMP agent. SNMP service is restarted to make this configuration effective in SNMP agent.

- Usage:
  ```
  config snmptrap del [-p <port_num>] [-v <vrf_name>] [-c <community>] trapserverip
  ```

- Example:
  ```
   admin@sonic:~$ sudo config snmptrap del -v mgmt -p 123 21.22.13.14

  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#management-vrf)

## Muxcable

### Muxcable Show commands

With Redis protection enabled, supported queries that request fresh cable data
use fixed passwordless sudo commands.
The command syntax and output remain the same.

Run `sudo show muxcable debugdumpregisters <port> [option] [--json]` as an
administrator in either Redis mode. The default vendor register dump can clear
hardware status registers.

**show muxcable status**

This command displays all the status of either all the ports which are connected to muxcable or any individual port selected by the user. The resultant table or json output will show the current status of muxcable on the port (auto/active) and also the health of the muxcable.

- Usage:
  ```
  show muxcable status [OPTIONS] [PORT]
  ```

While displaying the muxcable status, users can configure the following fields

- PORT     optional - Port name should be a valid port
- --json   optional - -- option to display the result in json format. By default output will be in tabular format.

With no optional argument, all the ports muxcable status will be displayed in tabular form, or user can pass --json option to display in json format

- Example:
    ```
      admin@sonic:~$ show muxcable status
      PORT        STATUS    HEALTH
      ----------  --------  --------
      Ethernet32  active    HEALTHY
      Ethernet0   auto      HEALTHY
    ```
    ```
      admin@sonic:~$ show muxcable status --json
    ```
    ```json
           {
               "MUX_CABLE": {
                     "Ethernet32": {
                         "STATUS": "active",
                         "HEALTH": "HEALTHY"
                    },
                    "Ethernet0": {
                          "STATUS": "auto",
                          "HEALTH": "HEALTHY"
                     }
                }
           }

    ```
    ```
      admin@sonic:~$ show muxcable status Ethernet0
      PORT       STATUS    HEALTH
      ---------  --------  --------
      Ethernet0  auto      HEALTHY
    ```
    ```
      admin@sonic:~$ show muxcable status Ethernet0 --json
    ```
    ```json
           {
                "MUX_CABLE": {
                    "Ethernet0": {
                         "STATUS": "auto",
                         "HEALTH": "HEALTHY"
                     }
                }
          }
    ```

**show muxcable config**

This command displays all the configurations of either all the ports which are connected to muxcable or any individual port selected by the user. The resultant table or json output will show the current configurations of muxcable on the port(active/standby) and also the ipv4 and ipv6 address of the port as well as peer TOR ip address with the hostname.

- Usage:
  ```
  show muxcable config [OPTIONS] [PORT]
  ```

With no optional argument, all the ports muxcable configuration will be displayed in tabular form
While displaying the muxcable configuration, users can configure the following fields

- PORT   optional - Port name should be a valid port
- --json optional -  option to display the result in json format. By default output will be in tabular format.

- Example:
    ```
        admin@sonic:~$ show muxcable config
        SWITCH_NAME    PEER_TOR
        -------------  ----------
        sonic          10.1.1.1
        port       state    ipv4      ipv6
        ---------  -------  --------  --------
        Ethernet0  active  10.1.1.1  fc00::75
    ```
    ```
        admin@sonic:~$ show muxcable config --json
    ```
    ```json
	{
            "MUX_CABLE": {
                "PEER_TOR": "10.1.1.1",
                "PORTS": {
                    "Ethernet0": {
                        "STATE": "active",
                        "SERVER": {
                            "IPv4": "10.1.1.1",
                            "IPv6": "fc00::75"
                         }
                     }
                 }
             }
        }
    ```
    ```
        admin@sonic:~$ show muxcable config Ethernet0
        SWITCH_NAME    PEER_TOR
        -------------  ----------
        sonic          10.1.1.1
        port       state    ipv4      ipv6
        ---------  -------  --------  --------
        Ethernet0  active  10.1.1.1  fc00::75
    ```
    ```
        admin@sonic:~$ show muxcable config Ethernet0 --json
    ```
    ```json
           {
              "MUX_CABLE": {
                  "PORTS": {
                       "Ethernet0": {
                           "STATE": "active",
                           "SERVER": {
                                "IPv4": "10.1.1.1",
                                "IPv6": "fc00::75"
                            }
                        }
                    }
               }
          }
    ```

**show muxcable ber-info**

This command displays the ber(Bit error rate) of the port user provides on the target user provides. The target provided as an integer corresponds to actual target as.
0 -> local
1 -> tor 1
2 -> tor 2
3 -> nic

- Usage:
  ```
  Usage: show muxcable ber-info [OPTIONS] PORT TARGET
  ```


- PORT   required - Port number should be a valid port
- TARGET required - the actual target to get the ber info of.

- Example:
    ```
        admin@sonic:~$ show muxcable ber-info 1 1
        Lane1    Lane2
        -------  -------
        0       0
    ```

**show muxcable ber-info**

This command displays the eye info in mv(milli volts) of the port user provides on the target user provides. The target provided as an integer corresponds to actual target as.
0 -> local
1 -> tor 1
2 -> tor 2
3 -> nic

- Usage:
  ```
  Usage: show muxcable eye-info [OPTIONS] PORT TARGET
  ```

- PORT   required - Port number should be a valid port
- TARGET required - the actual target to get the eye info of.

- Example:
    ```
        admin@sonic:~$ show muxcable ber-info 1 1
        Lane1    Lane2
        -------  -------
        632      622
    ```


**show muxcable health <port>**

This command displays the hardware health of  the Y-cable which are connected to muxcable. The resultant table or json output will show the current hadrware health of the cable as Ok, Not Ok, Unknown.

- Usage:
  ```
  show muxcable health [OPTIONS] [PORT]
  ```

While displaying the muxcable health, users need to provide the following fields

- PORT     required - Port name should be a valid port
- --json   optional - -- option to display the result in json format. By default output will be in tabular format.

-Ok means the cable is healthy

in order to detemine whether the health of the cable is Ok
the following are checked
- the vendor name is correct able to be read
- the FW is correctly loaded for SerDes by reading the appropriate register val
- the Counters for UART are displaying healthy status 
       i.e Error Counters , retry Counters for UART or internal xfer protocols are below a threshold


- Example:
    ```
      admin@sonic:~$ show muxcable health Ethernet4
      PORT       ATTR    HEALTH
      ---------  ------  --------
      Ethernet4  health  Ok
    ```
    ```
      admin@sonic:~$ show muxcable health Ethernet4 --json
    ```
    ```json
           {
               "health": "Ok"
           }

    ```


**show muxcable queueinfo <port>**

This command displays the queue info of  the Y-cable which are connected to muxcable. The resultant table or json output will show the queue info in terms transactions for the UART stats in particular currently relevant to the MCU of the cable.

- Usage:
  ```
  show muxcable queueinfo [OPTIONS] [PORT]
  ```

While displaying the muxcable queueinfo, users need to provide the following fields

- PORT     required - Port name should be a valid port
- --json   optional - -- option to display the result in json format. By default output will be in tabular format.

the result will be displayed like this, each item in the dictionary shows the health of the attribute in the queue
```
"{'VSC': {'r_ptr': 0, 'w_ptr': 0, 'total_count': 0, 'free_count': 0, 'buff_addr': 0, 'node_size': 0}, 'UART1': {'r_ptr': 0, 'w_ptr': 0, 'total_count': 0, 'free_count': 0, 'buff_addr': 209870, 'node_size': 1682183}, 'UART2': {'r_ptr': 13262, 'w_ptr': 3, 'total_count': 0, 'free_count': 0, 'buff_addr': 12, 'node_size': 0}
```

- Example:
    ```
      admin@sonic:~$ show muxcable queueinfo Ethernet0
      PORT       ATTR          VALUE
      ---------  ----------  -------
      Ethernet0  uart_stat1        2
      Ethernet0  uart_stat2        1
    ```
    ```
      admin@sonic:~$ show muxcable queueinfo Ethernet4 --json
    ```
    ```json
           {
               "uart_stat1": "2",
               "uart_stat2": "1",
                 
           }
    ```

**show muxcable operationtime <port>**

This command displays the operationtime of  the Y-cable which are connected to muxcable. The resultant table or json output will show the current operation time of the cable as `hh:mm:ss` format. Operation time means the time since the last time the reseated/reset of the cable is done, and the time would be in the format specified

- Usage:
  ```
  show muxcable operationtime [OPTIONS] [PORT]
  ```

While displaying the muxcable operationtime, users need to provide the following fields

- PORT     required - Port name should be a valid port
- --json   optional - -- option to display the result in json format. By default output will be in tabular format.


- Example:
    ```
      admin@sonic:~$ show muxcable operationtime Ethernet4
      PORT       ATTR            OPERATION_TIME
      ---------  --------------  ----------------
      Ethernet4  operation_time  00:22:22
    ```
    ```
      admin@sonic:~$ show muxcable operationtime Ethernet4 --json
    ```
    ```json
           {
               "operation_time": "00:22:22"
           }
    ```

**show muxcable resetcause <port>**

This command displays the resetcause of  the Y-cable which are connected to muxcable. The resultant table or json output will show the most recent reset cause of the cable as string format.

- Usage:
  ```
  show muxcable resetcause [OPTIONS] [PORT]
  ```

While displaying the muxcable resetcause, users need to provide the following fields

- PORT     required - Port name should be a valid port
- --json   optional - -- option to display the result in json format. By default output will be in tabular format.

the reset cause only records NIC MCU reset status. The NIC MCU will automatically broadcast the reset cause status to each TORs, corresponding values returned
display cold reset if the last reset is cold reset (ex. HW/SW reset, power reset the cable, or reboot the NIC server)
display warm reset if the last reset is warm reset (ex. sudo config mux firmware activate....)
the value is persistent, no clear on read

- Example:
    ```
      admin@sonic:~$ show muxcable resetcause Ethernet4
      PORT       ATTR           RESETCAUSE
      ---------  -----------  ------------
      Ethernet4  reset_cause    warm reset
    ```
    ```
      admin@sonic:~$ show muxcable resetcause Ethernet4 --json
    ```
    ```json
           {
               "reset_cause": "warm reset"
           }
    ```


### Muxcable Config commands


**config muxcable mode**

This command is used for setting the configuration of a muxcable Port/all ports to be active or auto. The user has to enter a port number or else all to make the muxcable config operation on all the ports. Depending on the status of the muxcable port state the resultant output could be OK or INPROGRESS . OK would imply no change on the state, INPROGRESS would mean the toggle is happening in the background.

- Usage:
  ```
  config muxcable mode [OPTIONS] <operation_status> <port_name>
  ```

While configuring the muxcable, users needs to configure the following fields for the operation

- <auto/active> operation_state, permitted operation to be configured which can only be auto or active
- PORT   optional - Port name should be a valid port
-  --json optional -  option to display the result in json format. By default output will be in tabular format.


- Example:
    ```
        admin@sonic:~$ sudo config muxcable  mode active Ethernet0
        port       state
        ---------  -------
        Ethernet0  OK
    ```
    ```
        admin@sonic:~$ sudo config muxcable  mode --json active Ethernet0
    ```
    ```json
           {
               "Ethernet0": "OK"
           }
    ```
    ```
        admin@sonic:~$ sudo config muxcable  mode active all
        port        state
        ----------  ----------
        Ethernet0   OK
        Ethernet32  INPROGRESS
    ```
    ```
        admin@sonic:~$ sudo config muxcable  mode active all --json
    ```
    ```json
           {
                "Ethernet32": "INPROGRESS",
                "Ethernet0": "OK"
           }
    ```
**config muxcable prbs enable/disable**

This command is used for setting the configuration and enable/diable of prbs on a port user provides. While enabling in addition to port the user also needs to provides the target, prbs mode and lane map on which the user intends to run prbs on. The target reflects where the enable/dsiable will happen.

- Usage:
  ```
  config muxcable prbs enable [OPTIONS] PORT TARGET MODE_VALUE LANE_MAP
  config muxcable prbs disable [OPTIONS] PORT TARGET
  ```

While configuring the muxcable, users needs to configure the following fields for the operation

- PORT   required - Port number should be a valid port
- TARGET  required - the actual target to run the prbs on
                         0 -> local side,
                         1 -> TOR 1
                         2 -> TOR 2
                         3 -> NIC
- MODE_VALUE  required - the mode/type for configuring the PRBS mode.
             0x00 = PRBS 9, 0x01 = PRBS 15, 0x02 = PRBS 23, 0x03 = PRBS 31
- LANE_MAP  required - an integer representing the lane_map to be run PRBS on
             0bit for lane 0, 1bit for lane1 and so on.
             for example 3 -> 0b'0011 , means running on lane0 and lane1
- Example:
    ```
        admin@sonic:~$ sudo config muxcable prbs enable 1 1 3 3
        PRBS config sucessful
        admin@sonic:~$  sudo config muxcable prbs disable 1 0
        PRBS disable sucessful
    ```

**config muxcable loopback enable/disable**

This command is used for setting the configuration and enable/disable of loopback on a port user provides. While enabling in addition to port the user also needs to provides the target and lane map on which the user intends to run loopback on. The target reflects where the enable/dsiable will happen.

- Usage:
  ```
  config muxcable loopback enable [OPTIONS] PORT TARGET LANE_MAP
  config muxcable loopback disable [OPTIONS] PORT TARGET
  ```

While configuring the muxcable, users needs to configure the following fields for the operation

- PORT   required - Port number should be a valid port
- TARGET  required - the actual target to run the loopback on
                         0 -> local side,
                         1 -> TOR 1
                         2 -> TOR 2
                         3 -> NIC
- LANE_MAP  required - an integer representing the lane_map to be run loopback on
             0bit for lane 0, 1bit for lane1 and so on.
             for example 3 -> 0b'0011 , means running on lane0 and lane1

- Example:
    ```
        admin@sonic:~$ sudo config muxcable loopback enable 1 1 3
        loopback config sucessful
        admin@sonic:~$  sudo config muxcable loopback disable 1 0
        loopback disable sucessfull
    ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#muxcable)

## Mirroring

### Mirroring Show commands

**show mirror_session**

This command displays all the mirror sessions that are configured.

- Usage:
  ```
  show mirror_session
  ```

- Example:
  ```
  admin@sonic:~$ show mirror_session
  ERSPAN Sessions
  Name       Status    SRC IP     DST IP    GRE    DSCP    TTL    Queue    Monitor Port    SRC Port    Direction    Label    Policer
  ---------  --------  ---------  --------  -----  ------  -----  -------  --------------  ----------  -----------  -------  ---------
  everflow0  active    10.1.0.32  10.0.0.7

  SPAN Sessions
  Name    Status    DST Port    SRC Port       Direction    Queue    Label    Policer
  ------  --------  ----------  -------------  -----------  -------  -------  ---------
  port0   active    Ethernet0   PortChannel10  rx
  ```

### Mirroring Config commands

**config mirror_session**

This command is used to add or remove mirroring sessions. Mirror session is identified by "session_name".
This command supports configuring both SPAN/ERSPAN sessions.
In SPAN user can configure mirroring of list of source ports/LAG to destination port in ingress/egress/both directions.
In ERSPAN user can configure mirroring of list of source ports/LAG to a destination IP.
The ERSPAN tunnel endpoints must be two IPv4 addresses or two IPv6 addresses. Specify host addresses without a prefix length or zone identifier.
Both SPAN/ERSPAN support ACL based mirroring and can be used in ACL configurations.

While adding a new ERSPAN session, users need to configure the following fields that are used while forwarding the mirrored packets.

1) source IP address,
2) destination IP address,
3) DSCP (QoS) value with which mirrored packets are forwarded
4) TTL value
5) optional - GRE Type in case if user wants to send the packet via GRE tunnel. GRE type could be anything; it could also be left as empty; by default, it is 0x8949 for Mellanox; and 0x88be for the rest of the chips.
6) optional - Queue in which packets shall be sent out of the device. Valid values 0 to 7 for most of the devices. Users need to know their device and the number of queues supported in that device.
7) optional - Policer which will be used to control the rate at which frames are mirrored.
8) optional - List of source ports which can have both Ethernet and LAG ports.
9) optional - Direction - Mirror session direction when configured along with Source port. (Supported rx/tx/both. default direction is both)
10) optional - Stable mirror-session label used across warm reboot. Valid values contain 1 to 31 letters, digits, underscores, or hyphens. The option is rejected unless STATE_DB `SWITCH_CAPABILITY|switch` `MIRROR_SESSION_LABEL_CAPABLE` is `true`.

Configure sampling rate and optional truncation using `config mirror_session sample add`.
These settings are stored in `PORT_MIRROR_SAMPLE`, separately from the ERSPAN export session.

- Usage:
  ```
  config mirror_session erspan add <session_name> <src_ip> <dst_ip> <dscp> <ttl> [gre_type] [queue] [source-port-list] [direction] [--label <label>] [--policer <policer_name>]
  ```

  The following command is also supported to be backward compatible.
  This command will be deprecated in future releases.
  ```
  config mirror_session add <session_name> <src_ip> <dst_ip> <dscp> <ttl> [gre_type] [queue] [--label <label>] [--policer <policer_name>]
  ```

- Example:
  ```
  root@T1-2:~# config mirror_session add mrr_legacy 1.2.3.4 20.21.22.23 8 100 0x6558 0
  root@T1-2:~# show mirror_session
  Name        Status    SRC IP    DST IP       GRE       DSCP    TTL    Queue  Monitor Port    SRC Port    Direction    Label    Policer
  ----------  --------  --------  -----------  ------  ------  -----  -------  --------------  ----------  -----------  -------  ---------
  mrr_legacy  inactive  1.2.3.4   20.21.22.23  0x6558       8    100        0


  root@T1-2:~# config mirror_session erspan add mrr_abcd 1.2.3.4 20.21.22.23 8 100 0x6558 0 --label erspan_label
  root@T1-2:~# show mirror_session
  Name      Status    SRC IP    DST IP       GRE       DSCP    TTL    Queue  Monitor Port    SRC Port    Direction    Label         Policer
  --------  --------  --------  -----------  ------  ------  -----  -------  --------------  ----------  -----------  ------------  ---------
  mrr_abcd  inactive  1.2.3.4   20.21.22.23  0x6558       8    100        0                                           erspan_label
  root@T1-2:~#

  root@T1-2:~# config mirror_session erspan add mrr_port 1.2.3.4 20.21.22.23 8 100 0x6558 0 Ethernet0
  root@T1-2:~# show mirror_session
  Name      Status    SRC IP    DST IP       GRE       DSCP    TTL    Queue  Monitor Port    SRC Port    Direction    Label    Policer
  --------  --------  --------  -----------  ------  ------  -----  -------  --------------  ----------  -----------  -------  ---------
  mrr_port  inactive  1.2.3.4   20.21.22.23  0x6558       8    100        0                  Ethernet0   both
  root@T1-2:~#
  ```

  Example with IPv6 tunnel endpoints:
  ```
  config mirror_session erspan add mrr_v6 2001:db8::1 2001:db8::2 8 64 0x8949
  ```

While adding a new SPAN session, users need to configure the following fields that are used while forwarding the mirrored packets.
1) destination port,
2) optional - List of source ports- List of source ports which can have both Ethernet and LAG ports.
3) optional - Direction - Mirror session direction when configured along with Source port. (Supported rx/tx/both. default direction is both)
4) optional - Queue in which packets shall be sent out of the device. Valid values 0 to 7 for most of the devices. Users need to know their device and the number of queues supported in that device.
5) optional - Policer which will be used to control the rate at which frames are mirrored.
6) optional - Stable mirror-session label used across warm reboot. Valid values contain 1 to 31 letters, digits, underscores, or hyphens. The option is rejected unless STATE_DB `SWITCH_CAPABILITY|switch` `MIRROR_SESSION_LABEL_CAPABLE` is `true`.

- Usage:
  ```
  config mirror_session span add <session_name> <dst_port> [source-port-list] [direction] [queue] [--label <label>] [--policer <policer_name>]
  ```

- Example:
  ```
  root@T1-2:~# config mirror_session span add port0 Ethernet0 Ethernet4,PortChannel001,Ethernet8 --label span_label
  root@T1-2:~# show mirror_session
  Name    Status    DST Port    SRC Port                           Direction    Queue    Label       Policer
  ------  --------  ----------  ---------------------------------  -----------  -------  ----------  ---------
  port0   active    Ethernet0   Ethernet4,PortChannel10,Ethernet8  both                  span_label
  root@T1-2:~#
  ```

**config mirror_session hwsflow**

The ASIC builds and sends the sFlow datagrams of an HWSFLOW session. The session sets
the collector, the sample rate and the truncate size. Bind source ports with
`config mirror_session sample add`.

- Usage:
  ```
  config mirror_session hwsflow add <session_name> <src_ip> <dst_ip> <dscp> <ttl> --sample_rate <N> [--truncate_size <bytes>] [--udp_src_port <port>] [--udp_dst_port <port>]
  ```

1) source IP address. It is also the agent address in the sFlow datagram.
2) destination IP address of the collector.
3) DSCP value of the datagrams.
4) TTL value of the datagrams.
5) Sample rate - Required. All bindings of the session sample one in every N packets. Valid range: 2..4294967295.
6) optional - Truncate size in bytes. Valid range: 64..9216. Default: 128.
7) optional - UDP source port of the datagrams. Default: 6343.
8) optional - UDP destination port of the datagrams. Default: 6343.

- Example:
  ```
  config mirror_session hwsflow add hws0 10.1.0.32 10.0.0.3 8 64 --sample_rate 1024 --truncate_size 128
  config mirror_session sample add hws0 Ethernet0,PortChannel1001 rx
  ```

- An HWSFLOW session is not supported as an ACL mirror action.
- HWSFLOW bindings and `SFLOW|global` cannot be configured together.
- Where the ASIC samples at the PortChannel, bind the PortChannel and not its member ports.
- To change the sample rate or the truncate size, remove the bindings and the session,
  then add them again.

`show mirror_session` lists HWSFLOW sessions in their own table when at least one exists:

```text
HWSFLOW Sessions
Name    Status    SRC IP     DST IP      DSCP    TTL    UDP SRC Port    UDP DST Port    Sample Rate  Truncate Size    Monitor Port
------  --------  ---------  --------  ------  -----  --------------  --------------  -------------  ---------------  --------------
hws0    active    10.1.0.32  10.0.0.3       8     64            6343            6343           1024  128              Ethernet8
```

**config mirror_session sample**

Create a destination-only ERSPAN export (no source port), then bind a front-panel
Ethernet port or a PortChannel:

```text
config mirror_session erspan add export1 10.0.0.1 10.0.0.2 8 64
config mirror_session sample add export1 Ethernet0 both --sample_rate 5000 --truncate_size 128
config mirror_session sample add export1 PortChannel1001 rx --sample_rate 1000 --disabled
config mirror_session sample enable export1 PortChannel1001 rx
config mirror_session sample disable export1 Ethernet0 both
show mirror_session sample
config mirror_session sample remove export1 Ethernet0 both
```

While adding sampled bindings, users need to configure the following fields:

1) Session name - An existing ERSPAN/HWSFLOW export session without source port configuration.
2) Source port list - One or more front-panel Ethernet ports or PortChannels, separated by commas.
3) Direction - Mirror session direction for the specified source ports. (Supported rx/tx/both)
4) Sample rate - Sampling rate shared by the specified sources. Valid range: 2..4294967295. Required for an ERSPAN session.
5) optional - Truncate size in bytes. Valid range: 64..9216. When omitted, no truncation is requested.
6) optional - Disabled. Create bindings with admin_state down instead of the CLI default up.

- Usage:
  ```
  config mirror_session sample add <session_name> <source-port-list> <direction> [--sample_rate <N>] [--truncate_size <bytes>] [--disabled]
  config mirror_session sample remove <session_name> <source-port-list> <direction>
  config mirror_session sample enable <session_name> <source-port-list> <direction>
  config mirror_session sample disable <session_name> <source-port-list> <direction>
  ```

- `--sample_rate` is required for an ERSPAN session, in range 2..4294967295. Zero and one are invalid.
- A binding on an HWSFLOW session takes neither `--sample_rate` nor `--truncate_size`.
  `show mirror_session sample` reports the rate and the truncate size of its session.
- All sources in `<source-port-list>` (for example, `Ethernet0,Ethernet4`) receive the same policy.
  Each source/direction is stored as a separate entry; a list is never stored in a key.
  Empty list elements, duplicate sources after alias resolution, and overlapping
  PortChannel/member sources within the request are rejected.
- `add` (including `--disabled`) and `enable` reject internal ports such as `Ethernet-IB0`
  and `Ethernet-Rec0`, even when specified by alias. Existing bindings on these ports
  can still be disabled or removed.
- `--truncate_size` is optional, in range 64..9216. Omit it for no truncation.
- Bindings default to `admin_state=up`; `--disabled` stores `down`.
- `enable` and `disable` update only `admin_state` on existing bindings, preserving
  their sampling policy and export reference. Repeating the same state is a no-op.
  Every selected binding must exist and reference the specified session; `both`
  requires both directional entries. All targets are checked before any writes.
  Policy changes still require removing and recreating the binding. Disabled
  bindings remain mutually exclusive with explicit `SFLOW|global` configuration
  in the same namespace.
- `both` creates separate `rx` and `tx` entries. Both are checked before writes;
  duplicate keys and overlapping PortChannel/member ownership are rejected.
- PortChannels are stored as logical bindings, not expanded into member entries.
- A binding must reference an existing ERSPAN or HWSFLOW session without a `src_port` field.
- Removal checks references before deleting. `both` removes whichever matching
  directional entries exist, but rejects any mismatched reference without deletion.
  Every requested source must have at least one matching entry in the selected
  direction(s), otherwise nothing is deleted.
- All requested sources are resolved and checked for references, conflicts, and
  applicable capabilities before writes. With YANG validation enabled, bindings
  are submitted in one GCU patch per namespace. Cross-namespace writes are sequential,
  not an atomic transaction.
- Remove and re-add a binding to change its policy. Removing bindings retains the
  export; export deletion is rejected while sampled or ACL references remain.
- Explicit `SFLOW|global` configuration and sampled bindings are mutually exclusive
  within each namespace, even when disabled. This CLI/GCU validation checks CONFIG_DB
  only; accepting a configuration does not guarantee that SWSS can program it.
  Global sFlow commands (including `disable`,
  polling interval, sample direction, drop monitor limit and agent ID) reject writes
  while bindings exist in the database they update. The global sFlow CLI updates the
  host database. Disabling sFlow does not remove its global configuration; remove
  that configuration, for example with a valid GCU patch, before adding bindings
  in the same namespace.
  SFLOW_SESSION and collector configuration alone do not trigger this exclusion.
  Sample add/remove/enable/disable and sFlow global writers share `/etc/sonic/sampling.lock`
  across their conflict checks and writes in all affected namespaces. If another
  protected command holds the lock, the command fails before changing configuration
  and can be retried. GCU operations and direct Redis writes do not take this lock.
- **SWSS limitation:** Namespace-local validation accepts `SFLOW|global` in one
  namespace and sampled bindings in another, but current SWSS does not support
  running these modes together across the chassis. With global DB configuration
  loaded, `orchagent` scans all namespaces, detects this as a sampling-mode conflict,
  and refuses to program sampled bindings. Do not deploy mixed modes across namespaces.
- **Switching modes:** A successful GCU patch updates CONFIG_DB; even an atomic patch
  that removes one mode and adds the other does not switch the running `orchagent`
  to the new mode. Remove the old mode's configuration first, including disabled
  `PORT_MIRROR_SAMPLE` bindings when leaving sampled ERSPAN, or sFlow configuration
  including `SFLOW|global` when leaving sFlow. Wait for `orchagent` to detach the old
  sampling resources from the affected ports and remove its SamplePacket objects,
  restart `orchagent`, and only then configure the new mode.
- Run GCU apply-patch, replace and rollback with exclusive access to sampling configuration.
  Concurrent sampling updates through other CLI commands, GCU operations or direct
  Redis writes are unsupported: they can invalidate the configuration snapshot
  after conflict validation and leave conflicting modes in the same namespace.
  Per-namespace validation is not a concurrency guarantee for GCU operations.

`show mirror_session sample` reports configuration, one row per source/direction:

```text
Sampled Mirror Bindings
Source Port      Direction    Mirror Session    Admin State      Sample Rate  Truncate Size
---------------  -----------  ----------------  -------------  -------------  ---------------
Ethernet0        rx           export1           up                      5000  128
Ethernet0        tx           export1           up                      5000  128
PortChannel1001  rx           export1           down                    1000  Disabled
```

Multi-ASIC output includes a Namespace column. The `sample` argument selects this
binding display; use `show mirror_session --session-name sample` to inspect an existing export
whose name is literally `sample`. Plain `show mirror_session` retains the existing
session display. Capability checks reject explicit unsupported sampling directions
or truncation. Absent capability fields are tolerated for older images;
STATE_DB access failures are reported before writing configuration.

Go Back To [Beginning of the document](#) or [Beginning of this section](#mirroring)

## MMU

### MMU Show commands

This subsection explains how to display switch Memory Management Unit (MMU) configuration.

**show mmu**

This command displays MMU configuration.

- Usage:
  ```bash
  show mmu [OPTIONS]
  ```

- Options:
  - _-n,--namespace_: namespace name or all
  - _-vv,--verbose_: enable verbose output

- Example:
  ```bash
  admin@sonic:~$ show mmu
  Pool: ingress_lossless_pool
  ----  --------
  xoff  4194112
  type  ingress
  mode  dynamic
  size  10875072
  ----  --------

  Pool: egress_lossless_pool
  ----  --------
  type  egress
  mode  static
  size  15982720
  ----  --------

  Pool: egress_lossy_pool
  ----  -------
  type  egress
  mode  dynamic
  size  9243812
  ----  -------

  Profile: egress_lossy_profile
  ----------  -------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL|egress_lossy_pool]
  size        1518
  ----------  -------------------------------

  Profile: pg_lossless_100000_300m_profile
  ----------  -----------------------------------
  xon_offset  2288
  dynamic_th  -3
  xon         2288
  xoff        268736
  pool        [BUFFER_POOL|ingress_lossless_pool]
  size        1248
  ----------  -----------------------------------

  Profile: egress_lossless_profile
  ---------  ----------------------------------
  static_th  3995680
  pool       [BUFFER_POOL|egress_lossless_pool]
  size       1518
  ---------  ----------------------------------

  Profile: pg_lossless_100000_40m_profile
  ----------  -----------------------------------
  xon_offset  2288
  dynamic_th  -3
  xon         2288
  xoff        177632
  pool        [BUFFER_POOL|ingress_lossless_pool]
  size        1248
  ----------  -----------------------------------

  Profile: ingress_lossy_profile
  ----------  -----------------------------------
  dynamic_th  3
  pool        [BUFFER_POOL|ingress_lossless_pool]
  size        0
  ----------  -----------------------------------

  Profile: pg_lossless_40000_40m_profile
  ----------  -----------------------------------
  xon_offset  2288
  dynamic_th  -3
  xon         2288
  xoff        71552
  pool        [BUFFER_POOL|ingress_lossless_pool]
  size        1248
  ----------  -----------------------------------

  Profile: q_lossy_profile
  ---------------------  -----------------
  packet_discard_action  drop
  dynamic_th             0
  pool                   egress_lossy_pool
  size                   0
  ---------------------  -----------------
  ```

### MMU Config commands

This subsection explains how to configure switch Memory Management Unit (MMU).

**config mmu**

This command is used to manage switch MMU configuration.

- Usage:
  ```bash
  config mmu [OPTIONS]
  ```

- Options:
  - _-p_: profile name
  - _-a_: set alpha for profile type dynamic
  - _-s_: set staticth for profile type static
  - _-t_: set packet trimming eligibility
  - _-n,--namespace_: namespace name or all
  - _-vv,--verbose_: enable verbose output

- Examples:
  ```bash
  config mmu -p alpha_profile -a 2
  config mmu -p ingress_lossless_profile -s 12121215
  config mmu -p q_lossy_profile -t on
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#mmu)

## NAT

### NAT Show commands

**show nat config**

This command displays the NAT configuration.

- Usage:
  ```
  show nat config [static | pool | bindings | globalvalues | zones]
  ```

With no optional arguments, the whole NAT configuration is displayed.

- Example:
  ```
  admin@sonic:~$ show nat config static

  Nat Type  IP Protocol Global IP      Global L4 Port  Local IP       Local L4 Port  Twice-Nat Id
  --------  ----------- ------------   --------------  -------------  -------------  ------------
  dnat      all         65.55.45.5     ---             10.0.0.1       ---            ---
  dnat      all         65.55.45.6     ---             10.0.0.2       ---            ---
  dnat      tcp         65.55.45.7     2000            20.0.0.1       4500           1
  snat      tcp         20.0.0.2       4000            65.55.45.8     1030           1

  admin@sonic:~$ show nat config pool

  Pool Name      Global IP Range             Global L4 Port Range
  ------------   -------------------------   --------------------
  Pool1          65.55.45.5                  1024-65535
  Pool2          65.55.45.6-65.55.45.8       ---
  Pool3          65.55.45.10-65.55.45.15     500-1000

  admin@sonic:~$ show nat config bindings

  Binding Name   Pool Name      Access-List    Nat Type  Twice-Nat Id
  ------------   ------------   ------------   --------  ------------
  Bind1          Pool1          ---            snat      ---
  Bind2          Pool2          1              snat      1
  Bind3          Pool3          2              snat      --

  admin@sonic:~$ show nat config globalvalues

  Admin Mode     : enabled
  Global Timeout : 600 secs
  TCP Timeout    : 86400 secs
  UDP Timeout    : 300 secs

  admin@sonic:~$ show nat config zones

  Port       Zone
  ----       ----
  Ethernet2  0
  Vlan100    1
  ```

**show nat statistics**

This command displays the NAT translation statistics for each entry.

- Usage:
  ```
  show nat statistics
  ```

- Example:
  ```
  admin@sonic:~$ show nat statistics

  Protocol Source           Destination          Packets          Bytes
  -------- ---------        --------------       -------------    -------------
  all      10.0.0.1         ---                            802          1009280
  all      10.0.0.2         ---                             23             5590
  tcp      20.0.0.1:4500    ---                            110            12460
  udp      20.0.0.1:4000    ---                           1156           789028
  tcp      20.0.0.1:6000    ---                             30            34800
  tcp      20.0.0.1:5000    65.55.42.1:2000                128           110204
  tcp      20.0.0.1:5500    65.55.42.1:2000                  8             3806
  ```

**show nat translations**

This command displays the NAT translation entries.

- Usage:
  ```
  show nat translations [count]
  ```
Giving the optional count argument displays only the details about the number of translation entries.
- Example:
  ```
  admin@sonic:~$ show nat translations

  Static NAT Entries        ................. 4
  Static NAPT Entries       ................. 2
  Dynamic NAT Entries       ................. 0
  Dynamic NAPT Entries      ................. 4
  Static Twice NAT Entries  ................. 0
  Static Twice NAPT Entries ................. 4
  Dynamic Twice NAT Entries  ................ 0
  Dynamic Twice NAPT Entries ................ 0
  Total SNAT/SNAPT Entries   ................ 9
  Total DNAT/DNAPT Entries   ................ 9
  Total Entries              ................ 14

  Protocol Source           Destination       Translated Source  Translated Destination
  -------- ---------        --------------    -----------------  ----------------------
  all      10.0.0.1         ---               65.55.42.2         ---
  all      ---              65.55.42.2        ---                10.0.0.1
  all      10.0.0.2         ---               65.55.42.3         ---
  all      ---              65.55.42.3        ---                10.0.0.2
  tcp      20.0.0.1:4500    ---               65.55.42.1:2000    ---
  tcp      ---              65.55.42.1:2000   ---                20.0.0.1:4500
  udp      20.0.0.1:4000    ---               65.55.42.1:1030    ---
  udp      ---              65.55.42.1:1030   ---                20.0.0.1:4000
  tcp      20.0.0.1:6000    ---               65.55.42.1:1024    ---
  tcp      ---              65.55.42.1:1024   ---                20.0.0.1:6000
  tcp      20.0.0.1:5000    65.55.42.1:2000   65.55.42.1:1025    20.0.0.1:4500
  tcp      20.0.0.1:4500    65.55.42.1:1025   65.55.42.1:2000    20.0.0.1:5000
  tcp      20.0.0.1:5500    65.55.42.1:2000   65.55.42.1:1026    20.0.0.1:4500
  tcp      20.0.0.1:4500    65.55.42.1:1026   65.55.42.1:2000    20.0.0.1:5500

  admin@sonic:~$ show nat translations count

  Static NAT Entries        ................. 4
  Static NAPT Entries       ................. 2
  Dynamic NAT Entries       ................. 0
  Dynamic NAPT Entries      ................. 4
  Static Twice NAT Entries  ................. 0
  Static Twice NAPT Entries ................. 4
  Dynamic Twice NAT Entries  ................ 0
  Dynamic Twice NAPT Entries ................ 0
  Total SNAT/SNAPT Entries   ................ 9
  Total DNAT/DNAPT Entries   ................ 9
  Total Entries              ................ 14
  ```

### NAT Config commands

**config nat add static**

This command is used to add a static NAT or NAPT entry.
When configuring the Static NAT entry, user has to specify the following fields with 'basic' keyword.

1. Global IP address,
2. Local IP address,
3. NAT type (snat / dnat) to be applied on the Global IP address. Default value is dnat. This is optinoal argument.
4. Twice NAT Id. This is optional argument used in case of twice nat configuration.

When configuring the Static NAPT entry, user has to specify the following fields.

1. IP protocol type (tcp / udp)
2. Global IP address + Port
3. Local IP address + Port
4. NAT type (snat / dnat) to be applied on the Global IP address + Port. Default value is dnat. This is optional argument.
5. Twicw NAT Id. This is optional argument used in case of twice nat configuration.

- Usage:
  ```
  config nat add static {{basic (global-ip) (local-ip)} | {{tcp | udp} (global-ip) (global-port) (local-ip) (local-port)}} [-nat_type {snat | dnat}] [-twice_nat_id (value)]
  ```

To delete a static NAT or NAPT entry, use the command below. Giving the all argument deletes all the configured static NAT and NAPT entries.
```
config nat remove static {{basic (global-ip) (local-ip)} | {{tcp | udp} (global-ip) (global-port) (local-ip) (local-port)} | all}
```
- Example:
  ```
  admin@sonic:~$ sudo config nat add static basic 65.55.45.1 12.12.12.14 -nat_type dnat
  admin@sonic:~$ sudo config nat add static tcp 65.55.45.2 100 12.12.12.15 200 -nat_type dnat

  admin@sonic:~$ show nat translations

  Static NAT Entries        ................. 2
  Static NAPT Entries       ................. 2
  Dynamic NAT Entries       ................. 0
  Dynamic NAPT Entries      ................. 0
  Static Twice NAT Entries  ................. 0
  Static Twice NAPT Entries ................. 0
  Dynamic Twice NAT Entries  ................ 0
  Dynamic Twice NAPT Entries ................ 0
  Total SNAT/SNAPT Entries   ................ 2
  Total DNAT/DNAPT Entries   ................ 2
  Total Entries              ................ 4

  Protocol Source           Destination       Translated Source  Translated Destination
  -------- ---------        --------------    -----------------  ----------------------
  all      12.12.12.14      ---               65.55.42.1         ---
  all      ---              65.55.42.1        ---                12.12.12.14
  tcp      12.12.12.15:200  ---               65.55.42.2:100     ---
  tcp      ---              65.55.42.2:100    ---                12.12.12.15:200
  ```

**config nat add pool**

This command is used to create a NAT pool used for dynamic Source NAT or NAPT translations.
Pool can be configured in one of the following combinations.

1. Global IP address range (or)
2. Global IP address + L4 port range (or)
3. Global IP address range + L4 port range.

- Usage:
  ```
  config nat add pool (pool-name) (global-ip-range) (global-port-range)
  ```
To delete a NAT pool, use the command. Pool cannot be removed if it is referenced by a NAT binding. Giving the pools argument removes all the configured pools.
```
config nat remove {pool (pool-name) | pools}
```
- Example:
  ```
  admin@sonic:~$ sudo config nat add pool pool1 65.55.45.2-65.55.45.10
  admin@sonic:~$ sudo config nat add pool pool2 65.55.45.3 100-1024

  admin@sonic:~$ show nat config pool

  Pool Name    Global IP Range         Global Port Range
  -----------  ----------------------  -------------------
  pool1        65.55.45.2-65.55.45.10  ---
  pool2        65.55.45.3              100-1024
  ```

**config nat add binding**

This command is used to create a NAT binding between a pool and an ACL. The following fields are needed for configuring the binding.

  1. ACL is an optional argument. If ACL argument is not given, the NAT binding is applicable to match all traffic.
  2. NAT type is an optional argument. Only DNAT type is supoprted for binding.
  3. Twice NAT Id is an optional argument. This Id is used to form a twice nat grouping with the static NAT/NAPT entry configured with the same Id.

- Usage:
  ```
  config nat add binding (binding-name) [(pool-name)] [(acl-name)] [-nat_type {snat | dnat}] [-twice_nat_id (value)]
  ```
To delete a NAT binding, use the command below. Giving the bindings argument removes all the configured bindings.
```
config nat remove {binding (binding-name) | bindings}
```
- Example:
  ```
  admin@sonic:~$ sudo config nat add binding bind1 pool1 acl1
  admin@sonic:~$ sudo config nat add binding bind2 pool2

  admin@sonic:~$ show nat config bindings

  Binding Name    Pool Name    Access-List    Nat Type    Twice-NAT Id
  --------------  -----------  -------------  ----------  --------------
  bind1           pool1        acl1           snat        ---
  bind2           pool2                       snat        ---
  ```

**config nat add interface**

This command is used to configure NAT zone on an L3 interface. Default value of NAT zone on an L3 interface is 0. Valid range of zone values is 0-3.

- Usage:
  ```
  config nat add interface (interface-name) -nat_zone (value)
  ```
To reset the NAT zone on an interface, use the command below. Giving the interfaces argument resets the NAT zone on all the L3 interfaces to 0.
```
config nat remove {interface (interface-name) | interfaces}
```
- Example:
  ```
  admin@sonic:~$ sudo config nat add interface Ethernet28 -nat_zone 1

  admin@sonic:~$ show nat config zones

  Port          Zone
  ----------  ------
  Ethernet0        0
  Ethernet28       1
  Ethernet22       0
  Vlan2091         0
  ```

**config nat set**

This command is used to set the NAT timeout values. Different timeout values can be configured for the NAT entry timeout, NAPT TCP entry timeout, NAPT UDP entry timeout.
Range for Global NAT entry timeout is 300 sec to 432000 sec, default value is 600 sec.
Range for TCP NAT/NAPT entry timeout is 300 sec to 432000 sec, default value is 86400 sec.
Range for UDP NAT/NAPT entry timeout is 120 sec to 600 sec, default value is 300 sec.

- Usage:
  ```
  config nat set {tcp-timeout (value) | timeout (value) | udp-timeout (value)}
  ```
To reset the timeout values to the default values, use the command
```
config nat reset {tcp-timeout | timeout | udp-timeout}
```
- Example:
  ```
  admin@sonic:~$ sudo config nat add set tcp-timeout 3600

  admin@sonic:~$ show nat config globalvalues

  Admin Mode     : enabled
  Global Timeout : 600 secs
  TCP Timeout    : 600 secs
  UDP Timeout    : 300 secs
  ```

**config nat feature**

This command is used to enable or disable the NAT feature.

- Usage:
  ```
  config nat feature {enable | disable}
  ```

- Example:
  ```
  admin@sonic:~$ sudo config nat feature enable
  admin@sonic:~$ sudo config nat feature disable
  ```

### NAT Clear commands

**sonic-clear nat translations**

This command is used to clear the dynamic NAT and NAPT translation entries.

- Usage:
  ```
  sonic-clear nat translations
  ```

**sonic-clear nat statistics**

This command is used to clear the statistics of all the NAT and NAPT entries.

- Usage:
  ```
  sonic-clear nat statistics
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#nat)


## NTP

### NTP show commands

**show ntp**

This command displays a list of NTP peers known to the server as well as a summary of their state.

- Usage:
  ```
  show ntp
  ```

- Example:
  ```
  admin@sonic:~$ show ntp
  synchronised to NTP server (204.2.134.164) at stratum 3
     time correct to within 326797 ms
     polling server every 1024 s

       remote           refid      st t when poll reach   delay   offset  jitter
  ==============================================================================
   23.92.29.245    .XFAC.          16 u    - 1024    0    0.000    0.000   0.000
  *204.2.134.164   46.233.231.73    2 u  916 1024  377    3.079    0.394   0.128
  ```


### NTP Config Commands

This sub-section of commands is used to add or remove the configured NTP servers.

**config ntp add**

This command is used to add a NTP server IP address to the NTP server list.  Note that more that one NTP server IP address can be added in the device.

- Usage:
  ```
  config ntp add <ip_address>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config ntp add 9.9.9.9
  NTP server 9.9.9.9 added to configuration
  ```

**config ntp delete**

This command is used to delete a configured NTP server IP address.

- Usage:
  ```
  config ntp del <ip_address>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config ntp del 9.9.9.9
  NTP server 9.9.9.9 removed from configuration
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#NTP)

## Orchagent

This section explains the orchagent runtime introspection commands.

`orchagent` is the SONiC orchestration agent that processes APPL_DB updates and drives the hardware via SAI. Each Executor in orchagent represents a self-scheduled task (per-table consumers, periodic timers, etc.); the commands below surface how long each task is taking and how long it waits between invocations so operators can identify select-loop starvation without rebuilding orchagent.

### Orchagent show commands

**show orchagent tasks**

This command displays the per-Executor execution-time statistics that orchagent maintains internally. Each row corresponds to one orchagent task (an `Orch` subclass or named periodic). Rows are sorted by total run time descending; ties break by task name.

Ordinary users can run this command without changing its syntax or output.

Columns:

- `TASK` — Executor name.
- `RUN TIME` — `median/q1/q3/max` of per-invocation wall-clock duration, in milliseconds. Median is the headline, Q1/Q3 give spread, max exposes the worst tail.
- `RUNS` — total number of completed invocations.
- `OUTLIERS` — Tukey 1.5×IQR sum (high + low) — invocations whose duration fell outside the bulk of the distribution.
- `SCHED LATENCY` — `median/q1/q3/max` of the gap between when the task finished and when it was next scheduled, in milliseconds. Exposes select-loop starvation.
- `TOTAL` — cumulative `<run>/<sched>` wall-clock spent inside the task vs waiting before it, in milliseconds.

Slots that have never run print `-` in place of the quartet/total values; `RUNS` / `OUTLIERS` remain integers.

The CLI talks to orchagent over two APPL_DB notification channels (`ORCH_TASK_STATS_QUERY` / `ORCH_TASK_STATS_REPLY`); the command exits non-zero with an error message if orchagent does not reply within 10 seconds.

On multi-ASIC platforms orchagent runs per-ASIC, each instance inside its own `asicN` namespace with a separate APPL_DB. By default the command queries every ASIC namespace and aggregates the results into a single table with a leading `ASIC` column identifying the owning namespace. Use `-n/--namespace asicN` to restrict the output to one ASIC. On a single-ASIC platform the `ASIC` column is omitted and the output is unchanged. On a fabric-only supervisor (no route-processing orchagent) the command is a graceful no-op.

- Usage:
  ```
  show orchagent tasks [-n|--namespace <asic_namespace>]
  ```

- Example (single-ASIC):
  ```
  admin@sonic:~$ show orchagent tasks
  TASK         RUN TIME                          RUNS  OUTLIERS  SCHED LATENCY                    TOTAL
               median/q1/q3/max                                  median/q1/q3/max                 run/sched
               (in msec)                                         (in msec)                        (in msec)
  ROUTE_TABLE  1745.53/1391.34/2242.07/3913.36     43         5  1.06/0.41/48.40/1436.01          77619.63/5.04
  ```

- Example (multi-ASIC — all namespaces aggregated, note the leading `ASIC` column):
  ```
  admin@sonic:~$ show orchagent tasks
  ASIC   TASK         RUN TIME                          RUNS  OUTLIERS  SCHED LATENCY                    TOTAL
                      median/q1/q3/max                                  median/q1/q3/max                 run/sched
                      (in msec)                                         (in msec)                        (in msec)
  asic0  ROUTE_TABLE  1745.53/1391.34/2242.07/3913.36     43         5  1.06/0.41/48.40/1436.01          77619.63/5.04
  asic1  ROUTE_TABLE  1502.11/1200.02/1980.55/3401.20     41         3  0.98/0.39/44.10/1201.55          61586.51/4.87
  ```

- Example (multi-ASIC — single namespace):
  ```
  admin@sonic:~$ show orchagent tasks -n asic0
  ASIC   TASK         RUN TIME                          RUNS  OUTLIERS  SCHED LATENCY                    TOTAL
                      median/q1/q3/max                                  median/q1/q3/max                 run/sched
                      (in msec)                                         (in msec)                        (in msec)
  asic0  ROUTE_TABLE  1745.53/1391.34/2242.07/3913.36     43         5  1.06/0.41/48.40/1436.01          77619.63/5.04
  ```

### Orchagent clear commands

**sonic-clear orchagent tasks**

This command resets orchagent's per-Executor execution-time counters in place. Subsequent `show orchagent tasks` output starts accumulating from zero.

On multi-ASIC platforms the counters are reset for every ASIC's orchagent by default (one `OK (asicN)` line per namespace); pass `-n/--namespace asicN` to reset a single ASIC. On a single-ASIC platform the output is a plain `OK`.

- Usage:
  ```
  sonic-clear orchagent tasks [-n|--namespace <asic_namespace>]
  ```

- Example (single-ASIC):
  ```
  admin@sonic:~$ sonic-clear orchagent tasks
  OK
  ```

- Example (multi-ASIC):
  ```
  admin@sonic:~$ sonic-clear orchagent tasks
  OK (asic0)
  OK (asic1)
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#orchagent)

# PFC Watchdog Commands
Detailed description of the PFC Watchdog can be found on [this wiki page](https://github.com/sonic-net/SONiC/wiki/PFC-Watchdog)

When the platform runs the PFC watchdog in hardware (`RECOVERY_MECHANISM` is `HARDWARE` in STATE_DB `PFC_WD_STATE_TABLE|PFC_WD`):
- `config pfcwd start` rejects detection and restoration times outside the range the hardware reports, narrowed to the 100-5000 ms and 100-60000 ms the configuration allows. Without `--restoration-time`, the default of twice the detection time is capped at the hardware maximum. It also rejects an action that differs from the hardware's (`drop` when `--action` is not given) unless no port is configured or the only configured port is being reconfigured, since the hardware uses one action for all ports.
- `config pfcwd stop` is refused while any of the selected queues is stormed.
- `config pfcwd interval` and `config pfcwd big_red_switch` are not supported.
- `config pfcwd start_default` uses 200 ms detection and restoration times on every port, without scaling by port count, and removes a polling interval left by the software watchdog. Like `config pfcwd start`, it is refused when the hardware uses an action other than `drop` and ports are configured.

**config pfcwd start \<arguments\>**

This command starts PFC Watchdog

- Usage:
  ```
  config pfcwd start --action drop all 400 --restoration-time 400
  config pfcwd start --action forward Ethernet0 Ethernet8 400
  config pfcwd start --action drop all 400 --restoration-time 400 --pfc-stat-history
  ```

**config pfcwd stop**

This command stops PFC Watchdog

- Usage:
  ```
  config pfcwd stop
  ```

**config pfcwd interval \<interval_in_ms\>**

This command sets PFC Watchdog counter polling interval (in ms)

- Usage:
  ```
  config pfcwd interval 200
  ```

**config pfcwd counter_poll \<enable/disable\>**

This command enables or disables PFCWD related counters polling

- Usage:
  ```
  config pfcwd counter_poll disable
  ```

**config pfcwd big_red_switch \<enable/disable\>**

This command enables or disables PFCWD's "BIG RED SWITCH"(BRS). After enabling BRS PFC Watchdog will be activated on all ports/queues it is configured for no matter whether the storm was detected or not

- Usage:
  ```
  config pfcwd big_red_switch enable
  ```

**config pfcwd pfc_stat_history \<enable/disable\> \<ports>**

This command enables or disables PFCWD's PFC Historical Statistics estimation. After enabling, PFC Watchdog will be configured to estimate pause transitions, total pause time, and the pause time and timstamp of the most recent pause activity on those ports.

NOTE: The estimation will only be performed on ports the PFCWD has been started on, alternatively use the --pfc-stat-history flag with the `start` command to simultaneously enable history on those ports.

- Usage:
  ```
  config pfcwd pfc_stat_history enable all
  config pfcwd pfc_stat_history disable Ethernet0 Ethernet8
  ```

**config pfcwd start_default**

This command starts PFC Watchdog with the default settings.

- Usage:
  ```
  config pfcwd start_default
  ```

Default values are the following:

   - detection time - 200ms
   - restoration time - 200ms
   - polling interval - 200ms
   - action - 'drop'
   - pfc stat history - disable (a port that already has a setting keeps it)

Additionally if the number of ports the watchdog is enabled on exceeds 32, all times will be multiplied by roughly <num_ports\>/32. Only ports that PFC watchdog is actually configured on are counted, i.e. ports that have `pfc_enable` set in `PORT_QOS_MAP`; ports that are skipped because PFC is not enabled on them do not affect these times.


**show pfcwd config**

This command shows current PFC Watchdog configuration. In hardware mode it prints `Recovery mode: hardware` above the table. `--json` prints the configuration in JSON format, with the recovery mode (on multi-ASIC systems the polling interval and BIG_RED_SWITCH are given per ASIC namespace), and in hardware mode the supported timer ranges and the per-port values and status programmed in hardware.

- Usage:
  ```
  show pfcwd config [--json]
  ```

**show pfcwd stats**

This command shows current PFC Watchdog statistics (storms detected, packets dropped, etc). In hardware mode the RX columns show `N/A`, since the hardware watchdog does not count RX.

- Usage:
  ```
  show pfcwd stats [--history [--count <n>] [--json]] [<queue>|<port> ...]
  ```

  With `--history`, the command lists recent PFC storms, newest first (ordered by detection time; a storm still in progress shows `-` in RESTORED, and a storm whose handling was ended by a swss cold start, such as `config reload`, shows `interrupted`), instead of the cumulative statistics. Without arguments it shows the 5 most recent storms on the switch. Given queues (`Ethernet0:3`) or ports (`Ethernet0`), it shows every stored storm of those queues. `--count <n>` sets the number of storms shown in either case. The storms are read from the STATE_DB table `PFC_WD_STORM_HISTORY`, which has one entry per `<port>|<queue>` in which orchagent keeps the last 10 storms of that queue. Each row gives the queue, the storm number on that queue, detection time, restoration time, duration and the TX/TX-DROP and RX/RX-DROP packet counts of that storm. Storm numbers count from 1 per queue and restart when the queue's history is cleared, which happens when the watchdog is removed from the port (`config pfcwd stop`). `--history` cannot be combined with `-e` or `--check-storm`. Explicitly named queues or ports are shown even when `-d frontend` would filter their port out, matching the precedence of the regular stats. `--json` (valid only with `--history`) prints the same entries as a flat `storms` list in JSON format. Each storm carries the recovery mechanism that handled it, as orchagent recorded it at detection (`software`, `hardware`, or `unknown` for a record that does not carry one); the top-level `recovery_mechanism` is their common value, or `mixed` when the listed storms were handled differently, for example across a recovery mode change or ASICs in different modes.

- Example:
  ```
  admin@sonic:~$ show pfcwd stats --history
        QUEUE    #                     DETECTED                     RESTORED    DURATION(ms)    TX/TX-DROP    RX/RX-DROP
  -----------  ---  ---------------------------  ---------------------------  --------------  ------------  ------------
  Ethernet0:3    1  2025-10-21T03:33:49.123456Z                            -               -           -/-           -/-
  Ethernet4:3    2  2025-10-21T02:26:40.000000Z  2025-10-21T02:26:40.310000Z             310       640/640       512/512
  Ethernet8:4    4  2025-10-21T02:00:00.000000Z  2025-10-21T02:00:00.120000Z             120         80/80         40/40
  Ethernet8:4    3  2025-10-21T01:43:20.000000Z  2025-10-21T01:43:20.150000Z             150       100/100         50/50
  Ethernet4:3    1  2025-10-21T01:26:40.000000Z  2025-10-21T01:26:40.475000Z             475     1200/1200       980/980
  ```

  Timestamps are ISO-8601 UTC with microsecond resolution and record when orchagent observed the detection/restoration, not the hardware's own instant; in hardware mode this trails the ASIC's detection by up to one watchdog scan interval.

Go Back To [Beginning of the document](#) or [Beginning of this section](#pfc-watchdog-commands)

## Platform Component Firmware

### Platform Component Firmware show commands

**show platform firmware status**

This command displays platform components firmware status information.

- Usage:
  ```bash
  show platform firmware status
  ```

- Example:
  ```bash
  admin@sonic:~$ sudo show platform firmware status
  Chassis    Module    Component    Version                  Description
  ---------  --------  -----------  -----------------------  ----------------------------------------
  MSN3800    N/A       ONIE         2020.11-5.2.0022-9600    ONIE - Open Network Install Environment
                      SSD          0202-000                 SSD - Solid-State Drive
                      BIOS         0ACLH004_02.02.008_9600  BIOS - Basic Input/Output System
                      CPLD1        CPLD000120_REV0900       CPLD - Complex Programmable Logic Device
                      CPLD2        CPLD000165_REV0500       CPLD - Complex Programmable Logic Device
                      CPLD3        CPLD000166_REV0300       CPLD - Complex Programmable Logic Device
                      CPLD4        CPLD000167_REV0100       CPLD - Complex Programmable Logic Device
  ```

**show platform firmware updates**

This command displays platform components firmware updates information.

- Usage:
  ```bash
  show platform firmware updates [-i|--image]
  ```

- Options:
  - _-i|--image_: show updates using current/next SONiC image

    Valid values:
    - current
    - next

    Default:
    - current

- Example:
  ```bash
  admin@sonic:~$ sudo show platform firmware updates
  Chassis    Module    Component    Firmware                                    Version (Current/Available)                        Status
  ---------  --------  -----------  ------------------------------------------  -------------------------------------------------  ------------------
  MSN3800    N/A       ONIE         /usr/local/lib/firmware/mellanox/onie.bin   2020.11-5.2.0022-9600 / 2020.11-5.2.0024-9600      update is required
                      SSD          /usr/local/lib/firmware/mellanox/ssd.bin    0202-000 / 0204-000                                update is required
                      BIOS         /usr/local/lib/firmware/mellanox/bios.bin   0ACLH004_02.02.008_9600 / 0ACLH004_02.02.010_9600  update is required
                      CPLD1        /usr/local/lib/firmware/mellanox/cpld.mpfa  CPLD000120_REV0900 / CPLD000120_REV0900            up-to-date
                      CPLD2        /usr/local/lib/firmware/mellanox/cpld.mpfa  CPLD000165_REV0500 / CPLD000165_REV0500            up-to-date
                      CPLD3        /usr/local/lib/firmware/mellanox/cpld.mpfa  CPLD000166_REV0300 / CPLD000166_REV0300            up-to-date
                      CPLD4        /usr/local/lib/firmware/mellanox/cpld.mpfa  CPLD000167_REV0100 / CPLD000167_REV0100            up-to-date
  ```

- Note:
  - current/next values for _-i|--image_ are taken from `sonic-installer list`
  ```bash
  admin@sonic:~$ sudo sonic-installer list
  Current: SONiC-OS-202012.0-fb89c28c9
  Next: SONiC-OS-201911.0-2bec3004e
  Available:
  SONiC-OS-202012.0-fb89c28c9
  SONiC-OS-201911.0-2bec3004e
  ```

**show platform firmware version**

This command displays platform components firmware utility version.

- Usage:
  ```bash
  show platform firmware version
  ```

- Example:
  ```bash
  admin@sonic:~$ show platform firmware version
  fwutil version 2.0.0.0
  ```

### Platform Component Firmware config commands

**config platform firmware install**

This command is used to install a platform component firmware.
Both modular and non modular chassis platforms are supported.

- Usage:
  ```bash
  config platform firmware install chassis component <component_name> fw <fw_path> [-y|--yes]
  config platform firmware install module <module_name> component <component_name> fw <fw_path> [-y|--yes]
  ```

- Options:
  - _-y|--yes_: automatic yes to prompts. Assume "yes" as answer to all prompts and run non-interactively

- Example:
  ```bash
  admin@sonic:~$ sudo config platform firmware install chassis component BIOS fw /usr/local/lib/firmware/mellanox/sn3800/chassis1/bios.bin
  Warning: Immediate cold reboot is required to complete BIOS firmware update.
  New firmware will be installed, continue? [y/N]: y
  Installing firmware:
      /usr/local/lib/firmware/mellanox/sn3800/chassis1/bios.bin

  admin@sonic:~$ sudo config platform firmware install module Module1 component BIOS fw https://www.mellanox.com/fw/sn3800/module1/bios.bin
  Warning: Immediate cold reboot is required to complete BIOS firmware update.
  New firmware will be installed, continue? [y/N]: y
  Downloading firmware:
      [##################################################]  100%
  Installing firmware:
      /tmp/bios.bin
  ```

- Note:
  - <fw_path> can be absolute path or URL

**config platform firmware update**

This command is used to update a platform component firmware from current/next SONiC image.
Both modular and non modular chassis platforms are supported.

FW update requires `platform_components.json` to be created and placed at:
sonic-buildimage/device/<platform_name>/<onie_platform>/platform_components.json

Example:
1. Non modular chassis platform
  ```json
  {
      "chassis": {
          "Chassis1": {
              "component": {
                  "BIOS": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/chassis1/bios.bin",
                      "version": "<bios_version>"
                  },
                  "CPLD": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/chassis1/cpld.bin",
                      "version": "<cpld_version>"
                  },
                  "FPGA": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/chassis1/fpga.bin",
                      "version": "<fpga_version>"
                  }
              }
          }
      }
  }
  ```

2. Modular chassis platform
  ```json
  {
      "chassis": {
          "Chassis1": {
              "component": {
                  "BIOS": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/chassis1/bios.bin",
                      "version": "<bios_version>"
                  },
                  "CPLD": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/chassis1/cpld.bin",
                      "version": "<cpld_version>"
                  },
                  "FPGA": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/chassis1/fpga.bin",
                      "version": "<fpga_version>"
                  }
              }
          }
      },
      "module": {
          "Module1": {
              "component": {
                  "CPLD": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/module1/cpld.bin",
                      "version": "<cpld_version>"
                  },
                  "FPGA": {
                      "firmware": "/usr/local/lib/firmware/<platform_name>/<onie_platform>/module1/fpga.bin",
                      "version": "<fpga_version>"
                  }
              }
          }
      }
  }
  ```

- Usage:
  ```bash
  config platform firmware update chassis component <component_name> fw [-y|--yes] [-f|--force] [-i|--image]
  config platform firmware update module <module_name> component <component_name> fw [-y|--yes] [-f|--force] [-i|--image]
  ```

- Options:
  - _-y|--yes_: automatic yes to prompts. Assume "yes" as answer to all prompts and run non-interactively
  - _-f|--force_: update FW regardless the current version
  - _-i|--image_: update FW using current/next SONiC image

    Valid values:
    - current
    - next

    Default:
    - current

- Example:
  ```bash
  admin@sonic:~$ sudo config platform firmware update chassis component BIOS fw
  Warning: Immediate cold reboot is required to complete BIOS firmware update.
  New firmware will be installed, continue? [y/N]: y
  Updating firmware:
      /usr/local/lib/firmware/mellanox/x86_64-mlnx_msn3800-r0/chassis1/bios.bin

  admin@sonic:~$ sudo config platform firmware update module Module1 component BIOS fw
  Warning: Immediate cold reboot is required to complete BIOS firmware update.
  New firmware will be installed, continue? [y/N]: y
  Updating firmware:
      /usr/local/lib/firmware/mellanox/x86_64-mlnx_msn3800-r0/module1/bios.bin
  ```

- Note:
  - FW update will be disabled if component definition is not provided (e.g., 'BIOS': { })
  - FW version will be read from image if `version` field is not provided
  - current/next values for _-i|--image_ are taken from `sonic-installer list`
  ```bash
  admin@sonic:~$ sudo sonic-installer list
  Current: SONiC-OS-202012.0-fb89c28c9
  Next: SONiC-OS-201911.0-2bec3004e
  Available:
  SONiC-OS-202012.0-fb89c28c9
  SONiC-OS-201911.0-2bec3004e
  ```

### Platform Component Firmware vendor specific behaviour

#### Mellanox

**CPLD update**

On Mellanox platforms CPLD update can be done either for single or for all components at once.
The second approach is preferred. In this case an aggregated `vme` binary is used and
CPLD component can be specified arbitrary.

- Example:
  ```bash
  root@sonic:/home/admin# show platform firmware
  Chassis                 Module    Component    Version                  Description
  ----------------------  --------  -----------  -----------------------  ----------------------------------------
  x86_64-mlnx_msn3800-r0  N/A       BIOS         0ACLH004_02.02.007_9600  BIOS - Basic Input/Output System
                                    CPLD1        CPLD000000_REV0400       CPLD - Complex Programmable Logic Device
                                    CPLD2        CPLD000000_REV0300       CPLD - Complex Programmable Logic Device
                                    CPLD3        CPLD000000_REV0300       CPLD - Complex Programmable Logic Device
                                    CPLD4        CPLD000000_REV0100       CPLD - Complex Programmable Logic Device

  root@sonic:/home/admin# BURN_VME="$(pwd)/FUI000091_Burn_SN3800_CPLD000120_REV0600_CPLD000165_REV0400_CPLD000166_REV0300_CPLD000167_REV0100.vme"
  root@sonic:/home/admin# REFRESH_VME="$(pwd)/FUI000091_Refresh_SN3800_CPLD000120_REV0600_CPLD000165_REV0400_CPLD000166_REV0300_CPLD000167_REV0100.vme"

  root@sonic:/home/admin# config platform firmware install chassis component CPLD1 fw -y ${BURN_VME}
  root@sonic:/home/admin# config platform firmware install chassis component CPLD1 fw -y ${REFRESH_VME}

  root@sonic:/home/admin# show platform firmware
  Chassis                 Module    Component    Version                  Description
  ----------------------  --------  -----------  -----------------------  ----------------------------------------
  x86_64-mlnx_msn3800-r0  N/A       BIOS         0ACLH004_02.02.007_9600  BIOS - Basic Input/Output System
                                    CPLD1        CPLD000000_REV0600       CPLD - Complex Programmable Logic Device
                                    CPLD2        CPLD000000_REV0400       CPLD - Complex Programmable Logic Device
                                    CPLD3        CPLD000000_REV0300       CPLD - Complex Programmable Logic Device
                                    CPLD4        CPLD000000_REV0100       CPLD - Complex Programmable Logic Device
  ```

Note: the update will have the same effect if any of CPLD1/CPLD2/CPLD3/CPLD4 will be used

Go Back To [Beginning of the document](#) or [Beginning of this section](#platform-component-firmware)


## Platform Security UEFI

UEFI Secure Boot key management for PK, KEK, db, and dbx. Design: [SONiC HLD PR 1451](https://github.com/sonic-net/SONiC/pull/1451).

The CLI is apply-only. AUTH2 and ESL files are built on the owner host (`openssl`, `cert-to-efi-sig-list`, `sign-efi-sig-list`). The switch never takes a private key and does not retry a firmware reject. Default backend is efitools (`efi-readvar` / `efi-updatevar`) plus efivarfs. A platform package may replace that backend.

There is no `secureboot enable` / `disable`. Enforcement follows ownership claim and unclaim.

### UEFI show commands

**show platform security uefi status**

Show `SetupMode` and `SecureBoot`.

- Usage:
  ```
  show platform security uefi status
  ```

- Example:
  ```
  admin@sonic:~$ show platform security uefi status
  SetupMode: 0 (User Mode)
  SecureBoot: 1 (enforcing)
  ```

**show platform security uefi variables**

Show PK, KEK, db, and/or dbx via `efi-readvar`. A named variable uses `efi-readvar -v`.

- Usage:
  ```
  show platform security uefi variables [all|pk|kek|db|dbx]
  ```

- Example:
  ```
  admin@sonic:~$ show platform security uefi variables pk
  Variable PK, length 1234
  PK: list 0, type X509
  ```

**show platform security uefi inspect**

Dump AUTH2/ESL layout (EFI_TIME, PKCS#7, certificates or hashes). Does not apply the file. Empty ESL is the unclaim payload.

- Usage:
  ```
  show platform security uefi inspect <file.auth|file.esl>
  ```

**show platform security uefi compare**

Compare the current store to an AUTH2/ESL file. Does not apply the file.

- Usage:
  ```
  show platform security uefi compare [pk|kek|db|dbx] <file.auth|file.esl>
  ```

**show platform security uefi health**

Certificate hygiene warnings (Setup Mode leftover keys, expiry, db/dbx overlap). Firmware may still trust expired certificates.

- Usage:
  ```
  show platform security uefi health
  ```

### UEFI config commands

Writes need `sudo` / config privilege. `-y` skips the confirm prompt.

**config platform security uefi enroll**

Setup Mode enrollment. `kek` / `db` / `dbx` take an unsigned ESL (`efi-updatevar -e`). `pk` takes a self-signed AUTH2 (`efi-updatevar -f`) and is the ownership claim.

- Usage:
  ```
  sudo config platform security uefi enroll [-y] [pk|kek|db|dbx] <file.esl|file.auth>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config platform security uefi enroll -y kek KEK.esl
  admin@sonic:~$ sudo config platform security uefi enroll -y pk PK.auth
  ```

**config platform security uefi append**

User Mode AUTH2 append (`efi-updatevar -a`). The AUTH2 must be built with `sign-efi-sig-list -a`. Revoke is `append dbx`.

- Usage:
  ```
  sudo config platform security uefi append [-y] [pk|kek|db|dbx] <file.auth>
  ```

**config platform security uefi update**

User Mode AUTH2 replace (`efi-updatevar -f`). Certificates omitted from the ESL are removed. `update pk` with a new certificate stays in User Mode.

- Usage:
  ```
  sudo config platform security uefi update [-y] [pk|kek|db|dbx] <file.auth>
  ```

**config platform security uefi unclaim**

Empty-PK AUTH2; returns to Setup Mode. This is not `update pk` with a new certificate.

- Usage:
  ```
  sudo config platform security uefi unclaim [-y] PK.empty.auth
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#platform-security-uefi)


## Platform Specific Commands

### Mellanox Platform Specific Commands

config platform mlnx

This command is valid only on mellanox devices. The sub-commands for "config platform" gets populated only on mellanox platforms. There are no other subcommands on non-Mellanox devices and hence this command appears empty and useless in other platforms. 

The platform mellanox command currently includes no sub command.

Go Back To [Beginning of the document](#) or [Beginning of this section](#platform-specific-commands)


## PortChannels

### PortChannel Show commands

**show interfaces portchannel**

This command displays all the port channels that are configured in the device and its current status.

- Usage:
  ```
  show interfaces portchannel
  ```

- Example:
  ```
  admin@sonic:~$ show interfaces portchannel
  Flags: A - active, I - inactive, Up - up, Dw - Down, N/A - not available, S - selected, D - deselected
    No.  Team Dev       Protocol     Ports
  -----  -------------  -----------  ---------------------------
     24  PortChannel24  LACP(A)(Up)  Ethernet28(S) Ethernet24(S)
     48  PortChannel48  LACP(A)(Up)  Ethernet52(S) Ethernet48(S)
     40  PortChannel40  LACP(A)(Up)  Ethernet44(S) Ethernet40(S)
      0  PortChannel0   LACP(A)(Up)  Ethernet0(S) Ethernet4(S)
      8  PortChannel8   LACP(A)(Up)  Ethernet8(S) Ethernet12(S)
  ```


### PortChannel Config commands

This sub-section explains how to configure the portchannel and its member ports.

**config portchannel**

This command is used to add or delete the portchannel.
It is recommended to use portchannel names in the format "PortChannelxxxx", where "xxxx" is number of 1 to 4 digits. Ex: "PortChannel0002".

NOTE: If users specify any other name like "pc99", command will succeed, but such names are not supported. Such names are not printed properly in the "show interface portchannel" command. It is recommended not to use such names.

When any port is already member of any other portchannel and if user tries to add the same port in some other portchannel (without deleting it from the current portchannel), the command fails internally. But, it does not print any error message. In such cases, remove the member from current portchannel and then add it to new portchannel.

Command takes two optional arguements given below.
1) min-links  - minimum number of links required to bring up the portchannel
2) fallback - true/false. LACP fallback feature can be enabled / disabled.  When it is set to true, only one member port will be selected as active per portchannel during fallback mode. Refer https://github.com/sonic-net/SONiC/blob/master/doc/lag/LACP%20Fallback%20Feature%20for%20SONiC_v0.5.md for more details about fallback feature.
3) fast-rate - true/false, default is false (slow). Option specifying the rate in which we'll ask our link partner to transmit LACPDU packets in 802.3ad mode. slow - request partner to transmit LACPDUs every 30 seconds, fast - request partner to transmit LACPDUs every 1 second. In slow mode 60-90 seconds needed to detect linkdown, in fast mode only 2-3 seconds.

A port channel can be deleted only if it does not have any members or the members are already deleted. When a user tries to delete a port channel and the port channel still has one or more members that exist, the deletion of port channel is blocked. A port channel also cannot be deleted while a `DHCPV4_RELAY` entry uses it as `source_interface`; the error names the command to run first.

- Usage:
  ```
  config portchannel (add | del) <portchannel_name> [--min-links <num_min_links>] [--fallback (true | false)  [--fast-rate (true | false)]
  ```

- Example (Create the portchannel with name "PortChannel0011"):
  ```
  admin@sonic:~$ sudo config portchannel add PortChannel0011
  ```

**config portchannel member**

This command adds or deletes a member port to/from the already created portchannel.

- Usage:
  ```
  config portchannel member (add | del) <portchannel_name> <member_portname>
  ```

- Example (Add interface Ethernet4 as member of the portchannel "PortChannel0011"):
  ```
  admin@sonic:~$ sudo config portchannel member add PortChannel0011 Ethernet4
  ```

### Bridge-port protection

**config portchannel protection**

Configure software bridge-port protection on an existing PortChannel. Physical interfaces and subinterfaces are not supported. Remove protection configuration before deleting the PortChannel.

- Usage:
  ```bash
  config portchannel [-n <namespace>] protection <PortChannel> <setting> <value>
  config portchannel [-n <namespace>] protection <PortChannel> delete
  ```

| Setting | Accepted values | Effective default in this software implementation |
| --- | --- | --- |
| `protection_mode` | `software` | `SOFTWARE` |
| `admin_mode` | `auto`, `primary`, `protection` | `AUTO` |
| `revertive` | `true`, `false` | `false` |
| `wait_to_restore_time_ms` | Integer `0..4294967295`, milliseconds | `0` |

Each command stores the selected field and preserves previously configured fields. Unspecified fields are left absent from CONFIG_DB; the model and SWSS supply their effective defaults. Hardware protection configuration is not supported by this CLI implementation.

`auto` follows aggregate PortChannel operational state. `primary` pins the local path; `protection` requests the backup path. With `auto` and `revertive=true`, restoration waits for a continuous link-up interval of `wait_to_restore_time_ms`; zero means no delay. Updates are accepted while the existing PortChannel is down.

- Example:
  ```bash
  sudo config portchannel protection PortChannel0 protection_mode software
  sudo config portchannel protection PortChannel0 admin_mode auto
  sudo config portchannel protection PortChannel0 revertive true
  sudo config portchannel protection PortChannel0 wait_to_restore_time_ms 5000
  sudo config portchannel protection PortChannel0 delete
  ```

**show bridge-port-protection**

Display protection state from STATE_DB for all protected interfaces or one interface:

```bash
show bridge-port-protection [<PortChannel>] [-n <namespace>] [--verbose]
```

`STATE` is the last confirmed SAI-observed `PRIMARY`/`PROTECTION` path, distinct from configured `ADMIN_MODE`. Before the first valid observation it is shown as an em dash. For software protection, `RECONCILIATION` is `STEADY` only after matching successful readback; otherwise it is `INCONSISTENT`. `LAST_RESYNC` is the latest successful SAI readback time. `--verbose` adds reconciliation timing, arbitration-source and cache diagnostics; hardware-only fields display `n/a` in software mode.

On multi-ASIC systems use the existing PortChannel `-n` option to select the configuration namespace. Show defaults to all front-end namespaces and adds a NAMESPACE column. These options do not establish multi-ASIC feature qualification.

Go Back To [Beginning of the document](#) or [Beginning of this section](#portchannels)

# Packet Trimming

This section explains the various show commands and configuration commands available for users.

### Packet Trimming Show commands

This subsection explains how to display switch trimming configuration.

**show switch-trimming global**

This command displays switch trimming global configuration.

- Usage:
  ```bash
  show switch-trimming global [OPTIONS]
  ```

- Options:
  - _-j,--json_: display in JSON format

- Example:
  ```bash
  admin@sonic:~$ show switch-trimming global
  +-----------------------------+---------+
  | Configuration               | Value   |
  +=============================+=========+
  | Packet trimming size        | 200     |
  +-----------------------------+---------+
  | Packet trimming DSCP value  | 20      |
  +-----------------------------+---------+
  | Packet trimming TC value    | N/A     |
  +-----------------------------+---------+
  | Packet trimming queue index | 2       |
  +-----------------------------+---------+

  admin@sonic:~$ show switch-trimming global --json
  {
      "size": "200",
      "dscp_value": "20",
      "tc_value": "N/A",
      "queue_index": "2"
  }
  ```

### Packet Trimming Config commands

This subsection explains how to configure switch trimming.

**config switch-trimming global**

This command is used to manage switch trimming global configuration.

- Usage:
  ```bash
  config switch-trimming global [OPTIONS]
  ```

- Options:
  - _-s,--size_: size (in bytes) to trim eligible packet
  - _-d,--dscp_: dscp value assigned to a packet after trimming
  - _-t,--tc_: tc value assigned to a packet after trimming
  - _-q,--queue_: queue index to use for transmission of a packet after trimming

- Examples:
  ```bash
  admin@sonic:~$ config switch-trimming global --size '128' --dscp '48' --queue '6'
  admin@sonic:~$ config switch-trimming global --size '128' --dscp '48' --queue 'dynamic'
  admin@sonic:~$ config switch-trimming global --size '128' --dscp 'from-tc' --tc '6' --queue '6'
  admin@sonic:~$ config switch-trimming global --size '128' --dscp 'from-tc' --tc '6' --queue 'dynamic'
  ```

- Note:
  - At least one option must be provided
  - When `--dscp` value is set to `from-tc`, the `--tc` value is used for mapping to DSCP
  - When `--queue` value is set to `dynamic`, the `--dscp` value is used for mapping to the queue

Go Back To [Beginning of the document](#) or [Beginning of this section](#packet-trimming)

## NVGRE

This section explains the various show commands and configuration commands available for users.

### NVGRE show commands

This subsection explains how to display the NVGRE configuration.

**show nvgre-tunnel**

This command displays the NVGRE tunnel configuration.

- Usage:
  ```bash
  show nvgre-tunnel
  ```

- Example:
  ```bash
  admin@sonic:~$ show nvgre-tunnel
  TUNNEL NAME    SRC IP
  -------------  --------
  tunnel_1       10.0.0.1
  ```

**show nvgre-tunnel-map**

This command displays the NVGRE tunnel map configuration.

- Usage:
  ```bash
  show nvgre-tunnel-map
  ```

- Example:
  ```bash
  admin@sonic:~$ show nvgre-tunnel-map
  TUNNEL NAME    TUNNEL MAP NAME    VLAN ID    VSID
  -------------  -----------------  ---------  ------
  tunnel_1       Vlan1000           1000       5000
  tunnel_1       Vlan2000           2000       6000
  ```

### NVGRE config commands

This subsection explains how to configure the NVGRE.

**config nvgre-tunnel**

This command is used to manage the NVGRE tunnel objects.
It supports add/delete operations.

- Usage:
  ```bash
  config nvgre-tunnel add <tunnel-name> --src-ip <source ip address>
  config nvgre-tunnel delete <tunnel-name>
  ```

- Parameters:
  - _tunnel-name_: the name of the NVGRE tunnel
  - _src-ip_: source ip address

- Examples:
  ```bash
  config nvgre-tunnel add 'tunnel_1' --src-ip '10.0.0.1'
  config nvgre-tunnel delete 'tunnel_1'
  ```

**config nvgre-tunnel-map**

This command is used to manage the NVGRE tunnel map objects.
It supports add/delete operations.

- Usage:
  ```bash
  config nvgre-tunnel-map add <tunnel-name> <tunnel-map-name> --vlan-id <vlan> --vsid <virtual subnet>
  config nvgre-tunnel-map delete <tunnel-name> <tunnel-map-name>
  ```

- Parameters:
  - _tunnel-name_: the name of the NVGRE tunnel
  - _tunnel-map-name_: the name of the NVGRE tunnel map
  - _vlan-id_: VLAN identifier
  - _vsid_: Virtual Subnet Identifier

- Examples:
  ```bash
  config nvgre-tunnel-map add 'tunnel_1' 'Vlan2000' --vlan-id '2000' --vsid '6000'
  config nvgre-tunnel-map delete 'tunnel_1' 'Vlan2000'
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#nvgre)

## PBH

This section explains the various show commands and configuration commands available for users.

### PBH show commands

This subsection explains how to display PBH configuration and statistics.

**show pbh table**

This command displays PBH table configuration.

- Usage:
  ```bash
  show pbh table
  ```

- Example:
  ```bash
  admin@sonic:~$ show pbh table
  NAME       INTERFACE        DESCRIPTION
  ---------  ---------------  ---------------
  pbh_table  Ethernet0        NVGRE and VxLAN
            Ethernet4
            PortChannel0001
            PortChannel0002
  ```

**show pbh rule**

This command displays PBH rule configuration.

- Usage:
  ```bash
  show pbh rule
  ```

- Example:
  ```bash
  admin@sonic:~$ show pbh rule
  TABLE      RULE    PRIORITY    MATCH                                 HASH           ACTION         COUNTER
  ---------  ------  ----------  ------------------------------------  -------------  -------------  ---------
  pbh_table  nvgre   2           ether_type:        0x0800             inner_v6_hash  SET_ECMP_HASH  DISABLED
                                ip_protocol:       0x2f
                                gre_key:           0x2500/0xffffff00
                                inner_ether_type:  0x86dd
  pbh_table  vxlan   1           ether_type:        0x0800             inner_v4_hash  SET_LAG_HASH   ENABLED
                                ip_protocol:       0x11
                                l4_dst_port:       0x12b5
                                inner_ether_type:  0x0800
  ```

**show pbh hash**

This command displays PBH hash configuration.

- Usage:
  ```bash
  show pbh hash
  ```

- Example:
  ```bash
  admin@sonic:~$ show pbh hash
  NAME           HASH FIELD
  -------------  -----------------
  inner_v4_hash  inner_ip_proto
                inner_l4_dst_port
                inner_l4_src_port
                inner_dst_ipv4
                inner_src_ipv4
  inner_v6_hash  inner_ip_proto
                inner_l4_dst_port
                inner_l4_src_port
                inner_dst_ipv6
                inner_src_ipv6
  ```

**show pbh hash-field**

This command displays PBH hash field configuration.

- Usage:
  ```bash
  show pbh hash-field
  ```

- Example:
  ```bash
  admin@sonic:~$ show pbh hash-field
  NAME               FIELD              MASK       SEQUENCE    SYMMETRIC
  -----------------  -----------------  ---------  ----------  -----------
  inner_ip_proto     INNER_IP_PROTOCOL  N/A        1           No
  inner_l4_dst_port  INNER_L4_DST_PORT  N/A        2           Yes
  inner_l4_src_port  INNER_L4_SRC_PORT  N/A        2           Yes
  inner_dst_ipv4     INNER_DST_IPV4     255.0.0.0  3           Yes
  inner_src_ipv4     INNER_SRC_IPV4     0.0.0.255  3           Yes
  inner_dst_ipv6     INNER_DST_IPV6     ffff::     4           Yes
  inner_src_ipv6     INNER_SRC_IPV6     ::ffff     4           Yes
  ```

- Note:
  - _SYMMETRIC_ is an artificial column and is only used to indicate fields symmetry

**show pbh statistics**

This command displays PBH statistics.

- Usage:
  ```bash
  show pbh statistics
  ```

- Example:
  ```bash
  admin@sonic:~$ show pbh statistics
  TABLE      RULE    RX PACKETS COUNT    RX BYTES COUNT
  ---------  ------  ------------------  ----------------
  pbh_table  nvgre   0                   0
  pbh_table  vxlan   0                   0
  ```

- Note:
  - _RX PACKETS COUNT_ and _RX BYTES COUNT_ can be cleared by user:
  ```bash
  admin@sonic:~$ sonic-clear pbh statistics
  ```

### PBH config commands

This subsection explains how to configure PBH.

**config pbh table**

This command is used to manage PBH table objects.
It supports add/update/remove operations.

- Usage:
  ```bash
  config pbh table add <table_name> --interface-list <interface_list> --description <description>
  config pbh table update <table_name> [ --interface-list <interface_list> ] [ --description <description> ]
  config pbh table delete <table_name>
  ```

- Parameters:
  - _table_name_: the name of the PBH table
  - _interface_list_: interfaces to which PBH table is applied
  - _description_: the description of the PBH table

- Examples:
  ```bash
  config pbh table add 'pbh_table' \
  --interface-list 'Ethernet0,Ethernet4,PortChannel0001,PortChannel0002' \
  --description 'NVGRE and VxLAN'
  config pbh table update 'pbh_table' \
  --interface-list 'Ethernet0'
  config pbh table delete 'pbh_table'
  ```

**config pbh rule**

This command is used to manage PBH rule objects.
It supports add/update/remove operations.

- Usage:
  ```bash
  config pbh rule add <table_name> <rule_name> --priority <priority> \
  [ --gre-key <gre_key> ] [ --ether-type <ether_type> ] [ --ip-protocol <ip_protocol> ] \
  [ --ipv6-next-header <ipv6_next_header> ] [ --l4-dst-port <l4_dst_port> ] [ --inner-ether-type <inner_ether_type> ] \
  --hash <hash> [ --packet-action <packet_action> ] [ --flow-counter <flow_counter> ]
  config pbh rule update <table_name> <rule_name> [ --priority <priority> ] \
  [ --gre-key <gre_key> ] [ --ether-type <ether_type> ] [ --ip-protocol <ip_protocol> ] \
  [ --ipv6-next-header <ipv6_next_header> ] [ --l4-dst-port <l4_dst_port> ] [ --inner-ether-type <inner_ether_type> ] \
  [ --hash <hash> ] [ --packet-action <packet_action> ] [ --flow-counter <flow_counter> ]
  config pbh rule delete <table_name> <rule_name>
  ```

- Parameters:
  - _table_name_: the name of the PBH table
  - _rule_name_: the name of the PBH rule
  - _priority_: the priority of the PBH rule
  - _gre_key_: packet match for the PBH rule: GRE key (value/mask)
  - _ether_type_: packet match for the PBH rule: EtherType (IANA Ethertypes)
  - _ip_protocol_: packet match for the PBH rule: IP protocol (IANA Protocol Numbers)
  - _ipv6_next_header_: packet match for the PBH rule: IPv6 Next header (IANA Protocol Numbers)
  - _l4_dst_port_: packet match for the PBH rule: L4 destination port
  - _inner_ether_type_: packet match for the PBH rule: inner EtherType (IANA Ethertypes)
  - _hash_: _hash_ object to apply with the PBH rule
  - _packet_action_: packet action for the PBH rule

    Valid values:
    - SET_ECMP_HASH
    - SET_LAG_HASH

    Default:
    - SET_ECMP_HASH

  - _flow_counter_: packet/byte counter for the PBH rule

    Valid values:
    - DISABLED
    - ENABLED

    Default:
    - DISABLED

- Examples:
  ```bash
  config pbh rule add 'pbh_table' 'nvgre' \
  --priority '2' \
  --ether-type '0x0800' \
  --ip-protocol '0x2f' \
  --gre-key '0x2500/0xffffff00' \
  --inner-ether-type '0x86dd' \
  --hash 'inner_v6_hash' \
  --packet-action 'SET_ECMP_HASH' \
  --flow-counter 'DISABLED'
  config pbh rule update 'pbh_table' 'nvgre' \
  --flow-counter 'ENABLED'
  config pbh rule delete 'pbh_table' 'nvgre'
  ```

**config pbh hash**

This command is used to manage PBH hash objects.
It supports add/update/remove operations.

- Usage:
  ```bash
  config pbh hash add <hash_name> --hash-field-list <hash_field_list>
  config pbh hash update <hash_name> [ --hash-field-list <hash_field_list> ]
  config pbh hash delete <hash_name>
  ```

- Parameters:
  - _hash_name_: the name of the PBH hash
  - _hash_field_list_: list of _hash-field_ objects to apply with the PBH hash

- Examples:
  ```bash
  config pbh hash add 'inner_v6_hash' \
  --hash-field-list 'inner_ip_proto,inner_l4_dst_port,inner_l4_src_port,inner_dst_ipv6,inner_src_ipv6'
  config pbh hash update 'inner_v6_hash' \
  --hash-field-list 'inner_ip_proto'
  config pbh hash delete 'inner_v6_hash'
  ```

**config pbh hash-field**

This command is used to manage PBH hash field objects.
It supports add/update/remove operations.

- Usage:
  ```bash
  config pbh hash-field add <hash_field_name> \
  --hash-field <hash_field> [ --ip-mask <ip_mask> ] --sequence-id <sequence_id>
  config pbh hash-field update <hash_field_name> \
  [ --hash-field <hash_field> ] [ --ip-mask <ip_mask> ] [ --sequence-id <sequence_id> ]
  config pbh hash-field delete <hash_field_name>
  ```

- Parameters:
  - _hash_field_name_: the name of the PBH hash field
  - _hash_field_: native hash field for the PBH hash field

    Valid values:
    - INNER_IP_PROTOCOL
    - INNER_L4_DST_PORT
    - INNER_L4_SRC_PORT
    - INNER_DST_IPV4
    - INNER_SRC_IPV4
    - INNER_DST_IPV6
    - INNER_SRC_IPV6

  - _ip_mask_: IPv4/IPv6 address mask for the PBH hash field

    Valid only: _hash_field_ is:
    - INNER_DST_IPV4
    - INNER_SRC_IPV4
    - INNER_DST_IPV6
    - INNER_SRC_IPV6

  - _sequence_id_: the order in which fields are hashed

- Examples:
  ```bash
  config pbh hash-field add 'inner_dst_ipv6' \
  --hash-field 'INNER_DST_IPV6' \
  --ip-mask 'ffff::' \
  --sequence-id '4'
  config pbh hash-field update 'inner_dst_ipv6' \
  --ip-mask 'ffff:ffff::'
  config pbh hash-field delete 'inner_dst_ipv6'
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#pbh)

## PINS

### PINS Show commands

#### P4RT Table

**show p4-table**

This command displays the P4RT (P4 Runtime) tables in the application database.

These tables are used by PINS (P4 Integrated Network Stack) for orchagent to
communicate with the P4RT application.

- Usage:
  ```bash
  show p4-table
  show p4-table <table_prefix>
  ```

- Example:

  ```bash
  admin@sonic:~$ show p4-table
  {
      "P4RT_TABLE:ACL_TABLE_DEFINITION_TABLE:ACL_ACL_PRE_INGRESS_TABLE": {
          "stage":"PRE_INGRESS",
          "match/dst_ipv6":"{\"bitwidth\":128,\"format\":\"IPV6\",\"kind\":\"sai_field\",\"sai_field\":\"SAI_ACL_TABLE_ATTR_FIELD_DST_IPV6\"}",
          "match/in_port":"{\"format\":\"STRING\",\"kind\":\"sai_field\",\"sai_field\":\"SAI_ACL_TABLE_ATTR_FIELD_IN_PORT\"}",
          "match/is_ipv4":"{\"bitwidth\":1,\"format\":\"HEX_STRING\",\"kind\":\"sai_field\",\"sai_field\":\"SAI_ACL_TABLE_ATTR_FIELD_ACL_IP_TYPE/IPV4ANY\"}",
          "action/set_vrf": "[{\"action\":\"SAI_PACKET_ACTION_FORWARD\"},{\"action\":\"SAI_ACL_ENTRY_ATTR_ACTION_SET_VRF\",\"param\":\"vrf_id\"}]"
      },
      "P4RT_TABLE:ACL_ACL_PRE_INGRESS_TABLE:{\"match/dst_ip\":\"10.53.192.0&255.255.240.0\",\"match/is_ipv4\":\"0x1\",\"priority\":1132}": {
          "action": "set_vrf",
          "param/vrf_id": "p4rt-vrf-80",
          "controller_metadata": "my metadata"
      },
      ...
  }
  ```

  The command supports filtering entries by table name. If a prefix is
  specified, only p4 table entries matching that prefix will be displayed.

  ```bash
  admin@sonic:~$ show p4-table ACL_ACL_PRE_INGRESS_TABLE
  {
      "P4RT_TABLE:ACL_ACL_PRE_INGRESS_TABLE:{\"match/dst_ip\":\"10.53.192.0&255.255.240.0\",\"match/is_ipv4\":\"0x1\",\"priority\":1132}": {
          "action": "set_vrf",
          "param/vrf_id": "p4rt-vrf-80",
          "controller_metadata": "my metadata"
      },
      ...
  }
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#pbh)

## QoS

### QoS Show commands

#### PFC

**show pfc counters**

This command displays the details of Rx & Tx priority-flow-control (pfc) for all ports. This command can be used to clear the counters using -c option.

- Usage:
  ```
  show pfc counters
  ```

- Example:
   ```
   admin@sonic:~$ show pfc counters
      Port Rx    PFC0    PFC1    PFC2    PFC3    PFC4    PFC5    PFC6    PFC7
    -----------  ------  ------  ------  ------  ------  ------  ------  ------
    Ethernet0       0       0       0       0       0       0       0       0
    Ethernet4       0       0       0       0       0       0       0       0
    Ethernet8       0       0       0       0       0       0       0       0
   Ethernet12       0       0       0       0       0       0       0       0

      Port Tx    PFC0    PFC1    PFC2    PFC3    PFC4    PFC5    PFC6    PFC7
    -----------  ------  ------  ------  ------  ------  ------  ------  ------
    Ethernet0       0       0       0       0       0       0       0       0
    Ethernet4       0       0       0       0       0       0       0       0
    Ethernet8       0       0       0       0       0       0       0       0
   Ethernet12       0       0       0       0       0       0       0       0

   ...
   ```

The history flag can be used to view historical statistics:

* Usage: see [PFC Watchdog Commands](#pfc-watchdog-commands) on enabling history estimation
  ```
  show pfc counters --history
  ```

* Example:
  ```
       Port    Priority    RX Pause Transitions    Total RX Pause Time US    Recent RX Pause Time US    Recent RX Pause Timestamp
  ---------  ----------  ----------------------  ------------------------  -------------------------  ---------------------------
  Ethernet0        PFC0                      12                    12,000                      1,200         01/10/2008, 21:20:00
  Ethernet0        PFC1                      21                    20,001                      2,001         05/18/2033, 03:33:20
  Ethernet0        PFC2                      22                    20,002                      2,002         05/18/2033, 03:33:20
  Ethernet0        PFC3                      23                    20,003                      2,003         05/18/2033, 03:33:20
  Ethernet0        PFC4                      24                    20,004                      2,004         05/18/2033, 03:33:20
  Ethernet0        PFC5                      25                    20,005                      2,005         05/18/2033, 03:33:20
  Ethernet0        PFC6                      26                    20,006                      2,006         05/18/2033, 03:33:20
  Ethernet0        PFC7                      27                    20,007                      2,007         05/18/2033, 03:33:20

  Ethernet4        PFC0                      14                    14,000                      1,400         05/13/2014, 16:53:20
  Ethernet4        PFC1                      41                    40,001                      4,001         10/02/2096, 07:06:40
  Ethernet4        PFC2                      42                    40,002                      4,002         10/02/2096, 07:06:40
  Ethernet4        PFC3                      43                    40,003                      4,003         10/02/2096, 07:06:40
  Ethernet4        PFC4                      44                    40,004                      4,004         10/02/2096, 07:06:40
  Ethernet4        PFC5                      45                    40,005                      4,005         10/02/2096, 07:06:40
  Ethernet4        PFC6                      46                    40,006                      4,006         10/02/2096, 07:06:40
  Ethernet4        PFC7                      47                    40,007                      4,007         10/02/2096, 07:06:40
  ```


- NOTE: PFC counters (including historical stats) can be cleared by the user with the following command:
  ```
  admin@sonic:~$ sonic-clear pfccounters
  ```

**show pfc asymmetric**

This command displays the status of asymmetric PFC for all interfaces or a given interface.

- Usage:
  ```
  show pfc asymmetric [<interface>]
  ```

- Example:
  ```
  admin@sonic:~$ show pfc asymmetric

  Interface    Asymmetric
  -----------  ------------
  Ethernet0    off
  Ethernet2    off
  Ethernet4    off
  Ethernet6    off
  Ethernet8    off
  Ethernet10   off
  Ethernet12   off
  Ethernet14   off

  admin@sonic:~$ show pfc asymmetric Ethernet0

  Interface    Asymmetric
  -----------  ------------
  Ethernet0    off
  ```

**show pfc priority**

This command displays the lossless priorities for all interfaces or a given interface.

- Usage:
  ```
  show pfc priority [<interface>]
  ```

- Example:
  ```
  admin@sonic:~$ show pfc priority

  Interface    Lossless priorities
  -----------  ---------------------
  Ethernet0    3,4
  Ethernet2    3,4
  Ethernet8    3,4
  Ethernet10   3,4
  Ethernet16   3,4

  admin@sonic:~$ show pfc priority Ethernet0

  Interface    Lossless priorities
  -----------  ---------------------
  Ethernet0    3,4
  ```

#### Queue And Priority-Group

This sub-section explains the following queue parameters that can be displayed using "show queue" command.
1) queue counters
2) queue watermark
3) priority-group  watermark
4) queue persistent-watermark
5) queue wredcounters


**show queue counters**

This command displays packet and byte counters for all queues of all ports or one specific-port given as arguement.
This command can be used to clear the counters for all queues of all ports. Note that port specific clear is not supported.

- Usage:
  ```
  show queue counters [OPTIONS] [interface_name]
  ```

- Parameters:
  - _interface_name_: display counters for interface name only

- Options:
  - _-a,--all_: display all counters
  - _-T,--trim_: display trimming counters only
  - _-V,--voq_: display VOQ counters only
  - _-nz,--nonzero_: display non zero counters
  - _-j,--json_: display counters in JSON format

- Example:
  ```
  admin@sonic:~$ show queue counters
       Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes
  ---------  -----  --------------  ---------------  -----------  ------------
  Ethernet0    UC0               0                0            0             0
  Ethernet0    UC1               0                0            0             0
  Ethernet0    UC2               0                0            0             0
  Ethernet0    UC3               0                0            0             0
  Ethernet0    UC4               0                0            0             0
  Ethernet0    UC5               0                0            0             0
  Ethernet0    UC6               0                0            0             0
  Ethernet0    UC7               0                0            0             0
  Ethernet0    UC8               0                0            0             0
  Ethernet0    UC9               0                0            0             0
  Ethernet0    MC0               0                0            0             0
  Ethernet0    MC1               0                0            0             0
  Ethernet0    MC2               0                0            0             0
  Ethernet0    MC3               0                0            0             0
  Ethernet0    MC4               0                0            0             0
  Ethernet0    MC5               0                0            0             0
  Ethernet0    MC6               0                0            0             0
  Ethernet0    MC7               0                0            0             0
  Ethernet0    MC8               0                0            0             0
  Ethernet0    MC9               0                0            0             0

       Port    TxQ    Counter/pkts    Counter/bytes    Drop/pkts    Drop/bytes
  ---------  -----  --------------  ---------------  -----------  ------------
  Ethernet4    UC0               0                0            0             0
  Ethernet4    UC1               0                0            0             0
  Ethernet4    UC2               0                0            0             0
  Ethernet4    UC3               0                0            0             0
  Ethernet4    UC4               0                0            0             0
  Ethernet4    UC5               0                0            0             0
  Ethernet4    UC6               0                0            0             0
  Ethernet4    UC7               0                0            0             0
  Ethernet4    UC8               0                0            0             0
  Ethernet4    UC9               0                0            0             0
  Ethernet4    MC0               0                0            0             0
  Ethernet4    MC1               0                0            0             0
  Ethernet4    MC2               0                0            0             0
  Ethernet4    MC3               0                0            0             0
  Ethernet4    MC4               0                0            0             0
  Ethernet4    MC5               0                0            0             0
  Ethernet4    MC6               0                0            0             0
  Ethernet4    MC7               0                0            0             0
  Ethernet4    MC8               0                0            0             0
  Ethernet4    MC9               0                0            0             0

  ...

  admin@sonic:~$ show queue counters --trim
       Port    TxQ    Trim/pkts    TrimSent/pkts    TrimDrop/pkts
  ---------  -----  -----------  ---------------  ---------------
  Ethernet0    UC0            0                0                0
  Ethernet0    UC1          100              100                0
  Ethernet0    UC2          200              100              100
  Ethernet0    UC3          300              300                0
  Ethernet0    UC4          400              200              200
  Ethernet0    UC5          500              500                0
  Ethernet0    UC6          600              300              300
  Ethernet0    UC7          700              700                0
  Ethernet0    UC8          800              400              400
  Ethernet0    UC9          900              900                0
  Ethernet0    MC0          N/A              N/A              N/A
  Ethernet0    MC1          N/A              N/A              N/A
  Ethernet0    MC2          N/A              N/A              N/A
  Ethernet0    MC3          N/A              N/A              N/A
  Ethernet0    MC4          N/A              N/A              N/A
  Ethernet0    MC5          N/A              N/A              N/A
  Ethernet0    MC6          N/A              N/A              N/A
  Ethernet0    MC7          N/A              N/A              N/A
  Ethernet0    MC8          N/A              N/A              N/A
  Ethernet0    MC9          N/A              N/A              N/A
  ```

Optionally, you can specify an interface name in order to display only that particular interface

- Example:
  ```
  admin@sonic:~$ show queue counters Ethernet72
  ```

- NOTE: Queue counters can be cleared by the user with the following command:
  ```
  admin@sonic:~$ sonic-clear queuecounters
  ```

**show queue watermark**

This command displays the user watermark for the queues (Egress shared pool occupancy per queue) for either the unicast queues or multicast queues for all ports

- Usage:
  ```
  show queue watermark (multicast | unicast)
  ```

- Example:
  ```
  admin@sonic:~$ show queue watermark unicast
  Egress shared pool occupancy per unicast queue:
         Port    UC0    UC1    UC2    UC3    UC4    UC5    UC6    UC7
  -----------  -----  -----  -----  -----  -----  -----  -----  -----
    Ethernet0      0      0      0      0      0      0      0      0
    Ethernet4      0      0      0      0      0      0      0      0
    Ethernet8      0      0      0      0      0      0      0      0
    Ethernet12     0      0      0      0      0      0      0      0

  admin@sonic:~$ show queue watermark multicast (Egress shared pool occupancy per multicast queue)
  ```

**show priority-group**

This command displays:
1) The user watermark or persistent-watermark for the Ingress "headroom" or "shared pool occupancy" per priority-group for all ports.
2) Dropped packets per priority-group for all ports

- Usage:
  ```
  show priority-group (watermark | persistent-watermark) (headroom | shared)
  show priority-group drop counters
  ```

- Example:
  ```
  admin@sonic:~$ show priority-group watermark shared
  Ingress shared pool occupancy per PG:
         Port    PG0    PG1    PG2    PG3    PG4    PG5    PG6    PG7
  -----------  -----  -----  -----  -----  -----  -----  -----  -----
    Ethernet0      0      0      0      0      0      0      0      0
    Ethernet4      0      0      0      0      0      0      0      0
    Ethernet8      0      0      0      0      0      0      0      0
    Ethernet12     0      0      0      0      0      0      0      0
  ```

- Example (Ingress headroom per PG):
  ```
  admin@sonic:~$ show priority-group watermark headroom
  ```

- Example (Ingress shared pool occupancy per PG):
  ```
  admin@sonic:~$ show priority-group persistent-watermark shared
  ```

- Example (Ingress headroom per PG):
  ```
  admin@sonic:~$ show priority-group persistent-watermark headroom
  ```

- Example (Ingress dropped packets per PG):
  ```
  admin@sonic:~$ show priority-group drop counters
  Ingress PG dropped packets:
        Port    PG0    PG1    PG2    PG3    PG4    PG5    PG6    PG7
  -----------  -----  -----  -----  -----  -----  -----  -----  -----
    Ethernet0      0      0      0      0      0      0      0      0
    Ethernet4      0      0      0      0      0      0      0      0
    Ethernet8      0      0      0      0      0      0      0      0
   Ethernet12      0      0      0      0      0      0      0      0
  ```

In addition to user watermark("show queue|priority-group watermark ..."), a persistent watermark is available.
It hold values independently of user watermark. This way user can use "user watermark" for debugging, clear it, etc, but the "persistent watermark" will not be affected.

**show queue persistent-watermark**

This command displays the user persistet-watermark for the queues (Egress shared pool occupancy per queue) for either the unicast queues or multicast queues for all ports

- Usage:
  ```
  show queue persistent-watermark (unicast | multicast)
  ```

- Example:
  ```
  admin@sonic:~$ show queue persistent-watermark unicast
  Egress shared pool occupancy per unicast queue:
         Port    UC0    UC1    UC2    UC3    UC4    UC5    UC6    UC7
  -----------  -----  -----  -----  -----  -----  -----  -----  -----
    Ethernet0    N/A    N/A    N/A    N/A    N/A    N/A    N/A    N/A
    Ethernet4    N/A    N/A    N/A    N/A    N/A    N/A    N/A    N/A
    Ethernet8    N/A    N/A    N/A    N/A    N/A    N/A    N/A    N/A
    Ethernet12   N/A    N/A    N/A    N/A    N/A    N/A    N/A    N/A
  ```

- Example (Egress shared pool occupancy per multicast queue):
  ```
  admin@sonic:~$ show queue persistent-watermark multicast
  ```

- NOTE: "user watermark", "persistent watermark" and "ingress dropped packets" can be cleared by user:

  ```
  admin@sonic:~$ sonic-clear queue persistent-watermark unicast

  admin@sonic:~$ sonic-clear queue persistent-watermark multicast

  admin@sonic:~$ sonic-clear priority-group persistent-watermark shared

  admin@sonic:~$ sonic-clear priority-group persistent-watermark headroom

  admin@sonic:~$ sonic-clear priority-group drop counters
  ```

**show queue wredcounters**

This command displays wred-drop packet/byte and ecn-marked packet/byte counters for all queues of all ports or one specific-port given as arguement.
This command can be used to clear the counters for all queues of all ports. Note that port specific clear is not supported.

- Usage:
  ```
  show queue wredcounters [<interface_name>]
  ```

- Example:
  ```
  admin@sonic:~$ show queue wredcounters
     Port      TxQ    WredDrp/pkts    WredDrp/bytes  EcnMarked/pkts  EcnMarked/bytes
  ---------  -----  --------------  --------------- --------------- ----------------

  Ethernet0    UC0               0                0               0                0
  Ethernet0    UC1               0                0               0                0
  Ethernet0    UC2               0                0               0                0
  Ethernet0    UC3               0                0               0                0
  Ethernet0    UC4               0                0               0                0
  Ethernet0    UC5               0                0               0                0
  Ethernet0    UC6               0                0               0                0
  Ethernet0    UC7               0                0               0                0
  Ethernet0    UC8               0                0               0                0
  Ethernet0    UC9               0                0               0                0
  Ethernet0    MC0               0                0               0                0
  Ethernet0    MC1               0                0               0                0
  Ethernet0    MC2               0                0               0                0
  Ethernet0    MC3               0                0               0                0
  Ethernet0    MC4               0                0               0                0
  Ethernet0    MC5               0                0               0                0
  Ethernet0    MC6               0                0               0                0
  Ethernet0    MC7               0                0               0                0
  Ethernet0    MC8               0                0               0                0
  Ethernet0    MC9               0                0               0                0

     Port      TxQ    WredDrp/pkts    WredDrp/bytes  EcnMarked/pkts  EcnMarked/bytes
  ---------  -----  --------------  --------------- --------------- ----------------

  Ethernet4    UC0               0                0               0                0
  Ethernet4    UC1               0                0               0                0
  Ethernet4    UC2               0                0               0                0
  Ethernet4    UC3               0                0               0                0
  Ethernet4    UC4               0                0               0                0
  Ethernet4    UC5               0                0               0                0
  Ethernet4    UC6               0                0               0                0
  Ethernet4    UC7               0                0               0                0
  Ethernet4    UC8               0                0               0                0
  Ethernet4    UC9               0                0               0                0
  Ethernet4    MC0               0                0               0                0
  Ethernet4    MC1               0                0               0                0
  Ethernet4    MC2               0                0               0                0
  Ethernet4    MC3               0                0               0                0
  Ethernet4    MC4               0                0               0                0
  Ethernet4    MC5               0                0               0                0
  Ethernet4    MC6               0                0               0                0
  Ethernet4    MC7               0                0               0                0
  Ethernet4    MC8               0                0               0                0
  Ethernet4    MC9               0                0               0                0

  ...
  ```

Optionally, you can specify an interface name in order to display only that particular interface

- Example:
  ```
  admin@sonic:~$ show queue wredcounters Ethernet72
  ```

- NOTE: Queue counters can be cleared by the user with the following command:
  ```
  admin@sonic:~$ sonic-clear queue wredcounters
  ```

  To clear VOQ wred counters, use the `--voq` option:
  ```
  admin@sonic:~$ sonic-clear queue wredcounters --voq
  ```


#### Buffer Pool

This sub-section explains the following buffer pool parameters that can be displayed using "show buffer_pool" command.
1) buffer pool watermark
2) buffer pool persistent-watermark

**show buffer_pool watermark**

This command displays the user watermark for all the buffer pools

- Usage:
  ```
  show buffer_pool watermark
  ```

- Example:
  ```
  admin@sonic:~$ show buffer_pool watermark
  Shared pool maximum occupancy:
                   Pool    Bytes
  ---------------------  -------
  ingress_lossless_pool        0
             lossy_pool     2464
  ```


**show buffer_pool persistent-watermark**

This command displays the user persistent-watermark for all the buffer pools

- Usage:
  ```
  show buffer_pool persistent-watermark
  ```

- Example:
  ```
  admin@sonic:~$ show buffer_pool persistent-watermark
  Shared pool maximum occupancy:
                   Pool    Bytes
  ---------------------  -------
  ingress_lossless_pool        0
             lossy_pool     2464
  ```

- NOTE: "user watermark" and "persistent watermark" can be cleared by user:

  ```
  admin@sonic:~$ sonic-clear buffer_pool watermark

  admin@sonic:~$ sonic-clear buffer_pool persistent-watermark
  ```



### QoS config commands

**config qos clear**

This command is used to clear all the QoS configuration from all the following QOS Tables in ConfigDB.

1) TC_TO_PRIORITY_GROUP_MAP,
2) MAP_PFC_PRIORITY_TO_QUEUE,
3) TC_TO_QUEUE_MAP,
4) DSCP_TO_TC_MAP,
5) MPLS_TC_TO_TC_MAP,
6) SCHEDULER,
7) PFC_PRIORITY_TO_PRIORITY_GROUP_MAP,
8) PORT_QOS_MAP,
9) WRED_PROFILE,
10) QUEUE,
11) CABLE_LENGTH,
12) BUFFER_POOL,
13) BUFFER_PROFILE,
14) BUFFER_PG,
15) BUFFER_QUEUE

- Usage:
  ```
  config qos clear
  ```

- Example:
  ```
  admin@sonic:~$ sudo config qos clear
  ```

**config qos reload**

This command is used to reload the QoS configuration.
QoS configuration has got two sets of configurations.
1) Generic QOS Configuration - This gives complete list of all possible QOS configuration. Its given in the file /usr/share/sonic/templates/qos_config.j2 in the device.
   Reference: https://github.com/sonic-net/sonic-buildimage/blob/master/files/build_templates/qos_config.j2
   Users have flexibility to have platform specific qos configuration by placing the qos_config.j2 file at /usr/share/sonic/device/<platform>/<hwsku>/.
   If users want to modify any of this loaded QOS configuration, they can modify this file in the device and then issue the "config qos reload" command.

2) Platform specific buffer configuration. Every platform has got platform specific and topology specific (T0 or T1 or T2) buffer configuration at /usr/share/sonic/device/<platform>/<hwsku>/buffers_defaults_tx.j2
   In addition to platform specific configuration file, a generic configuration file is also present at /usr/share/sonic/templates/buffers_config.j2.
   Reference: https://github.com/sonic-net/sonic-buildimage/blob/master/files/build_templates/buffers_config.j2
   Users can either modify the platform specific configuration file, or the generic configuration file and then issue this "config qos reload" command.

These configuration files are already loaded in the device as part of the reboot process. In case if users wants to modify any of these configurations, they need to modify the appropriate QOS tables and fields in these files and then use this reload command.
This command uses those modified buffers.json.j2 file & qos.json.j2 file and reloads the new QOS configuration.
If users have not made any changes in these configuration files, this command need not be executed.

Some of the example QOS configurations that users can modify are given below.
1) TC_TO_PRIORITY_GROUP_MAP
2) MAP_PFC_PRIORITY_TO_QUEUE
3) TC_TO_QUEUE_MAP
4) DSCP_TO_TC_MAP
5) MPLS_TC_TO_TC_MAP
6) SCHEDULER
7) PFC_PRIORITY_TO_PRIORITY_GROUP_MAP
8) PORT_QOS_MAP
9) WRED_PROFILE
10) CABLE_LENGTH
11) BUFFER_QUEUE

- Usage:
  ```
  config qos reload
  ```

- Example:
  ```
  admin@sonic:~$ sudo config qos reload
  Running command: /usr/local/bin/sonic-cfggen -d -t /usr/share/sonic/device/x86_64-dell_z9100_c2538-r0/Force10-Z9100-C32/buffers.json.j2 >/tmp/buffers.json
  Running command: /usr/local/bin/sonic-cfggen -d -t /usr/share/sonic/device/x86_64-dell_z9100_c2538-r0/Force10-Z9100-C32/qos.json.j2 -y /etc/sonic/sonic_version.yml >/tmp/qos.json
  Running command: /usr/local/bin/sonic-cfggen -j /tmp/buffers.json --write-to-db
  Running command: /usr/local/bin/sonic-cfggen -j /tmp/qos.json --write-to-db

  In this example, it uses the buffers.json.j2 file and qos.json.j2 file from platform specific folders.
  When there are no changes in the platform specific configutation files, they internally use the file "/usr/share/sonic/templates/buffers_config.j2" and "/usr/share/sonic/templates/qos_config.j2" to generate the configuration.
  When an error occurs, such as "Operation not completed successfully, please save and reload configuration," the system will record the status, after executing all the latter commands, exit with code 1.
  ```

**config qos reload --ports port_list**

This command is used to reload the default QoS configuration on a group of ports.
Typically, the default QoS configuration is in the following tables.
1) PORT_QOS_MAP
2) QUEUE
3) BUFFER_PG
4) BUFFER_QUEUE
5) BUFFER_PORT_INGRESS_PROFILE_LIST
6) BUFFER_PORT_EGRESS_PROFILE_LIST
7) CABLE_LENGTH

If there was QoS configuration in the above tables for the ports:

  - if `--force` option is provied, the existing QoS configuration will be replaced by the default QoS configuration,
  - otherwise, the command will exit with nothing updated.

- Usage:
  ```
  config qos reload --ports <port>[,port]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config qos reload --ports Ethernet0,Ethernet4

  In this example, it updates the QoS configuration on port Ethernet0 and Ethernet4 to default.
  If there was QoS configuration on the ports, the command will clear the existing QoS configuration on the port and reload to default.
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#qos)

## Radius

### show radius commands

This command displays the global radius configuration that includes the auth_type, retransmit, timeout  and passkey.

- Usage:
  ```
  show radius
  ```
- Example:

  ```
  admin@sonic:~$ show radius
	RADIUS global auth_type pap (default)
	RADIUS global retransmit 3 (default)
	RADIUS global timeout 5 (default)
	RADIUS global passkey <EMPTY_STRING> (default)

  ```

### Radius config commands

This command is to config the radius server for various parameter listed.

 - Usage:
  ```
  config radius
  ```
- Example:
  ```
  admin@sonic:~$ config radius

  add         Specify a RADIUS server
  authtype    Specify RADIUS server global auth_type [chap | pap | mschapv2]
  default     set its default configuration
  delete      Delete a RADIUS server
  nasip       Specify RADIUS server global NAS-IP|IPV6-Address <IPAddress>
  passkey     Specify RADIUS server global passkey <STRING>
  retransmit  Specify RADIUS server global retry attempts <0 - 10>
  sourceip    Specify RADIUS server global source ip <IPAddress>
  statistics  Specify RADIUS server global statistics [enable | disable |...
  timeout     Specify RADIUS server global timeout <1 - 60>

  ```

## SAG MAC

### SAG MAC config commands

This section explains all the commands that are supported in SONiC to configure static-anycast-gateway MAC address.

**config static-anycast-gateway mac_address add <mac_address>**

This command enables use to add a static-anycast-gateway MAC address
- Usage:
  ```
  config static-anycast-gateway mac_address add <mac_address>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config static-anycast-gateway mac_address add 00:11:22:33:44:55
  ```

**config static-anycast-gateway mac_address del**

This command enables user to delete the static-anycast-gateway MAC address.

- Usage:
  ```
  config static-anycast-gateway mac_address del
  ```

- Example:
  ```
  admin@sonic:~$ sudo config static-anycast-gateway mac_address del
  ```

### SAG MAC Show commands
**show static-anycast-gateway**
This command displays all the interfaces which have enabled the SAG MAC address.
- Usage:
  ```
  show static-anycast-gateway
  ```

- Example:
  ```
  admin@sonic:~$ show static-anycast-gateway
  Static Anycast Gateway Information
  MacAddress         Interfaces
  -----------------  ------------
  00:11:22:33:44:55  Vlan3
                     Vlan4

  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#sag)

# Switch

This section explains the various show, configuration and clear commands available for users.

### Switch Show commands

This subsection explains how to display switch configuration or stats.

**show switch counters**

This command displays switch stats.

- Usage:
  ```bash
  show switch counters [OPTIONS]
  show switch counters all [OPTIONS]
  show switch counters trim [OPTIONS]
  show switch counters detailed [OPTIONS]
  ```

- Options:
  - _-p,--period_: display stats over a specified period (in seconds)
  - _-d,--display_: show internal interfaces
  - _-n,--namespace_: namespace name or all
  - _-j,--json_: display in JSON format
  - _-v,--verbose_: enable verbose output

- Example:
  ```bash
  admin@sonic:~$ show switch counters
    TrimSent/pkts    TrimDrop/pkts
  ---------------  ---------------
              100              100

  admin@sonic:~$ show switch counters all
    TrimSent/pkts    TrimDrop/pkts
  ---------------  ---------------
              100              100

  admin@sonic:~$ show switch counters trim
    TrimSent/pkts    TrimDrop/pkts
  ---------------  ---------------
              100              100

  admin@sonic:~$ show switch counters detailed
  Trimmed Sent Packets........................... 100
  Trimmed Dropped Packets........................ 100

  admin@sonic:~$ show switch counters --json
  {
      "trim_drop": "100",
      "trim_sent": "100"
  }
  ```

### Switch Clear commands

This subsection explains how to clear switch stats.

**sonic-clear switchcounters**

This command is used to clear switch counters.

- Usage:
  ```bash
  sonic-clear switchcounters
  ```

- Examples:
  ```bash
  admin@sonic:~$ sonic-clear switchcounters
  Cleared switch counters
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#switch)


## sFlow

### sFlow Show commands

**show sflow**

This command displays the global sFlow configuration that includes the admin state, collectors, the Agent ID and counter polling interval.

- Usage:
  ```
  show sflow
  ```

- Example:
  ```
  admin@sonic:~# show sflow
  sFlow Global Information:
  sFlow Admin State:          up
  sFlow Sample Direction:     both
  sFlow Polling Interval:     default
  sFlow AgentID:              lo

  2 Collectors configured:
    Name: collector_A         IP addr: 10.11.46.2 UDP port: 6343
    Name: collector_lo        IP addr: 127.0.0.1  UDP port: 6343
  ```


**show sflow interface**

This command displays the per-interface sflow admin status and the sampling rate.

- Usage:
  ```
  show sflow interface
  ```

- Example:
  ```
  admin@sonic:~# show sflow interface

  sFlow interface configurations
  +-------------+---------------+-----------------+----------------------+
  | Interface   | Admin State   |   Sampling Rate | Sampling Direction   |
  +=============+===============+=================+======================+
  | Ethernet0   | up            |            4000 | both                 |
  +-------------+---------------+-----------------+----------------------|
  | Ethernet1   | up            |            4000 | tx                   |
  +-------------+---------------+-----------------+----------------------+
  ...
  +-------------+---------------+-----------------+----------------------+
  | Ethernet61  | up            |            4000 | rx                   |
  +-------------+---------------+-----------------+----------------------+
  | Ethernet62  | up            |            4000 | tx                   |
  +-------------+---------------+-----------------+----------------------+
  | Ethernet63  | up            |            4000 | both                 |
  +-------------+---------------+-----------------+----------------------+

  ```
### sFlow Config commands

**config sflow collector add**

This command is used to add a sFlow collector. Note that a maximum of 2 collectors is allowed.

- Usage:
  ```
  config sflow collector add <collector-name> <ipv4-address | ipv6-address> [port <number>]
  ```

  - Parameters:
    - collector-name: unique name of the sFlow collector
    - ipv4-address : IP address of the collector in dotted decimal format for IPv4
    - ipv6-address : x: x: x: x::x format for IPv6 address of the collector (where :: notation specifies successive hexadecimal fields of zeros)
    - port (OPTIONAL): specifies the UDP port of the collector (the range is from 0 to 65535. The default is 6343.)

- Example:
  ```
  admin@sonic:~# sudo config sflow collector add collector_A 10.11.46.2
  ```

**config sflow collector del**

This command is used to delete a sFlow collector with the given name.

- Usage:
  ```
  config sflow collector del <collector-name>
  ```

  - Parameters:
    - collector-name: unique name of the sFlow collector

- Example:
  ```
  admin@sonic:~# sudo config sflow collector del collector_A
  ```

**config sflow agent-id**

This command is used to add/delete the sFlow agent-id. This setting is global (applicable to both collectors) and optional. Only a single agent-id is allowed. If agent-id is not specified (with this CLI), an appropriate IP that belongs to the switch is used as the agent-id based on some simple heuristics.

- Usage:
  ```
  config sflow agent-id <add|del> <interface-name>
  ```

  - Parameters:
    - interface-name: specify the interface name whose ipv4 or ipv6 address will be used as the agent-id in sFlow datagrams.

- Example:
  ```
  admin@sonic:~# sudo config sflow agent-id add lo
  ```

**config sflow**

Globally, sFlow is disabled by default. When sFlow is enabled globally, the sflow deamon is started and sampling will start on all interfaces which have sFlow enabled at the interface level (see “config sflow interface…”). When sflow is disabled globally, sampling is stopped on all relevant interfaces and sflow daemon is stopped.

- Usage:
  ```
  config sflow <enable|disable>
  ```
- Example:
  ```
  admin@sonic:~# sudo config sflow enable
  ```
**config sflow sample-direction**

This command takes global sflow sample direction. If not configured, default is "rx" for backward compatibility. Based on the direction, the sFlow is enabled at all the interface level at rx or tx or both.

- Usage:
  ```
  config sflow sample-direction <rx|tx|both>
  ```
- Example:
  ```
  admin@sonic:~# sudo config sflow sample-direction tx
  ```
**config sflow drop-monitor-limit**

This command is used to enable or disable the drop notification and configure the maximum rate at which such notifications are sent. By default, drop monitoring is disabled.

- Usage:
  ```
  config sflow drop-monitor-limit <limit>
  ```

  - Parameters:
    - limit: specify the maximum number of drop notifications to be sent per second. The valid range is 0 to 500. 0 means disable drop monitoring.

- Example:
  ```
  admin@sonic:~# sudo config sflow drop-monitor-limit 100
  ```
**config sflow interface**

Enable/disable sflow at an interface level. By default, sflow is enabled on all interfaces at the interface level. Use this command to explicitly disable sFlow for a specific interface. An interface is sampled if sflow is enabled globally as well as at the interface level. Note that this configuration deals only with sFlow flow samples and not counter samples.

- Usage:
  ```
  config sflow interface <enable|disable> <interface-name|all>
  ```

  - Parameters:
    - interface-name: specify the interface for which sFlow flow samples have to be enabled/disabled. The “all” keyword is used as a convenience to enable/disable sflow at the interface level for all the interfaces.

- Example:
  ```
  admin@sonic:~# sudo config sflow interface disable Ethernet40
  ```

**config sflow interface sample-direction**

Set sample direction to determine ingress sampling or egress sampling or both. If not configured, default is "rx".

- Usage:
  ```
  config sflow sample-direction <interface-name|all> <rx|tx|both>
  ```

  - Parameters:
    - interface-name: specify the interface for which sFlow flow sample-direction has to be set. The “all” keyword is used as a convenience to set sflow sample-direction at the interface level for all the interfaces.

- Example:
  ```
  admin@sonic:~# sudo config sflow interface sample-direction Ethernet40 tx
  ```
Note: The local configuration applied to an interface has higher precedence over the global configuration provided through the "all" keyword.

**config sflow interface sample-rate**

Configure the sample-rate for a specific interface.

The default sample rate for any interface is (ifSpeed / 1e6) where ifSpeed is in bits/sec. So, the default sample rate based on interface speed is:

    1-in-1000 for a 1G link
    1-in-10,000 for a 10G link
    1-in-40,000 for a 40G link
    1-in-50,000 for a 50G link
    1-in-100,000 for a 100G link

It is recommended not to change the defaults. This CLI is to be used only in case of exceptions (e.g., to set the sample-rate to the nearest power-of-2 if there are hardware restrictions in using the defaults)

- Usage:
  ```
  config sflow interface sample-rate <interface-name> <value>
  ```

  - Parameters:
    - interface-name: specify the interface for which the sampling rate value is to be set
    - value: value is the average number of packets skipped before the sample is taken. "The sampling rate specifies random sampling probability as the ratio of packets observed to samples generated. For example a sampling rate of 256 specifies that, on average, 1 sample will be generated for every 256 packets observed." Valid range 256:8388608.

- Example:
  ```
  admin@sonic:~# sudo config sflow interface sample-rate Ethernet32 1000
  ```
**config sflow polling-interval**

This command is used to set the counter polling interval. Default is 20 seconds.

- Usage:
  ```
  config sflow polling-interval <value>
  ```

  - Parameters:
    - value: 0-300 seconds. Set polling-interval to 0 to disable counter polling

- Example:
  ```
  admin@sonic:~# sudo config sflow polling-interval 30
  ```


Go Back To [Beginning of the document](#) or [Beginning of this section](#sflow)

## SED

SED (Self-Encrypting Drive) commands are used to manage passwords for self-encrypting drives in the system, and to securely erase the boot drive.

### SED Config commands

**config sed change-password**

This command changes the SED password. The new password is entered at interactive prompts (hidden input).

- Usage:
  ```
  config sed change-password
  ```

- Example:
  ```
  admin@sonic:~$ config sed change-password
  New SED password:
  Handling SED password change started...
  SED password change process completed successfully
  ```

**config sed reset-password**

This command resets the SED password to the default value.

- Usage:
  ```
  config sed reset-password
  ```

- Example:
  ```
  admin@sonic:~$ config sed reset-password
  Handling SED password reset started...
  SED password reset process completed successfully
  ```

### SED Erase command

**ssd-erase**

This command performs a graceful SSD erase: SED PSID revert (crypto erase) followed by NVMe sanitize (block erase). The operation is **irreversible** - after erase the switch cannot boot until re-imaged (ONIE / rescue image).

It is a standalone one-shot command rather than a `config` subcommand, because it does not change configuration; it destroys the contents of the boot drive.

The erase runs from a RAM-disk after the OS root is pivoted, so it survives an SSH disconnect. Follow progress in syslog via `journalctl -f -t ssd_erase.sh`.

- Usage:

  ```console
  ssd-erase [-y | --yes]
  ```

- Options:
  - `-y, --yes` : skip the interactive confirmation prompt (for automation).

- Example (interactive):

  ```console
  admin@sonic:~$ sudo ssd-erase
  This will PERMANENTLY erase the SSD. Continue? [y/N]: y
  =========================================================================
   SSD ERASE STARTED
     * Do NOT power off the switch or interrupt this session.
     * The erase runs from a RAM-disk and will keep going even if SSH drops.
     * Follow progress in syslog: journalctl -f -t ssd_erase.sh
     * When it finishes, reboot with: sudo /sbin/reboot
  =========================================================================
  SSD erase completed successfully. Reboot now with `sudo /sbin/reboot`.
  ```

After the erase completes, reboot with `sudo /sbin/reboot` (or via BMC / power cycle). The full SONiC `/usr/local/bin/reboot` script is not supported after erase because it depends on `/host` and Redis, which no longer exist.

Go Back To [Beginning of the document](#) or [Beginning of this section](#sed)

## SNMP

### SNMP Show commands

**show runningconfiguration snmp**

This command displays the global SNMP configuration that includes the location, contact, community, and user settings.

- Usage:
  ```
  show runningconfiguration snmp
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp
  Location
  ------------
  Emerald City


  SNMP_CONTACT    SNMP_CONTACT_EMAIL
  --------------  --------------------
  joe             joe@contoso.com


  Community String    Community Type
  ------------------  ----------------
  Jack                RW


  User    Permission Type    Type    Auth Type    Auth Password    Encryption Type    Encryption Password
  ------  -----------------  ------  -----------  ---------------  -----------------  ---------------------
  Travis  RO                 Priv    SHA          TravisAuthPass   AES                TravisEncryptPass
  ```

**show runningconfiguration snmp location**

This command displays the SNMP location setting.

- Usage:
  ```
  show runningconfiguration snmp location
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp location
  Location
  ------------
  Emerald City
  ```

- Usage:
  ```
  show runningconfiguration snmp location --json
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp location --json
  {'Location': 'Emerald City'}
  ```

**show runningconfiguration snmp contact**

This command displays the SNMP contact setting.

- Usage:
  ```
  show runningconfiguration snmp contact
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp contact
  Contact    Contact Email
  ---------  ---------------
  joe        joe@contoso.com
  ```

- Usage:
  ```
  show runningconfiguration snmp contact --json
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp contact --json
  {'joe': 'joe@contoso.com'}
  ```

**show runningconfiguration snmp community**

This command display the SNMP community settings.

- Usage:
  ```
  show runningconfiguration snmp community
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp community
  Community String    Community Type
  ------------------  ----------------
  Jack                RW
  ```

- Usage:
  ```
  show runningconfiguration snmp community --json
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp community --json
  {'Jack': {'TYPE': 'RW'}}
  ```

**show runningconfiguration snmp user**

This command display the SNMP user settings.

- Usage:
  ```
  show runningconfiguration snmp user
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp user
  User    Permission Type    Type    Auth Type    Auth Password    Encryption Type    Encryption Password
  ------  -----------------  ------  -----------  ---------------  -----------------  ---------------------
  Travis  RO                 Priv    SHA          TravisAuthPass   AES                TravisEncryptPass
  ```

- Usage:
  ```
  show runningconfiguration snmp user --json
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp user --json
  {'Travis': {'SNMP_USER_TYPE': 'Priv', 'SNMP_USER_PERMISSION': 'RO', 'SNMP_USER_AUTH_TYPE': 'SHA', 'SNMP_USER_AUTH_PASSWORD': 'TravisAuthPass', 'SNMP_USER_ENCRYPTION_TYPE': 'AES', 'SNMP_USER_ENCRYPTION_PASSWORD': 'TravisEncryptPass'}}
  ```


### SNMP Config commands

This sub-section explains how to configure SNMP.

**config snmp location add/del/modify**

This command is used to add, delete, or modify the SNMP location.

- Usage:
  ```
  config snmp location (add | del | modify) <location>
  ```

- Example (Add new SNMP location "Emerald City" if it does not already exist):
  ```
  admin@sonic:~$ sudo config snmp location add Emerald City
  SNMP Location Emerald City has been added to configuration
  Restarting SNMP service...
  ```

- Example (Delete SNMP location "Emerald City" if it already exists):
  ```
  admin@sonic:~$ sudo config snmp location del Emerald City
  SNMP Location Emerald City removed from configuration
  Restarting SNMP service...
  ```

- Example (Modify SNMP location "Emerald City" to "Redmond"):
  ```
  admin@sonic:~$ sudo config snmp location modify Redmond
  SNMP location Redmond modified in configuration
  Restarting SNMP service...
  ```

**config snmp contact add/del/modify**

This command is used to add, delete, or modify the SNMP contact.

- Usage:
  ```
  config snmp contact add <contact> <contact_email>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp contact add joe joe@contoso.com
  Contact name joe and contact email joe@contoso.com have been added to configuration
  Restarting SNMP service...
  ```

- Usage:
  ```
  config snmp contact del <contact>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp contact del joe
  SNMP contact joe removed from configuration
  Restarting SNMP service...
  ```

- Usage:
  ```
  config snmp contact modify <contact> <contact_email>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp contact modify test test@contoso.com
  SNMP contact test and contact email test@contoso.com updated
  Restarting SNMP service...
  ```

**config snmp community add/del/replace**

This command is used to add, delete, or replace the SNMP community.

- Usage:
  ```
  config snmp community add <community> (RO | RW)
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp community add testcomm ro
  SNMP community testcomm added to configuration
  Restarting SNMP service...
  ```

- Usage:
  ```
  config snmp community del <community>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp community del testcomm
  SNMP community testcomm removed from configuration
  Restarting SNMP service...
  ```

- Usage:
  ```
  config snmp community replace <community> <new_community>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp community replace testcomm newtestcomm
  SNMP community newtestcomm added to configuration
  SNMP community newtestcomm replace community testcomm
  Restarting SNMP service...
  ```

**config snmp user add/del**

This command is used to add or delete the SNMP user for SNMPv3.

- Usage:
  ```
  config snmp user add <user> (noAuthNoPriv | AuthNoPriv | Priv) (RO | RW) [[(MD5 | SHA | MMAC-SHA-2) <auth_password>] [(DES |AES) <encrypt_password>]]
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp user add testuser1 noauthnopriv ro
  SNMP user testuser1 added to configuration
  Restarting SNMP service...
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp user add testuser2 authnopriv ro sha testuser2_auth_pass
  SNMP user testuser2 added to configuration
  Restarting SNMP service...
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp user add testuser3 priv rw md5 testuser3_auth_pass aes testuser3_encrypt_pass
  SNMP user testuser3 added to configuration
  Restarting SNMP service...
  ```

- Usage:
  ```
  config snmp user del <user>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config snmp user del testuser1
  SNMP user testuser1 removed from configuration
  Restarting SNMP service...
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#snmp)

## Startup & Running Configuration

### Startup Configuration

**show startupconfiguration bgp**

This command is used to display the startup configuration for the BGP module.

- Usage:
  ```
  show startupconfiguration bgp
  ```

- Example:
  ```
  admin@sonic:~$ show startupconfiguration bgp
  Routing-Stack is: frr
  !
  ! =========== Managed by sonic-cfggen DO NOT edit manually! ====================
  ! generated by templates/quagga/bgpd.conf.j2 with config DB data
  ! file: bgpd.conf
  !
  !
  hostname T1-2
  password zebra
  log syslog informational
  log facility local4
  ! enable password !
  !
  ! bgp multiple-instance
  !
  route-map FROM_BGP_SPEAKER_V4 permit 10
  !
  route-map TO_BGP_SPEAKER_V4 deny 10
  !
  router bgp 65000
    bgp log-neighbor-changes
    bgp bestpath as-path multipath-relax
    no bgp default ipv4-unicast
    bgp graceful-restart restart-time 180

  <Only the partial output is shown here. In actual command, more configuration information will be displayed>
  ```

### Running Configuration
This sub-section explains the show commands for displaying the running configuration for the following modules.
1) bgp
2) interfaces
3) ntp
4) snmp
5) all
6) acl
7) ports
8) syslog
9) copp

**show runningconfiguration all**

This command displays the entire running configuration.

- Usage:
  ```
  show runningconfiguration all
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration all
  ```

**show runningconfiguration bgp**

This command displays the running configuration of the BGP module.

- Usage:
  ```
  show runningconfiguration bgp
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration bgp
  ```

**show runningconfiguration interfaces**

This command displays the running configuration for the "interfaces".

- Usage:
  ```
  show runningconfiguration interfaces
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration interfaces
  ```

**show runningconfiguration ntp**

This command displays the running configuration of the ntp module.

- Usage:
  ```
  show runningconfiguration ntp
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration ntp
  NTP Servers
  -------------
  1.1.1.1
  2.2.2.2
  ```

**show runningconfiguration syslog**

This command displays the running configuration of the syslog module.

- Usage:
  ```
  show runningconfiguration syslog
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration syslog
  Syslog Servers
  ----------------
  4.4.4.4
  5.5.5.5
  ```


**show runningconfiguration snmp**

This command displays the running configuration of the snmp module.

- Usage:
  ```
  show runningconfiguration snmp
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration snmp
  ```

**show runningconfiguration acl**

 This command displays the running configuration of the acls

- Usage:
  ```
  show runningconfiguration acl
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration acl
  ```

 **show runningconfiguration ports**

 This command displays the running configuration of the ports

- Usage:
  ```
  show runningconfiguration ports [<portname>]
  ```

- Examples:
  ```
  admin@sonic:~$ show runningconfiguration ports
  ```

  ```
  admin@sonic:~$ show runningconfiguration ports Ethernet0
  ```

 **show runningconfiguration copp**

 This command displays the running configuration of copp

- Usage:
  ```
  show runningconfiguration copp
  ```

- Example:
  ```
  admin@sonic:~$ show runningconfiguration copp
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#Startup--Running-Configuration)


## Static routing

### Static routing Config Commands

This sub-section explains of commands is used to add or remove the static route. On multi-ASIC platforms, the `-n`/`--namespace` option is required; on single-ASIC platforms it is optional.

**config route add**

This command is used to add a static route. Note that prefix /nexthop vrf`s and interface name are optional.

- Usage:

  ```
  config route [-n <namespace>] add prefix [vrf <vrf>] <A.B.C.D/M> nexthop [vrf <vrf>] <A.B.C.D> dev <interface name>
  ```

- Example:

  ```
  admin@sonic:~$ config route add prefix 2.2.3.4/32 nexthop 30.0.0.9
  admin@sonic:~$ config route add prefix 4.0.0.0/24 nexthop dev Ethernet32.10
  ```

It also supports ECMP, and adding a new nexthop to the existing prefix will complement it and not overwrite them.

- Example:

  ```
  admin@sonic:~$ sudo config route add prefix 2.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.9
  admin@sonic:~$ sudo config route add prefix 2.2.3.4/32 nexthop vrf Vrf-BLUE 30.0.0.10
  ```

  On multi-ASIC platforms, specify the namespace (e.g. `-n asic0`):

  ```
  admin@sonic:~$ sudo config route -n asic0 add prefix 2.2.3.4/32 nexthop 30.0.0.9
  ```

**config route del**

This command is used to remove a static route. Note that prefix /nexthop vrf`s and interface name are optional.

- Usage:

  ```
  config route [-n <namespace>] del prefix [vrf <vrf>] <A.B.C.D/M> nexthop [vrf <vrf>] <A.B.C.D> dev <interface name>
  ```

- Example:

  ```
  admin@sonic:~$ sudo config route del prefix 2.2.3.4/32 nexthop vrf Vrf-RED 30.0.0.9
  admin@sonic:~$ sudo config route del prefix 2.2.3.4/32 nexthop vrf Vrf-BLUE 30.0.0.10
  ```

  On multi-ASIC platforms, specify the namespace (e.g. `-n asic0`):

  ```
  admin@sonic:~$ sudo config route -n asic0 del prefix 2.2.3.4/32 nexthop 30.0.0.9
  ```

This sub-section explains of command is used to show current routes.

**show ip route**

- Usage:

  ```
  show ip route
  ```

- Example:

  ```
  admin@sonic:~$ show ip route
  Codes: K - kernel route, C - connected, S - static, R - RIP,
         O - OSPF, I - IS-IS, B - BGP, E - EIGRP, N - NHRP,
         T - Table, v - VNC, V - VNC-Direct, A - Babel, D - SHARP,
         F - PBR, f - OpenFabric,
         > - selected route, * - FIB route, q - queued, r - rejected, b - backup

  S>* 0.0.0.0/0 [200/0] via 192.168.111.3, eth0, weight 1, 3d03h58m
  S>  1.2.3.4/32 [1/0] via 30.0.0.7, weight 1, 00:00:06
  C>* 10.0.0.18/31 is directly connected, Ethernet36, 3d03h57m
  C>* 10.0.0.20/31 is directly connected, Ethernet40, 3d03h57m
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#static-routing)

## Subinterfaces

### Subinterfaces Show Commands

**show subinterfaces status**

This command displays all the subinterfaces that are configured on the device and its current status.

- Usage:
  ```
  show subinterfaces status [<subinterfacename>] [-d <display>] [-n <namespace>]
  ```

- Options:
  - _-d,--display_: Show interfaces (all | frontend). Default is all on single-ASIC and frontend on multi-ASIC.
  - _-n,--namespace_: Specify one namespace on multi-ASIC systems. Omit `-n` to display subinterfaces from all namespaces. `all` is not an accepted value.

- Example:
  ```
  admin@sonic:~$ show subinterfaces status
  Sub port interface    Speed    MTU    Vlan    Admin                 Type
  ------------------  -------  -----  ------  -------  -------------------
      Eth64.10          100G   9100    100       up  dot1q-encapsulation
      Ethernet0.100     100G   9100    100       up  dot1q-encapsulation
  ```

- Example (Multi-ASIC, show subinterfaces from all namespaces):
  ```
  admin@sonic:~$ show subinterfaces status
  Sub port interface    Namespace    Speed    MTU    Vlan    Admin                 Type
  ------------------  -----------  -------  -----  ------  -------  -------------------
      Eth1000.100        asic1      100G    9100    100       up  dot1q-encapsulation
      Ethernet0.100      asic0      100G    9100    100       up  dot1q-encapsulation
  ```

- Example (Multi-ASIC, show subinterfaces for a specific namespace):
  ```
  admin@sonic:~$ show subinterfaces status -n asic0
  Sub port interface    Speed    MTU    Vlan    Admin                 Type
  ------------------  -------  -----  ------  -------  -------------------
      Ethernet0.100     100G   9100    100       up  dot1q-encapsulation
  ```

### Subinterfaces Config Commands

This sub-section explains how to configure subinterfaces.

**config subinterface add**

This command is used to add a subinterface.

- Usage:
  ```
  config subinterface [-n <namespace>] [-s <redis_unix_socket_path>] add <subinterface_name> [<vid>]
  ```

- Options:
  - _-n,--namespace_: Namespace name (required on multi-ASIC systems)
  - _-s,--redis-unix-socket-path_: Unix socket path for redis connection

- Arguments:
  - _subinterface_name_: Name of the subinterface (e.g., Ethernet0.100, Eth64.100)
  - _vid_: VLAN ID (1-4094). Required for short name subinterfaces (e.g., Eth64.100, Po1.100). Optional for long name subinterfaces (e.g., Ethernet0.100, PortChannel1.100) where the VLAN ID can be inferred from the name suffix.

- Notes:
  - The total subinterface name length must not exceed 15 characters.
  - On platforms with large interface indices (for example, `Ethernet1000`), use the short name form (for example, `Eth1000.100`) if the long name would exceed 15 characters.
  - For long name subinterfaces, the extra `<vid>` argument can be omitted even though `config subinterface add --help` prints `<vid>`.

- Example (Create the subinterface with name "Ethernet0.100"):
  ```
  admin@sonic:~$ sudo config subinterface add Ethernet0.100
  ```

- Example (Create the subinterface with name "Eth64.100" with explicit VLAN ID):
  ```
  admin@sonic:~$ sudo config subinterface add Eth64.100 100
  ```

- Example (Multi-ASIC, create a subinterface in a specific namespace):
  ```
  admin@sonic:~$ sudo config subinterface -n asic0 add Ethernet0.100
  ```

- Example (Multi-ASIC, create a subinterface using a Redis unix socket path):
  ```
  admin@sonic:~$ sudo config subinterface -n asic1 -s /var/run/redis1/redis.sock add Eth1000.100 100
  ```

**config subinterface del**

This command is used to delete a subinterface.

- Usage:
  ```
  config subinterface [-n <namespace>] [-s <redis_unix_socket_path>] del <subinterface_name>
  ```

- Options:
  - _-n,--namespace_: Namespace name (required on multi-ASIC systems)
  - _-s,--redis-unix-socket-path_: Unix socket path for redis connection

- Arguments:
  - _subinterface_name_: Name of the subinterface to delete

- Example (Delete the subinterface with name "Ethernet0.100"):
  ```
  admin@sonic:~$ sudo config subinterface del Ethernet0.100
  ```

- Example (Delete the subinterface with name "Eth64.100"):
  ```
  admin@sonic:~$ sudo config subinterface del Eth64.100
  ```

- Example (Multi-ASIC, delete a subinterface in a specific namespace):
  ```
  admin@sonic:~$ sudo config subinterface -n asic0 del Ethernet0.100
  ```

- Example (Multi-ASIC, delete a subinterface using a Redis unix socket path):
  ```
  admin@sonic:~$ sudo config subinterface -n asic1 -s /var/run/redis1/redis.sock del Eth1000.100
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#subinterfaces)


## Switchport Modes
### Switchport Modes Config Commands
This subsection explains how to configure switchport modes on a Port/PortChannel.
**config switchport mode **
Usage:
  ```
  config switchport mode <access|trunk|routed> <member_portname/member_portchannel>
  ```
- Example (Config switchport mode access on "Ethernet0):
  ```
  admin@sonic:~$ sudo config switchport mode access Ethernet0
  ```
- Example (Config switchport mode trunk on "Ethernet4"):
  ```
  admin@sonic:~$ sudo config switchport mode trunk Ethernet4
  ```
- Example (Config switchport mode routed on "Ethernet12"):
  ```
  admin@sonic:~$ sudo config switchport mode routed Ethernet12
  `
``
Go Back To [Beginning of the document](#) or [Beginning of this section](#switchport-modes)


## Syslog

### Syslog Show Commands

This subsection explains how to display syslog related configuration.

**show syslog**

This command displays configured syslog servers.

- Usage:
  ```
  show syslog
  ```

- Example:
  ```
  admin@sonic:~$ show syslog
  SERVER IP    SOURCE IP    PORT    VRF
  -----------  -----------  ------  -------
  2.2.2.2      1.1.1.1      514     default
  ```

**show syslog rate-limit-host**

This command displays rate limit configuration for host.

- Usage
  ```
  show syslog rate-limit-host
  ```

- Example:
  ```
  admin@sonic:~$ show syslog rate-limit-host
  INTERVAL     BURST
  ----------   --------
  500          50000
  ```

**show syslog rate-limit-container**

This command displays rate limit configuration for containers.

- Usage
  ```
  show syslog rate-limit-container [<service_name>] -n [<namespace>]
  ```

- Example:
  ```
  admin@sonic:~$ show syslog rate-limit-container
  SERVICE         INTERVAL    BURST
  --------------  ----------  -------
  bgp             0           0
  database        300         20000
  gnmi            300         20000
  lldp            300         20000
  mgmt-framework  300         20000
  pmon            300         20000
  radv            300         20000
  snmp            300         20000
  swss            300         20000
  syncd           300         20000
  teamd           300         20000

  admin@sonic:~$ show syslog rate-limit-container bgp
  SERVICE         INTERVAL    BURST
  --------------  ----------  -------
  bgp             0           0

  # Multi ASIC
  show syslog rate-limit-container
  SERVICE    INTERVAL     BURST
  --------   ----------   --------
  bgp        500          N/A
  snmp       300          20000
  swss       2000         12000
  Namespace asic0:
  SERVICE    INTERVAL     BURST
  --------   ----------   --------
  bgp        500          N/A
  snmp       300          20000
  swss       2000         12000

  # Multi ASIC
  show syslog rate-limit-container bgp
  SERVICE    INTERVAL     BURST
  --------   ----------   --------
  bgp        500          5000
  Namespace asic0:
  SERVICE    INTERVAL     BURST
  --------   ----------   --------
  bgp        500          5000

  # Multi ASIC
  show syslog rate-limit-container bgp -n asic1
  Namespace asic1:
  SERVICE    INTERVAL     BURST
  --------   ----------   --------
  bgp        500          5000
  ```

### Syslog Config Commands

This subsection explains how to configure syslog.

**config syslog add**

This command is used to add a syslog server to the syslog server list.
Note that more that one syslog server can be added in the device.

- Usage:
  ```
  config syslog add <server_address>
  ```

- Parameters:
  - _server_address_: syslog server IP address
  - _source_: syslog source IP address
  - _port_: syslog server UDP port
  - _vrf_: syslog VRF device

- Example:
  ```
  admin@sonic:~$ sudo config syslog add 2.2.2.2 --source 1.1.1.1 --port 514 --vrf default
  ```

**config syslog del**

This command is used to delete the configured syslog server.

- Usage:
  ```
  config syslog del <server_address>
  ```

- Parameters:
  - _server_address_: syslog server IP address

- Example:
  ```
  admin@sonic:~$ sudo config syslog del 2.2.2.2
  ```

**config syslog rate-limit-host**

This command is used to configure syslog rate limit for host.

- Usage:
  ```
  config syslog rate-limit-host
  ```

- Parameters:
  - _interval_: determines the amount of time that is being measured for rate limiting.
  - _burst_: defines the amount of messages, that have to occur in the time limit of interval, to trigger rate limiting

- Example:
  ```
  admin@sonic:~$ sudo config syslog rate-limit-host --interval 300 --burst 20000
  ```

**config syslog rate-limit-container**

This command is used to configure syslog rate limit for containers.

- Usage:
  ```
  config syslog rate-limit-container <container-name>
  ```

- Parameters:
  - _interval_: determines the amount of time that is being measured for rate limiting.
  - _burst_: defines the amount of messages, that have to occur in the time limit of interval, to trigger rate limiting
  - _namespace_: namespace name or all. Value "default" indicates global namespace.

- Example:
  ```
  # Config bgp for all namespaces. For multi ASIC platforms, bgp service in all namespaces will be affected.
  # For single ASIC platforms, bgp service in global namespace will be affected.
  admin@sonic:~$ sudo config syslog rate-limit-container bgp --interval 300 --burst 20000

  # Config bgp for global namespace only.
  config syslog rate-limit-container bgp --interval 300 --burst 20000 -n default

  # Config bgp for asic0 namespace only.
  config syslog rate-limit-container bgp --interval 300 --burst 20000 -n asic0
  ```

**config syslog rate-limit-feature enable**

This command is used to enable syslog rate limit feature.

- Usage:
  ```
  config syslog rate-limit-feature enable [<service_name>] -n [<namespace>]
  ```

- Example:
  ```
  # Enable syslog rate limit for all services in all namespaces
  admin@sonic:~$ sudo config syslog rate-limit-feature enable

  # Enable syslog rate limit for all services in global namespace
  config syslog rate-limit-feature enable -n default

  # Enable syslog rate limit for all services in asic0 namespace
  config syslog rate-limit-feature enable -n asic0

  # Enable syslog rate limit for database in all namespaces
  config syslog rate-limit-feature enable database

  # Enable syslog rate limit for database in default namespace
  config syslog rate-limit-feature enable database -n default

  # Enable syslog rate limit for database in asci0 namespace
  config syslog rate-limit-feature enable database -n asci0
  ```

**config syslog rate-limit-feature disable**

This command is used to disable syslog rate limit feature.

- Usage:
  ```
  config syslog rate-limit-feature disable [<service_name>] -n [<namespace>]
  ```

- Example:
  ```
  # Disable syslog rate limit for all services in all namespaces
  admin@sonic:~$ sudo config syslog rate-limit-feature disable

  # Disable syslog rate limit for all services in global namespace
  config syslog rate-limit-feature disable -n default

  # Disable syslog rate limit for all services in asic0 namespace
  config syslog rate-limit-feature disable -n asic0

  # Disable syslog rate limit for database in all namespaces
  config syslog rate-limit-feature disable database

  # Disable syslog rate limit for database in default namespace
  config syslog rate-limit-feature disable database -n default

  # Disable syslog rate limit for database in asci0 namespace
  config syslog rate-limit-feature disable database -n asci0
  ```

**config syslog level**

This command is used to configure log level for a given log identifier.

- Usage:
  ```
  config syslog level -i <log_identifier> -l <log_level> --container [<container_name>] --program [<program_name>]

  config syslog level -i <log_identifier> -l <log_level> --container [<container_name>] --pid [<process_id>]

  config syslog level -i <log_identifier> -l <log_level> ---pid [<process_id>]
  ```

- Example:

  ```
  # Update the log level without refresh the configuration
  config syslog level -i xcvrd -l DEBUG

  # Update the log level and send SIGHUP to xcvrd running in PMON
  config syslog level -i xcvrd -l DEBUG --container pmon --program xcvrd

  # Update the log level and send SIGHUP to PID 20 running in PMON
  config syslog level -i xcvrd -l DEBUG --container pmon --pid 20

  # Update the log level and send SIGHUP to PID 20 running in host
  config syslog level -i xcvrd -l DEBUG --pid 20
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#syslog)

## System State

### Processes

This command is used to determine the CPU utilization. It also lists the active processes along with their corresponding process ID and other relevant parameters.

This sub-section explains the various "processes" specific data that includes the following.
1) cpu      Show processes CPU info
2) memory   Show processes memory info
3) summary  Show processes info

“show processes” commands provide a wrapper over linux’s “top” command. “show process cpu” sorts the processes being displayed by cpu-utilization, whereas “show process memory” does it attending to processes’ memory-utilization.

**show processes cpu**

This command displays the current CPU usage by process. This command uses linux's "top -bn 1 -o %CPU" command to display the output.

- Usage:
  ```
  show processes cpu
  ```

*TIP: Users can pipe the output to "head" to display only the "n" number of lines (e.g., `show processes cpu | head -n 10`)*

- Example:
  ```
  admin@sonic:~$ show processes cpu
  top - 23:50:08 up  1:18,  1 user,  load average: 0.25, 0.29, 0.25
  Tasks: 161 total,   1 running, 160 sleeping,   0 stopped,   0 zombie
  %Cpu(s):  3.8 us,  1.0 sy,  0.0 ni, 95.1 id,  0.1 wa,  0.0 hi,  0.0 si,  0.0 st
  KiB Mem:   8181216 total,  1161060 used,  7020156 free,   105656 buffers
  KiB Swap:        0 total,        0 used,        0 free.   557560 cached Mem

    PID USER      PR  NI    VIRT    RES    SHR S  %CPU %MEM     TIME+ COMMAND
   2047 root      20   0  683772 109288  39652 S  23.8  1.3   7:44.79 syncd
   1351 root      20   0   43360   5616   2844 S  11.9  0.1   1:41.56 redis-server
  10093 root      20   0   21944   2476   2088 R   5.9  0.0   0:00.03 top
      1 root      20   0   28992   5508   3236 S   0.0  0.1   0:06.42 systemd
      2 root      20   0       0      0      0 S   0.0  0.0   0:00.00 kthreadd
      3 root      20   0       0      0      0 S   0.0  0.0   0:00.56 ksoftirqd/0
      5 root       0 -20       0      0      0 S   0.0  0.0   0:00.00 kworker/0:0H
  ...
  ```

*TIP: Advanced users can view individual processes using variations of the `ps` command (e.g., `ps -ax | grep <process name>`)*

**show processes memory**

This command displays the current memory usage by processes. This command uses linux's "top -bn 1 -o %MEM" command to display the output.

- Usage:
  ```
  show processes memory
  ```

*NOTE that pipe option can be used using " | head -n" to display only the "n" number of lines*

- Example:
  ```
  admin@sonic:~$ show processes memory
  top - 23:41:24 up 7 days, 39 min,  2 users,  load average: 1.21, 1.19, 1.18
  Tasks: 191 total,   2 running, 189 sleeping,   0 stopped,   0 zombie
  %Cpu(s):  2.8 us, 20.7 sy,  0.0 ni, 76.3 id,  0.0 wa,  0.0 hi,  0.2 si,  0.0 st
  KiB Mem :  8162264 total,  5720412 free,   945516 used,  1496336 buff/cache
  KiB Swap:        0 total,        0 free,        0 used.  6855632 avail Mem

    PID USER      PR  NI    VIRT    RES    SHR S  %CPU %MEM     TIME+ COMMAND
  18051 root      20   0  851540 274784   8344 S   0.0  3.4   0:02.77 syncd
  17760 root      20   0 1293428 259212  58732 S   5.9  3.2  96:46.22 syncd
    508 root      20   0  725364  76244  38220 S   0.0  0.9   4:54.49 dockerd
  30853 root      20   0   96348  56824   7880 S   0.0  0.7   0:00.98 show
  17266 root      20   0  509876  49772  30640 S   0.0  0.6   0:06.36 docker
  24891 admin     20   0  515864  49560  30644 S   0.0  0.6   0:05.54 docker
  17643 admin     20   0  575668  49428  30628 S   0.0  0.6   0:06.29 docker
  23885 admin     20   0  369552  49344  30840 S   0.0  0.6   0:05.57 docker
  18055 root      20   0  509076  49260  30296 S   0.0  0.6   0:06.36 docker
  17268 root      20   0  371120  49052  30372 S   0.0  0.6   0:06.45 docker
   1227 root      20   0  443284  48640  30100 S   0.0  0.6   0:41.91 docker
  23785 admin     20   0  443796  48552  30128 S   0.0  0.6   0:05.58 docker
  17820 admin     20   0  435088  48144  29480 S   0.0  0.6   0:06.33 docker
    506 root      20   0 1151040  43140  23964 S   0.0  0.5   8:51.08 containerd
  18437 root      20   0   84852  26388   7380 S   0.0  0.3  65:59.76 python3.6
  ```


**show processes summary**

This command displays the current summary information about all the processes

- Usage:
  ```
  show processes summary
  ```

- Example:
  ```
  admin@sonic:~$ show processes summary
  PID  PPID CMD                         %MEM %CPU
  1       0 /sbin/init                   0.0  0.0
  2       0 [kthreadd]                   0.0  0.0
  3       2 [ksoftirqd/0]                0.0  0.0
  5       2 [kworker/0:0H]               0.0  0.0
  ...
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#System-State)

### Services & Memory

These commands are used to know the services that are running and the memory that is utilized currently.


**show services**

This command displays the state of all the SONiC processes running inside a docker container. This helps to identify the status of SONiC’s critical processes.

- Usage:
  ```
  show services
  ```

- Example:
  ```
  admin@sonic:~$ show services
  dhcp_relay      docker
  ---------------------------
  UID        PID  PPID  C STIME TTY          TIME CMD
  root         1     0  0 05:26 ?        00:00:12 /usr/bin/python /usr/bin/supervi
  root        24     1  0 05:26 ?        00:00:00 /usr/sbin/rsyslogd -n

  nat     docker
  ---------------------------
  USER       PID PPID  C STIME TTY          TIME CMD
  root         1    0  0 05:26 ?        00:00:12 /usr/bin/python /usr/bin/supervisord
  root        18    1  0 05:26 ?        00:00:00 /usr/sbin/rsyslogd -n
  root        23    1  0 05:26 ?        00:00:01 /usr/bin/natmgrd
  root        34    1  0 05:26 ?        00:00:00 /usr/bin/natsyncd

  snmp    docker
  ---------------------------
  UID        PID  PPID  C STIME TTY          TIME CMD
  root         1     0  0 05:26 ?        00:00:16 /usr/bin/python /usr/bin/supervi
  root        24     1  0 05:26 ?        00:00:02 /usr/sbin/rsyslogd -n
  Debian-+    29     1  0 05:26 ?        00:00:04 /usr/sbin/snmpd -f -LS4d -u Debi
  root        31     1  1 05:26 ?        00:15:10 python3.6 -m sonic_ax_impl

  syncd   docker
  ---------------------------
  UID        PID  PPID  C STIME TTY          TIME CMD
  root         1     0  0 05:26 ?        00:00:13 /usr/bin/python /usr/bin/supervi
  root        12     1  0 05:26 ?        00:00:00 /usr/sbin/rsyslogd -n
  root        17     1  0 05:26 ?        00:00:00 /usr/bin/dsserve /usr/bin/syncd
  root        27    17 22 05:26 ?        04:09:30 /usr/bin/syncd --diag -p /usr/sh
  root        51    27  0 05:26 ?        00:00:01 /usr/bin/syncd --diag -p /usr/sh

  swss    docker
  ---------------------------
  UID        PID  PPID  C STIME TTY          TIME CMD
  root         1     0  0 05:26 ?        00:00:29 /usr/bin/python /usr/bin/supervi
  root        25     1  0 05:26 ?        00:00:00 /usr/sbin/rsyslogd -n
  root        30     1  0 05:26 ?        00:00:13 /usr/bin/orchagent -d /var/log/s
  root        42     1  1 05:26 ?        00:12:40 /usr/bin/portsyncd -p /usr/share
  root        45     1  0 05:26 ?        00:00:00 /usr/bin/intfsyncd
  root        48     1  0 05:26 ?        00:00:03 /usr/bin/neighsyncd
  root        59     1  0 05:26 ?        00:00:01 /usr/bin/vlanmgrd
  root        92     1  0 05:26 ?        00:00:01 /usr/bin/intfmgrd
  root      3606     1  0 23:36 ?        00:00:00 bash -c /usr/bin/arp_update; sle
  root      3621  3606  0 23:36 ?        00:00:00 sleep 300

  ...
  ```

**show system-memory**

This command displays the system-wide memory utilization information – just a wrapper over linux native “free” command

- Usage:
  ```
  show system-memory
  ```

- Example:
  ```
  admin@sonic:~$ show system-memory
  Command: free -m -h
               total       used       free     shared    buffers     cached
  Mem:          3.9G       2.0G       1.8G        33M       324M       791M
  -/+ buffers/cache:       951M       2.9G
  Swap:           0B         0B         0B
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#System-State)

### System-Health

These commands are used to monitor the system current running services and hardware state.

**show system-health summary**

This command displays the current status of 'Services' and 'Hardware' under monitoring.
If any of the elements under each of these two sections is 'Not OK' a proper message will appear under the relevant section.

- Usage:
  ```
  show system-health summary
  ```

- Example:
  ```
  admin@sonic:~$ show system-health summary
  System status summary

  System status LED  red
  Services:
    Status: Not OK
    Not Running: 'telemetry', 'sflowmgrd'
  Hardware:
    Status: OK
  ```
  ```
  admin@sonic:~$ show system-health summary
  System status summary

  System status LED  green
  Services:
    Status: OK
  Hardware:
    Status: OK
  ```

**show system-health monitor-list**

This command displays a list of all current 'Services' and 'Hardware' being monitored, their status and type.

- Usage:
  ```
  show system-health monitor-list
  ```

- Example:
  ```
  admin@sonic:~$ show system-health monitor-list
  System services and devices monitor list

  Name            Status    Type
  --------------  --------  ----------
  telemetry       Not OK    Process
  orchagent       Not OK    Process
  neighsyncd      OK        Process
  vrfmgrd         OK        Process
  dialout_client  OK        Process
  zebra           OK        Process
  rsyslog         OK        Process
  snmpd           OK        Process
  redis_server    OK        Process
  intfmgrd        OK        Process
  vxlanmgrd       OK        Process
  lldpd_monitor   OK        Process
  portsyncd       OK        Process
  var-log         OK        Filesystem
  lldpmgrd        OK        Process
  syncd           OK        Process
  sonic           OK        System
  buffermgrd      OK        Process
  portmgrd        OK        Process
  staticd         OK        Process
  bgpd            OK        Process
  lldp_syncd      OK        Process
  bgpcfgd         OK        Process
  snmp_subagent   OK        Process
  root-overlay    OK        Filesystem
  fpmsyncd        OK        Process
  sflowmgrd       OK        Process
  vlanmgrd        OK        Process
  nbrmgrd         OK        Process
  PSU 2           OK        PSU
  psu_1_fan_1     OK        Fan
  psu_2_fan_1     OK        Fan
  fan11           OK        Fan
  fan10           OK        Fan
  fan12           OK        Fan
  ASIC            OK        ASIC
  fan1            OK        Fan
  PSU 1           OK        PSU
  fan3            OK        Fan
  fan2            OK        Fan
  fan5            OK        Fan
  fan4            OK        Fan
  fan7            OK        Fan
  fan6            OK        Fan
  fan9            OK        Fan
  fan8            OK        Fan
  ```

**show system-health detail**

This command displays the current status of 'Services' and 'Hardware' under monitoring.
If any of the elements under each of these two sections is 'Not OK' a proper message will appear under the relevant section.
In addition, displays a list of all current 'Services' and 'Hardware' being monitored and a list of ignored elements.

- Usage:
  ```
  show system-health detail
  ```

- Example:
  ```
  admin@sonic:~$ show system-health detail
  System status summary

  System status LED  red
  Services:
    Status: Not OK
    Not Running: 'telemetry', 'orchagent'
  Hardware:
    Status: OK

  System services and devices monitor list

  Name            Status    Type
  --------------  --------  ----------
  telemetry       Not OK    Process
  orchagent       Not OK    Process
  neighsyncd      OK        Process
  vrfmgrd         OK        Process
  dialout_client  OK        Process
  zebra           OK        Process
  rsyslog         OK        Process
  snmpd           OK        Process
  redis_server    OK        Process
  intfmgrd        OK        Process
  vxlanmgrd       OK        Process
  lldpd_monitor   OK        Process
  portsyncd       OK        Process
  var-log         OK        Filesystem
  lldpmgrd        OK        Process
  syncd           OK        Process
  sonic           OK        System
  buffermgrd      OK        Process
  portmgrd        OK        Process
  staticd         OK        Process
  bgpd            OK        Process
  lldp_syncd      OK        Process
  bgpcfgd         OK        Process
  snmp_subagent   OK        Process
  root-overlay    OK        Filesystem
  fpmsyncd        OK        Process
  sflowmgrd       OK        Process
  vlanmgrd        OK        Process
  nbrmgrd         OK        Process
  PSU 2           OK        PSU
  psu_1_fan_1     OK        Fan
  psu_2_fan_1     OK        Fan
  fan11           OK        Fan
  fan10           OK        Fan
  fan12           OK        Fan
  ASIC            OK        ASIC
  fan1            OK        Fan
  PSU 1           OK        PSU
  fan3            OK        Fan
  fan2            OK        Fan
  fan5            OK        Fan
  fan4            OK        Fan
  fan7            OK        Fan
  fan6            OK        Fan
  fan9            OK        Fan
  fan8            OK        Fan

  System services and devices ignore list

  Name         Status    Type
  -----------  --------  ------
  psu.voltage  Ignored   Device
  ```

**show system-health dpu <option>**

This is a smartswitch specific cli.  This cli shows the midplane, control plane and data plane health of the DPU modules in the smartswitch.

This can take two forms of "<option>" 1. DPU module name (ex: DPU0) 2. all, which will list all the DPUs in the smartswitch

- Usage:
  ```
  show system-health dpu DPU0
  ```

- Example:
  ```
root@MtFuji-dut:/home/cisco# show system-health dpu DPU0
Name    Oper-Status    State-Detail             State-Value    Time                             Reason
------  -------------  -----------------------  -------------  -------------------------------  ------------------------------------------------------------------------------------
DPU0    Online         dpu_midplane_link_state  up             Mon Dec 23 05:12:17 PM UTC 2024
                       dpu_control_plane_state  up             Mon Dec 23 05:12:17 PM UTC 2024 All containers are up and running, host-ethlink-status: Uplink1/1 is UP
                       dpu_data_plane_state     up             Mon Dec 23 05:12:17 PM UTC 2024 DPU container named polaris is running, pdsagent running : OK, pciemgrd running : OK

root@MtFuji-dut:/home/cisco# show system-health dpu all
Name    Oper-Status    State-Detail             State-Value    Time                             Reason
------  -------------  -----------------------  -------------  -------------------------------  ------------------------------------------------------------------------------------
DPU0    Online         dpu_midplane_link_state  up             Mon Dec 23 05:12:17 PM UTC 2024
                       dpu_control_plane_state  up             Mon Dec 23 05:12:17 PM UTC 2024 All containers are up and running, host-ethlink-status: Uplink1/1 is UP
                       dpu_data_plane_state     up             Mon Dec 23 05:12:17 PM UTC 2024 DPU container named polaris is running, pdsagent running : OK, pciemgrd running : OK
DPU1    Online         dpu_midplane_link_state  up             Mon Dec 23 05:12:17 PM UTC 2024
                       dpu_control_plane_state  up             Mon Dec 23 05:12:17 PM UTC 2024 All containers are up and running, host-ethlink-status: Uplink1/1 is UP
                       dpu_data_plane_state     up             Mon Dec 23 05:12:17 PM UTC 2024 DPU container named polaris is running, pdsagent running : OK, pciemgrd running : OK

Go Back To [Beginning of the document](#) or [Beginning of this section](#System-Health)

## VLAN & FDB

### VLAN

#### VLAN show commands

**show vlan brief**

This command displays brief information about all the vlans configured in the device. It displays the vlan ID, IP address (if configured for the vlan), list of vlan member ports, whether the port is tagged or in untagged mode, the DHCPv4 Helper Address, the proxy ARP status, and the Static Anycast Gateway status. On multi-ASIC platforms, use -n to show a specific namespace or omit to show all namespaces.

- Usage:
  ```
  show vlan brief [-n <namespace>]
  ```

- Example:
  ```
  admin@sonic:~$ show vlan brief
  +-----------+------------------+-----------+----------------+-------------+--------------------------+-----------------------+
  |   VLAN ID | IP Address       | Ports     | Port Tagging   | Proxy ARP   | Static Anycast Gateway   | DHCP Helper Address   |
  +===========+==================+===========+================+=============+==========================+=======================+
  |         3 | 200.200.200.1/24 | Ethernet8 | untagged       | disabled    | enabled                  |                       |
  +-----------+------------------+-----------+----------------+-------------+--------------------------+-----------------------+
  |         4 | 100.200.200.1/24 | Ethernet4 | untagged       | disabled    | enabled                  |                       |
  +-----------+------------------+-----------+----------------+-------------+--------------------------+-----------------------+
  ```


**show vlan config**

This command displays all the vlan configuration. On multi-ASIC platforms, use -n to show a specific namespace or omit to show all namespaces.

- Usage:
  ```
  show vlan config [-n <namespace>]
  ```

- Example:
  ```
  admin@sonic:~$ show vlan config
  Name       VID  Member     Mode
  -------  -----  ---------  ------
  Vlan100    100  Ethernet0  tagged
  Vlan100    100  Ethernet4  tagged
  ```


#### VLAN Config commands

This sub-section explains how to configure the vlan and its member ports. On multi-ASIC platforms, -n/--namespace is required for all config vlan commands. On single-ASIC platforms it is optional.

**config vlan add/del**

This command is used to add or delete the vlan.

- Usage:
  ```
  config vlan [-n <namespace>] (add | del) <vlan_id>
  ```

- Example (Create the VLAN "Vlan100" if it does not already exist):
  ```
  admin@sonic:~$ sudo config vlan add 100
  ```

A VLAN cannot be deleted while it has IP addresses, members or VXLAN mappings, while it has DHCP relay configuration in the `DHCPV4_RELAY` or `DHCP_RELAY` table, or while a `DHCPV4_RELAY` entry uses it as `source_interface`. Remove those first; the DHCP relay errors name the command to run, except for a `DHCP_RELAY` entry that has no servers. Legacy DHCP servers in the `VLAN` entry are deleted with the VLAN. The `--no_restart_dhcp_relay` option no longer has any effect: `config vlan del` used to delete the VLAN's `DHCP_RELAY` entry and restart the DHCP relay service, and now refuses instead, the same as for `DHCPV4_RELAY`.


**config vlan add/del -m**
This command is used to add or delete multiple vlans via single command.
- Usage:
  ```
  config vlan [-n <namespace>] (add | del) -m <vlan_id>
  ```
- Example01 (Create the VLAN "Vlan100, Vlan101, Vlan102, Vlan103" if these does not already exist)
  ```
  admin@sonic:~$ sudo config vlan add -m 100-103
  ```
- Example02 (Create the VLAN "Vlan105, Vlan106, Vlan107, Vlan108" if these does not already exist):
  ```
  admin@sonic:~$ sudo config vlan add -m 105,106,107,108
  ```

**config vlan member add/del**

This command is to add or delete a member port into the already created vlan.

- Usage:
  ```
  config vlan [-n <namespace>] member add/del [-u|--untagged] <vlan_id> <member_portname>
  ```

*NOTE: Adding the -u or --untagged flag will set the member in "untagged" mode*


- Example:
  ```
  admin@sonic:~$ sudo config vlan member add 100 Ethernet0
  This command will add Ethernet0 as member of the vlan 100

  admin@sonic:~$ sudo config vlan member add 100 Ethernet4
  This command will add Ethernet4 as member of the vlan 100.
  ```
**config sag enable/disable**

This command is used to enable or disable static-anycast-gateway for a VLAN interface

- Usage:
  ```
  config vlan static-anycast-gateway enable/disable <vlan_id>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config vlan static-anycast-gateway enable 3
  static-anycast-gateway setting saved to ConfigDB
  admin@sonic:~$ sudo config vlan static-anycast-gateway disable 3
  static-anycast-gateway setting saved to ConfigDB
  ```

**config vlan member add/del -m -e**
This command is to add or delete a member port into multiple already created vlans.
- Usage:
  ```
  config vlan [-n <namespace>] member add/del [-m] [-e] <vlan_id> <member_portname>
  ```
*NOTE: -m flag multiple Vlans in range or comma separted list can be added as a member port.*
*NOTE: -e is used as an except flag as explained with examples below.*
- Example:
  ```
  admin@sonic:~$ sudo config vlan member add -m 100-103 Ethernet0
  This command will add Ethernet0 as member of the vlan 100, vlan 101, vlan 102, vlan 103

  admin@sonic:~$ sudo config vlan member add -m 100,101,102 Ethernet4
  This command will add Ethernet4 as member of the vlan 100, vlan 101, vlan 102

  admin@sonic:~$ sudo config vlan member add -e -m 104,105 Ethernet8
  Suppose vlan 100, vlan 101, vlan 102, vlan 103, vlan 104, vlan 105 are existing vlans. This command will add Ethernet8 as member of  vlan 100, vlan 101, vlan 102, vlan 103

  admin@sonic:~$ sudo config vlan member add -e 100 Ethernet12
  Suppose vlan 100, vlan 101, vlan 102, vlan 103, vlan 104, vlan 105 are existing vlans. This command will add Ethernet12 as member of vlan 101, vlan 102, vlan 103, vlan 104, vlan 105

  admin@sonic:~$ sudo config vlan member add all Ethernet20
  Suppose vlan 100, vlan 101, vlan 102, vlan 103, vlan 104, vlan 105 are existing vlans. This command will add Ethernet20 as member of vlan 100, vlan 101, vlan 102, vlan 103, vlan 104, vlan 105
  ```

**config proxy_arp enabled/disabled**

This command is used to enable or disable proxy ARP for a VLAN interface

- Usage:
  ```
  config vlan [-n <namespace>] proxy_arp <vlan_id> enabled/disabled
  ```

- Example:
  ```
  admin@sonic:~$ sudo config vlan proxy_arp 1000 enabled
  This command will enable proxy ARP for the interface 'Vlan1000'
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#vlan--FDB)

### FDB

#### FDB show commands

**show mac**

This command displays the MAC (FDB) entries either in full or partial as given below.
1) show mac - displays the full table
2) show mac -v <vlanid> - displays the MACs learnt on the particular VLAN ID.
3) show mac -p <port>  - displays the MACs learnt on the particular port.
4) show mac -a <mac-address> - display the MACs that match a specific mac-address
5) show mac -t <type> - display the MACs that match a specific type (static/dynamic)
6) show mac -c - display the count of MAC addresses
7) show mac -n <namespace> - display the MACs that belong to a specific namespace

To show the default MAC address aging time on the switch.

- Usage:
  ```
  show mac [-v <vlan_id>] [-p <port_name>] [-a <mac_address>] [-t <type>] [-c] [-n <namespace>]
  ```

- Example:
  ```
  admin@sonic:~$ show mac
  No.    Vlan  MacAddress         Port           Type
  -----  ------  -----------------  -----------  -------
    1    1000  E2:8C:56:85:4A:CD  Ethernet192    Dynamic
    2    1000  A0:1B:5E:47:C9:76  Ethernet192    Dynamic
    3    1000  AA:54:EF:2C:EE:30  Ethernet192    Dynamic
    4    1000  A4:3F:F2:17:A3:FC  Ethernet192    Dynamic
    5    1000  0C:FC:01:72:29:91  Ethernet192    Dynamic
    6    1000  48:6D:01:7E:C9:FD  Ethernet192    Dynamic
    7    1000  1C:6B:7E:34:5F:A6  Ethernet192    Dynamic
    8    1000  EE:81:D9:7B:93:A9  Ethernet192    Dynamic
    9    1000  CC:F8:8D:BB:85:E2  Ethernet192    Dynamic
   10    1000  0A:52:B3:9C:FB:6C  Ethernet192    Dynamic
   11    1000  C6:E2:72:02:D1:23  Ethernet192    Dynamic
   12    1000  8A:C9:5C:25:E9:28  Ethernet192    Dynamic
   13    1000  5E:CD:34:E4:94:18  Ethernet192    Dynamic
   14    1000  7E:49:1F:B5:91:B5  Ethernet192    Dynamic
   15    1000  AE:DD:67:F3:09:5A  Ethernet192    Dynamic
   16    1000  DC:2F:D1:08:4B:DE  Ethernet192    Dynamic
   17    1000  50:96:23:AD:F1:65  Ethernet192    Static
   18    1000  C6:C9:5E:AE:24:42  Ethernet192    Static
  Total number of entries 18
  ```

Optionally, you can specify a VLAN ID or interface name or type or mac-address in order to display only that particular entries

- Examples:
  ```
  admin@sonic:~$ show mac -v 1000
  No.    Vlan  MacAddress         Port           Type
  -----  ------  -----------------  -----------  -------
    1    1000  E2:8C:56:85:4A:CD  Ethernet192    Dynamic
    2    1000  A0:1B:5E:47:C9:76  Ethernet192    Dynamic
    3    1000  AA:54:EF:2C:EE:30  Ethernet192    Dynamic
    4    1000  A4:3F:F2:17:A3:FC  Ethernet192    Dynamic
    5    1000  0C:FC:01:72:29:91  Ethernet192    Dynamic
    6    1000  48:6D:01:7E:C9:FD  Ethernet192    Dynamic
    7    1000  1C:6B:7E:34:5F:A6  Ethernet192    Dynamic
    8    1000  EE:81:D9:7B:93:A9  Ethernet192    Dynamic
    9    1000  CC:F8:8D:BB:85:E2  Ethernet192    Dynamic
   10    1000  0A:52:B3:9C:FB:6C  Ethernet192    Dynamic
   11    1000  C6:E2:72:02:D1:23  Ethernet192    Dynamic
   12    1000  8A:C9:5C:25:E9:28  Ethernet192    Dynamic
   13    1000  5E:CD:34:E4:94:18  Ethernet192    Dynamic
   14    1000  7E:49:1F:B5:91:B5  Ethernet192    Dynamic
   15    1000  AE:DD:67:F3:09:5A  Ethernet192    Dynamic
   16    1000  DC:2F:D1:08:4B:DE  Ethernet192    Dynamic
   17    1000  50:96:23:AD:F1:65  Ethernet192    Static
   18    1000  C6:C9:5E:AE:24:42  Ethernet192    Static
  Total number of entries 18
  ```
  ```
  admin@sonic:~$ show mac -p Ethernet192
  No.    Vlan  MacAddress         Port           Type
  -----  ------  -----------------  -----------  -------
    1    1000  E2:8C:56:85:4A:CD  Ethernet192    Dynamic
    2    1000  A0:1B:5E:47:C9:76  Ethernet192    Dynamic
    3    1000  AA:54:EF:2C:EE:30  Ethernet192    Dynamic
    4    1000  A4:3F:F2:17:A3:FC  Ethernet192    Dynamic
    5    1000  0C:FC:01:72:29:91  Ethernet192    Dynamic
    6    1000  48:6D:01:7E:C9:FD  Ethernet192    Dynamic
    7    1000  1C:6B:7E:34:5F:A6  Ethernet192    Dynamic
    8    1000  EE:81:D9:7B:93:A9  Ethernet192    Dynamic
    9    1000  CC:F8:8D:BB:85:E2  Ethernet192    Dynamic
   10    1000  0A:52:B3:9C:FB:6C  Ethernet192    Dynamic
   11    1000  C6:E2:72:02:D1:23  Ethernet192    Dynamic
   12    1000  8A:C9:5C:25:E9:28  Ethernet192    Dynamic
   13    1000  5E:CD:34:E4:94:18  Ethernet192    Dynamic
   14    1000  7E:49:1F:B5:91:B5  Ethernet192    Dynamic
   15    1000  AE:DD:67:F3:09:5A  Ethernet192    Dynamic
   16    1000  DC:2F:D1:08:4B:DE  Ethernet192    Dynamic
   17    1000  50:96:23:AD:F1:65  Ethernet192    Static
   18    1000  C6:C9:5E:AE:24:42  Ethernet192    Static
  Total number of entries 18
  ```
  ```
  admin@sonic:~$ show mac -a E2:8C:56:85:4A:CD
  No.    Vlan  MacAddress         Port           Type
  -----  ------  -----------------  -----------  -------
    1    1000  E2:8C:56:85:4A:CD  Ethernet192    Dynamic
  Total number of entries 1
  ```
  ```
  admin@sonic:~$ show mac -t Static
  No.    Vlan  MacAddress         Port           Type
  -----  ------  -----------------  -----------  -------
    2    1000  50:96:23:AD:F1:65  Ethernet192    Static
    2    1000  C6:C9:5E:AE:24:42  Ethernet192    Static
  Total number of entries 2
  ```
  ```
  admin@sonic:~$ show mac -c
  Total number of entries 18
  ```
  ```
  admin@sonic:~$ show mac -n asic0
  No.    Vlan  MacAddress         Port           Type
  -----  ------  -----------------  -----------  -------
    2    1000  50:96:23:AD:F1:65  Ethernet192    Static
    2    1000  C6:C9:5E:AE:24:42  Ethernet192    Static
  Total number of entries 2
  ```

**show mac aging-time**

This command displays the default mac aging time on the switch

  ```
  admin@sonic:~$ show mac aging-time
  Aging time for switch is 600 seconds
  ```

**show mac sync-mode**

This command displays how MAC (FDB) state is synchronized with FRR: `kernel` (through the Linux kernel bridge FDB) or `fpm` (over the FPM channel). It displays the configured mode, which is `kernel` when the mode is not configured and always `fpm` on a device with the `L3EvpnMH` subtype, and the running mode that fpmsyncd published in STATE_DB, which is `unknown` until fpmsyncd has published it. The two differ after a mode change until the bgp container restarts, and the command then says so. On a multi-ASIC device each ASIC namespace has its own mode: `-n` selects one, and without it the modes of each namespace are displayed under its name.

- Usage:
  ```
  show mac [-n <namespace>] sync-mode
  ```

- Example:
  ```
  admin@sonic:~$ show mac sync-mode
  Configured: fpm
  Running: kernel
  The configured mode takes effect when the bgp container restarts.
  ```

**sonic-clear fdb all**

Clear the FDB table. On multi-ASIC platforms, clears FDB entries in all namespaces. The fdbclear script (when run directly) supports -n <namespace> or -n all to clear a specific namespace or all namespaces.

- Usage:
  ```
  sonic-clear fdb all
  ```
- Example:
  ```
  admin@sonic:~$ sonic-clear fdb all
  FDB entries are cleared.
  ```

#### FDB config commands

**config fdb mac-sync-mode**

This command selects how MAC (FDB) state is synchronized with FRR. `kernel`, the default, synchronizes it through the Linux kernel bridge FDB; `fpm` synchronizes it over the FPM channel. zebra and fpmsyncd pick up the mode when the bgp container restarts. A device with the `L3EvpnMH` subtype always uses `fpm`, so `kernel` is refused there. On a multi-ASIC device the mode is set per ASIC namespace, which `-n` selects.

- Usage:
  ```
  config fdb [-n <namespace>] mac-sync-mode <kernel|fpm>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config fdb mac-sync-mode fpm
  admin@sonic:~$ sudo config save -y
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#vlan--FDB)

## VxLAN & Vnet

### VxLAN

On multi-ASIC platforms, the `show vxlan`, `show vnet`, `config vxlan`, and `config vnet` groups support the `-n/--namespace <namespace>` option.

- For `show` commands, omit `-n` to display all namespaces.
- For `config vxlan` on multi-ASIC, `-n <namespace>` is required.
- Place `-n` immediately after the command group, for example `show vxlan -n asic0 tunnel`.
- Literal `-n all` is not supported.

#### VxLAN show commands

**show vxlan tunnel**

This command displays brief information about all the vxlans configured in the device. It displays the vxlan tunnel name, source IP address, destination IP address (if configured), tunnel map name and mapping.

- Usage:

  ```
  show vxlan [ -n <namespace> ] tunnel
  ```

- Example:

  ```
  admin@sonic:~$ show vxlan tunnel
  vxlan tunnel name    source ip    destination ip    tunnel map name    tunnel map mapping(vni -> vlan)
  -------------------  -----------  ----------------  -----------------  ---------------------------------
  tunnel1              10.10.10.10
  tunnel2              10.10.10.10  20.10.10.10       tmap1              1234 -> 100
  tunnel3              10.10.10.10  30.10.10.10       tmap2              1235 -> 200
  ```

**show vxlan name <vxlan_name>**

This command displays <vlan_name> configuration.

- Usage:

  ```
  show vxlan [ -n <namespace> ] name <vxlan_name>
  ```

- Example:

  ```
  admin@sonic:~$ show vxlan name tunnel3
  vxlan tunnel name    source ip    destination ip    tunnel map name    tunnel map mapping(vni -> vlan)
  -------------------  -----------  ----------------  -----------------  ---------------------------------
  tunnel3              10.10.10.10  30.10.10.10       tmap2              1235 -> 200
  ```

**Additional show vxlan commands**

- `show vxlan [ -n <namespace> ] interface`
- `show vxlan [ -n <namespace> ] vlanvnimap [count]`
- `show vxlan [ -n <namespace> ] vrfvnimap`
- `show vxlan [ -n <namespace> ] remotevtep [count]`
- `show vxlan [ -n <namespace> ] remotevni <remote_vtep_ip|all> [count]`
- `show vxlan [ -n <namespace> ] remotemac <remote_vtep_ip|all> [count]`
- `show vxlan [ -n <namespace> ] counters [<tunnel>] [-p <period>] [--verbose]`

For `show vxlan counters <tunnel>` without `-n` on a multi-ASIC platform, the CLI searches all namespaces and only runs `tunnelstat` in namespaces where that tunnel is configured.

#### VxLAN config commands

The `config vxlan` group supports:

- `config vxlan [ -n <namespace> ] add <vxlan_name> <src_ip>`
- `config vxlan [ -n <namespace> ] del <vxlan_name>`
- `config vxlan [ -n <namespace> ] evpn_nvo add <nvo_name> <vxlan_name>`
- `config vxlan [ -n <namespace> ] evpn_nvo del <nvo_name>`
- `config vxlan [ -n <namespace> ] map add <vxlan_name> <vlan_id> <vni>`
- `config vxlan [ -n <namespace> ] map del <vxlan_name> <vlan_id> <vni>`
- `config vxlan [ -n <namespace> ] map_range add <vxlan_name> <vlan_start> <vlan_end> <vni_start>`
- `config vxlan [ -n <namespace> ] map_range del <vxlan_name> <vlan_start> <vlan_end> <vni_start>`

Notes:

- On multi-ASIC platforms, `config vxlan` requires `-n <namespace>` and the option must appear before the subcommand.
- Only one VXLAN tunnel is allowed per namespace.
- `config vxlan map del` fails if the VNI is still mapped to a VRF.
- `config vxlan map_range del` skips VLAN/VNI pairs whose VNI is still mapped to a VRF.

### Vnet

#### Vnet show commands

**show vnet brief**

This command displays brief information about all the vnets configured in the device. It displays the vnet name, vxlan tunnel name, vni and peer list (if configured).

- Usage:

  ```
  show vnet [ -n <namespace> ] brief
  ```

- Example:

  ```
  admin@sonic:~$ show vnet brief
  vnet name    vxlan tunnel      vni  peer list
  -----------  --------------  -----  ------------------
  Vnet_2000    tunnel1          2000
  Vnet_3000    tunnel1          3000  Vnet_2000,Vnet4000
  ```

**show vnet endpoint <ip/ipv6>**

This command displays the list or vxlan tunnel endpoints and their status. In addition it also shows the number of prefixes associated with each endpoints in the tunnels. If an IP address of an endpoint is provided, this command also shows the associated prefixes a well.

- Usage:

  ```
  show vnet [ -n <namespace> ] endpoint [<ipv4_address/ipv6_address>]

  ```

- Example:

  ```
  admin@sonic:~$ show vnet endpoint
  Endpoint                 prefix count  status
  ---------------------  --------------  --------
  fddd:a100:a251::a10:1               1  Down
  fddd:a101:a251::a10:1               1  Up
  100.251.7.1                         3  Up

  or

  admin@sonic:~$ show vnet endpoint fddd:a101:a251::a10:1
  Endpoint               prefix                        status
  ---------------------  ----------------------------  --------
  fddd:a101:a251::a10:1  ['fddd:a150:a251::a6:1/128']  Up

  or

  admin@sonic:~$ show vnet endpoint 100.251.7.1
  Endpoint     prefix                                                     status
  -----------  ---------------------------------------------------------  --------
  100.251.7.1  ['160.62.191.1/32', '160.63.191.1/32', '160.64.191.1/32']  Up
  ```

**show vnet name <vnet_name>**

This command displays brief information about <vnet_name> configured in the device.

- Usage:

  ```
  show vnet [ -n <namespace> ] name <vnet_name>
  ```

- Example:

  ```
  admin@sonic:~$ show vnet name Vnet_3000
  vnet name    vxlan tunnel      vni  peer list
  -----------  --------------  -----  ------------------
  Vnet_3000    tunnel1          3000  Vnet_2000,Vnet4000
  ```

**show vnet interfaces**

This command displays vnet interfaces information about all the vnets configured in the device.

- Usage:

  ```
  show vnet [ -n <namespace> ] interfaces
  ```

- Example:

  ```
  admin@sonic:~$ show vnet interfaces
  vnet name    interfaces
  -----------  ------------
  Vnet_2000    Ethernet1
  Vnet_3000    Vlan2000
  Vnet_1000    PortChannel0002
  Vnet_5000    Po0002.101
  Vnet_4000    Loopback0
  ```

**show vnet neighbors**

This command displays vnet neighbor information about all the vnets configured in the device. It displays the vnet name, neighbor IP address, neighbor mac address (if configured) and interface.

- Usage:

  ```
  show vnet [ -n <namespace> ] neighbors
  ```

- Example:

  ```
  admin@sonic:~$ show vnet neighbors
  Vnet_2000    neighbor     mac_address    interfaces
  -----------  -----------  -------------  ------------
               11.11.11.11                 Ethernet1
               11.11.11.12                 Ethernet1
               11.11.11.13                 PortChannel0002
               11.11.11.14                 Po0002.101

  Vnet_3000    neighbor     mac_address        interfaces
  -----------  -----------  -----------------  ------------
               20.20.20.20  aa:bb:cc:dd:ee:ff  Vlan2000
               30.30.30.30  11:22:33:44:55:66  Ethernet0.1002
  ```

**show vnet routes all [<vnet_name>]**

This command displays either all routes information about all the vnets or a specified vnet configured in the device. It also shows the vnet routes which are configured but may or may not be active based on endpoint BFD status.

For ECMP tunnel routes with per-endpoint `mac_address` or `vni` lists, the endpoints, MAC addresses, and VNIs are wrapped together in aligned chunks (2 per row when any item exceeds 15 characters, 3 per row otherwise).

- Usage:

  ```
  show vnet [ -n <namespace> ] routes all [<vnet_name>]
  ```

- Example:

  ```
  admin@sonic:~$ show vnet routes all
  vnet name    prefix          nexthop    interface
  -----------  --------------  ---------  -----------
  Vnet_2000    100.100.3.0/24             Ethernet52
  Vnet_3000    100.100.4.0/24             Vlan2000

  vnet name         prefix           endpoint                             mac address                          vni      metric    status
  ----------------  ---------------  -----------------------------------  -----------------------------------  -------  --------  --------
  Vnet_2000         100.100.1.1/32   10.10.10.1,10.10.10.2                aa:bb:cc:00:00:01,aa:bb:cc:00:00:02  100,200            active
                                     10.10.10.3,10.10.10.4                aa:bb:cc:00:00:03,aa:bb:cc:00:00:04  300,400
  Vnet_3000         100.100.2.1/32   10.10.10.5                           00:00:00:00:03:04                             0         inactive
  Vnet_3000         100.100.2.3/32   10.10.10.6                           00:00:00:00:03:04
  ```

**show vnet routes local [<vnet_name>]**

This command displays either local routes information about all the vnets or a specified vnet configured in the device.

- Usage:

  ```
  show vnet [ -n <namespace> ] routes local [<vnet_name>]
  ```

- Example:

  ```
  admin@sonic:~$ show vnet routes local
  vnet name    prefix          nexthop    interface
  -----------  --------------  ---------  -----------
  Vnet_2000    100.100.3.0/24             Ethernet52
  Vnet_3000    100.100.4.0/24             Vlan2000
  ```

**show vnet routes tunnel [<vnet_name>]**

This command displays tunnel routes information about all the vnets or a specified vnet configured in the device.

For ECMP routes with per-endpoint `mac_address` or `vni` lists, the endpoints, MAC addresses, and VNIs are wrapped together in aligned chunks. An optional vnet name argument filters the output to a single vnet.

- Usage:

  ```
  show vnet [ -n <namespace> ] routes tunnel [<vnet_name>]
  ```

- Example:

  ```
  admin@sonic:~$ show vnet routes tunnel
  vnet name         prefix           endpoint                             mac address                          vni      metric    status
  ----------------  ---------------  -----------------------------------  -----------------------------------  -------  --------  --------
  Vnet_2000         100.100.1.1/32   10.10.10.1,10.10.10.2                aa:bb:cc:00:00:01,aa:bb:cc:00:00:02  100,200            active
                                     10.10.10.3,10.10.10.4                aa:bb:cc:00:00:03,aa:bb:cc:00:00:04  300,400
  Vnet_3000         100.100.2.1/32   10.10.10.5                           00:00:00:00:03:04                             0         inactive

  admin@sonic:~$ show vnet routes tunnel Vnet_2000
  vnet name         prefix           endpoint                             mac address                          vni      metric    status
  ----------------  ---------------  -----------------------------------  -----------------------------------  -------  --------  --------
  Vnet_2000         100.100.1.1/32   10.10.10.1,10.10.10.2                aa:bb:cc:00:00:01,aa:bb:cc:00:00:02  100,200            active
                                     10.10.10.3,10.10.10.4                aa:bb:cc:00:00:03,aa:bb:cc:00:00:04  300,400
  ```

**Additional show vnet commands**

- `show vnet [ -n <namespace> ] alias [<vnet_alias>]`
- `show vnet [ -n <namespace> ] advertised-routes [<community>]`
- `show vnet [ -n <namespace> ] guid <guid>`

When `-n` is omitted on a multi-ASIC platform, `show vnet` commands iterate over all namespaces and print a `Namespace:` header before each section.

#### Vnet config commands

**config vnet add**

This command creates vnet in SONiC system with provided vnet-name.

- Usage:
  ```
  config vnet [ -n <namespace> ] add <vnet-name> <vni> <vxlan-tunnel> [<peer_list>] [<guid>] [<scope>] [<advertise_prefix>] [<overlay_dmac>] [<src_mac>]
  ```

Note: vnet-name should always start with keyword "Vnet_"
Mandatory Parameters: vnet_name, vni, vxlan_tunnel
Optional Parameters: peer_list, guid, scope, advertised_prefix, overlay_dmac, src_mac

**config vnet del**

This command deletes vnet with vnet-name and its associated binded interfaces and routes.

A VNET cannot be deleted while a `DHCPV4_RELAY` entry uses a loopback interface bound to it as `source_interface`. Deleting a VNET also removes the IP addresses of the VLANs bound to it, so it fails while such a VLAN has legacy DHCP servers (see `config interface ip remove`). The error names the command to run first.

- Usage:
  ```
  config vnet [ -n <namespace> ] del <vnet-name>
  ```

**config vnet add route**

This command creates vnet route in SONiC system with provided vnet-name and prefix.

- Usage:
  ```
  config vnet [ -n <namespace> ] add-route <vnet-name> <prefix> <endpoint> [<vni>] [<mac_address>] [<endpoint_monitor>] [<profile>] [<primary>] [<monitoring>] [<adv_prefix>]
  ```

Note: vnet-name should always start with keyword "Vnet_"
Mandatory Parameters: vnet_name, prefix, endpoint
Optional Parameters: vni, mac_address, endpoint_monitor, profile, primary, monitoring, adv_prefix

**config vnet del-route <vnet-name>**

This command deletes a vnet route with vnet-name and prefix. It deletes all routes for the provided vnet if prefix isnt specified.

- Usage:
  ```
  config vnet [ -n <namespace> ] del-route <vnet-name> [<prefix>]
  ```

On multi-ASIC platforms, `config vnet` also uses a group-level `-n <namespace>` option and the namespace must be placed before the subcommand.

Go Back To [Beginning of the document](#) or [Beginning of this section](#vxlan--vnet)

## Warm Reboot

warm-reboot command initiates a warm reboot of the device.

warm-reboot command doesn't require setting warm restart configuration. The
command will setup everything needed to perform warm reboot.

This command requires root privilege.

- Usage:
  ```
  warm-reboot [-h|-?|-v|-f|-r|-k|-x|-c <control plane assistant IP list>|-s|-D]
  ```

- Parameters:
  ```
    -h,-? : get this help
    -v    : turn on verbose mode
    -f    : force execution
    -r    : reboot with /sbin/reboot
    -k    : reboot with /sbin/kexec -e [default]
    -x    : execute script with -x flag
    -c    : specify control plane assistant IP list
    -s    : strict mode: do not proceed without:
            - control plane assistant IP list.
    -D    : detached mode - closing terminal will not cause stopping reboot
  ```

- Example:
  ```
  admin@sonic:~$ sudo warm-reboot -v
  Tue Oct 22 23:20:53 UTC 2019 Pausing orchagent ...
  Tue Oct 22 23:20:53 UTC 2019 Stopping radv ...
  Tue Oct 22 23:20:54 UTC 2019 Stopping bgp ...
  Tue Oct 22 23:20:54 UTC 2019 Stopped bgp ...
  Tue Oct 22 23:20:57 UTC 2019 Initialize pre-shutdown ...
  Tue Oct 22 23:20:58 UTC 2019 Requesting pre-shutdown ...
  Tue Oct 22 23:20:58 UTC 2019 Waiting for pre-shutdown ...
  Tue Oct 22 23:20:59 UTC 2019 Pre-shutdown succeeded ...
  Tue Oct 22 23:20:59 UTC 2019 Backing up database ...
  Tue Oct 22 23:21:00 UTC 2019 Stopping teamd ...
  Tue Oct 22 23:21:00 UTC 2019 Stopped teamd ...
  Tue Oct 22 23:21:00 UTC 2019 Stopping syncd ...
  Tue Oct 22 23:21:11 UTC 2019 Stopped syncd ...
  Tue Oct 22 23:21:11 UTC 2019 Stopping all remaining containers ...
  Tue Oct 22 23:21:13 UTC 2019 Stopped all remaining containers ...
  Tue Oct 22 23:21:15 UTC 2019 Rebooting with /sbin/kexec -e to SONiC-OS-20191021.01 ...
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#Warm-Reboot)

## Warm Restart

Besides device level warm reboot, SONiC also provides docker based warm restart. This feature is currently supported by following dockers: BGP, teamD,  and SWSS. A user can manage to restart a particular docker, with no interruption on packet forwarding and no effect on other services. This helps to reduce operational costs as well as development efforts. For example, to fix a bug in BGP routing stack, only the BGP docker image needs to be built, tested and upgraded.

To achieve uninterrupted packet forwarding during the restarting stage and database reconciliation at the post restarting stage, warm restart enabled dockers with adjacency state machine facilitate standardized protocols. For example, a BGP restarting switch must have BGP "Graceful Restart" enabled, and its BGP neighbors must be "Graceful Restart Helper Capable", as specified in [IETF RFC4724](https://tools.ietf.org/html/rfc4724).

Before warm restart BGP docker, the following BGP commands should be enabled:
  ```
  bgp graceful-restart
  bgp graceful-restart preserve-fw-state
  ```
In current SONiC release, the above two commands are enabled by default.

It should be aware that during a warm restart, certain BGP fast convergence feature and black hole avoidance feature should either be disabled or be set to a lower preference to avoid conflicts with BGP graceful restart.

For example, BGP BFD could be disabled via:

  ```
  no neighbor <A.B.C.D|X:X::X:X|WORD> bfd
  ```

otherwise, the fast failure detection would cause packet drop during warm reboot.

Another commonly deployed blackhole avoidance feature: dynamic route priority adjustment, could be disabled via:

  ```
  no bgp max-med on-peerup
  ```

to avoid large routes churn during BGP restart.


### Warm Restart show commands

**show warm_restart config**

This command displays all the configuration related to warm_restart.

- Usage:
  ```
  show warm_restart config
  ```

- Example:
  ```
  admin@sonic:~$ show warm_restart config
  name    enable    timer_name        timer_duration
  ------  --------  ----------------  ----------------
  bgp     true      bgp_timer         100
  teamd   false     teamsyncd_timer   300
  swss    false     neighsyncd_timer  200
  system  true      NULL              NULL
  ```

**show warm_restart state**

This command displays the warm_restart state.

- Usage:
  ```
  show warm_restart state
  ```

- Example:
  ```
  admin@sonic:~$ show warm_restart state
  name          restore_count  state
  ----------  ---------------  ----------
  orchagent                 0
  vlanmgrd                  0
  bgp                       1  reconciled
  portsyncd                 0
  teammgrd                  1
  neighsyncd                0
  teamsyncd                 1
  syncd                     0
  natsyncd                  0
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#warm-restart)

### Warm Restart Config commands

This sub-section explains the various configuration related to warm restart feature. Following parameters can be configured using this command.
1) bgp_timer
2) disable
3) enable
4) neighsyncd_timer
5) teamsyncd_timer
Each of these sub-commands are explained in the following section.

Users can use an optional parameter "-s" to use the unix domain socket for communicating with the RedisDB which will be faster when compared to using the default network sockets.
All these commands have the following option.

Options:
  -s, --redis-unix-socket-path TEXT
       unix socket path for redis connection


**config warm_restart bgp_timer**

This command is used to set the bgp_timer value for warm_restart of BGP service.
bgp_timer holds the time interval utilized by fpmsyncd during warm-restart episodes.
During this interval fpmsyncd will recover all the routing state previously pushed to AppDB, as well as all the new state coming from zebra/bgpd.
Upon expiration of this timer, fpmsyncd will execute the reconciliation logic to eliminate all the stale entries from AppDB.
This timer should match the BGP-GR restart-timer configured within the elected routing-stack.
Supported range: 1-3600.

- Usage:
  ```
  config warm_restart [-s|--redis-unix-socket-path <socket_path>] bgp_timer <seconds>
  ```

  - Parameters:
    - seconds: Range from 1 to 3600

- Example:
  ```
  admin@sonic:~$ sudo config warm_restart bgp_timer 1000
  ```

**config warm_restart enable/disable**

This command is used to enable or disable the warm_restart for a particular service that supports warm reboot.
Following four services support warm reboot. When user restarts the particular service using "systemctl restart <service_name>", this configured value will be checked for whether it is enabled or disabled.
If this configuration is enabled for that service, it will perform warm reboot for that service. Otherwise, it will do cold restart of the service.

- Usage:
  ```
  config warm_restart [-s|--redis-unix-socket-path <socket_path>] enable [<module_name>]
  ```

  - Parameters:
    - module_name: Can be either system or swss or bgp or teamd. If "module_name" argument is not specified, it will enable "system" module.

- Example (Set warm_restart as "enable" for the "system" service):
  ```
  admin@sonic:~$ sudo config warm_restart enable
  ```

- Example (Set warm_restart as "enable" for the "swss" service. When user does "systemctl restart swss", it will perform warm reboot instead of cold reboot)
  ```
  admin@sonic:~$ sudo config warm_restart enable swss
  ```

- Example (Set warm_restart as "enable" for the "teamd" service. When user does "systemctl restart teamd", it will perform warm reboot instead of cold reboot)
  ```
  admin@sonic:~$ sudo config warm_restart enable teamd
  ```


**config warm_restart neighsyncd_timer**

This command is used to set the neighsyncd_timer value for warm_restart of "swss" service.
neighsyncd_timer is the timer used for "swss" (neighsyncd) service during the warm restart.
Timer is started after the neighborTable is restored to internal data structures.
neighborsyncd then starts to read all Linux kernel entries and mark the entries in the data structures accordingly.
Once the timer is expired, reconciliation is done and the delta is pushed to appDB
Valid value is 1-9999. 0 is invalid.

- Usage:
  ```
  config warm_restart [-s|--redis-unix-socket-path <socket_path>] neighsyncd_timer <seconds>
  ```

  - Parameters:
    - seconds: Range from 1 to 9999

- Example:
  ```
  admin@sonic:~$ sudo config warm_restart neighsyncd_timer 2000
  ```


**config warm_restart bgp_timer**

This command is used to set the bgp_timer value for warm_restart of "bgp" service.
bgp_timer is the timer used for "bgp" service during the warm restart.
Timer is started after the BGP table is restored to internal data structures.
BGP services then start to read all Linux kernel entries and mark the entries in the data structures accordingly.
Once the timer is expired, reconciliation is done and the delta is pushed to appDB
Valid value is 1-9999. 0 is invalid.

- Usage:
  ```
  config warm_restart [-s|--redis-unix-socket-path <socket_path>] bgp_timer <seconds>
  ```

  - Parameters:
    - seconds: Range from 1 to 9999

- Example:
  ```
  admin@sonic:~$ sudo config warm_restart bgp_timer 2000
  ```

**config warm_restart teamsyncd_timer**

This command is used to set the teamsyncd_timer value for warm_restart of teamd service.
teamsyncd_timer holds the time interval utilized by teamsyncd during warm-restart episodes.
The timer is started when teamsyncd starts. During the timer interval, teamsyncd will preserve all LAG interface changes, but it will not apply them.
The changes will only be applied when the timer expires.
When the changes are applied, the stale LAG entries will be removed, the new LAG entries will be created.
Supported range: 1-9999. 0 is invalid

- Usage:
  ```
  config warm_restart teamsyncd_timer <seconds>
  ```

  - Parameters:
    - seconds: Range from 1 to 9999

- Example:
  ```
  admin@sonic:~$ sudo config warm_restart teamsyncd_timer 3000
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#warm-restart)


## Watermark

### Watermark Show commands

**show watermark telemetry interval**

This command displays the configured interval for the telemetry.

- Usage:
  ```
  show watermark telemetry interval
  ```

- Example:
  ```
  admin@sonic:~$ show watermark telemetry interval

  Telemetry interval 120 second(s)
  ```

### Watermark Config commands

**config watermark telemetry interval**

This command is used to configure the interval for telemetry.
The default interval is 120 seconds.
There is no regulation on the valid range of values; it leverages linux timer.

- Usage:
  ```
  config watermark telemetry interval <value>
  ```

- Example:
  ```
  admin@sonic:~$ sudo config watermark telemetry interval 999
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#watermark)



## Software Installation and Management

SONiC images can be installed in one of two methods:
1. From within a running SONiC image using the `sonic-installer` utility
2. From the vendor's bootloader (E.g., ONIE,  Aboot, etc.)

SONiC packages are available as prebuilt Docker images and meant to be installed with the *sonic-package-manager* utility.

### SONiC Package Manager

The *sonic-package-manager* is a command line tool to manage (e.g. install, upgrade or uninstall) SONiC Packages.

**sonic-package-manager list**

This command lists all available SONiC packages, their desription, installed version and installation status.
SONiC package status can be *Installed*, *Not installed* or *Built-In*. "Built-In" status means that a feature is built-in to SONiC image and can't be upgraded or uninstalled.

- Usage:
  ```
  sonic-package-manager list
  ```

- Example:
  ```
  admin@sonic:~$ sonic-package-manager list
  Name            Repository                   Description                   Version    Status
  --------------  ---------------------------  ----------------------------  ---------  --------------
  cpu-report      azure/cpu-report             CPU report package            N/A        Not Installed
  database        docker-database              SONiC database package        1.0.0      Built-In
  dhcp-relay      azure/docker-dhcp-relay      SONiC dhcp-relay package      1.0.0      Installed
  fpm-frr         docker-fpm-frr               SONiC fpm-frr package         1.0.0      Built-In
  gnmi            docker-sonic-gnmi            SONiC gnmi package            1.0.0      Built-In
  lldp            docker-lldp                  SONiC lldp package            1.0.0      Built-In
  macsec          docker-macsec                SONiC macsec package          1.0.0      Built-In
  mgmt-framework  docker-sonic-mgmt-framework  SONiC mgmt-framework package  1.0.0      Built-In
  nat             docker-nat                   SONiC nat package             1.0.0      Built-In
  pmon            docker-platform-monitor      SONiC pmon package            1.0.0      Built-In
  radv            docker-router-advertiser     SONiC radv package            1.0.0      Built-In
  sflow           docker-sflow                 SONiC sflow package           1.0.0      Built-In
  snmp            docker-snmp                  SONiC snmp package            1.0.0      Built-In
  swss            docker-orchagent             SONiC swss package            1.0.0      Built-In
  syncd           docker-syncd-mlnx            SONiC syncd package           1.0.0      Built-In
  teamd           docker-teamd                 SONiC teamd package           1.0.0      Built-In
  ```

**sonic-package-manager repository add**

This command will add a new repository as source for SONiC packages to the database. *NOTE*: requires elevated (root) privileges to run

- Usage:
  ```
  Usage: sonic-package-manager repository add [OPTIONS] NAME REPOSITORY

    Add a new repository to database.

    NOTE: This command requires elevated (root) privileges to run.

  Options:
    --default-reference TEXT  Default installation reference. Can be a tag or
                              sha256 digest in repository.
    --description TEXT        Optional package entry description.
    --help                    Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sudo sonic-package-manager repository add \
    cpu-report azure/sonic-cpu-report --default-reference 1.0.0
  ```

**sonic-package-manager repository remove**

This command will remove a repository as source for SONiC packages from the database . The package has to be *Not Installed* in order to be removed from package database. *NOTE*: requires elevated (root) privileges to run

- Usage:
  ```
  Usage: sonic-package-manager repository remove [OPTIONS] NAME

    Remove repository from database.

    NOTE: This command requires elevated (root) privileges to run.

  Options:
    --help  Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sudo sonic-package-manager repository remove cpu-report
  ```

**sonic-package-manager install**

This command pulls and installs a package on SONiC host. *NOTE*: this command requires elevated (root) privileges to run

- Usage:
  ```
  Usage: sonic-package-manager install [OPTIONS] [PACKAGE_EXPR]

    Install/Upgrade package using [PACKAGE_EXPR] in format
    "<name>[=<version>|@<reference>]".

      The repository to pull the package from is resolved by lookup in
      package database,    thus the package has to be added via "sonic-
      package-manager repository add" command.

      In case when [PACKAGE_EXPR] is a package name "<name>" this command
      will install or upgrade    to a version referenced by "default-
      reference" in package database.

    NOTE: This command requires elevated (root) privileges to run.

  Options:
    --enable                  Set the default state of the feature to enabled
                              and enable feature right after installation. NOTE:
                              user needs to execute "config save -y" to make
                              this setting persistent.
    --set-owner [local|kube]  Default owner configuration setting for a feature.
    --from-repository TEXT    Fetch package directly from image registry
                              repository. NOTE: This argument is mutually
                              exclusive with arguments: [package_expr,
                              from_tarball].
    --from-tarball FILE       Fetch package from saved image tarball. NOTE: This
                              argument is mutually exclusive with arguments:
                              [package_expr, from_repository].
    -f, --force               Force operation by ignoring package dependency
                              tree and package manifest validation failures.
    -y, --yes                 Automatically answer yes on prompts.
    -v, --verbosity LVL       Either CRITICAL, ERROR, WARNING, INFO or DEBUG.
                              Default is INFO.
    --skip-host-plugins       Do not install host OS plugins provided by the
                              package (CLI, etc). NOTE: In case when package
                              host OS plugins are set as mandatory in package
                              manifest this option will fail the installation.
    --allow-downgrade         Allow package downgrade. By default an attempt to
                              downgrade the package will result in a failure
                              since downgrade might not be supported by the
                              package, thus requires explicit request from the
                              user.
    --help                    Show this message and exit..
  ```
- Example:
  ```
  admin@sonic:~$ sudo sonic-package-manager install dhcp-relay=1.0.2
  ```
  ```
  admin@sonic:~$ sudo sonic-package-manager install dhcp-relay@latest
  ```
  ```
  admin@sonic:~$ sudo sonic-package-manager install dhcp-relay@sha256:9780f6d83e45878749497a6297ed9906c19ee0cc48cc88dc63827564bb8768fd
  ```
  ```
  admin@sonic:~$ sudo sonic-package-manager install --from-repository azure/sonic-cpu-report:latest
  ```
  ```
  admin@sonic:~$ sudo sonic-package-manager install --from-tarball sonic-docker-image.gz
  ```

**sonic-package-manager uninstall**

This command uninstalls package from SONiC host. User needs to stop the feature prior to uninstalling it.
*NOTE*: this command requires elevated (root) privileges to run.

- Usage:
  ```
  Usage: sonic-package-manager uninstall [OPTIONS] NAME

    Uninstall package.

    NOTE: This command requires elevated (root) privileges to run.

  Options:
    -f, --force          Force operation by ignoring package dependency tree and
                        package manifest validation failures.
    -y, --yes            Automatically answer yes on prompts.
    -v, --verbosity LVL  Either CRITICAL, ERROR, WARNING, INFO or DEBUG. Default
                        is INFO.
    --help               Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sudo sonic-package-manager uninstall dhcp-relay
  ```

**sonic-package-manager reset**

This comamnd resets the package by reinstalling it to its default version. *NOTE*: this command requires elevated (root) privileges to run.

- Usage:
  ```
  Usage: sonic-package-manager reset [OPTIONS] NAME

    Reset package to the default version.

    NOTE: This command requires elevated (root) privileges to run.

  Options:
    -f, --force          Force operation by ignoring package dependency tree and
                        package manifest validation failures.
    -y, --yes            Automatically answer yes on prompts.
    -v, --verbosity LVL  Either CRITICAL, ERROR, WARNING, INFO or DEBUG. Default
                        is INFO.
    --skip-host-plugins  Do not install host OS plugins provided by the package
                        (CLI, etc). NOTE: In case when package host OS plugins
                        are set as mandatory in package manifest this option
                        will fail the installation.
    --help               Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sudo sonic-package-manager reset dhcp-relay
  ```

**sonic-package-manager show package versions**

This command will retrieve a list of all available versions for the given package from the configured upstream repository

- Usage:
  ```
  Usage: sonic-package-manager show package versions [OPTIONS] NAME

    Show available versions.

  Options:
    --all    Show all available tags in repository.
    --plain  Plain output.
    --help   Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sonic-package-manager show package versions dhcp-relay
  • 1.0.0
  • 1.0.2
  • 2.0.0
  ```
  ```
  admin@sonic:~$ sonic-package-manager show package versions dhcp-relay --plain
  1.0.0
  1.0.2
  2.0.0
  ```
  ```
  admin@sonic:~$ sonic-package-manager show package versions dhcp-relay --all
  • 1.0.0
  • 1.0.2
  • 2.0.0
  • latest
  ```

**sonic-package-manager show package changelog**

This command fetches the changelog from the package manifest and displays it. *NOTE*: package changelog can be retrieved from registry or read from image tarball without installing it.

- Usage:
  ```
  Usage: sonic-package-manager show package changelog [OPTIONS] [PACKAGE_EXPR]

    Show package changelog.

  Options:
    --from-repository TEXT  Fetch package directly from image registry
                            repository NOTE: This argument is mutually exclusive
                            with arguments: [from_tarball, package_expr].
    --from-tarball FILE     Fetch package from saved image tarball NOTE: This
                            argument is mutually exclusive with arguments:
                            [package_expr, from_repository].
    --help                  Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sonic-package-manager show package changelog dhcp-relay
  1.0.0:

    • Initial release

        Author (author@email.com) Mon, 25 May 2020 12:25:00 +0300
  ```

**sonic-package-manager show package manifest**

This command fetches the package manifest and displays it. *NOTE*: package manifest can be retrieved from registry or read from image tarball without installing it.

- Usage:
  ```
  Usage: sonic-package-manager show package manifest [OPTIONS] [PACKAGE_EXPR]

    Show package manifest.

  Options:
    --from-repository TEXT  Fetch package directly from image registry
                            repository NOTE: This argument is mutually exclusive
                            with arguments: [package_expr, from_tarball].
    --from-tarball FILE     Fetch package from saved image tarball NOTE: This
                            argument is mutually exclusive with arguments:
                            [from_repository, package_expr].
    -v, --verbosity LVL     Either CRITICAL, ERROR, WARNING, INFO or DEBUG
    --help                  Show this message and exit.
  ```
- Example:
  ```
  admin@sonic:~$ sonic-package-manager show package manifest dhcp-relay=2.0.0
  {
    "version": "1.0.0",
    "package": {
      "version": "2.0.0",
      "depends": [
        "database>=1.0.0,<2.0.0"
      ]
    },
    "service": {
      "name": "dhcp_relay"
    }
  }
  ```

### SONiC Installer
This is a command line tool available as part of the SONiC software; If the device is already running the SONiC software, this tool can be used to install an alternate image in the partition.
This tool has facility to install an alternate image, list the available images and to set the next reboot image.
This command requires elevated (root) privileges to run.

**sonic-installer list**

This command displays information about currently installed images. It displays a list of installed images, currently running image and image set to be loaded in next reboot.

- Usage:
  ```
  sonic-installer list
  ```

- Example:
   ```
  admin@sonic:~$ sudo sonic-installer list
  Current: SONiC-OS-HEAD.XXXX
  Next: SONiC-OS-HEAD.XXXX
  Available:
  SONiC-OS-HEAD.XXXX
  SONiC-OS-HEAD.YYYY
  ```

TIP: This output can be obtained without evelated privileges by running the `show boot` command. See [here](#show-system-status) for details.

**sonic-installer install**

This command is used to install a new image on the alternate image partition.  This command takes a path to an installable SONiC image or URL and installs the image.

- Usage:
  ```
  sonic-installer install <image_file_path>
  ```

- Example:

  ```bash
  admin@sonic:~$ sudo sonic-installer install "https://sonic-build.azurewebsites.net/api/sonic/artifacts?branchName=xxxx&platform=xxxx&target=target%2Fsonic-xxxx.bin"
  New image will be installed, continue? [y/N]: y
  Downloading image...
  ...99%, 980 MB, 1017 KB/s, 0 seconds left...
  Installing image SONiC-OS-xxxxx and setting it as default...
  Command: bash /tmp/sonic_image
  Verifying image checksum ... OK.
  Preparing image archive ... OK.
  Installing SONiC in SONiC
  ONIE Installer: platform: x86_64-vs-r0
  onie_platform: x86_64-kvm_x86_64-r0
  Installing SONiC to /host/image-xxxx
  Archive:  fs.zip
    creating: /host/image-xxxx/boot/
    inflating: /host/image-xxxx/boot/System.map-5.10.0-12-2-amd64
    inflating: /host/image-xxxx/boot/initrd.img-5.10.0-12-2-amd64
    inflating: /host/image-xxxx/boot/vmlinuz-5.10.0-12-2-amd64
    inflating: /host/image-xxxx/boot/config-5.10.0-12-2-amd64
  extracting: /host/image-xxxx/fs.squashfs
  ONIE_IMAGE_PART_SIZE=32768
  EXTRA_CMDLINE_LINUX=
  Switch CPU vendor is: GenuineIntel
  Switch CPU cstates are: disabled
  EXTRA_CMDLINE_LINUX=
  Installed SONiC base image SONiC-OS successfully

  Command: grub-set-default --boot-directory=/host 0

  Command: config-setup backup
  Taking backup of current configuration

  Command: mkdir -p /tmp/image-xxxx-fs
  Command: mount -t squashfs /host/image-xxxx/fs.squashfs /tmp/image-xxxx-fs
  Command: sonic-cfggen -d -y /tmp/image-xxxx-fs/etc/sonic/sonic_version.yml -t /tmp/image-xxxx-fs/usr/share/sonic/templates/sonic-environment.j2
  Command: umount -r -f /tmp/image-xxxx-fs
  Command: rm -rf /tmp/image-xxxx-fs
  Command: mkdir -p /tmp/image-xxxx-fs
  Command: mount -t squashfs /host/image-xxxx/fs.squashfs /tmp/image-xxxx-fs
  Command: mkdir -p /host/image-xxxx/rw
  Command: mkdir -p /host/image-xxxx/work
  Command: mkdir -p /tmp/image-xxxx-fs
  Command: mount overlay -t overlay -o rw,relatime,lowerdir=/tmp/image-xxxx-fs,upperdir=/host/image-xxxx/rw,workdir=/host/image-xxxx/work /tmp/image-xxxx-fs
  Command: mkdir -p /tmp/image-xxxx-fs/var/lib/docker
  Command: mount --bind /host/image-xxxx/docker /tmp/image-xxxx-fs/var/lib/docker
  Command: chroot /tmp/image-xxxx-fs mount proc /proc -t proc
  Command: chroot /tmp/image-xxxx-fs mount sysfs /sys -t sysfs
  Command: cp /tmp/image-xxxx-fs/etc/default/docker /tmp/image-xxxx-fs/tmp/docker_config_backup
  Command: sh -c echo 'DOCKER_OPTS="$DOCKER_OPTS -H unix:// --storage-driver=overlay2 --bip=240.127.1.1/24 --iptables=false --ipv6=true --fixed-cidr-v6=fd00::/80 "' >> /tmp/image-xxxx-fs/etc/default/docker
  Command: chroot /tmp/image-xxxx-fs /usr/lib/docker/docker.sh start
  mount: /sys/fs/cgroup/cpu: cgroup already mounted on /sys/fs/cgroup.
  mount: /sys/fs/cgroup/cpuacct: cgroup already mounted on /sys/fs/cgroup.
  Command: cp /var/lib/sonic-package-manager/packages.json /tmp/image-xxxx-fs/tmp/packages.json
  Command: touch /tmp/image-xxxx-fs/tmp/docker.sock
  Command: mount --bind /var/run/docker.sock /tmp/image-xxxx-fs/tmp/docker.sock
  Command: chroot /tmp/image-xxxx-fs sh -c command -v sonic-package-manager
  Command: chroot /tmp/image-xxxx-fs sonic-package-manager migrate /tmp/packages.json --dockerd-socket /tmp/docker.sock -y
  migrating package dhcp-relay
  skipping dhcp-relay as installed version is newer
  migrating package macsec
  skipping macsec as installed version is newer
  Command: chroot /tmp/image-xxxx-fs /usr/lib/docker/docker.sh stop
  Command: mv /tmp/image-xxxx-fs/tmp/docker_config_backup /tmp/image-xxxx-fs/etc/default/docker
  Command: umount -f -R /tmp/image-xxxx-fs
  Command: umount -r -f /tmp/image-xxxx-fs
  Command: rm -rf /tmp/image-xxxx-fs
  Command: sync;sync;sync

  Command: sleep 3

  Done
  ```

Installing a new image using the sonic-installer will keep using the packages installed on the currently running SONiC image and automatically migrate those. In order to perform clean SONiC installation use the *--skip-package-migration* option:

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer install "https://sonic-build.azurewebsites.net/api/sonic/artifacts?branchName=xxxx&platform=xxxx&target=target%2Fsonic-xxxx.bin" --skip-package-migration
  ```

**sonic-installer set_default**

This command is be used to change the image which can be loaded by default in all the subsequent reboots. It also clears any pending `set_next_boot` selection, so the next reboot uses this default image.

- Usage:
  ```
  sonic-installer set_default <image_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer set_default SONiC-OS-HEAD.XXXX
  ```

**sonic-installer set_next_boot**

This command is used to change the image that can be loaded in the *next* reboot only; subsequent reboots fall back to the `set_default` image. Note that a later `set_default` overrides this one-time selection.

- Usage:
  ```
  sonic-installer set_next_boot <image_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer set_next_boot SONiC-OS-HEAD.XXXX
  ```

**sonic-installer remove**

This command is used to remove the unused SONiC image from the disk. Note that it's *not* allowed to remove currently running image.

- Usage:
  ```
  sonic-installer remove [-y|--yes] <image_name>
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer remove SONiC-OS-HEAD.YYYY
  Image will be removed, continue? [y/N]: y
  Updating GRUB...
  Done
  Removing image root filesystem...
  Done
  Command: grub-set-default --boot-directory=/host 0

  Image removed
  ```

**sonic-installer cleanup**

This command removes all unused images from the device, leaving only the currently active image and the image which will be booted into next (if different) installed. If there are no images which can be removed, the command will output `No image(s) to remove`

- Usage:
  ```
  sonic-installer cleanup [-y|--yes]
  ```

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer cleanup
  Remove images which are not current and next, continue? [y/N]: y
  No image(s) to remove
  ```

**sonic-installer get-fips**

This command is used to get the fips status.

- Usage:
  ```
  sonic-installer get-fips [<image_name>]
  ```
If the image is not specified, the next boot image will be used.

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer get-fips
  FIPS is enabled
  ```

**sonic-installer set-fips**

The command is used to enable or disable the fips.

- Usage:
  ```
  sonic-installer set-fips [--enable-fips|--disable-fips] [<image_name>]
  ```
If the option --enable-fips or --disable-fips is not specified, the default behavior is to enable fips.

- Example:
  ```
  admin@sonic:~$ sudo sonic-installer set-fips --enable-fips
  Done
  Set FIPS for the image successfully
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#software-installation-and-management)



## Troubleshooting Commands

For troubleshooting and debugging purposes, this command gathers pertinent information about the state of the device; information is as diverse as syslog entries, database state, routing-stack state, etc., It then compresses it into an archive file. This archive file can be sent to the SONiC development team for examination.
Resulting archive file is saved as `/var/dump/<DEVICE_HOST_NAME>_YYYYMMDD_HHMMSS.tar.gz`

- Usage:
  ```
  show techsupport
  ```

- Example:
  ```
  admin@sonic:~$ show techsupport [--since=<time_specifier>]
  ```

If the SONiC system was running for quite some time `show techsupport` will produce a large dump file. To reduce the amount of syslog and core files gathered during system dump use `--since` option:

- Examples:
  ```
  admin@sonic:~$ show techsupport --since=yesterday  # Will collect syslog and core files for the last 24 hours
  ```
  ```
  admin@sonic:~$ show techsupport --since='hour ago' # Will collect syslog and core files for the last one hour
  ```

### Debug Dumps

In SONiC, there usually exists a set of tables related/relevant to a particular module. All of these might have to be looked at to confirm whether any configuration update is properly applied and propagated. This utility comes in handy because it prints a unified view of the redis-state for a given module

- Usage:
  ```
  Usage: dump state [OPTIONS] MODULE IDENTIFIER
  Dump the redis-state of the identifier for the module specified

  Options:
	  -s, --show            Display Modules Available
	  -d, --db TEXT         Only dump from these Databases
	  -t, --table           Print in tabular format  [default: False]
	  -k, --key-map         Only fetch the keys matched, don't extract field-value dumps  [default: False]
	  -v, --verbose         Prints any intermediate output to stdout useful for dev & troubleshooting  [default: False]
	  -n, --namespace TEXT  Dump the redis-state for this namespace.  [default: DEFAULT_NAMESPACE]
	  --help                Show this message and exit.
  ```


- Examples:
  ```
  root@sonic# dump state --show
  Module    Identifier
  --------  ------------
  port      port_name
  copp      trap_id
  ```

  ```
  admin@sonic:~$ dump state copp arp_req --key-map --db ASIC_DB
  {
	    "arp_req": {
		"ASIC_DB": {
		    "keys": [
			"ASIC_STATE:SAI_OBJECT_TYPE_HOSTIF_TRAP:oid:0x22000000000c5b",
			"ASIC_STATE:SAI_OBJECT_TYPE_HOSTIF_TRAP_GROUP:oid:0x11000000000c59",
			"ASIC_STATE:SAI_OBJECT_TYPE_POLICER:oid:0x12000000000c5a",
			"ASIC_STATE:SAI_OBJECT_TYPE_QUEUE:oid:0x15000000000626"
		    ],
		    "tables_not_found": [],
		    "vidtorid": {
			"oid:0x22000000000c5b": "oid:0x200000000022",
			"oid:0x11000000000c59": "oid:0x300000011",
			"oid:0x12000000000c5a": "oid:0x200000012",
			"oid:0x15000000000626": "oid:0x12e0000040015"
		    }
		}
	    }
	}
  ```

### Event Driven Techsupport Invocation

This feature/capability makes the techsupport invocation event-driven based on system events like core dump generation or low RAM availability.
This feature is only applicable for the processes running in the containers. More detailed explanation can be found in the HLD https://github.com/sonic-net/SONiC/blob/master/doc/auto_techsupport_and_coredump_mgmt.md

#### config auto-techsupport global commands

**config auto-techsupport global state**

- Usage:
  ```
  config auto-techsupport global state <enabled/disabled>
  ```

- Example:
  ```
  config auto-techsupport global state enabled
  ```

**config auto-techsupport global rate-limit-interval <uint16>**

- Usage:
  ```
  config auto-techsupport global rate-limit-interval <uint16>
  ```
  - Parameters:
    - rate-limit-interval: Minimum time in seconds to wait after the last techsupport creation time before invoking a new one.

- Example:
  ```
  config auto-techsupport global rate-limit-interval 200
  ```

**config auto-techsupport global max-techsupport-limit <float upto two decimal places>**

- Usage:
  ```
  config auto-techsupport global max-techsupport-limit <float upto two decimal places>
  ```
  - Parameters:
    - max-techsupport-limit: A percentage value should be specified. This signifies maximum size to which /var/dump/ directory can be grown until.

- Example:
  ```
  config auto-techsupport global max-techsupport-limit 10.15
  ```

**config auto-techsupport global max-core-limit <float upto two decimal places>**

- Usage:
  ```
  config auto-techsupport global max-core-limit <float upto two decimal places>
  ```
  - Parameters:
    - max-core-limit: A percentage value should be specified. This signifies maximum size to which /var/core/ directory can be grown until.

- Example:
  ```
  config auto-techsupport global max-core-limit 10.15
  ```

**config auto-techsupport global since**

- Usage:
  ```
  config auto-techsupport global since <string>
  ```
  - Parameters:
    - since: This limits the auto-invoked techsupport to only collect the logs & core-dumps generated since the time provided.  Any valid date string of the formats specified here can be used. (https://www.gnu.org/software/coreutils/manual/html_node/Date-input-formats.html). If this value is not explicitly configured or a non-valid string is provided, a default value of "2 days ago" is used.

- Example:
  ```
  config auto-techsupport global since <string>
  ```

**config auto-techsupport global available-mem-threshold**

Configure available memory threshold in %. System will automatically generate a techsupport dump when available memory goes below the configured threshold. Setting this field to 0 will disable techsupport invokation.

- Usage:
  ```
  config auto-techsupport global available-mem-threshold <float up to two decimal places>
  ```
  - Parameters:
    - available-mem-threshold: Memory threshold. Configure 0 to disable techsupport invocation on memory usage threshold crossing
- Example:
  ```
  config auto-techsupport global available-mem-threshold 20
  ```

**config auto-techsupport global min-available-mem**

Configure minimum available memory in MB. System will automatically generate a techsupport dump when available memory goes below the configured threshold.

- Usage:
  ```
  config auto-techsupport global min-available-mem <uint32>
  ```
  - Parameters:
    - min-available-mem: Minimum free memory amount in MB to trigger techsupport dump
- Example:
  ```
  config auto-techsupport global min-available-mem 200
  ```

#### config auto-techsupport-feature commands

**config auto-techsupport-feature add**

- Usage:
  ```
  config auto-techsupport-feature add <feature_name> --state <enabled/disabled> --rate-limit-interval <uint16> --available-mem-threshold <float up to two decimal places>
  ```
  - Parameters:
    - state: enable/disable the capability for the specific feature/container.
    - rate-limit-interval: Rate limit interval for the corresponding feature. Configure 0 to explicitly disable. For the techsupport to be generated by auto-techsupport, both the global and feature specific rate-limit-interval has to be passed
    - available-mem-threshold: Memory threshold. Configure 0 to disable techsupport invocation on memory usage threshold crossing.

- Example:
  ```
  config auto-techsupport-feature add bgp --state enabled --rate-limit-interval 200 --available-mem-threshold 50
  ```


**config auto-techsupport-feature delete**

- Usage:
  ```
  config auto-techsupport-feature delete <feature_name>
  ```

- Example:
  ```
  config auto-techsupport-feature delete swss
  ```

**config auto-techsupport-feature update**

- Usage:
  ```
  config auto-techsupport-feature update <feature_name> --state <enabled/disabled>
  config auto-techsupport-feature update <feature_name> --rate-limit-interval <uint16>
  config auto-techsupport-feature update <feature_name> --available-mem-threshold <float up to two decimal places>
  ```

- Example:
  ```
  config auto-techsupport-feature update snmp --state enabled
  config auto-techsupport-feature update swss --rate-limit-interval 200
  ```

#### show auto-techsupport commands

**show auto-techsupport global**

- Usage:
  ```
  show auto-techsupport global
  ```

- Example:
  ```
  admin@sonic:~$ show auto-techsupport global
  STATE    RATE LIMIT INTERVAL (sec)    MAX TECHSUPPORT LIMIT (%)    MAX CORE LIMIT (%)    AVAILABLE MEM THRESHOLD (%)    MIN AVAILABLE MEM (Kb)    SINCE
  -------  ---------------------------  ---------------------------  --------------------  -----------------------------  ------------------------  ------------
  enabled  180                          10                           5                     10                             200                       2 days ago
  ```

**show auto-techsupport-feature**

- Usage:
  ```
  show auto-techsupport-feature
  ```

- Example:
  ```
  admin@sonic:~$ show auto-techsupport-feature
  FEATURE NAME    STATE       RATE LIMIT INTERVAL (sec) AVAILABLE MEM THRESHOLD (%)
  --------------  --------  --------------------------  ------------------------------
  bgp             enabled                          600                              10
  database        enabled                          600                              10
  dhcp_relay      enabled                          600                              10
  lldp            enabled                          600                              10
  swss            disabled                         800                              10
  ```

**show auto-techsupport history**

- Usage:
  ```
  show auto-techsupport history
  ```

- Example:
  ```
  admin@sonic:~$ show auto-techsupport history
  TECHSUPPORT DUMP                          TRIGGERED BY    EVENT TYPE      CORE DUMP
  ----------------------------------------  --------------  --------------  -----------------------------
  sonic_dump_r-lionfish-16_20210901_221402  bgp             core            bgpcfgd.1630534439.55.core.gz
  sonic_dump_r-lionfish-16_20210901_203725  snmp            core            python3.1630528642.23.core.gz
  sonic_dump_r-lionfish-16_20210901_222408  teamd           core            python3.1630535045.34.core.gz
  sonic_dump_r-lionfish-16_20210901_222511  N/A             memory          N/A
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#troubleshooting-commands)

## Routing Stack

SONiC uses FRR as its routing stack. Use `vtysh` to access the FRR CLI and configure routing protocols. See the [FRR Command Reference](https://buildmedia.readthedocs.org/media/pdf/frrouting/latest/frrouting.pdf) for the available commands.


Go Back To [Beginning of the document](#) or [Beginning of this section](#routing-stack)


## ZTP Configuration and Show Commands

This section explains all the Zero Touch Provisioning commands that are supported in SONiC.

### ZTP show commands

**show ztp status**
This command displays the current ZTP configuration of the switch. It also displays detailed information about current state of a ZTP session. It displays information related to all configuration sections as defined in the switch provisioning information discovered in a particular ZTP session.

- Usage:
  ```
  show ztp status [--verbose]
  ```

- Example:

  ```
  root@B1-SP1-7712:/home/admin# show ztp status
  ZTP Admin Mode : True
  ZTP Service    : Inactive
  ZTP Status     : SUCCESS
  ZTP Source     : dhcp-opt67 (eth0)
  Runtime        : 05m 31s
  Timestamp      : 2019-09-11 19:12:24 UTC

  ZTP Service is not running

  01-configdb-json: SUCCESS
  02-connectivity-check: SUCCESS
  ```
Use the verbose option to display more detailed information.

  ```
  root@B1-SP1-7712:/home/admin# show ztp status --verbose
  Command: ztp status --verbose
  ========================================
  ZTP
  ========================================
  ZTP Admin Mode : True
  ZTP Service    : Inactive
  ZTP Status     : SUCCESS
  ZTP Source     : dhcp-opt67 (eth0)
  Runtime        : 05m 31s
  Timestamp      : 2019-09-11 19:12:16 UTC
  ZTP JSON Version : 1.0

  ZTP Service is not running

  ----------------------------------------
  01-configdb-json
  ----------------------------------------
  Status          : SUCCESS
  Runtime         : 02m 48s
  Timestamp       : 2019-09-11 19:11:55 UTC
  Exit Code       : 0
  Ignore Result   : False

  ----------------------------------------
  02-connectivity-check
  ----------------------------------------
  Status          : SUCCESS
  Runtime         : 04s
  Timestamp       : 2019-09-11 19:12:16 UTC
  Exit Code       : 0
  Ignore Result   : False
  ```

- Description

  - **ZTP Admin Mode** - Displays if the ZTP feature is administratively enabled or disabled. Possible values are True or False. This value is configurable using "config ztp enabled" and "config ztp disable" commands.
  - **ZTP Service** - Displays the ZTP service status. The following are possible values this field can display:
    - *Active Discovery*: ZTP service is operational and is performing DHCP discovery to learn switch provisioning information
    - *Processing*: ZTP service has discovered switch provisioning information and is processing it
  - **ZTP Status** - Displays the current state and result of ZTP session. The following are possible values this field can display:
    - *IN-PROGRESS*: ZTP session is currently in progress. ZTP service is processing switch provisioning information.
    - *SUCCESS*: ZTP service has successfully processed the switch provisioning information.
    - *FAILED*:  ZTP service has failed to process the switch provisioning information.
    - *Not Started*: ZTP service has not started processing the discovered switch provisioning information.
  - **ZTP Source** - Displays the DHCP option and then interface name from which switch provisioning information has been discovered.
  - **Runtime** - Displays the time taken for ZTP process to complete from start to finish. For individual configuration sections it indicates the time taken to process the associated configuration section.
  - **Timestamp** - Displays the date/time stamp when the status field has last changed.
  - **ZTP JSON Version** - Version of ZTP JSON file used for describing switch provisioning information.
  - **Status** - Displays the current state and result of a configuration section. The following are possible values this field can display:
    - *IN-PROGRESS*: Corresponding configuration section is currently being processed.
    - *SUCCESS*: Corresponding configuration section was processed successfully.
    - *FAILED*:  Corresponding configuration section failed to execute successfully.
    - *Not Started*: ZTP service has not started processing the corresponding configuration section.
    - *DISABLED*: Corresponding configuration section has been marked as disabled and will not be processed.
  - **Exit Code** - Displays the program exit code of the configuration section executed. Non-zero exit code indicates that the configuration section has failed to execute successfully.
  - **Ignore Result** - If this value is True, the result of the corresponding configuration section is ignored and not used to evaluate the overall ZTP result.
  - **Activity String** - In addition to above information an activity string is displayed indicating the current action being performed by the ZTP service and how much time it has been performing the mentioned activity. Below is an example.
    -    (04m 12s) Discovering provisioning data

### ZTP configuration commands

This sub-section explains the list of the configuration options available for ZTP.

**config ztp enable**

Use this command to enable ZTP administrative mode

- Usage:

  ```
  config ztp enable
  ```

- Example:

  ```
  root@sonic:/home/admin# config ztp enable
  Running command: ztp enable
  ```



**config ztp disable**

Use this command to disable ZTP administrative mode.  This command can also be used to abort a current ZTP session and load the factory default switch configuration.

- Usage:

  ```
  config ztp disable [-y|--yes]
  ```

- Example:

  ```
  root@sonic:/home/admin# config ztp disable
  Active ZTP session will be stopped and disabled, continue? [y/N]: y
  Running command: ztp disable -y
  ```


**config ztp run**

Use this command to manually restart a new ZTP session.  This command deletes the existing */etc/sonic/config_db.json* file and stats ZTP service. It also erases the previous ZTP session data. ZTP configuration is loaded on to the switch and ZTP discovery is performed.

- Usage:
  ```
  config ztp run [-y|--yes]
  ```

- Example:

  ```
  root@sonic:/home/admin# config ztp run
  ZTP will be restarted. You may lose switch data and connectivity, continue? [y/N]: y
  Running command: ztp run -y
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#ztp-configuration-and-show-commands)

# MACsec Commands

This sub-section explains the list of the configuration options available for MACsec. MACsec feature is as a plugin to SONiC, So please install MACsec package before using MACsec commands.

## MACsec config command

- Add MACsec profile
  ```
  admin@sonic:~$ sudo config macsec profile add --help
  Usage: config macsec profile add [OPTIONS] <profile_name>

    Add MACsec profile

  Options:
    --priority <priority>           For Key server election. In 0-255 range with
                                    0 being the highest priority.  [default:
                                    255]
    --cipher_suite <cipher_suite>   The cipher suite for MACsec.  [default: GCM-
                                    AES-128]
    --primary_cak <primary_cak>     Primary Connectivity Association Key.
                                    [required]
    --primary_ckn <primary_cak>     Primary CAK Name.  [required]
    --policy <policy>               MACsec policy. INTEGRITY_ONLY: All traffic,
                                    except EAPOL, will be converted to MACsec
                                    packets without encryption.  SECURITY: All
                                    traffic, except EAPOL, will be encrypted by
                                    SecY.  [default: security]
    --enable_replay_protect / --disable_replay_protect
                                    Whether enable replay protect.  [default:
                                    False]
    --replay_window <enable_replay_protect>
                                    Replay window size that is the number of
                                    packets that could be out of order. This
                                    field works only if ENABLE_REPLAY_PROTECT is
                                    true.  [default: 0]
    --send_sci / --no_send_sci      Send SCI in SecTAG field of MACsec header.
                                    [default: True]
    --rekey_period <rekey_period>   The period of proactively refresh (Unit
                                    second).  [default: 0]
    -?, -h, --help                  Show this message and exit.
  ```

- Delete MACsec profile
  ```
  admin@sonic:~$ sudo config macsec profile del --help
  Usage: config macsec profile del [OPTIONS] <profile_name>

    Delete MACsec profile

  Options:
    -?, -h, --help  Show this message and exit.
  ```

- Enable MACsec on the port
  ```
  admin@sonic:~$ sudo config macsec port add --help
  Usage: config macsec port add [OPTIONS] <port_name> <profile_name>

    Add MACsec port

  Options:
    -?, -h, --help  Show this message and exit.
  ```


- Disable MACsec on the port
  ```
  admin@sonic:~$ sudo config macsec port del --help
  Usage: config macsec port del [OPTIONS] <port_name>

    Delete MACsec port

  Options:
    -?, -h, --help  Show this message and exit.
  ```

## MACsec show command

- Show MACsec

  ```
  admin@vlab-02:~$ show macsec --help
  Usage: show macsec [OPTIONS] [INTERFACE_NAME]

  Options:
    -d, --display [all]  Show internal interfaces  [default: all]
    -n, --namespace []   Namespace name or all
    -h, -?, --help       Show this message and exit.
  ```

  ```
  admin@vlab-02:~$ show macsec
  MACsec port(Ethernet0)
  ---------------------  -----------
  cipher_suite           GCM-AES-256
  enable                 true
  enable_encrypt         true
  enable_protect         true
  enable_replay_protect  false
  replay_window          0
  send_sci               true
  ---------------------  -----------
    MACsec Egress SC (5254008f4f1c0001)
    -----------  -
    encoding_an  2
    -----------  -
      MACsec Egress SA (1)
      -------------------------------------  ----------------------------------------------------------------
      auth_key                               849B69D363E2B0AA154BEBBD7C1D9487
      next_pn                                1
      sak                                    AE8C9BB36EA44B60375E84BC8E778596289E79240FDFA6D7BA33D3518E705A5E
      salt                                   000000000000000000000000
      ssci                                   0
      SAI_MACSEC_SA_ATTR_CURRENT_XPN         179
      SAI_MACSEC_SA_STAT_OCTETS_ENCRYPTED    0
      SAI_MACSEC_SA_STAT_OCTETS_PROTECTED    0
      SAI_MACSEC_SA_STAT_OUT_PKTS_ENCRYPTED  0
      SAI_MACSEC_SA_STAT_OUT_PKTS_PROTECTED  0
      -------------------------------------  ----------------------------------------------------------------
      MACsec Egress SA (2)
      -------------------------------------  ----------------------------------------------------------------
      auth_key                               5A8B8912139551D3678B43DD0F10FFA5
      next_pn                                1
      sak                                    7F2651140F12C434F782EF9AD7791EE2CFE2BF315A568A48785E35FC803C9DB6
      salt                                   000000000000000000000000
      ssci                                   0
      SAI_MACSEC_SA_ATTR_CURRENT_XPN         87185
      SAI_MACSEC_SA_STAT_OCTETS_ENCRYPTED    0
      SAI_MACSEC_SA_STAT_OCTETS_PROTECTED    0
      SAI_MACSEC_SA_STAT_OUT_PKTS_ENCRYPTED  0
      SAI_MACSEC_SA_STAT_OUT_PKTS_PROTECTED  0
      -------------------------------------  ----------------------------------------------------------------
    MACsec Ingress SC (525400edac5b0001)
      MACsec Ingress SA (1)
      ---------------------------------------  ----------------------------------------------------------------
      active                                   true
      auth_key                                 849B69D363E2B0AA154BEBBD7C1D9487
      lowest_acceptable_pn                     1
      sak                                      AE8C9BB36EA44B60375E84BC8E778596289E79240FDFA6D7BA33D3518E705A5E
      salt                                     000000000000000000000000
      ssci                                     0
      SAI_MACSEC_SA_ATTR_CURRENT_XPN           103
      SAI_MACSEC_SA_STAT_IN_PKTS_DELAYED       0
      SAI_MACSEC_SA_STAT_IN_PKTS_INVALID       0
      SAI_MACSEC_SA_STAT_IN_PKTS_LATE          0
      SAI_MACSEC_SA_STAT_IN_PKTS_NOT_USING_SA  0
      SAI_MACSEC_SA_STAT_IN_PKTS_NOT_VALID     0
      SAI_MACSEC_SA_STAT_IN_PKTS_OK            0
      SAI_MACSEC_SA_STAT_IN_PKTS_UNCHECKED     0
      SAI_MACSEC_SA_STAT_IN_PKTS_UNUSED_SA     0
      SAI_MACSEC_SA_STAT_OCTETS_ENCRYPTED      0
      SAI_MACSEC_SA_STAT_OCTETS_PROTECTED      0
      ---------------------------------------  ----------------------------------------------------------------
      MACsec Ingress SA (2)
      ---------------------------------------  ----------------------------------------------------------------
      active                                   true
      auth_key                                 5A8B8912139551D3678B43DD0F10FFA5
      lowest_acceptable_pn                     1
      sak                                      7F2651140F12C434F782EF9AD7791EE2CFE2BF315A568A48785E35FC803C9DB6
      salt                                     000000000000000000000000
      ssci                                     0
      SAI_MACSEC_SA_ATTR_CURRENT_XPN           91824
      SAI_MACSEC_SA_STAT_IN_PKTS_DELAYED       0
      SAI_MACSEC_SA_STAT_IN_PKTS_INVALID       0
      SAI_MACSEC_SA_STAT_IN_PKTS_LATE          0
      SAI_MACSEC_SA_STAT_IN_PKTS_NOT_USING_SA  0
      SAI_MACSEC_SA_STAT_IN_PKTS_NOT_VALID     0
      SAI_MACSEC_SA_STAT_IN_PKTS_OK            0
      SAI_MACSEC_SA_STAT_IN_PKTS_UNCHECKED     0
      SAI_MACSEC_SA_STAT_IN_PKTS_UNUSED_SA     0
      SAI_MACSEC_SA_STAT_OCTETS_ENCRYPTED      0
      SAI_MACSEC_SA_STAT_OCTETS_PROTECTED      0
      ---------------------------------------  ----------------------------------------------------------------
  MACsec port(Ethernet1)
  ---------------------  -----------
  cipher_suite           GCM-AES-256
  enable                 true
  enable_encrypt         true
  enable_protect         true
  enable_replay_protect  false
  replay_window          0
  send_sci               true
  ---------------------  -----------
    MACsec Egress SC (5254008f4f1c0001)
    -----------  -
    encoding_an  1
    -----------  -
      MACsec Egress SA (1)
      -------------------------------------  ----------------------------------------------------------------
      auth_key                               35FC8F2C81BCA28A95845A4D2A1EE6EF
      next_pn                                1
      sak                                    1EC8572B75A840BA6B3833DC550C620D2C65BBDDAD372D27A1DFEB0CD786671B
      salt                                   000000000000000000000000
      ssci                                   0
      SAI_MACSEC_SA_ATTR_CURRENT_XPN         4809
      SAI_MACSEC_SA_STAT_OCTETS_ENCRYPTED    0
      SAI_MACSEC_SA_STAT_OCTETS_PROTECTED    0
      SAI_MACSEC_SA_STAT_OUT_PKTS_ENCRYPTED  0
      SAI_MACSEC_SA_STAT_OUT_PKTS_PROTECTED  0
      -------------------------------------  ----------------------------------------------------------------
    MACsec Ingress SC (525400edac5b0001)
      MACsec Ingress SA (1)
      ---------------------------------------  ----------------------------------------------------------------
      active                                   true
      auth_key                                 35FC8F2C81BCA28A95845A4D2A1EE6EF
      lowest_acceptable_pn                     1
      sak                                      1EC8572B75A840BA6B3833DC550C620D2C65BBDDAD372D27A1DFEB0CD786671B
      salt                                     000000000000000000000000
      ssci                                     0
      SAI_MACSEC_SA_ATTR_CURRENT_XPN           5033
      SAI_MACSEC_SA_STAT_IN_PKTS_DELAYED       0
      SAI_MACSEC_SA_STAT_IN_PKTS_INVALID       0
      SAI_MACSEC_SA_STAT_IN_PKTS_LATE          0
      SAI_MACSEC_SA_STAT_IN_PKTS_NOT_USING_SA  0
      SAI_MACSEC_SA_STAT_IN_PKTS_NOT_VALID     0
      SAI_MACSEC_SA_STAT_IN_PKTS_OK            0
      SAI_MACSEC_SA_STAT_IN_PKTS_UNCHECKED     0
      SAI_MACSEC_SA_STAT_IN_PKTS_UNUSED_SA     0
      SAI_MACSEC_SA_STAT_OCTETS_ENCRYPTED      0
      SAI_MACSEC_SA_STAT_OCTETS_PROTECTED      0
      ---------------------------------------  ----------------------------------------------------------------
  ```

## MACsec clear command

Clear MACsec counters which is to reset all MACsec counters to ZERO.

  ```
  admin@sonic:~$ sonic-clear macsec --help
  Usage: sonic-clear macsec [OPTIONS]

    Clear MACsec counts. This clear command will generated a cache for next
    show commands which will base on this cache as the zero baseline to show
    the increment of counters.

  Options:
    --clean-cache BOOLEAN  If the option of clean cache is true, next show
                          commands will show the raw counters which based on
                          the service booted instead of the last clear command.
    -h, -?, --help         Show this message and exit.
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#macsec-commands)

# SFP Utilities Commands
 This sub-section explains the list of commands available for SFP utilities feature.

Use `sfputil` for SFP ports and `cpoutil` for CPO ports.
Queries such as `sfputil show eeprom` and `sfputil show lpmode` filter out CPO ports
when no port is specified. Explicitly selecting a CPO port for these queries reports
`Error: Port '<port>' is a CPO port; please use cpoutil instead` and exits with status 1.

## SFP Utilities show commands
 
- Show SFP EEPROM hex dump

```
admin@sonic:~$ sfputil show eeprom-hexdump --help
Usage: sfputil show eeprom-hexdump [OPTIONS]
  Display EEPROM hexdump of SFP transceiver(s)
Options:
  -p, --port <port_name>    Display SFP EEPROM hexdump for port <port_name>
  -n, --page <page_number>  Display SFP EEPROM hexdump for <page_number>
                            (decimal, hex (with 0x prefix) or octal (with 0o
                            prefix))
  --help                    Show this message and exit.
```

```
admin@sonic:~$ sfputil show eeprom-hexdump --port Ethernet0 --page 0
EEPROM hexdump for port Ethernet0 page 0h
        Lower page 0h
        00000000 18 30 80 03 00 00 00 00  00 00 00 00 00 00 00 00 |.0..............|
        00000010 00 00 00 00 00 00 00 00  00 00 08 00 00 00 00 00 |................|
        00000020 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000030 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000040 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000050 00 00 00 00 00 03 1d 01  88 01 1c 01 44 11 1b 01 |............D...|
        00000060 22 55 1a 01 44 11 18 01  11 ff 17 01 44 11 16 01 |"U..D.......D...|
        00000070 11 ff 01 01 11 ff 00 00  00 00 00 00 00 00 00 00 |................|

        Upper page 0h
        00000080 18 4d 65 6c 6c 61 6e 6f  78 20 20 20 20 20 20 20 |.Mellanox       |
        00000090 20 00 02 c9 4d 43 50 31  36 36 30 2d 57 30 30 41 | ...MCP1660-W00A|
        000000a0 45 33 30 20 41 32 4d 54  32 30 31 39 56 53 30 34 |E30 A2MT2019VS04|
        000000b0 37 39 35 20 20 20 32 30  30 35 30 37 20 20 00 00 |795   200507  ..|
        000000c0 00 00 00 00 00 00 00 00  00 01 05 23 04 05 07 15 |...........#....|
        000000d0 00 00 00 02 0a 00 00 00  00 00 00 00 00 00 77 00 |..............w.|
        000000e0 33 30 33 33 30 4b 34 33  34 31 30 44 00 00 00 00 |30330K43410D....|
        000000f0 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|

admin@sonic:~$ sfputil show eeprom-hexdump --port Ethernet0 --page 1
EEPROM hexdump for port Ethernet0 page 1h
        Lower page 0h
        00000000 11 08 06 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000010 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000020 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000030 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000040 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000050 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000060 00 00 00 00 00 00 00 00  00 00 00 00 00 01 08 00 |................|
        00000070 00 10 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|

        Upper page 1h
        00000080 11 00 23 88 00 00 04 00  00 00 00 08 ff 00 00 00 |..#.............|
        00000090 00 00 01 a0 4d 65 6c 6c  61 6e 6f 78 20 20 20 20 |....Mellanox    |
        000000a0 20 20 20 20 00 00 02 c9  4d 43 50 31 36 35 30 2d |    ....MCP1650-|
        000000b0 56 30 30 31 45 33 30 20  41 32 02 03 05 07 46 c5 |V001E30 A2....F.|
        000000c0 40 00 00 00 4d 54 32 30  31 30 56 53 30 38 33 32 |@...MT2010VS0832|
        000000d0 39 20 20 20 32 30 30 33  30 32 20 20 00 00 6a 84 |9   200302  ..j.|
        000000e0 31 39 32 32 39 33 31 43  41 31 43 54 00 1e 00 00 |1922931CA1CT....|
        000000f0 00 00 00 00 00 00 00 00  00 00 00 00 00 30 00 00 |.............0..|

admin@sonic:~$ sfputil show eeprom-hexdump
EEPROM hexdump for port Ethernet0
        Lower page 0h
        00000000 11 08 06 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000010 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000020 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000030 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000040 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000050 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000060 00 00 00 00 00 00 00 00  00 00 00 00 00 01 08 00 |................|
        00000070 00 10 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|

        Upper page 0h
        00000080 11 00 23 88 00 00 04 00  00 00 00 08 ff 00 00 00 |..#.............|
        00000090 00 00 01 a0 4d 65 6c 6c  61 6e 6f 78 20 20 20 20 |....Mellanox    |
        000000a0 20 20 20 20 00 00 02 c9  4d 43 50 31 36 35 30 2d |    ....MCP1650-|
        000000b0 56 30 30 31 45 33 30 20  41 32 02 03 05 07 46 c5 |V001E30 A2....F.|
        000000c0 40 00 00 00 4d 54 32 30  31 30 56 53 30 38 33 32 |@...MT2010VS0832|
        000000d0 39 20 20 20 32 30 30 33  30 32 20 20 00 00 6a 84 |9   200302  ..j.|
        000000e0 31 39 32 32 39 33 31 43  41 31 43 54 00 1e 00 00 |1922931CA1CT....|
        000000f0 00 00 00 00 00 00 00 00  00 00 00 00 00 30 00 00 |.............0..|

EEPROM hexdump for port Ethernet8
        Lower page 0h
        00000000 18 30 80 03 00 00 00 00  00 00 00 00 00 00 00 00 |.0..............|
        00000010 00 00 00 00 00 00 00 00  00 00 08 00 00 00 00 00 |................|
        00000020 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000030 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000040 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000050 00 00 00 00 00 03 1d 01  88 01 1c 01 44 11 1b 01 |............D...|
        00000060 22 55 1a 01 44 11 18 01  11 ff 17 01 44 11 16 01 |"U..D.......D...|
        00000070 11 ff 01 01 11 ff 00 00  00 00 00 00 00 00 00 00 |................|

        Upper page 0h
        00000080 18 4d 65 6c 6c 61 6e 6f  78 20 20 20 20 20 20 20 |.Mellanox       |
        00000090 20 00 02 c9 4d 43 50 31  36 36 30 2d 57 30 30 41 | ...MCP1660-W00A|
        000000a0 45 33 30 20 41 32 4d 54  32 30 31 39 56 53 30 34 |E30 A2MT2019VS04|
        000000b0 37 39 35 20 20 20 32 30  30 35 30 37 20 20 00 00 |795   200507  ..|
        000000c0 00 00 00 00 00 00 00 00  00 01 05 23 04 05 07 15 |...........#....|
        000000d0 00 00 00 02 0a 00 00 00  00 00 00 00 00 00 77 00 |..............w.|
        000000e0 33 30 33 33 30 4b 34 33  34 31 30 44 00 00 00 00 |30330K43410D....|
        000000f0 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
```

- Show SFP low-power mode status

  By default the status is read from the module EEPROM. Passing `--use-lpmode-pin` reads it from the platform's
  hardware LPMode pin instead. The hardware pin path requires the platform to implement `get_lpmode_via_pin`
  from `SfpBase`".

```
admin@sonic:~$ sfputil show lpmode --help
Usage: sfputil show lpmode [OPTIONS]

  Display low-power mode status of SFP transceiver(s)

Options:
  -p, --port <port_name>  Display SFP low-power mode status for port
                          <port_name> only
  --use-lpmode-pin        Use Xcvr LPMode pin instead of EEPROM
  --help                  Show this message and exit.
```

```
admin@sonic:~$ sudo sfputil show lpmode -p Ethernet0
Port       Low-power Mode
---------  ----------------
Ethernet0  Off

admin@sonic:~$ sudo sfputil show lpmode -p Ethernet0 --use-lpmode-pin
Port       Low-power Mode
---------  ----------------
Ethernet0  On
```

- Enable / disable SFP low-power mode

  By default the request is written to the module EEPROM. Passing `--use-lpmode-pin` writes the platform's
  hardware LPMode pin instead. The hardware pin path requires the platform to implement `set_lpmode_via_pin`
  from `SfpBase`.

```
admin@sonic:~$ sfputil lpmode on --help
Usage: sfputil lpmode on [OPTIONS] <port_name>

  Enable low-power mode for SFP transceiver

Options:
  --use-lpmode-pin  Use Xcvr LPMode pin instead of EEPROM
  --help            Show this message and exit.
```

```
admin@sonic:~$ sudo sfputil lpmode on Ethernet0
Enabling low-power mode for port Ethernet0 ... OK
admin@sonic:~$ sudo sfputil lpmode off Ethernet0
Disabling low-power mode for port Ethernet0 ... OK

admin@sonic:~$ sudo sfputil lpmode on Ethernet0 --use-lpmode-pin
Enabling low-power mode for port Ethernet0 ... OK
admin@sonic:~$ sudo sfputil lpmode off Ethernet0 --use-lpmode-pin
Disabling low-power mode for port Ethernet0 ... OK
```

# SFP Utilities lpmode commands

These commands control and inspect the low-power mode of SFP transceivers.

**sfputil lpmode show**

Display the low-power mode status of one or all SFP transceivers. Equivalent to `sfputil show lpmode`.

- Usage:
  ```
  sfputil lpmode show [-p <port_name>]
  ```

- Example:
  ```
  admin@sonic:~$ sfputil lpmode show -p Ethernet0
  Port       Low-power Mode
  ---------  ----------------
  Ethernet0  On
  ```

# SFP Utilities read command

- Read SFP EEPROM data

```
admin@sonic:~$ sfputil read-eeprom --help
Usage: sfputil read-eeprom [OPTIONS]

  Read SFP EEPROM data

Options:
  -p, --port <logical_port_name>  Logical port name  [required]
  -n, --page <page>               EEPROM page number in hex [required]
  -o, --offset <offset>           EEPROM offset within the page  [required]
  -s, --size <size>               Size of byte to be read  [required]
  --no-format                     Display non formatted data
  --wire-addr TEXT                Wire address of sff8472
  --help                          Show this message and exit.
```

```
admin@sonic:~$ sfputil read-eeprom -p Ethernet0 -n 0 -o 100 -s 2
        00000064 4a 44                                            |..|

admin@sonic:~$ sfputil read-eeprom --port Ethernet0 --page 0 --offset 0 --size 32
        00000000 11 08 06 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|
        00000010 00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00 |................|

admin@sonic:~$ sfputil read-eeprom --port Ethernet0 --page 0 --offset 100 --size 2 --no-format
4a44
```

# SFP Utilities write command

- Write SFP EEPROM data

```
admin@sonic:~$ sfputil write-eeprom --help
Usage: sfputil write-eeprom [OPTIONS]

  Write SFP EEPROM data

Options:
  -p, --port <logical_port_name>  Logical port name  [required]
  -n, --page <page>               EEPROM page number in hex [required]
  -o, --offset <offset>           EEPROM offset within the page  [required]
  -d, --data <data>               Hex string EEPROM data  [required]
  --wire-addr TEXT                Wire address of sff8472
  --verify                        Verify the data by reading back
  --help                          Show this message and exit.
```

- Write success
```
admin@sonic:~$ sfputil write-eeprom -p Ethernet0 -n 0 -o 100 -d 4a44

admin@sonic:~$ sfputil write-eeprom --port Etherent0 --page 0 --offset 100 --data 0000 --verify

```

- Write fail
```
admin@sonic:~$ sfputil write-eeprom -p Etherent0 -n 0 -o 100 -d 4a44 --verify
Error: Write data failed! Write: 4a44, read: 0000.
```

Go Back To [Beginning of the document](#) or [Beginning of this section](#sfp-utilities-commands)

# CPO Utilities Commands

This sub-section explains the commands available for Co-Packaged Optics (CPO) devices through `cpoutil`.

Run `cpoutil` subcommands as root, using `sudo cpoutil ...` from a regular account. Like `sfputil`, a non-root invocation prints `Root privileges are required for this operation` and exits with status 1 before platform initialization. Top-level `cpoutil -h` and `cpoutil --help` remain available without root privileges.

A CPO port is served by an Optical Engine (OE) and an External Laser Source (ELS). The platform describes the mapping between ports, OEs and ELS in `cpo.json`, and exposes each port as a CPO virtual module through `Chassis.get_cpo()`.

The topology uses the community `devices` and `interfaces.associated_devices` format.
`platform_data` may supply zero-based, whole-interface `laser_ids` when precise laser-to-ASIC wiring is unavailable;
these groups cannot resolve a breakout subport. `legacy_bailly_reference` is ignored by the parser.
OE banks are local to each device and must be within its supported range; global bank numbering is not accepted.

`cpoutil` reads the hardware directly and controls it through the platform's CPO objects; it is a debug and manual-provisioning tool. The values that xcvrd publishes to STATE_DB for CPO ports remain available through `show interfaces transceiver`. On platforms without `cpo.json`, every hardware command exits with `Error: CPO topology is unavailable for this platform`; help remains available.

Most `show` commands accept `-j, --json` for machine-readable output. For OE and ELS `show` commands, indexes may be given as a number (`0`) or a name (`oe0`, `els0`); when omitted, all are shown.

Select front-panel interfaces with `-p, --port`; positional port arguments are not accepted. The option is optional for `show interface` commands and required for `config interface` and `read-eeprom/write-eeprom interface` commands.

## CPO Utilities show commands

When a presence read fails during a bulk query, the command prints the error to
stderr, marks the affected result as unavailable, and continues with the other
targets. With `--json`, stdout contains the JSON result. A presence read
failure for a single selected target returns a nonzero exit status.

`cpoutil show interface dom` combines the API's cable length descriptor and
value in both text and JSON output, for example `Length(km): 2` in text
and `"Length(km)": 2` in JSON.

A query for all interfaces keeps available DOM sections and reports failed
reads without failing the command. A failed read for an explicitly selected
interface returns an error.

**cpoutil show interface presence**

Display CPO virtual-module presence by interface through the platform CPO object's
`get_presence()` method. With no `-p/--port`, all CPO interfaces are listed; ordinary SFP
interfaces are skipped. An explicitly selected SFP interface directs users to
sfputil. The ELS column identifies the associated ELS from the CPO topology;
presence still describes the CPO virtual module. JSON uses interface names as
keys, each containing an `els` name and a boolean `present` value. In a query
for all interfaces, a presence read failure is `N/A` in text and `null` in
JSON. An unimplemented presence API returns an error for both query modes.

- Usage:
  ```
  cpoutil show interface presence [-p PORT] [--json]
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil show interface presence -p Ethernet32
  Interface    ELS    Presence
  -----------  -----  ----------
  Ethernet32   ELS1   Present
  ```

**cpoutil show interface map|dom|tx-disable|speed|lane-status**

These commands display per-interface CPO information. When `-p/--port` is omitted, all CPO interfaces are shown. `tx-disable` displays `Tx Disable Status` per lane: `true` means TX is disabled, and `false` means TX is enabled. JSON output keeps these values as booleans.

For all-interface `tx-disable`, `speed application`, and `lane-status`
queries, an unavailable readback displays `N/A` for the affected interface
or endpoint. Other interfaces and endpoints continue to be listed.

`show interface speed application` displays four columns: Interface, Lane, Configured Application, and Active Application. Each application is displayed as `AppSel: Host interface / Media interface`, using the complete descriptions returned by the public API. It does not infer a numeric link speed. JSON preserves the complete `Application Advertisement` and the per-lane AppSel IDs under `Application Select Controls` and `Active Application Control Set`. Breakout subports display only their own lanes.

`show interface lane-status` displays two tables: OE datapath state per interface lane, and ELS lane state per interface laser. It does not query or display ELS module status. JSON retains `Data Path State Indicator`, `ELS Lane State`, and topology metadata, without an `ELS Status` section. A laser shared by multiple OE lanes appears once per interface in the ELS table; the two tables do not imply a one-to-one lane-to-laser association. OE and ELS are queried independently. An unsupported reader is marked `Not supported` in its table, while the other reader's results are retained.

An all-interface query marks an unavailable or invalid readback, such as an
empty OE datapath result, as `N/A` for the affected endpoint and exits with
status 0 if only these reads fail. A read error for an explicitly selected
interface returns an error. Topology errors fail either query. JSON leaves
the affected result map empty and records the reason in
`OE Datapath State Error` or `ELS Lane State Error`. An absent ELS
is reported as `Not Present` in both the table and the JSON error field.

For a breakout subport, `map` and `lane-status` identify its ELS lasers only when `cpo.json` provides `laser_to_asic_lane_mapping`; otherwise the lasers are shown as `N/A (needs laser_to_asic_lane_mapping)`. OE datapath rows are still shown when the interface's laser selection is unresolved; ELS lane states are not guessed.

- Usage:
  ```
  cpoutil show interface map [-p PORT] [--json]          # OE, bank, lanes, ELS and lasers of each interface
  cpoutil show interface dom [-p PORT] [--json]          # OE and ELS information, monitors and thresholds
  cpoutil show interface tx-disable [-p PORT] [--json]   # per-lane Tx disable status
  cpoutil show interface speed application [-p PORT] [--json]  # full configured and active applications per lane
  cpoutil show interface lane-status [-p PORT] [--json]  # OE datapath state and ELS lane state
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil show interface tx-disable -p Ethernet0
  Interface    Lane    Tx Disable Status
  -----------  ------  -------------------
  Ethernet0    Lane 1  false
  Ethernet0    Lane 2  true
  ```

- Lane-status example:
  ```
  admin@sonic:~$ sudo cpoutil show interface lane-status -p Ethernet0
  OE datapath state:
  Interface    Lane    Data Path State
  -----------  ------  -----------------
  Ethernet0    Lane 1  DataPathActivated
  Ethernet0    Lane 2  DataPathActivated

  ELS lane state:
  Interface    ELS    Laser  ELS Lane State
  -----------  -----  -----  ----------------
  Ethernet0    ELS0       0  Output on
  Ethernet0    ELS0       1  Output on
  ```

**cpoutil show oe lpmode|status|temperature**

These commands display Optical Engine state.

When querying all OEs, a read failure displays `N/A` in text or `null` in JSON
for the affected OE. The command keeps the other results and exits with
status 0 if only these reads fail. A read error for a selected OE or an
unimplemented required API returns an error.

- Usage:
  ```
  cpoutil show oe {lpmode|status|temperature} [OE_INDEX] [--json]
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil show oe status 7
  OE    Module State
  ----  --------------
  OE7   ModuleReady
  ```

**cpoutil show els lpmode|status|temperature**

These commands display External Laser Source state.

When querying all ELS devices, a read failure displays `N/A` in text or
`null` in JSON for the affected ELS. The command keeps the other results
and exits with status 0 if only these reads fail. An absent ELS displays
`Not Present` in text and `null` in JSON. A read error for a selected ELS
or an unimplemented required API returns an error.

- Usage:
  ```
  cpoutil show els {lpmode|status|temperature} [ELS_INDEX] [--json]
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil show els temperature 1
  ELS      Temperature (C)
  -----  -----------------
  ELS1                21.973
  ```

**cpoutil show oe|els fwversion**

This command displays the firmware versions of an OE or ELS, or of every OE or ELS when no index is given; like the other `cpoutil show oe` and `cpoutil show els` commands, it does not take `all`. When the device supports CDB firmware management, it shows the image A, image B and factory image versions, the running and committed images, and the active and inactive firmware versions, as `sfputil show fwversion` does, with the image (A or B) that holds each of the active and inactive firmware: the running image holds the active firmware, the other image the inactive firmware. Otherwise it shows only the active and inactive firmware versions read from the EEPROM; a version that the EEPROM does not report is N/A. When the running image is not known, as with the EEPROM versions, the image is not shown in the text output and is N/A in the JSON output (`Active Image`, `Inactive Image`). Targets are processed in turn; a failure on one, including an OE or ELS that is unavailable or that returns no data, does not stop the others, and the command exits non-zero naming the failed targets. While a firmware operation is in progress, a platform that serializes firmware operations reports the targets as busy.

- Usage:
  ```
  cpoutil show oe fwversion  [OE_INDEX] [--json]
  cpoutil show els fwversion [ELS_INDEX] [--json]
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil show els fwversion 0
  ELS0:
    Image A Version: 1.2.0
    Image B Version: 1.1.0
    Factory Image Version: 1.0.0
    Running Image: A
    Committed Image: A
    Active Firmware: 1.2.0 (Image A)
    Inactive Firmware: 1.1.0 (Image B)

  admin@sonic:~$ sudo cpoutil show oe fwversion
  OE0:
    Active Firmware: 2.1
    Inactive Firmware: 2.0
  OE1:
    Active Firmware: 2.1
    Inactive Firmware: 2.1

  admin@sonic:~$ sudo cpoutil show oe fwversion 0 --json
  {
      "oe0": {
          "Active Firmware": "2.1",
          "Active Image": "N/A",
          "Inactive Firmware": "2.0",
          "Inactive Image": "N/A"
      }
  }
  ```

## CPO Utilities config commands

**cpoutil config interface tx-disable**

This command enables or disables Tx-disable on every lane of the mapped OE bank through the platform CPO object's `tx_disable()` method. The value `true` disables TX, and `false` enables TX. Unsupported platform controls report that they are not implemented.

The required `-p, --port` option selects one interface or a comma-separated list. All interfaces sharing the selected OE bank are affected, including breakout subports; the command lists the affected interfaces.

- Usage:
  ```
  cpoutil config interface tx-disable -p PORT {true|false}
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil config interface tx-disable -p Ethernet448 true
  Enabling Tx-disable for Ethernet448 (Ethernet448) ... OK
  ```

**cpoutil config oe|els lpmode|reset**

These commands control an Optical Engine or External Laser Source through the selected endpoint's `OeBase`/`ElsfpBase` hooks. Support depends on the platform; unsupported operations report that they are not implemented. After an OE reset, the OE's ports may need application and datapath re-provisioning.

- Usage:
  ```
  cpoutil config oe lpmode OE_INDEX {full|low}
  cpoutil config oe reset OE_INDEX
  cpoutil config els lpmode ELS_INDEX {full|low}
  cpoutil config els reset ELS_INDEX
  ```

- Example (unsupported endpoint):
  ```
  admin@sonic:~$ sudo cpoutil config oe lpmode 7 low
  Enabling low-power mode for OE7 (Ethernet448, Ethernet456, Ethernet464, Ethernet472, Ethernet480, Ethernet488, Ethernet496, Ethernet504) ... Failed
  Error: OE set_lpmode is not implemented for this platform
  ```

## CPO Utilities EEPROM commands

**cpoutil read-eeprom|write-eeprom**

These commands read or write raw EEPROM data of an OE, an ELS, or the OE/ELS mapped to an interface. Without page, offset and size, `read-eeprom` dumps the standard pages; `cpoutil read-eeprom` with no target dumps every OE and ELS.

The `-i, --index` option requires an integer OE or ELS index, for example `-i 0`. Device names such as `oe0` and `els0` are not accepted.

Offsets 0-127 address lower memory and are valid only with page 0. Nonzero pages accept offsets 0x80-0xFF. Each operation must stay within one memory half of a CMIS page.

OE and ELS raw EEPROM access is limited to the pages and memory ranges declared in their respective memory maps. Where both endpoints address the same hardware page, any range allowed by these checks can be accessed through either endpoint, including fields used by the other endpoint.

`write-eeprom` prints `OK` when the platform's EEPROM write method returns a successful result. The command does not read the data back, so `OK` does not confirm that the device stored the new value. A write to a read-only address can report `OK` if the platform reports success even though the device ignores the write.

- Usage:
  ```
  cpoutil read-eeprom oe [-i OE_INDEX] [-b BANK] [-n PAGE -o OFFSET -s SIZE]
  cpoutil read-eeprom els [-i ELS_INDEX] [-n PAGE -o OFFSET -s SIZE]
  cpoutil read-eeprom interface -p PORT {--oe|--els} [-n PAGE -o OFFSET -s SIZE]
  cpoutil write-eeprom oe -i OE_INDEX [-b BANK] -n PAGE -o OFFSET -d DATA
  cpoutil write-eeprom els -i ELS_INDEX -n PAGE -o OFFSET -d DATA
  cpoutil write-eeprom interface -p PORT {--oe|--els} -n PAGE -o OFFSET -d DATA
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil read-eeprom oe -i 0 -b 0 -n 0x11 -o 0x80 -s 16
  EEPROM hexdump for OE0 bank 0h page 11h offset 80h size 16
          00000080 44 44 44 44 ff 00 00 00  00 00 00 00 00 00 00 00 |DDDD............|

  admin@sonic:~$ sudo cpoutil read-eeprom oe -i 0 -b 0 -n 0x11 -o 2 -s 1
  Error: Invalid offset 0x02 for page 11h; valid range: 80h-FFh
  ```

## CPO Utilities firmware commands

**cpoutil firmware upgrade|download|run|commit**

These commands manage OE and ELS firmware from a raw firmware binary through the platform's OE and ELS endpoints. An OE or ELS is selected by its index; `all` selects every OE or every ELS in the system. `upgrade` downloads the image to the inactive firmware image, runs it and commits it: its progress bar covers the download, and a line follows while it runs and commits the image; `download`, `run` and `commit` perform one step each. Targets are processed in turn; a failure on one, including an OE or ELS that is unavailable, does not stop the others, and the command exits non-zero naming the failed and completed targets. Running new firmware may disrupt traffic on the ports the OE or ELS serves. A platform that does not implement a firmware operation reports it as not implemented. Each operation is logged to syslog with the target and, for `upgrade` and `download`, the image file name and size; an operation interrupted by Ctrl-C, SIGTERM or SIGHUP (for example a lost SSH session) is aborted and logged as aborted (a session started with `nohup` keeps running), with the targets that completed. `cpoutil` does not inspect the image; validating it is left to the OE or ELS during the download. Each step can be verified with `cpoutil show {oe|els} fwversion`.

- Usage:
  ```
  cpoutil firmware upgrade  {oe|els} <index>|all --raw <fw.bin>
  cpoutil firmware download {oe|els} <index>|all --raw <fw.bin>
  cpoutil firmware run      {oe|els} <index>|all
  cpoutil firmware commit   {oe|els} <index>|all
  ```

- Example:
  ```
  admin@sonic:~$ sudo cpoutil firmware upgrade els 0 --raw els_fw.bin
  Upgrading ELS0 firmware  [####################################]  100%
  Upgrading ELS0 firmware: running and committing the new image ...
  Upgrading ELS0 firmware ... OK (262144 bytes)

  admin@sonic:~$ sudo cpoutil firmware upgrade oe all --raw oe_fw.bin
  Upgrading OE0 firmware  [####################################]  100%
  Upgrading OE0 firmware: running and committing the new image ...
  Upgrading OE0 firmware ... OK (524288 bytes)
  Upgrading OE1 firmware  [####################################]  100%
  Upgrading OE1 firmware: running and committing the new image ...
  Upgrading OE1 firmware ... OK (524288 bytes)

  admin@sonic:~$ sudo cpoutil firmware download els all --raw els_fw.bin
  Downloading ELS0 firmware  [####################################]  100%
  Downloading ELS0 firmware ... OK (262144 bytes)
  Downloading ELS1 firmware  [####################################]  100%
  Downloading ELS1 firmware ... OK (262144 bytes)

  admin@sonic:~$ sudo cpoutil firmware run els all
  Running ELS0 firmware ... OK
  Running ELS1 firmware ... OK

  admin@sonic:~$ sudo cpoutil firmware commit els all
  Committing ELS0 firmware ... OK
  Committing ELS1 firmware ... OK

  admin@sonic:~$ sudo cpoutil firmware run els 0
  Running ELS0 firmware ... Failed
  Error: Running ELS0 firmware failed: CDB status 0x45
  Error: ELS firmware run failed for ELS0
  ```

Go Back To [Beginning of the document](#) or [Beginning of this section](#cpo-utilities-commands)

# Static DNS Commands

This sub-section explains the list of the configuration options available for static DNS feature.

## Static DNS config command

- Add static DNS nameserver entry

```
admin@sonic:~$ config dns nameserver add -h
Usage: config dns nameserver add [OPTIONS] <ip_address>

  Add static DNS nameserver entry

Options:
  -?, -h, --help  Show this message and exit.
```

- Delete static DNS nameserver entry

```
admin@sonic:~$ config dns nameserver del -h
Usage: config dns nameserver del [OPTIONS] <ip_address>

  Delete static DNS nameserver entry

Options:
  -h, -?, --help  Show this message and exit.
```

## Static DNS  show command

- Show static DNS configuration

```
admin@sonic:~$ show dns nameserver -h
Usage: show dns nameserver [OPTIONS]

  Show static DNS configuration

Options:
  -h, -?, --help  Show this message and exit.
```
```
admin@sonic:~$ show dns nameserver
  Nameserver
------------
     1.1.1.1
     8.8.8.8

```

# Wake-on-LAN Commands

## Send Wake-on-LAN Magic Packet command

The `wol` command is used to send magic packet to target device.

### Usage

```
wol <interface> <target_mac> [-b] [-p password] [-c count] [-i interval] [-v]
```

- `interface`: SONiC interface name.
- `target_mac`: a list of target devices' MAC address, separated by comma.
- `-b`: Use broadcast MAC address instead of target device's MAC address as **Destination MAC Address in Ethernet Frame Header**.
- `-p password`: An optional 4 or 6 byte password, in ethernet hex format or quad-dotted decimal[^3].
- `-c count`: For each target MAC address, the `count` of magic packets to send. `count` must between 1 and 5. Default value is 1. This param must use with `-i`.
- `-i interval`: Wait `interval` milliseconds between sending each magic packet. `interval` must between 0 and 2000. Default value is 0. This param must use with `-c`.
- `-v`: Verbose output.

### Example

```
admin@sonic:~$ wol Ethernet10 00:11:22:33:44:55
admin@sonic:~$ wol Ethernet10 00:11:22:33:44:55 -b
admin@sonic:~$ wol Vlan1000 00:11:22:33:44:55,11:33:55:77:99:bb -p 00:22:44:66:88:aa
admin@sonic:~$ wol Vlan1000 00:11:22:33:44:55,11:33:55:77:99:bb -p 192.168.1.1 -c 3 -i 2000 -v
Sending 3 magic packet to 00:11:22:33:44:55 via interface Vlan1000
1st magic packet sent to 00:11:22:33:44:55
2nd magic packet sent to 00:11:22:33:44:55
3rd magic packet sent to 00:11:22:33:44:55
Sending 3 magic packet to 11:33:55:77:99:bb via interface Vlan1000
1st magic packet sent to 11:33:55:77:99:bb
2nd magic packet sent to 11:33:55:77:99:bb
3rd magic packet sent to 11:33:55:77:99:bb
```

For the 4th example, it specifise 2 target MAC addresses and `count` is 3. So it'll send 6 magic packets in total.

# Banner Commands

This sub-section explains the list of the configuration options available for Banner feature.

## Banner config commands

- Set banner feature state

```
admin@sonic:~$ config banner state <enabled|disabled>
Usage: config config banner state <enabled|disabled>

  Set banner feature state

Options:
  -?, -h, --help  Show this message and exit.
```

- Set login message

```
admin@sonic:~$ config banner login <message>
Usage: config banner login <message>

  Set login message

Options:
  -?, -h, --help  Show this message and exit.
```

- Set logout message

```
admin@sonic:~$ config banner logout <message>
Usage: config banner logout <message>

  Set logout message

Options:
  -?, -h, --help  Show this message and exit.
```

- Set message of the day

```
admin@sonic:~$ config banner motd <message>
Usage: config banner motd <message>

  Set message of the day

Options:
  -?, -h, --help  Show this message and exit.
```

## Banner show command

- how banner messages

```
admin@sonic:~$ show banner
Usage: show banner

  Show banner messages

Options:
  -h, -?, --help  Show this message and exit.
```
```
admin@sonic:~$ show banner
state    login    motd                                              logout
-------  -------  ------------------------------------------------  --------
enabled  Login    You are on
         Message    ____   ___  _   _ _  ____
                   / ___| / _ \| \ | (_)/ ___|
                   \___ \| | | |  \| | | |
                    ___) | |_| | |\  | | |___
                   |____/ \___/|_| \_|_|\____|

                  -- Software for Open Networking in the Cloud --

                  Unauthorized access and/or use are prohibited.
                  All access and/or use are subject to monitoring.

                  Help:    https://sonic-net.github.io/SONiC/
 ```                             
---

# Memory Statistics Commands

## Overview
These commands allow users to enable/disable memory statistics monitoring, configure data collection intervals, adjust data retention periods, view memory statistics, and check the current configuration. Memory statistics can help administrators monitor and analyze system memory usage over time.

**Common Use Cases** 
 - Monitor system memory trends over time. 
 - Track memory usage patterns during peak time.  
 - Plan system capacity based on historical memory data.

---

## Memory Statistics Config Commands

### Enable/Disable Memory Statistics Monitoring

To enable or disable the memory statistics monitoring feature:

```bash
admin@sonic:~$ config memory-stats enable/disable
```

This will **enable/disable** memory statistics monitoring.

By default, this feature is **disabled**.

**Examples**:

- To enable memory statistics monitoring:

  ```bash
  admin@sonic:~$ config memory-stats enable
  Memory statistics monitoring enabled.
  ```

- To disable memory statistics monitoring:

  ```bash
  admin@sonic:~$ config memory-stats disable
  Memory statistics monitoring disabled.
  ```

---

### Set the Frequency of Memory Data Collection

To configure the interval for memory data collection (specified in minutes):

```bash
admin@sonic:~$ config memory-stats sampling-interval <interval>
```

- `<interval>` is the sampling interval in minutes.
- The default sampling interval is **5 minutes**.

**Example**:

- To set the sampling interval to 10 minutes:

  ```bash
  admin@sonic:~$ config memory-stats sampling-interval 10
  Sampling interval set to 10 minutes.
  ```

---

### Adjust the Data Retention Period

To set how long the memory data should be retained (specified in days):

```bash
admin@sonic:~$ config memory-stats retention-period <period>
```

- `<period>` is the retention period in days.
- The default retention period is **15 days**.

**Example**:

- To set the retention period to 30 days:

  ```bash
  admin@sonic:~$ config memory-stats retention-period 30
  Retention period set to 30 days.
  ```

---

## Memory Statistics Show Commands

### View Memory Usage Statistics
To display memory usage statistics, use the following command with optional parameters for time range and specific metrics:

```bash
admin@sonic:~$ show memory-stats [--from <date-time>] [--to <date-time>] [--select <metric>]
```

**Command Options:**
- `show memory-stats`: Display basic memory usage statistics.
- `--from <date-time>`: Display memory statistics from the specified start date-time.
- `--to <date-time>`: Display memory statistics up to the specified end date-time.
- `--select <metric>`: Display specific memory statistics, such as total memory.

**Time Format for Statistics Retrieval:**
The time format for `--from` and `--to` options includes:
- **Relative time formats:**
  - 'X days ago', 'X hours ago', 'X minutes ago'
  - 'yesterday', 'today'
- **Specific times and dates:**
  - 'now'
  - 'July 23', 'July 23, 2024', '2 November 2024'
  - '7/24', '1/2'
- **Time expressions:**
  - '2 am', '3:15 pm'
  - 'Aug 01 06:43:40', 'July 1 3:00:00'
- **Named months:**
  - 'jan', 'feb', 'march', 'september', etc.
  - Full month names: 'January', 'February', 'March', etc.
- **ISO 8601 format:**
  - '2024-07-01T15:00:00'

---

### Default Historical Memory Statistics

To view the historical memory statistics:

```bash
admin@sonic:~$ show memory-stats
```

**Sample Output**:

```bash
Memory Statistics:
Codes: M - minutes, H - hours, D - days
--------------------------------------------------------------------------------
Report Generated:    2024-12-04 15:49:52
Analysis Period:     From 2024-11-19 15:49:52 to 2024-12-04 15:49:52
Interval:            2 Days
--------------------------------------------------------------------------------------------------------------------------------------------------
Metric             Current    High       Low        D19-D21     D21-D23     D23-D25     D25-D27     D27-D29     D29-D01     D01-D03     D03-D05    
                   Value      Value      Value      19Nov24     21Nov24     23Nov24     25Nov24     27Nov24     29Nov24     01Dec24     03Dec24    
--------------------------------------------------------------------------------------------------------------------------------------------------
total_memory       15.29GB    15.29GB    15.29GB    15.29GB     15.29GB     15.29GB     15.29GB     15.29GB    15.29GB      15.29GB     15.29GB    
used_memory        8.87GB     9.35GB     8.15GB     8.15GB      9.10GB      8.15GB      8.20GB      9.05GB     8.30GB       9.35GB      9.12GB     
free_memory        943.92MB   906.28MB   500.00MB   800.00MB    750.00MB    906.2MB     650.00MB    600.00MB   550.00MB     500.00MB    725.92MB   
available_memory   4.78GB     4.74GB     4.35GB     4.65GB      4.60GB      4.55GB      4.74GB      4.45GB     4.40GB       4.35GB      4.57GB     
cached_memory      5.17GB     5.08GB     4.96GB     5.08GB      5.06GB      5.04GB      5.02GB     5.00GB      4.98GB       4.96GB      5.05GB     
buffers_memory     337.83MB   333.59MB   295.00MB   325.00MB    320.00MB    315.00MB    333.59MB   305.00MB    300.00MB     295.00MB    317.84MB   
shared_memory      1.31GB     1.22GB     1.08GB     1.22GB      1.20GB      1.18GB      1.15GB     1.12GB      1.10GB       1.08GB      1.19GB
```

---

### Historical Memory Statistics for Last 10 Days

To view memory statistics for the last 10 days:

```bash
admin@sonic:~$ show memory-stats --from '10 days ago' --to 'now'
```

**Sample Output**:

```
Memory Statistics:
Codes: M - minutes, H - hours, D - days
--------------------------------------------------------------------------------
Report Generated:    2024-12-24 17:29:19
Analysis Period:     From 2024-12-14 17:29:19 to 2024-12-24 17:29:19
Interval:            1 Days
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Metric             Current    High       Low        D14-D15     D15-D16     D16-D17     D17-D18     D18-D19     D19-D20     D20-D21     D21-D22     D22-D23     D23-D24     D24-D25    
                   Value      Value      Value      14Dec24     15Dec24     16Dec24     17Dec24     18Dec24     19Dec24     20Dec24     21Dec24     22Dec24     23Dec24     24Dec24    
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
total_memory       15.29GB    15.29GB    15.29GB    -           -           -           -           -           -           -           -           -           -           15.29GB    
used_memory        11.74GB    9.14GB     9.14GB     -           -           -           -           -           -           -           -           -           -           9.14GB     
free_memory        704.33MB   2.61GB     2.61GB     -           -           -           -           -           -           -           -           -           -           2.61GB     
available_memory   2.21GB     4.73GB     4.73GB     -           -           -           -           -           -           -           -           -           -           4.73GB     
cached_memory      2.76GB     3.40GB     3.40GB     -           -           -           -           -           -           -           -           -           -           3.40GB     
buffers_memory     105.39MB   144.28MB   144.28MB   -           -           -           -           -           -           -           -           -           -           144.28MB   
shared_memory      1.00GB     1.08GB     1.08GB     -           -           -           -           -           -           -           -           -           -           1.08GB
```

---

### Historical Memory Statistics for Last 100 Minutes

```bash
admin@sonic:~$ show memory-stats --from '100 minutes ago' --to 'now'
```

**Sample Output**:

```
Memory Statistics:
Codes: M - minutes, H - hours, D - days
--------------------------------------------------------------------------------
Report Generated:    2024-12-24 17:24:08
Analysis Period:     From 2024-12-24 15:44:08 to 2024-12-24 17:24:08
Interval:            10 Minutes
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Metric             Current    High       Low        M44-M54     M54-M04     M04-M14     M14-M24     M24-M34     M34-M44     M44-M54     M54-M04     M04-M14     M14-M24     M24-M34    
                   Value      Value      Value      15:44       15:54       16:04       16:14       16:24       16:34       16:44       16:54       17:04       17:14       17:24      
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
total_memory       15.29GB    15.29GB    15.29GB    15.29GB     15.29GB     15.29GB     15.29GB     15.29GB     15.29GB     15.29GB     15.29GB     15.29GB     15.29GB     -          
used_memory        11.62GB    11.81GB    10.69GB    11.81GB     11.74GB     10.69GB     10.93GB     11.31GB     11.31GB     11.38GB     11.40GB     11.44GB     11.50GB     -          
free_memory        888.46MB   1.65GB     514.18MB   514.18MB    525.77MB    1.65GB      1.15GB      802.98MB    818.78MB    680.81MB    716.42MB    533.82MB    1.07GB      -          
available_memory   2.35GB     3.37GB     2.25GB     2.25GB      2.25GB      3.37GB      2.96GB      2.62GB      2.64GB      2.52GB      2.57GB      2.49GB      2.52GB      -          
cached_memory      2.70GB     3.15GB     2.63GB     2.85GB      2.91GB      2.82GB      3.07GB      3.05GB      3.03GB      3.09GB      3.03GB      3.15GB      2.63GB      -          
buffers_memory     101.39MB   186.47MB   99.00MB    134.77MB    136.97MB    140.94MB    148.42MB    153.82MB    157.19MB    160.90MB    165.18MB    186.47MB    99.00MB     -          
shared_memory      1005.79MB  1.07GB     917.46MB   926.08MB    993.94MB    917.46MB    1.07GB      1.01GB      1020.12MB   1.04GB      1001.18MB   1.01GB      961.13MB    -
```

---

### Historical Memory Statistics for Last 3 Hours

```bash
admin@sonic:~$ show memory-stats --from '3 hours ago' --to 'now'
```

**Sample Output**:

```
Memory Statistics:
Codes: M - minutes, H - hours, D - days
--------------------------------------------------------------------------------
Report Generated:    2024-12-24 17:24:51
Analysis Period:     From 2024-12-24 14:24:51 to 2024-12-24 17:24:51
Interval:            1 Hours
--------------------------------------------------------------------------------------------------
Metric             Current    High       Low        H14-H15     H15-H16     H16-H17     H17-H18    
                   Value      Value      Value      14:24       15:24       16:24       17:24      
--------------------------------------------------------------------------------------------------
total_memory       15.29GB    15.29GB    15.29GB    15.29GB     15.29GB     15.29GB     -          
used_memory        11.59GB    11.52GB    11.39GB    11.42GB     11.52GB     11.39GB     -          
free_memory        928.18MB   826.58MB   774.48MB   780.43MB    826.58MB    774.48MB    -          
available_memory   2.39GB     2.56GB     2.50GB     2.53GB      2.50GB      2.56GB      -          
cached_memory      2.70GB     3.00GB     2.83GB     2.89GB      2.83GB      3.00GB      -          
buffers_memory     101.62MB   153.76MB   132.42MB   149.62MB    132.42MB    153.76MB    -          
shared_memory      997.97MB   1020.80MB  961.19MB   971.47MB    961.19MB    1020.80MB   -
```

---

### Historical Memory Statistics for Specific Metric (Used Memory)

```bash
admin@sonic:~$ show memory-stats --from '100 minutes ago' --to 'now' --select 'used_memory'
```

**Sample Output**:

```
Memory Statistics:
Codes: M - minutes, H - hours, D - days
--------------------------------------------------------------------------------
Report Generated:    2024-12-24 17:27:58
Analysis Period:     From 2024-12-24 15:47:58 to 2024-12-24 17:27:58
Interval:            10 Minutes
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Metric             Current    High       Low        M47-M57     M57-M07     M07-M17     M17-M27     M27-M37     M37-M47     M47-M57     M57-M07     M07-M17     M17-M27     M27-M37    
                   Value      Value      Value      15:47       15:57       16:07       16:17       16:27       16:37       16:47       16:57       17:07       17:17       17:27      
--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
used_memory        11.69GB    11.79GB    10.55GB    11.79GB     11.35GB     10.55GB     11.24GB     11.30GB     11.33GB     11.40GB     11.39GB     11.46GB     11.62GB     -
     

```

---

### View Memory Statistics Configuration
To display the current configuration parameters such as data collection frequency, retention period, and enable/disable status, use the following command:

```bash
admin@sonic:~$ show memory-stats-config
```
**Example:**
```bash
admin@sonic:~$ show memory-stats-config
Memory Statistics Configuration:
--------------------------------
Enabled:            false
Sampling Interval:  5
Retention Period:   15
```
---
# CoPP Commands

## Overview
This sub-section explains the list of commands available for CoPP (Control Plane Policing) feature.

---

## CoPP Show Commands

These commands are used to display the current CoPP configuration and their status.

### Usage
```bash
show copp configuration <detailed> [--trapid <trap_id>] [--group <trap_group>]
```

**Example**:

```bash
show copp configuration
show copp configuration detailed --group queue1_group3
show copp configuration detailed --trapid neighbor_miss
```

### Show CoPP Configuration

Command to display the current CoPP configurations and hardware status of the traps.

```bash
admin@sonic:~$ show copp configuration
```

**Sample Output**:

```bash
admin@sonic:~$ show copp configuration
TrapId           Trap Group     Action      CBS    CIR  Meter Type    Mode    HW Status
---------------  -------------  --------  -----  -----  ------------  ------  -------------
arp_req          queue4_group2  copy        600    600  packets       sr_tcm  installed
arp_resp         queue4_group2  copy        600    600  packets       sr_tcm  installed
bgp              queue4_group1  trap       6000   6000  packets       sr_tcm  not-installed
bgpv6            queue4_group1  trap       6000   6000  packets       sr_tcm  not-installed
dest_nat_miss    queue1_group2  trap        600    600  packets       sr_tcm  installed
dhcp             queue4_group3  trap        100    100  packets       sr_tcm  installed
dhcpv6           queue4_group3  trap        100    100  packets       sr_tcm  installed
eapol            queue4_group1  trap       6000   6000  packets       sr_tcm  installed
ip2me            queue1_group1  trap       6000   6000  packets       sr_tcm  installed
lacp             queue4_group1  trap       6000   6000  packets       sr_tcm  installed
lldp             queue4_group3  trap        100    100  packets       sr_tcm  installed
neigh_discovery  queue4_group2  copy        600    600  packets       sr_tcm  installed
neighbor_miss    queue1_group3  trap        200    200  packets       sr_tcm  installed
sample_packet    queue2_group1  trap       1000   1000  packets       sr_tcm  not-installed
src_nat_miss     queue1_group2  trap        600    600  packets       sr_tcm  installed
udld             queue4_group3  trap        100    100  packets       sr_tcm  installed
```

### Show CoPP Configuration Detailed

Command to display the detailed CoPP configuration of a specific trap ID.

```bash
admin@sonic:~$ show copp configuration detailed --trapid neighbor_miss
```

**Sample Output**:

```bash
Trap Group.................. queue1_group3
queue....................... 1
Trap Priority............... 1
Trap Action................. trap
Meter Type.................. packets
Mode........................ sr_tcm
CBS......................... 200
CIR......................... 200
Green Action................ forward
Yellow Action............... forward
Red Action.................. drop
HW Status................... installed
```

Command to display the detailed CoPP configuration of a specific CoPP group.

```bash
admin@sonic:~$ show copp configuration detailed --group queue1_group3
```

**Sample Output**:

```bash
Trap Id(s).................. neighbor_miss
Queue....................... 1
Trap Priority............... 1
Trap Action................. trap
Meter Type.................. packets
Mode........................ sr_tcm
CBS......................... 200
CIR......................... 200
Yellow Action............... forward
Green Action................ forward
Red Action.................. drop
```
