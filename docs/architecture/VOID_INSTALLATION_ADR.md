# ADR: preserve both tracks and add a verifiable Linux installation path

Recorded 2026-12-30. Status: implemented backend; acceptance depends on exact image evidence.

## Observations

Research kernels have independent x86_64, ARM64 and RISC-V build/boot paths. Their
storage/application model cannot run the requested Linux desktop ecosystem today.
The separate Linux root contains Arch packages, Plasma/KWin, VPM and an original
UI-independent Core with a Qt/QML front end. Existing live builders did not install
a disk. Preserve both tracks and their honest compatibility boundaries.

## Decision

Add an original headless installer/recovery backend to the Linux image. Never
label it as a desktop running the independent research kernel. Keep VPM for backend operations.
vpk tracks collections on a shared root and requests read-only snapshots
before installed-system full updates.

Use GPT, BIOS boot space, a FAT32 EFI partition and Btrfs root/home/snapshot/log/cache
subvolumes. Root snapshots retain kernel/initramfs and package database together;
home and EFI remain separate. Verify both disk boot paths.

Validate devices, mounted descendants, swap, capacity and account inputs before
writes. Bind explicit confirmation to a reviewed plan and recheck identity. Copy
immutable live payload, remove live credentials/autologin, set the new password
through stdin and lock root. Test reboot separately from installation success.

Offline restore creates a writable root from a snapshot and atomically exchanges
root names with renameat2, preserving the prior root. Unsupported exchange fails
without a two-rename boot gap. Use established filesystem/boot tools and package
trust; introduce no new cryptographic scheme.

## Alternatives and consequences

An independent-kernel installer/desktop needs additional storage, filesystem,
process and ABI work. A distribution installer framework adds another runtime
and policy surface. A whole-disk CLI backend establishes a verifiable minimum;
a graphical front end can reuse it after acceptance.

Encryption, dual boot, resizing, hardware certification, Secure Boot, automatic
rollback, retention and graphical installation remain Planned. Revisit
when these workflows or independent-kernel persistent storage become operational.
