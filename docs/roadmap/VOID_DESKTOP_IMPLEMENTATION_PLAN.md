# VOID Desktop implementation plan

Evidence checkpoint: 2026-12-30. Distinguish source, completed local checks and
acceptance gates requiring execution. Update gates only with results for that
build; installed packages do not prove application or hardware functionality.

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

## Recorded evidence

| Track | Existing local evidence | Proven scope and limits |
|---|---|---|
| Research kernel x86_64 | build/desktop/gui-test/bios/result.json and uefi/result.json | framebuffer, PS/2 input, movable windows, RAMFS and five bounded Ring 3 PE samples; no Linux ABI/general Windows compatibility |
| Research kernel ARM64 | build/desktop/port-tests/aarch64-raw-128M.json | QEMU virt DTB/memory/RAMFS/exception/timer-IRQ markers; no GUI/user-isolation parity |
| Research kernel RISC-V 64 | build/desktop/port-tests/riscv64-opensbi-128M.json | QEMU virt/OpenSBI port markers; no physical hardware certification |
| Linux desktop root | build/linux/evidence/installation.json and installed-packages.txt | packages installed into separate target root; no final ISO/application/hardware proof |
| Shared Core | tests/test_voidcore.py; current local run passed 13 tests | isolated imports, API/schema checks, fake adapters, privacy, palette contrast and IANA rules; not guest/device acceptance |

The evidence paths are generated local artifacts excluded from source control.
Fresh native build/boot, BIOS/UEFI GUI, sanitizer/static and three 10,000-input
parser fuzz stages have passed; successful GUI repeats resolved the earlier
concurrent-build timeout. Final aggregate validation awaits completed documentation
and file review. Archive the resulting manifest/logs with release artifacts.
Subsequent source changes require regression; historical results do not certify
a new binary.

## Ordered delivery gates

| Gate | Checkpoint | Required acceptance evidence |
|---|---|---|
| D1: preserve and separate | architecture recorded; existing work retained | reviewed diff; no lost work; separate research-kernel and Linux outputs |
| D2: Linux image/boot | packages installed; final guest verification pending | build receipt, ISO SHA-256, BIOS/UEFI QEMU boots, live user session and logs |
| D3: desktop applications | source/target packages present; runtime acceptance pending | actual Wayland/VOID UI, input/window tests, Firefox HTTPS/certificates/downloads, C/C++/Python/Git/network tests inside guest |
| D4: VPM and isolation | CLI/backends in source; full transaction tests pending | signed install/update/remove, failures/corruption, isolated Ubuntu curl/Kali Nmap execution and independent databases |
| D5: curated channels | not deployed | project signing keys, provenance, Testing-to-Stable promotion, Security channel, mirror integrity/failover |
| D6: recovery/install | pending | disposable QEMU-disk installer, Btrfs snapshot/restore, interrupted updates and previous-kernel recovery |
| D7: reliability/privacy | local events/Core safeguards implemented; system-wide acceptance pending | crash/service recovery, bounded logs, redacted export, low-memory/full-disk/network failures and visible errors |
| D8: performance/hardware | research QEMU evidence; Linux hardware matrix pending | frame-time/input/resource measurements, guest VirtIO tests and separate physical GPU/Wi-Fi/audio/Bluetooth/suspend/battery reports |
| D9: expanded release | earlier bootstrap release exists; desktop release pending | current full regression, artifact/source provenance, honest limitations and official assets |

## Working rules

1. Fix boot/UI failures before calling Linux Desktop operational. Offscreen QML
   rendering cannot establish a running Wayland session or accelerated blur.
2. Install/test tools inside VOID's target root and guest. WSL host packages do not
   satisfy acceptance. Large toolchains remain optional profiles with real status.
3. Keep native Arch, Ubuntu and Kali roots/keyrings/databases independent. A planned
   backend or available package name does not mean Installed and Working.
4. Run meaningful regression after kernel, GUI, package or service changes. Record
   GCC/Clang/sanitizer and architecture results where supported; unavailable checks
   remain unavailable rather than passing.
5. Keep security tests within authorized scopes. Hardware-dependent features remain
   unverified until the relevant device is tested.
6. Add narrow versioned Core APIs only for current desktop value. Keep privileged
   controls, UI behavior and concrete drivers outside pure Core.
7. Maintain [mobile reference documentation](VOID_MOBILE_ROADMAP.md) without starting
   image builds, unlocking or flashing during Desktop stabilization.

## Future platform entry review

Before Mobile/Server work begins, rerun headless Core imports, version/capability
and adapter-failure tests, migration fixtures and authorization review. Document
reuse limits. Implement the platform OS, HAL, shell and device integration
independently; never promise a universal image or zero Core modifications.
