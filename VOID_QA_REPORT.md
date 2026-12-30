# VOID OS development QA report

Recorded 2026-12-30. Status: development checkpoint; not production acceptance.

## Independent native kernel

The current validation run passed LLVM builds and DWARF checks for x86_64, ARM64
and RISC-V, x64 BIOS/UEFI boot at 128 MiB and 2 GiB, both virt ports, six interactive
GUI scenarios under each PC firmware, GCC/Clang host sanitizers, static analysis,
negative boot-harness tests and 10,000 seeded fuzz iterations each for Multiboot2,
PE/COFF and FDT. The final file audit is being repeated after documentation writes.
Exact commands and per-check status are in build/desktop-validation/manifest.json.

An earlier GUI BIOS attempt timed out before kernel entry during concurrent image
construction. A focused retry and the following complete GUI BIOS/UEFI scenarios
passed. This is recorded as a transient unresolved host/resource timing observation,
not concealed or presented as a proven kernel fix.

Core currently has 13 successful tests for strict versioned requests, adapter
boundaries, UI-independent imports, invalid-settings preservation, redaction,
theme contrast, IANA rules and package argv/domain separation. VPM has a separate
suite covering effective signature policy and interrupted transactions.

## Linux desktop

The dedicated target root contains actual signed packages, recorded in
build/linux/evidence/installed-packages.txt. Package installation is not runtime
acceptance. The first Linux live ISO was produced (1,912,862,720 bytes); its QA
direct-kernel QEMU boot reached the independent VOID OS Linux userspace.
Wayland, visible application input, strict Firefox HTTPS and full guest results
remain pending in this checkpoint. The QA direct-kernel method does not test GRUB.

An offscreen QML smoke test passed after importing the correct Qt Quick window
type. Its screenshot reports the WSL host kernel explicitly, so it is not guest
or compositor-effect proof. The live ISO uses known development credentials;
see [build guide](BUILD_GUIDE.md).

## Release gates still open

- Final all-file audit and new artifact checksums against completed sources.
- Linux BIOS/UEFI GRUB boot, Wayland GUI/input and Firefox strict HTTPS evidence.
- Native/Ubuntu/Kali install-run-remove integration, isolation and mirror failover.
- Signed curated VOID repositories, reproducible promotion and secure update channel.
- Disk installation, Btrfs snapshot/restore, update interruption and recovery.
- Secure Boot, firmware/proprietary-driver licensing and physical-device matrices.
- Measured compositor frame times, memory pressure and sustained stress tests.

No phone has been flashed. No physical GPU, Wi-Fi, modem or other device is
certified by QEMU. Untested security tools and planned custom applications are
not listed as installed/working. See [desktop implementation gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).
