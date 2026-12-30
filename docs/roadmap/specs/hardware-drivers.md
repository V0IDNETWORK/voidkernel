# Driver, bus and DMA framework

Status: designed / research; implementation is limited to the current state below.

## Current state
PC serial/timer/keyboard are tested only in QEMU. No PCI, USB, DMA, storage/NIC, GPU or mobile driver framework exists.

## Required research
PCI/PCIe and VirtIO specifications; ACPI/FDT device discovery; IOMMU mappings; MMIO barriers; USB xHCI/HID and USB-C role/PD. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Bus/resource ownership is separate from drivers. Bind/start/quiesce/reset/suspend/unbind have finite states and explicit timeouts.

## Exact files and components affected
new include/hal/device.h; new drivers/core/; new drivers/pci/; new drivers/virtio/; new drivers/dma/; drivers/serial/; drivers/keyboard/; docs/drivers/hardware-compatibility.json. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Device graph/resource claims; IRQ/MSI registration; bounded DMA buffer API; VirtIO queue validation; driver reset/unplug; add actual devices one at a time.

## Dependencies
memory-protection, interrupts-smp, boot discovery and object rights.

## Security implications
No bus mastering before buffers are pinned and mapped; revoke MMIO/DMA before teardown; parsers cannot claim another device resource.

## Testing requirements
Fake descriptor unit inputs as logic tests only; real QEMU VirtIO queues; feature mismatch, malicious lengths, timeout/reset and hot-unplug.

## Acceptance criteria
One virtual block or network function performs actual I/O with reset and no leaked DMA/resources; hardware claims remain model-specific.

## Potential failure scenarios
Device keeps DMA after free, queue wrap, stale interrupt after unbind, power dependency cycle.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
