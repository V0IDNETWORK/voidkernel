# v0.4: virtual devices and shared platform services

## Current state
No block/NIC/GPU framework, persistent storage, power graph or physical board
support exists in the repaired foundation.

## Required research
VirtIO/PCI/FDT/ACPI/DMA specs, filesystems/network RFCs, display/input buffer
protocols, PSCI/power lifecycle and one exact board's vendor documentation.

## Architectural decisions
Virtual devices first. Read-only storage precedes writes; static IP/UDP
precedes complete transports; software display precedes GPU acceleration.
Compare one service placement across privilege boundaries using real workloads.

## Exact files and components affected
New `drivers/core/`, `drivers/virtio/`, `drivers/pci/`, `drivers/dma/`,
`fs/tmpfs/`, `fs/gpt.c`, `fs/fat32/`, `net/`, `services/storage/`,
`services/network/`, `services/display/`, `services/power/`,
`arch/aarch64/platform/`, and device/integration test suites.

## Implementation tasks
Resource/IRQ/DMA lifecycle; real VirtIO block/net/input/display; GPT and
read-only filesystem; bounded network stack/socket subsets; native display
and input clients; power graph and board selection; service recovery trials.

## Dependencies
v0.3 plus hardware-drivers, storage-filesystems, networking, graphics-input
and power-mobile feature subsets. Journaling/TLS/complex GPU have their own gates.

## Security implications
Hostile device queues, packets and filesystems are kernel attack surfaces.
Driver teardown revokes DMA/MMIO; network/capture and display/input access
require rights. Isolation is conditional on actual IOMMU support.

## Testing requirements
Real QEMU I/O; corrupt disk/packet descriptors; timeout/reset/unplug; app
and service crashes; resource pressure on 2 GiB; first board serial/memory
tests only after safe physical recovery is established.

## Acceptance criteria
Native apps use a real virtual disk/network/display/input path on both
ports without leaking memory; named board evidence is separate. IPC/driver
placement recommendation is backed by latency/memory/recovery measurements.

## Potential failure scenarios
DMA after free, virtual queue wrap, corrupt GPT, retry storm, display buffer
lifetime race, power dependency cycle, board recovery unavailable.

## Rollback strategy
Keep a serial-only recovery boot profile and previous guest disk snapshot;
disable/revert a failing optional driver without weakening capability checks.
