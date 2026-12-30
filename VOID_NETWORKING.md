# VOID networking

## Separate kernel tracks

The research kernel currently has PCI/device enumeration but no accepted native
NIC/network stack. Its ordinary QEMU tests use no network device. A PCI device
name is not evidence of an implemented Ethernet/TCP/IP driver.

The Linux desktop relies on the Linux networking stack and distribution drivers.
The target configuration enables NetworkManager, systemd-resolved and nftables;
selected networking packages are actually installed in its dedicated root.
Guest DHCP, DNS, TCP/UDP, IPv6, HTTPS, capture and reconnection acceptance remain
separate tests. A target configuration file is not proof a service has run.

## Implemented inspection and installed foundation

NetScope's Linux adapter reads sysfs interface state/counters, iproute2 addresses
and routes, and resolvectl DNS diagnostics. The asynchronous worker returns version
1 envelopes without blocking Qt on command timeouts. This is inspection, not a
finished topology editor, packet decoder or network configuration manager.

The networking profile includes curl, wget, iproute2, iputils, bind utilities,
traceroute, mtr, whois, ethtool, iperf3, Nmap, tcpdump, Wireshark, OpenSSH, socat,
netcat and nftables. See distro/profiles.json and the exact installation receipt
under build/linux/evidence. Installed package status does not mean each tool has
passed its own guest smoke test.

Read-only diagnostics inside the running VOID guest:

    ip -j address
    ip -j route
    resolvectl status
    getent ahostsv4 example.com
    curl --fail --show-error --max-time 45 https://example.com/
    vpm doctor

HTTPS checks must preserve certificate validation. The guest QA script also tests
the virtual gateway and localhost-only Nmap; it does not authorize external scans.

## Target firewall and device tests

The development nftables rules drop unsolicited input/forwarding, allow established
traffic and loopback, and permit ICMP and DHCP. Outbound traffic is allowed. Rules
are configuration, not a certified firewall policy; verify the loaded ruleset and
network/container behavior in the guest before changing them.
The Linux QEMU launcher requests VirtIO network with user-mode networking. Physical
Wi-Fi, roaming, monitor mode, Bluetooth, VPN, VLAN/bonding and router management
require their own implementations, authorization and device tests.

Advanced live traffic charts, connection history, topology, packet analysis and
configuration are planned. See [security workstation](VOID_CYBERSECURITY_WORKSTATION.md),
[driver support](VOID_DRIVER_SUPPORT.md), [Core API](docs/architecture/API_VERSIONING.md)
and [QA report](VOID_QA_REPORT.md).
