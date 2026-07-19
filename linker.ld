/*
 * linker.ld — VoidKernel x86_64 Linker Script
 *
 * This script controls how the kernel ELF is laid out in memory.
 *
 * Memory layout:
 *   0x0000000000000000 — 0x00000000000FFFFF   Low memory (BIOS, IVT, etc.)
 *   0x0000000000100000 — ...                  Kernel load address (1 MiB mark)
 *
 * The kernel is loaded by GRUB at physical address 0x100000 (1 MiB).
 * We use a higher-half mapping in the future (0xFFFFFFFF80000000),
 * but for Stage 1 we keep a flat identity map for simplicity.
 *
 * Section layout:
 *   .multiboot2  — Multiboot2 header (must be in first 32 KiB of ELF)
 *   .boot        — 32-bit boot code (entry point, page table setup)
 *   .text        — 64-bit kernel code
 *   .rodata      — Read-only data (strings, constants, GDT/IDT tables)
 *   .data        — Initialized read-write data
 *   .bss         — Uninitialized data (zero-filled by loader)
 *
 * Author: V0IDNETWORK <ilianothingg@gmail.com>
 * License: MIT
 */

/* Kernel entry point symbol (defined in arch/x86_64/boot/boot.asm) */
ENTRY(_start)

/* Kernel physical load address — 1 MiB mark */
KERNEL_PHYS_BASE = 0x0000000000100000;

SECTIONS
{
    /* -----------------------------------------------------------------------
     * Start loading at 1 MiB physical address
     * ----------------------------------------------------------------------- */
    . = KERNEL_PHYS_BASE;

    /* -----------------------------------------------------------------------
     * Multiboot2 Header
     * This MUST come first and be within 32768 bytes of the ELF start
     * ----------------------------------------------------------------------- */
    .multiboot2 BLOCK(4K) : ALIGN(4K)
    {
        *(.multiboot2)
    }

    /* -----------------------------------------------------------------------
     * Boot code (32-bit) — entry point and long mode setup
     * ----------------------------------------------------------------------- */
    .boot BLOCK(4K) : ALIGN(4K)
    {
        *(.boot)
    }

    /* -----------------------------------------------------------------------
     * Kernel executable code (64-bit)
     * ----------------------------------------------------------------------- */
    .text BLOCK(4K) : ALIGN(4K)
    {
        *(.text)
        *(.text.*)
    }

    /* -----------------------------------------------------------------------
     * Read-only data — strings, constants, lookup tables, GDT, IDT
     * ----------------------------------------------------------------------- */
    .rodata BLOCK(4K) : ALIGN(4K)
    {
        *(.rodata)
        *(.rodata.*)
    }

    /* -----------------------------------------------------------------------
     * Initialized read-write data
     * ----------------------------------------------------------------------- */
    .data BLOCK(4K) : ALIGN(4K)
    {
        *(.data)
        *(.data.*)
    }

    /* -----------------------------------------------------------------------
     * Uninitialized data (BSS) — zero-filled by the kernel at startup
     *
     * We export symbols for the BSS range so the kernel can explicitly
     * zero this region during initialization.
     * ----------------------------------------------------------------------- */
    .bss BLOCK(4K) : ALIGN(4K)
    {
        __bss_start = .;
        *(COMMON)
        *(.bss)
        *(.bss.*)
        __bss_end = .;
    }

    /* -----------------------------------------------------------------------
     * Export symbols for kernel memory layout
     * These are used by the PMM and VMM for determining usable memory ranges
     * ----------------------------------------------------------------------- */
    __kernel_start  = KERNEL_PHYS_BASE;
    __kernel_end    = .;
    __kernel_size   = __kernel_end - __kernel_start;

    /* -----------------------------------------------------------------------
     * Discard debug/unwinding sections not needed in kernel
     * ----------------------------------------------------------------------- */
    /DISCARD/ :
    {
        *(.comment)
        *(.note*)
        *(.eh_frame*)
        *(.gcc_except_table*)
    }
}
