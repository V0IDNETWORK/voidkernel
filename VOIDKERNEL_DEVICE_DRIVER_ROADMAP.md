# Device driver roadmap

Common driver contracts describe resources, discovery/probe, bind, start,
quiesce, suspend, resume, reset and unbind. Each operation reports errors,
ownership and timeouts. Bus discovery and resource allocation are separate
from the function driver. No unbind completes while DMA can still write.

| Stage | Scope | Acceptance |
|---|---|---|
| Foundation | QEMU COM1/PIT/PS2; ARM64 PL011 prototype | Automated serial, ticks and injected key; no real hardware claim |
| Common resources | IRQ/MMIO/clock/reset/DMA interfaces; PCI and FDT/ACPI adapters | Malformed descriptors rejected; resources cannot overlap illegally |
| Virtual devices | VirtIO block/net/input/GPU, RAM disk | Queue bounds, reset, timeout, feature negotiation and IOMMU-aware DMA tests |
| PC storage | AHCI then NVMe; GPT | Read-only first; read/write and power-loss tests before writable root |
| Board/mobile essentials | PMIC, eMMC, display, touch, clocks/regulators, thermal/battery | Exact board evidence, safe recovery and thermal cutoff |
| Expansion | USB xHCI/HID/storage, USB-C role/PD/OTG, audio, Wi-Fi/BT | Device unplug and suspend races, rate/permission policy |
| Complex media/radios | GPU, cameras/microphones/ISP, sensors, GNSS, cellular | Vendor documentation/firmware plus sandbox and DMA-boundary evidence |

GPU support separates display scanout from rendering and compute. A
framebuffer is not a GPU driver. USB-C electrical/PD policy and charging are
separate from USB data enumeration. Wi-Fi and Bluetooth may share firmware
and power resources but expose distinct permissions. Sensor subscriptions
must be bounded by sampling rate and energy policy.

Prioritize virtual hardware, then one x86 laptop and one accessible ARM64
board. Phone/tablet bring-up requires its own approved device record.
Specifications: [hardware drivers](docs/roadmap/specs/hardware-drivers.md),
[power/mobile](docs/roadmap/specs/power-mobile.md), [graphics/input](docs/roadmap/specs/graphics-input.md).
