# VoidKernel Memory Map

## Physical Address Space (x86_64)

The x86 PC platform divides physical address space into well-known regions.
VoidKernel respects these reserved regions and only uses RAM reported as
`MMAP_TYPE_AVAILABLE` by the Multiboot2 memory map.

```
Physical Address        Size        Description
─────────────────────────────────────────────────────────────────
0x0000000000000000    1 KiB      Real Mode Interrupt Vector Table (IVT)
0x0000000000000400    256 B      BIOS Data Area (BDA)
0x0000000000000500    ~30 KiB    Conventionally available (early boot use)
0x0000000000007C00    512 B      MBR / Bootloader stage 1 (not used with GRUB)
0x0000000000009000    ~124 KiB   Extended BIOS Data Area (EBDA) — varies
0x00000000000A0000    128 KiB    VGA RAM (frame buffer, fonts, etc.)
0x00000000000B8000    32 KiB     VGA Text Buffer (mapped at BIOS 0xB8000)
0x00000000000C0000    256 KiB    Video BIOS + Adapter ROMs
0x00000000000F0000    64 KiB     System BIOS ROM
0x0000000000100000    ?          ← KERNEL LOADED HERE (1 MiB mark)
0x0000000000100000    ~2 MiB     VoidKernel image (.multiboot2 + .boot + .text
                                  + .rodata + .data + .bss + PMM bitmap)
[kernel_end]          ?          Free physical RAM (managed by PMM)
...
[RAM top]                        End of physical memory
```

## Kernel Image Layout

The linker script (`linker.ld`) places the kernel at physical 0x100000:

```
0x0000000000100000   .multiboot2   Multiboot2 header (must be first)
0x0000000000101000   .boot         32-bit boot code (entry point, page setup)
0x0000000000102000   .text         64-bit kernel code
                     .rodata       Read-only data (GDT, IDT tables, strings)
                     .data         Initialized writable data
                     .bss          Uninitialized data (PMM bitmap is here)
[__kernel_end]       ---           First byte of free memory
```

## PMM Bitmap Location

The PMM bitmap is in the `.bss` section (statically allocated):

```c
static uint64_t pmm_bitmap[PMM_BITMAP_WORDS];   // in .bss
```

Size: `PMM_MAX_PHYS / PAGE_SIZE / 8` = `512 GiB / 4KiB / 8` = 16 MiB max

This means `.bss` can be up to 16 MiB. After boot, the PMM marks the kernel
image (including this bitmap) as used, so it is protected from allocation.

## Virtual Address Space (Stage 1)

In Stage 1, virtual addresses equal physical addresses (identity mapping).
The boot page tables map the first 1 GiB of physical memory with 2MB huge pages.

```
Virtual Address         → Physical Address     Description
─────────────────────────────────────────────────────────────────
0x0000000000000000      → 0x0000000000000000   Identity mapped (first 1 GiB)
0x000000003FFFFFFF      → 0x000000003FFFFFFF   End of identity map
[above 1 GiB]                                  NOT MAPPED (page fault)
```

## Virtual Address Space (Stage 6 — Higher Half)

In Stage 6, the kernel will be mapped at the higher half:

```
Virtual Address         → Physical Address     Description
─────────────────────────────────────────────────────────────────
0x0000000000000000      → ---                 User space (0 - 127 TiB)
  ...                                          Process code, data, heap, stack
0x00007FFFFFFFFFFF      → ---                 End of user canonical range
[non-canonical hole]                           Hardware enforced gap
0xFFFF800000000000      → 0x0000000000000000  Direct physical map (64 TiB)
0xFFFF880000000000      → ...                  Kernel heap / vmalloc
0xFFFFFFFF80000000      → 0x0000000000000000  Kernel image (-2 GiB)
0xFFFFFFFF80100000      → 0x0000000000100000  Kernel .text starts here
0xFFFFFFFFFFFFFFFF                            End of virtual space
```

## Page Table Structure

```
CR3 (4 KiB aligned physical address of PML4)
│
├── PML4 [512 entries × 8 bytes = 4 KiB]
│    ├── Entry [0]   → PDPT (user, lower half)
│    ├── Entry [1]   → PDPT (user, lower half)
│    │   ...
│    ├── Entry [256] → PDPT (kernel, higher half — Stage 6)
│    │   ...
│    └── Entry [511] → PDPT (kernel, highest range)
│
├── PDPT [512 entries × 8 bytes = 4 KiB]
│    ├── Entry [0]   → PD  (or 1 GiB huge page if PTE_HUGE)
│    └── ...
│
├── PD [512 entries × 8 bytes = 4 KiB]
│    ├── Entry [0]   → PT  (or 2 MiB huge page if PTE_HUGE)
│    └── ...
│
└── PT [512 entries × 8 bytes = 4 KiB]
     ├── Entry [0]   → 4 KiB physical frame
     └── ...
```

## Page Table Entry Format

```
Bit 63      — NX (No-Execute)
Bits 62:52  — Available (OS use)
Bits 51:12  — Physical frame address (4096-aligned)
Bit 11:9    — Available (OS use)
Bit 8       — Global (not flushed from TLB on CR3 reload)
Bit 7       — Huge (2MB in PD, 1GB in PDPT)
Bit 6       — Dirty (set by CPU on write)
Bit 5       — Accessed (set by CPU on read/write)
Bit 4       — PCD (Page Cache Disable)
Bit 3       — PWT (Page Write-Through)
Bit 2       — U/S (User/Supervisor: 1=user accessible)
Bit 1       — R/W (Read/Write: 1=writable)
Bit 0       — P   (Present: 1=page is in memory)
```

## Memory Regions Reserved by VoidKernel

The PMM automatically marks the following regions as USED:

1. Physical frame 0 (NULL pointer protection)
2. Kernel image: `[__kernel_start, __kernel_end)`
3. Multiboot2 info structure
4. PMM bitmap itself (within BSS, covered by kernel image)
5. All non-`MMAP_TYPE_AVAILABLE` regions from the Multiboot2 memory map
