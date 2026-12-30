# VOID driver and hardware support

Hardware claims are per product, architecture, device and test. Enumeration,
a loaded module, an installed firmware package and a working device are different
states. No physical laptop, desktop or phone is certified by QEMU results.

## Research-kernel evidence

| Target | Actual implemented/tested foundation | Limits |
|---|---|---|
| x86_64 QEMU PC | serial, PIT/PIC, PS/2 keyboard/mouse, bounded framebuffer and PCI enumeration | no native storage/network/USB/audio stack or physical GPU certification |
| ARM64 QEMU virt | PL011, FDT memory, GICv2 timer and exception handling | no phone HAL, camera/modem or graphical parity |
| RISC-V QEMU virt | UART, FDT, OpenSBI timer/traps | no complete graphical/device stack |

The native Driver Manager shows actual registry state and PCI discovery; its
implemented lifecycle controls are deliberately limited. A discovered PCI ID does
not mean the matching device driver exists in this kernel.

## Linux Desktop source and target root

The target has Linux LTS, Mesa, PipeWire/WirePlumber and relevant userland libraries.
The image initramfs requests VirtIO PCI/network/block/SCSI/GPU and live-root modules.
The Linux QEMU launcher requests VirtIO GPU/network, an xHCI controller and USB
tablet. It currently does not configure a virtual audio device or USB passthrough.
These choices require actual guest binding/input/network tests before Working.

Driver Center currently inspects PCI vendor/device/class IDs, bound drivers, USB
inventory and available power-supply fields. It does not implement automatic driver
installation, firmware selection, DKMS repair, module rollback or vendor support
certification. Driver Loaded is an inventory observation; functional device
acceptance is separate.

The selected profile does not establish a complete linux-firmware/SOF collection,
BlueZ daemon/manager, NVIDIA driver, DKMS/fwupd, printer/scanner support or wireless
management suite. For example bluez-libs alone is not Bluetooth pairing support.
Kernel build warnings about absent device firmware must remain visible, not become
claims of supported hardware.

## Hardware and repository gates

| Area | Required independent evidence |
|---|---|
| GPU/display | actual driver, DRM/KMS/EDID, rendering backend, multi-monitor and suspend tests |
| Wi-Fi/Ethernet | exact chip/revision, module/firmware, link/data, reconnect and power behavior |
| Bluetooth/audio | actual adapter/firmware, pairing, playback/input and failure recovery |
| Storage/USB/peripherals | real I/O, hotplug, errors, device permissions and recovery |
| Secure Boot/modules | measured boot policy, signed artifacts/modules and trusted-key management |
| Firmware/proprietary drivers | legitimate source/license, compatibility, integrity and explicit update/recovery workflow |

NVIDIA/AMD/Intel, Realtek/Broadcom/Qualcomm/MediaTek and other vendor families need
exact device tests; a vendor name is not a support matrix. Do not copy proprietary
firmware/drivers into the public repository without redistribution permission.
VOID Hardware/Open/Vendor/Firmware catalogs and an advanced Driver Center remain
planned. Unknown third-party modules are not installed automatically.

Routers/switches need protocol/API integration such as SSH, SNMP or NETCONF, not a
generic desktop driver. No completed router-management integration is claimed.
Mobile devices retain their [independent future matrices](docs/mobile/DEVICE_COMPATIBILITY.md).

See [SUPPORTED_ARCHITECTURES.md](SUPPORTED_ARCHITECTURES.md),
[networking](VOID_NETWORKING.md), [repositories](VOID_REPOSITORIES.md),
[desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md) and
[QA report](VOID_QA_REPORT.md).
