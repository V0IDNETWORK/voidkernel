# Driver support

Preserve the [native matrix](VOID_DRIVER_SUPPORT.md),
[architecture](DRIVER_ARCHITECTURE.md) and [roadmap](VOIDKERNEL_HARDWARE_SUPPORT.md).

Independent kernels and the Linux desktop have different drivers and boundaries.
An upstream Linux driver or installed firmware does not establish independent
kernel support. QEMU verifies only the recorded emulated device and operation.

Installer acceptance targets q35, VirtIO storage/GPU/network, USB tablet, user NAT,
BIOS and OVMF UEFI. Check each candidate's actual report before claiming PASS.
No physical GPU, Wi-Fi, Bluetooth, audio, NVMe, laptop, phone or Secure Boot setup
is certified. ARM64/RISC-V serial boots do not imply x86 desktop/installer parity.
