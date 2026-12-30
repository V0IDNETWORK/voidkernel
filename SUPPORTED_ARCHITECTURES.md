# Architecture verification status

Status recorded 2026-12-30. Every claim is scoped to its product and board.

| Product/architecture | Verified scope | Not established |
|---|---|---|
| Native x86_64 QEMU PC | GRUB BIOS/UEFI, bounded memory, IRQ/timer, framebuffer GUI, PS/2 input, RAMFS, limited Ring 3 PE samples | Physical devices, persistent storage, networking, SMP |
| Native ARM64 QEMU virt | EL1 boot, FDT RAM, GICv2 timer/exception, heap/frame-pool/RAMFS tests, serial shell | GUI, user isolation, phone/physical-board support |
| Native RISC-V 64 QEMU virt | OpenSBI S-mode boot, FDT RAM, traps/SBI timer, heap/frame-pool/RAMFS, serial shell | GUI, user isolation, physical-board support |
| Linux VOID Desktop x86_64 | Signed packages installed in dedicated target root; QML render test | Independent guest acceptance remains in progress |
| Linux Desktop ARM64/RISC-V | Architecture evaluation only | No booted desktop image or package parity claim |
| Android/Linux Mobile | Separate future targets and device matrices | No physical phone test or flash performed |

Fresh regression results are recorded per artifact in build/desktop-validation.
Earlier GUI/port evidence is under build/desktop; do not replace failed fresh checks
with old successes. A new architecture needs entry/boot, memory, interrupts,
exception tests, real execution and a documented board before being called supported.
