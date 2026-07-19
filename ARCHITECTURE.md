# VoidKernel Architecture

## Overview

VoidKernel is a monolithic kernel for the x86_64 architecture, written in C23 and x86_64 Assembly. It follows a layered architecture where each subsystem has a clearly defined interface and minimal dependencies on peer subsystems.

---

## Boot Process

```
BIOS/UEFI
    │
    ▼
GRUB2 (Multiboot2 bootloader)
    │  Loads kernel ELF at 0x100000
    │  Passes Multiboot2 info struct in EBX
    │  CPU is in 32-bit protected mode
    ▼
arch/x86_64/boot/boot.asm (_start)
    │  Validates Multiboot2 magic (EAX = 0x36D76289)
    │  Sets up 32-bit GDT (flat model)
    │  Builds 3-level page tables (PML4→PDPT→PD, 2MB huge pages)
    │  Identity-maps first 1 GiB
    │  Enables PAE (CR4.PAE)
    │  Sets EFER.LME (long mode enable)
    │  Enables paging (CR0.PG) → long mode activated
    │  Far-jumps to 64-bit code segment
    │  Sets RSP to kernel_stack_top
    ▼
kernel/main.c (kernel_main)
    │  Calls kernel_init() — ordered subsystem init
    │  Enters boot shell loop
    ▼
kernel/init.c (kernel_init)
    │  1. serial_init()
    │  2. vga_init()
    │  3. log_init()
    │  4. gdt_init()
    │  5. idt_init()
    │  6. pmm_init()
    │  7. vmm_init()
    │  8. timer_init()
    │  9. keyboard_init()
    │  10. STI (enable interrupts)
    │  11. vfs_init()
    │  12. proc_init()
    │  13. sched_init()
    │  14. syscall_init()
```

---

## Memory Map (Stage 1)

```
Physical Address Space:
┌─────────────────────────────┐ 0xFFFFFFFFFFFFFFFF
│  (non-canonical — unusable) │
├─────────────────────────────┤ 0x0000800000000000
│  Future: Higher-half kernel │  (Stage 6)
├─────────────────────────────┤ 0xFFFF800000000000
│  (non-canonical hole)       │
├─────────────────────────────┤ 0x0000800000000000
│                             │
│  Available RAM              │  (identity-mapped)
│                             │
├─────────────────────────────┤ ~0x00200000 (kernel end)
│  .bss section (kernel)      │
│  .data section (kernel)     │
│  .rodata section (kernel)   │
│  .text section (kernel)     │
├─────────────────────────────┤ 0x00100000 (1 MiB)
│  Reserved: BIOS/VGA/ROM     │
├─────────────────────────────┤ 0x000B8000
│  VGA text buffer            │  0xB8000 - 0xBFFFF
├─────────────────────────────┤ 0x00080000
│  Reserved (BIOS extensions) │
├─────────────────────────────┤ 0x00009000
│  BIOS data area (BDA)       │
├─────────────────────────────┤ 0x00000400
│  Real Mode IVT              │
└─────────────────────────────┘ 0x00000000 (NULL — not mapped)
```

---

## Subsystem Dependency Graph

```
kernel_main
    └── kernel_init
            ├── serial_init      (no deps)
            ├── vga_init         (no deps)
            ├── log_init         (serial, vga)
            ├── gdt_init         (no deps)
            ├── idt_init         (gdt)
            ├── pmm_init         (multiboot2 info)
            ├── vmm_init         (pmm)
            ├── timer_init       (idt)
            ├── keyboard_init    (idt)
            ├── vfs_init         (no deps)
            ├── proc_init        (vmm, pmm)
            ├── sched_init       (proc, idt, timer)
            └── syscall_init     (idt, proc, vfs)
```

---

## Interrupt Handling Flow

```
Hardware IRQ or Software INT
        │
        ▼
CPU pushes: [SS, RSP,] RFLAGS, CS, RIP [, error_code]
        │
        ▼
ISR stub (isr.asm):
    push error_code (if not already pushed by CPU)
    push vector_number
    push all GPRs (RAX, RBX, ... R15)
        │
        ▼
interrupt_dispatch(interrupt_frame_t *frame)   [idt.c]
        │
        ├── if vector < 32:   exception handler (panic or fixup)
        ├── if vector 32-47:  IRQ handler → registered C handler → EOI
        ├── if vector 0x80:   syscall_dispatch()
        └── else:             registered handler or ignore
        │
        ▼
ISR stub resumes:
    pop all GPRs
    add rsp, 16   (pop vector + error_code)
    IRETQ
```

---

## Syscall Flow (INT 0x80)

```
User process:
    mov rax, syscall_number
    mov rdi, arg1
    mov rsi, arg2
    int 0x80
        │
        ▼
IDT vector 128 (trap gate, DPL=3)
    CPU: save context, switch to ring 0 stack (TSS.RSP0)
        │
        ▼
isr128 stub → interrupt_dispatch → syscall_dispatch
        │
        ▼
syscall_table[RAX](RDI, RSI, RDX, R10, R8, R9)
        │
        ▼
Return value placed in frame->rax
        │
        ▼
IRETQ → user space resumes
```

---

## Page Table Structure (x86_64, 4-Level)

```
CR3 → PML4 table (512 entries × 8 bytes = 4 KiB)
         │
         ├── [0..255]  User virtual address space (0x0000_0000_0000_0000 ..
         │                                          0x0000_7FFF_FFFF_FFFF)
         │
         └── [256..511] Kernel virtual address space (future higher-half)

Each PML4 entry → PDPT (512 entries)
Each PDPT entry → PD (512 entries)  [or 1GB huge page]
Each PD entry   → PT (512 entries)  [or 2MB huge page]
Each PT entry   → 4 KiB physical frame
```

---

## Source Tree

```
voidkernel/
├── arch/x86_64/        Architecture-specific (GDT, IDT, ISR, paging, boot)
├── kernel/             Core kernel (main, init, panic, log)
├── mm/                 Memory management (PMM, VMM)
├── drivers/            Hardware drivers (VGA, serial, timer, keyboard)
├── lib/                Kernel standard library (string, stdio)
├── fs/                 Filesystem (VFS abstraction)
├── proc/               Process management (PCB, lifecycle)
├── sched/              CPU scheduler
├── sys/                Syscall dispatch
├── include/            All headers (organized by subsystem)
├── scripts/            Build utilities
├── docs/               Technical documentation
└── tests/              Test framework (future)
```

---

## Future Architecture Plans

- **Higher-half kernel** (Stage 6): Kernel mapped at 0xFFFFFFFF80000000
- **SMP** (Stage 5+): Per-CPU data, APIC, IPI-based scheduling
- **APIC** (Stage 3): Replace legacy PIC with APIC/IOAPIC
- **ACPI** (Stage 3): Parse MADT, FADT for hardware discovery
- **ELF loader** (Stage 7): Load and execute ELF64 binaries in ring 3
- **Network stack** (Stage 9): BSD socket interface over virtio-net/RTL8139
