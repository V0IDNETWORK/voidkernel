# Install the VOID Linux development image

The installer targets the Arch-derived Linux desktop track. Independent VOIDKERNEL
builds have separate capabilities and no Linux application/installer parity.
[Testing](TESTING.md) defines the gates before calling an image accepted.

Use a disposable virtual disk of at least 16 GiB (20 GiB in tests), 2 CPUs and
at least 2 GiB RAM. Physical hardware and Secure Boot remain unverified.
Whole-disk installation replaces every partition on the selected disk. Dual boot,
partition resizing, encrypted installation and a graphical installer are Planned.

1. Boot the Linux live ISO through BIOS or UEFI.
2. The development live account is `void` with password `void-live`.
3. Open **Install VOID OS (CLI)** in the launcher, or open Konsole and run
   `sudo void-install wizard`. Follow the prompts and inspect the plan.
   To preview from the command line instead, run `sudo void-install disks` to display disks and mountpoints.
4. Review the destination, capacity, model, serial and existing partitions.
   These are the equivalent manual commands. Do not install twice:

~~~sh
sudo void-install plan --disk /dev/vda --username alice --hostname void-workstation --timezone UTC
sudo void-install install --disk /dev/vda --username alice --hostname void-workstation --timezone UTC
~~~

`/dev/vda` is a QEMU example. Review the actual identity before selecting a device.
Mounted targets/descendants, active swap, read-only/optical devices and disks
smaller than 16 GiB are rejected. The installer displays a complete plan and asks
for its exact `ERASE ...` phrase. That phrase binds the device and configuration;
a changed disk or incorrect phrase is rejected. Then enter a new account password
of at least twelve characters twice. Passwords are accepted on the terminal or
stdin, never argv, and are omitted from output and the installation receipt.

The installer copies the read-only live payload, creates a new account, removes
the live account/autologin, locks root, rebuilds the installed initramfs, installs
BIOS GRUB and the UEFI fallback loader, and creates an initial snapshot. Successful
exit still requires a separate boot-from-disk test.

5. Reboot, disconnect the live ISO and select the virtual disk.
6. Sign in at the graphical login screen with the new account.
7. Check networking, applications and `vpk doctor`. Save acceptance evidence.

The receipt is `/etc/void-install.json`. Failure after partitioning may leave a
partial installation, which must not be reported as accepted.

## Snapshots and recovery

Btrfs uses `@`, `@home`, `@snapshots`, `@log` and `@cache`. Root snapshots include
the system, package database, kernel and initramfs. Home, logs, cache and the EFI
partition are excluded and require separate backups.

~~~sh
sudo void-recovery list
sudo void-recovery create before-update
~~~

Boot live media and leave the installed disk unmounted before an offline restore:

~~~sh
sudo void-recovery restore before-update --disk /dev/vda
~~~

This produces a preview. Repeat with `--confirm` and the exact quoted phrase to
apply it. Restore validates filesystem identity, stages a writable root from the
snapshot, atomically exchanges root names and retains the previous root. Reboot
from disk afterward. EFI is not restored. Retention/cleanup, automatic update
rollback and graphical recovery remain Planned.
