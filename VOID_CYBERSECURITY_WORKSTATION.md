# VOID cybersecurity workstation

The current implementation is a Linux workstation foundation, not the complete
requested security distribution. Tool installation and security testing must occur
inside the VOID root/guest or its explicit isolated compatibility environment.
WSL host availability does not satisfy this requirement.

## Actual foundation and limits

The target networking profile installs Nmap, Wireshark, tcpdump, OpenSSH, curl,
DNS/iproute diagnostics and related utilities. The developer profile provides
compilers, debuggers and Git. Package receipts exist under build/linux/evidence;
per-tool guest smoke tests and permissions remain acceptance gates.

The current guest QA script uses a controlled local target:

    nmap -sT -Pn -p 1 127.0.0.1
    tshark --version

This checks local execution/version availability. It is not proof of packet capture,
raw-socket permissions, wireless support, detection quality or a complete assessment.
External scans, exploitation and captures require a clearly authorized target and
scope. Do not infer authorization from merely having a tool installed.

## Requested extensions: planned, not installed

Optional catalogs include traffic analysis, network assessment, web testing,
forensics, dependency/configuration assessment and isolated labs. Metasploit with
PostgreSQL/workspaces, ZAP, Burp integration, Nuclei, ffuf, Gobuster, Nikto,
mitmproxy, Ghidra and other requested suites are not part of the selected installed
profiles and are not declared operational. Each needs an official compatible
source, license review, dependency installation and a safe local smoke test.

VOID SecLab, PacketLab, Metasploit Center, RouteMap, lab orchestration, structured
findings/evidence and security report workflows remain planned. The existing
NetScope is real Linux inspection, not those separate applications. A future
scope/authorization UI must actually constrain and record operations; the current
CLI does not implement a global scope enforcement service.

Kali tools belong in a separate rootless Kali environment managed by its APT
backend, not in the native Arch package database. Rootless containers still share
the Linux kernel and are not a replacement for disposable VMs when stronger lab
isolation is required. Do not automatically grant broad device, network or home
access to compatibility environments.

## Acceptance

Record source/version/architecture, signature policy, real help/version and a
controlled smoke test for each added tool. Test privilege failures and retain
reports locally without credentials/private packet contents. Wireless/GPU/external
hardware features need actual device evidence. Do not enable unattended external
scans or services simply to populate a tool catalog.

See [networking](VOID_NETWORKING.md), [repositories](VOID_REPOSITORIES.md),
[compatibility](VOID_COMPATIBILITY.md), [desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md)
and [QA report](VOID_QA_REPORT.md).
