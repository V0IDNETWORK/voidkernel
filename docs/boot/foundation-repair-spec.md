# Boot and memory foundation repair

Date: 2026-12-29. Status: designed before source modification.

## Current state
The original 73-file C/NASM tree fails its default build on GCC 15. It also
contains colliding C/assembly object names, missing freestanding headers, an
unresolved private GDTR, unallocated IST stacks, and an unbounded Multiboot2
parser. There is no executable test target. Preserve original input in
`build/audit/original-source.tar.gz`; its manifest records SHA-256 hashes.

## Research and decisions
Retain GRUB/Multiboot2 and the initial x86 identity map for this increment.
Normalize boot memory into a common, bounded boot-information structure.
Separate architecture instructions from common types. Use explicit GNU C17
until C23 migration is deliberately tested. LLVM bare-metal targets supply a
working cross compiler for x86_64 and ARM64; GCC remains a validation path.
ARM64 QEMU virt gets an independent serial boot prototype, not PC emulation.
No user execution, scheduler activation, or unsafe ELF loading is permitted
in the validated boot path until their later acceptance gates pass.

## Exact affected components
Makefile, linker.ld, include/kernel/types.h, include/hal/, include/boot/,
kernel/boot_info.c, mm/pmm.c, kernel/init.c, kernel/main.c, x86 GDT/ISR/IDT,
timer and keyboard drivers, lib/stdio.c, arch/aarch64/, tests/, scripts/, CI.
Existing process, VFS, scheduler, ELF and network prototypes remain available
for audit and compilation; they are not advertised as functioning services.

## Tasks and dependencies
Repair compile/link, allocate exception stacks, align ISR calls, validate
boot tags, implement reserved/allocated PMM ownership, gate experimental
entry points, preserve PIT ownership, add host regression tests, add BIOS
and OVMF boot checks, then compile and boot ARM64 independently. Requires
Clang/LLD, NASM, GNU make, Python 3, GRUB, xorriso, QEMU and OVMF.

## Security and failure scenarios
Reject truncated/zero-sized tags, arithmetic wrap, invalid map strides,
overlapping reserved RAM, out-of-map frames, invalid frees and zero usable
memory. Keep failure closed and emit serial diagnostics. Identity mapping
remains supervisor RWX; this is not user/kernel isolation or W^X. Host
sanitizers do not verify privileged instructions or actual hardware.

## Tests and acceptance
Both GCC and LLVM compile/link without undefined symbols. Host tests cover
malformed boot data and frame ownership. QEMU BIOS and OVMF must reach boot
and timer markers with no panic. ARM64 must reach its distinct serial marker
and report its current exception level. Missing markers and early emulator
exit must fail. Test low memory and 2 GiB guests; never equate guest capacity
with memory fully managed. Collect logs and actual image size.

## Rollback
Restore only changed files from the original archive after reviewing the
manifest; new files can be removed individually. No Git history exists in
this supplied workspace. Do not delete unrelated workspace files.
