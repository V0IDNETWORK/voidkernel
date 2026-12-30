# VOID OS development QA — 30 December 2026

**Local candidate only.** ISO SHA-256
`781239983521fabedd2495fe6f1a90418b78a70057608824edf9e43bc4c2415a`,
1,912,883,200 bytes. Export and independent hash matched. The original test image,
previous attempts and baseline reports remain separate under build/linux/.

The QEMU q35/KVM guest had two CPUs, 2304 MiB, VirtIO GPU, VirtIO storage and
user NAT, with a new 20 GiB qcow2. The read-only QA seed supplies test code, not
the operating system or a substitute bootloader. Each boot ended in a requested
reset and a new emulator process. Acceptance-install-05 was a fresh run.

| Phase | Evidence | Result |
|---|---|---|
| BIOS live | Plasma/KWin Wayland; reviewed disposable disk plan; Btrfs install, account and GRUB | 2/2 PASS |
| BIOS disk, ISO detached | New account via serial and SDDM, userland permissions, network/DNS/HTTPS, Firefox, compiler, firewall, package and root snapshot tests | 17/17 PASS |
| OVMF UEFI live | Restore named root snapshot offline | 1/1 PASS |
| OVMF UEFI disk, ISO detached | Login, restored file content, desktop, network, runtime, package policy and Firefox | 13/13 PASS |
| Separate BIOS live boot | Twelve checks including certificate-verified Firefox page load | 12/12 PASS |

The package test installed and ran tree 2.3.2-1, verified its file inventory,
executed a full update creating a read-only snapshot, then removed tree. Kernel
and Pacman versions stayed unchanged. A second install/remove via the integrity
collection restored the original set of package names. Daily profile expansion
was checked; full installation of each profile was not. No failed-update injection.
The restored test file proved the older contents survived a change and reboot.
This tests the installer engine; the CLI wizard was unit tested separately.

Previous RC3 runs had a missing package test input and premature input at the
UEFI login screen. RC4 used a real available package and checked that the greeter
had rendered. Earlier failed runs were not counted as passes. WSL connection
timeouts were retried; they are not guest results.

Independent LLVM builds booted in QEMU TCG with one CPU and 128 MiB. x86_64 BIOS
and UEFI accepted keyboard input, ARM64 and RISC-V reached idle on the serial
console. Minor: a band obscures the logo in one BIOS capture. Cause unresolved.
These tests run different kernels from the Linux installer.

## Remaining gates

- Release blockers: RC4 embedded a working-tree inventory based on 0294c37, not a
  clean matching commit. The archive matched all 393 staged file hashes. The ISO
  is unsigned. Of 768 Pacman license records, 69 were flagged for manual review;
  review artwork, all third-party terms and corresponding source before distribution.
- High: no physical or Secure Boot qualification, encrypted setup or graphical
  partitioning. No project signing chain or curated update mirror is deployed.
- Unverified: long-term reliability, full GUI automation, composited GPU blur,
  other distribution environments, and performance parity with external systems.
  See [performance](../../PERFORMANCE.md) for the short sample limits.

Keep raw serial logs, runtime paths and generated credentials local. The portfolio
exports only phase, firmware, media, check status and duration with artifact hashes.
