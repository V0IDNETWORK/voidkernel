# VoidKernel Boot Process

## Overview

VoidKernel uses GRUB2 as its bootloader with the Multiboot2 protocol.
The boot sequence takes the CPU from power-on BIOS/UEFI initialization
all the way to the kernel's C `kernel_main()` function in 64-bit long mode.

---

## Step-by-Step Boot Sequence

### Phase 1: BIOS/UEFI → GRUB2

1. CPU resets to real mode (16-bit), starts executing at `0xFFFFFFF0`
2. BIOS performs POST (Power-On Self Test), detects hardware
3. BIOS reads MBR / GPT and loads GRUB2 stage 1
4. GRUB2 loads its stage 2 from disk
5. GRUB2 reads `grub.cfg`, presents boot menu
6. User selects "VoidKernel" (or timeout occurs)
7. GRUB2 reads the kernel ELF from disk, loads it at physical 0x100000
8. GRUB2 parses the Multiboot2 header in the ELF
9. GRUB2 builds a Multiboot2 info structure in memory
10. GRUB2 switches CPU to 32-bit protected mode
11. GRUB2 jumps to `_start` with:
    - `EAX` = `0x36D76289` (Multiboot2 bootloader magic)
    - `EBX` = physical address of Multiboot2 info structure
    - A20 gate: enabled
    - CPU: 32-bit protected mode, flat segmentation, interrupts disabled

### Phase 2: 32-bit Boot Code (`arch/x86_64/boot/boot.asm`)

```asm
_start:                              ; 32-bit code (bits 32)
    cli                              ; Disable interrupts
    cmp eax, 0x36D76289             ; Verify Multiboot2 magic
    jne .hang                        ; If wrong, hang
    mov [multiboot2_info_ptr], ebx   ; Save MB2 info pointer
```

**Validate Multiboot2:**
- Check `EAX == 0x36D76289`
- Save `EBX` (Multiboot2 info pointer) to a known memory location

**Load 32-bit GDT:**
```asm
    lgdt [gdt32_descriptor]          ; Load temporary 32-bit GDT
    mov ax, GDT32_DATA_SEL
    mov ds, ax                       ; Reload all data segments
    ; ... es, fs, gs, ss
    mov esp, kernel_stack_top        ; Set initial stack
```

**Build Page Tables:**
```
PML4[0] → PDPT phys addr
PDPT[0] → PD   phys addr
PD[0..511] → 2MB huge pages (512 × 2MB = 1 GiB identity map)
```

**Enable Long Mode:**
```asm
    ; 1. Load PML4 into CR3
    mov eax, pml4_table
    mov cr3, eax

    ; 2. Enable PAE (Physical Address Extension) in CR4
    mov eax, cr4
    or  eax, (1 << 5)               ; CR4.PAE
    mov cr4, eax

    ; 3. Set EFER.LME via MSR
    mov ecx, 0xC0000080             ; EFER MSR
    rdmsr
    or  eax, (1 << 8)               ; EFER.LME
    wrmsr

    ; 4. Enable paging (activates long mode)
    mov eax, cr0
    or  eax, (1 << 31) | 1          ; CR0.PG | CR0.PE
    mov cr0, eax
```

After step 4, the CPU is in "compatibility mode" (64-bit long mode with
32-bit segment descriptors). A far jump to a 64-bit code segment activates
full 64-bit mode:

```asm
    lgdt [gdt64_descriptor]          ; Load 64-bit GDT
    jmp GDT64_CODE_SEL:.long_mode_entry  ; Far jump → 64-bit!
```

### Phase 3: 64-bit Long Mode Entry

```asm
bits 64
.long_mode_entry:
    mov ax, GDT64_DATA_SEL
    mov ds, ax
    ; ... es, fs, gs, ss
    mov rsp, kernel_stack_top
    and rsp, ~0xF                    ; 16-byte align stack (ABI requirement)

    xor rdi, rdi
    mov edi, [multiboot2_info_ptr]   ; RDI = MB2 info (first C arg)
    call kernel_main                 ; Jump to C!
```

### Phase 4: C Kernel Entry (`kernel/main.c`)

```c
void kernel_main(uint64_t mb2_phys) {
    kernel_init(mb2_phys);  // Initialize all subsystems
    boot_shell();           // Enter interactive shell
}
```

### Phase 5: Subsystem Initialization (`kernel/init.c`)

The `kernel_init()` function brings up all kernel subsystems in dependency order:

| Step | Subsystem | Why This Order |
|------|-----------|----------------|
| 1 | `serial_init()` | Provides output before VGA |
| 2 | `vga_init()` | Visual output for boot messages |
| 3 | `log_init()` | Structured logging needs serial+VGA |
| 4 | `gdt_init()` | Required before IDT (segment selectors) |
| 5 | `idt_init()` | Required before enabling interrupts |
| 6 | `pmm_init()` | Memory management before allocations |
| 7 | `vmm_init()` | Virtual memory needs PMM |
| 8 | `timer_init()` | IRQ0 handler registered before STI |
| 9 | `keyboard_init()` | IRQ1 handler registered before STI |
| 10 | `STI` | Enable interrupts after all handlers ready |
| 11 | `vfs_init()` | Filesystem before processes |
| 12 | `proc_init()` | Processes before scheduler |
| 13 | `sched_init()` | Scheduler last (depends on proc+timer) |
| 14 | `syscall_init()` | Syscall gate registered in IDT |

---

## Multiboot2 Info Structure

GRUB2 passes a pointer to a Multiboot2 information structure. VoidKernel
uses the following tags:

| Tag Type | Value | Used By |
|----------|-------|---------|
| Memory Map | 6 | `pmm_init()` — discovers usable RAM |
| Framebuffer | 8 | Future framebuffer driver |
| Command Line | 1 | Future kernel parameters |

The memory map tag contains entries describing each physical memory region:

```c
typedef struct {
    uint64_t base;      // Physical base address
    uint64_t length;    // Length in bytes
    uint32_t type;      // MMAP_TYPE_AVAILABLE (1) or reserved
    uint32_t reserved;
} mmap_entry_t;
```

---

## First Instruction Executed

The very first instruction after GRUB jumps to the kernel is at `_start`
in `arch/x86_64/boot/boot.asm`. This is the `ENTRY(_start)` symbol
defined in `linker.ld`.

To verify: `readelf -h build/voidkernel.elf | grep "Entry point"`

---

## Debugging the Boot Process

### QEMU + GDB

```bash
make debug
```

Set a breakpoint at the very first instruction:
```gdb
(gdb) target remote :1234
(gdb) break *0x100000        # First byte of kernel (approximate)
(gdb) break kernel_main      # C entry point
(gdb) break kernel_init      # Subsystem init
(gdb) continue
(gdb) info registers         # Inspect all registers
(gdb) x/10i $rip             # Disassemble at current PC
```

### Serial Output

QEMU with `-serial stdio` captures all serial output:
```bash
make run    # Shows serial output in terminal
```

Boot messages appear on both serial and VGA simultaneously.
