# Kernel and boot report

2027-01-01. The existing Linux desktop uses packaged Linux LTS, GRUB and live
initramfs/archiso contracts. The independent research kernel was preserved; no
kernel rewrite or claimed new architecture support was performed.

The historical BIOS ISO actually reached its prior graphical environment in
QEMU/KVM. Its serial banner identifies Linux 6.18.71-2-lts. Current staging boot
payload sizes total 58,230,422 bytes. The current two-edition GRUB/build source
has regression coverage, but fixture tool execution is not a real image build.

No new UEFI, Secure Boot, fallback-kernel, recovery restore or installed-disk boot
was validated. See `VOID_OS_VM_TEST_REPORT.md` for exact historical ISO checksum
and QEMU configuration, and `VOID_OS_ISO_BUILD_REPORT.md` for the current build
guard. No host boot partition or firmware setting was modified.
