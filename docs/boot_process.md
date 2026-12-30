# Current boot

PC: GRUB BIOS/UEFI → Multiboot2 protected mode → feature/DF/table setup → long mode → GDT/TSS/IDT/handlers → boot validation/reservations → PMM/VMM → PIT/keyboard → IRQs → regression probes → halt-based input wait.

ARM64: QEMU raw Image → masked IRQ entry → BSS/stack → PL011/DTB header diagnostics → WFI. No MMU/GIC/timer yet.

[Contracts](boot/README.md), [current state](../VOIDKERNEL_CURRENT_STATE.md).
