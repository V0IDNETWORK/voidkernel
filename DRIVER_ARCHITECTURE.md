# VOID driver architecture

Two independent driver domains are maintained.

## Native VOIDKERNEL

The booted x86_64 image uses serial, VGA fallback, bounded RGB framebuffer,
8259 PIC, PIT timer, PS/2 keyboard and PS/2 mouse drivers. The device registry
reports initialization state, version and errors. Critical drivers refuse an
unsafe stop; mouse enable/disable controls its IRQ and is tested through the GUI.
PCI configuration-space discovery identifies devices; it does not implement
storage, USB, audio or network functionality for those devices.

The ARM64 virt port uses PL011, GICv2 and an architectural timer. The RISC-V virt
port uses NS16550, OpenSBI and an SBI timer. These are separate board bindings.
No physical laptop, desktop or phone is certified by these emulation results.

## VOID OS Linux desktop

Linux modules, udev, firmware packages, DRM/KMS, NetworkManager and system services
own hardware access. VOID Core consumes an explicit platform adapter; it does not
load Linux modules itself. Current Driver Center reads PCI binding and power
supply data from sysfs and USB enumeration from the running system. A bound driver
is displayed as Driver Loaded, never as proof that the device works.

Automatic proprietary-driver installation, DKMS transitions, firmware updates,
module signing and driver rollback are not implemented by that read-only view.
Vendor licensing, kernel ABI compatibility, recovery and real-device tests are
required before introducing those actions.

Future Android HAL/vendor components and Linux-mobile drivers stay outside the
desktop implementation. Redmi Note 9 and POCO M3 remain unverified future targets.
See [platform boundaries](docs/architecture/PLATFORM_ABSTRACTION.md).
