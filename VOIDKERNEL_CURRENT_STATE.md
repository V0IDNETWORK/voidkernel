# VOIDKERNEL current state

Local build update, 2026-12-30: x86_64, ARM64 and RISC-V 64 now build and boot
in QEMU on the Windows/Ubuntu WSL host. RISC-V is a serial-only OpenSBI
bootstrap. [Current commands and results](docs/testing/LOCAL_BUILD.md).

Audit date: 2026-12-29. This document distinguishes the supplied source from
the repaired foundation. See [test evidence](docs/testing/VERIFICATION.md).

## Supplied workspace

73 files, 425,121 bytes, C, NASM, GNU make, shell, Markdown and GitHub Actions.
No `.git` directory, runnable tests, disk image or binary was supplied. Source
claims version 0.1.0; the release history could not be independently verified.
The old roadmap's Q3 2025 through Q4 2026 milestones are past as of this audit,
and their dates do not demonstrate completion.

The original default build fails on GCC 15 at a `bool` typedef under GNU C23.
Selecting GNU C17 exposes missing `stdarg.h` under `-nostdinc`. Inspection also
finds duplicate C/assembly object names and an inaccessible `gdtr` symbol.
`make test` has no rule; `make check` wrongly counts optional tools as required.
The existing CI accepts a QEMU timeout or crash with `|| true`. None of its old
green checkmarks establishes a working kernel.

## Verified foundation after this increment

| Component | Status | Evidence and limits |
|---|---|---|
| x86_64 Multiboot2, long mode, serial | Integration tested | QEMU TCG BIOS and OVMF; serial assertions |
| GDT/TSS, IDT and exception path | Integration tested, partial | `int3` returns; NMI/DF/MCE stacks allocated but not fault-injection verified |
| Boot-information adapter | Unit tested | Bounds, map strides, EFI sizes, modules, overflow; ASan/UBSan and parser fuzzing |
| Physical allocator | Unit and integration tested | Ownership, exhaustion, reserved overlaps, aligned freeing and QEMU memory writes |
| x86 bootstrap virtual mapping | Integration tested, partial | Query and huge-page mutation guards; identity map remains RWX, null is mapped |
| PIT and PS/2 | Integration tested on specified QEMU configuration | Tick marker and QMP-injected key echo; no real keyboard claim |
| VGA | Integration tested BIOS console | Used only if firmware reports 80x25 text at 0xB8000; December 30 screenshot inspected; OVMF remains serial-only |
| ARM64 QEMU virt boot | Integration tested prototype | Raw image header, EL report, PL011, DTB header; no MMU/GIC/scheduler |
| Shared HAL foundation | Implemented, partial | CPU primitives selected per architecture; common boot regions and PMM |
| Process, scheduler, syscall, ELF | Prototype, excluded from boot | Compiled separately; unsafe execution boundaries remain |
| VFS, framebuffer, network | Prototype, excluded from boot | No mounted filesystem, NIC, TCP/IP or working graphical console |
| SMP | Prototype declarations/stubs | One CPU executes; no AP startup or synchronization verification |
| User space / mobile hardware / compatibility | Research or designed | No applications, phone, GPU, storage or Linux/Windows/Android compatibility |

No component is hardware verified or production-ready. Status names are
defined in [engineering standards](docs/kernel/engineering-standards.md).

## Actual execution

PC: GRUB loads an ELF at 1 MiB; 32-bit assembly checks boot magic and CPU
features, maps the first 1 GiB with 2 MiB pages and enters long mode. C loads
GDT/IDT handlers, parses boot tags, reserves low memory/kernel/modules/boot
data, initializes PMM and adopts CR3, installs PIT/keyboard, enables IRQs,
executes regression probes and waits for keyboard events using `sti; hlt`.

ARM64: QEMU loads a raw image into virt RAM, assembly masks interrupts, zeros
BSS and installs a stack; C prints through the virt PL011, checks DTB magic
and waits. This is not yet the shared kernel at feature parity.

The PMM intentionally manages only usable frames below 1 GiB while x86 uses
its temporary identity map. Booting with 2 GiB is not proof of managing all
2 GiB. Two bitmaps consume 64 KiB instead of the original 16 MiB bitmap.

## Developer environment

Windows host with Ubuntu 26.04 under WSL2. Codex CLI 0.180.0. LLVM bare-metal
targets are the default cross toolchain; native Linux GCC provides an
independent x86 ELF validation build. Windows MinGW emits a different ABI and
is not silently substituted. Installed tools and exact package inventories
are in [required toolchains](VOIDKERNEL_REQUIRED_TOOLCHAINS.md).
