# Network stack and isolation

Status: designed / research; implementation is limited to the current state below.

## Current state
Packet structs/device list/checksum prototype exist; receive drops packets; no NIC, sockets or IP stack.

## Required research
Ethernet/VirtIO net; ARP/IPv4/IPv6/ICMP/UDP/TCP RFCs; DNS/DHCP/routing; firewall policy; TLS library prerequisites. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Bound packet queues and parsers; separate NIC framing, transport state and user socket/name/configuration services. Network namespaces are later explicit objects.

## Exact files and components affected
net/net.c; include/net/net.h; new drivers/virtio/net.c; new net/ethernet.c; new net/arp.c; new net/ip.c; new net/udp.c; new net/tcp.c; new services/network/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Correct byte-order/alignment API; NIC receive/transmit; ARP/ICMP and static IP; UDP; DHCP/DNS; TCP state/retransmit; IPv6; socket rights; filtering; TLS via established library.

## Dependencies
hardware-drivers, reclaiming memory, timers, ipc-services and security-capabilities.

## Security implications
Length checks before every read; bound fragments/connections/retransmits; privilege-separated configuration and raw capture; no default unrestricted network.

## Testing requirements
Packet corpus/fuzzing, QEMU isolated peer, ARP/ping/UDP/TCP loss/reorder/reset, IPv6, routing denial, TLS known-answer/interoperability.

## Acceptance criteria
Actual bidirectional traffic and resource reclamation survive malformed packets/loss; protocol conformance documented by implemented subset.

## Potential failure scenarios
Packet storm, checksum alignment fault, fragment exhaustion, sequence wrap, DNS timeout, route change during socket lifetime.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
