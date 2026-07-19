/**
 * @file include/arch/x86_64/gdt.h
 * @brief Global Descriptor Table (GDT) definitions for x86_64
 *
 * In 64-bit long mode, segmentation is largely deprecated. The CPU ignores
 * segment bases and limits (except for FS and GS, which are used for
 * per-CPU and per-thread data via MSRs). However, the GDT is still required
 * because:
 *
 *   1. The CPU uses segment descriptors to determine privilege levels (DPL)
 *   2. The CS.L bit selects 64-bit vs 32-bit code execution
 *   3. The Task State Segment (TSS) is loaded via the GDT
 *   4. Syscall/sysret use segment selectors from the GDT
 *
 * GDT Layout:
 *   Index 0: Null descriptor (required by x86 spec)
 *   Index 1: Kernel code segment (ring 0, 64-bit, execute/read)
 *   Index 2: Kernel data segment (ring 0, read/write)
 *   Index 3: User code segment  (ring 3, 64-bit, execute/read)
 *   Index 4: User data segment  (ring 3, read/write)
 *   Index 5: TSS descriptor     (64-bit, 16 bytes — two GDT slots)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef ARCH_X86_64_GDT_H
#define ARCH_X86_64_GDT_H

#include <kernel/types.h>

/* ==========================================================================
 * GDT Selector Values
 *
 * A segment selector encodes:
 *   Bits [15:3] — Index into GDT (or LDT)
 *   Bit  [2]    — Table indicator (0=GDT, 1=LDT)
 *   Bits [1:0]  — Requested Privilege Level (RPL)
 *
 * For ring-0 kernel selectors, RPL=0; for ring-3 user selectors, RPL=3.
 * ========================================================================== */

#define GDT_SELECTOR_NULL       0x00    /**< Null descriptor selector */
#define GDT_SELECTOR_KCODE      0x08    /**< Kernel code selector (index 1) */
#define GDT_SELECTOR_KDATA      0x10    /**< Kernel data selector (index 2) */
#define GDT_SELECTOR_UCODE      0x1B    /**< User code selector  (index 3, RPL=3) */
#define GDT_SELECTOR_UDATA      0x23    /**< User data selector  (index 4, RPL=3) */
#define GDT_SELECTOR_TSS        0x28    /**< TSS selector (index 5) */

/* Number of GDT entries (null + kcode + kdata + ucode + udata + TSS×2) */
#define GDT_ENTRY_COUNT         7

/* ==========================================================================
 * GDT Access Byte Flags (bits [7:0] of the Access byte)
 * ========================================================================== */

#define GDT_ACCESS_PRESENT      (1 << 7)    /**< Segment is present in memory */
#define GDT_ACCESS_DPL_RING0    (0 << 5)    /**< Descriptor Privilege Level = 0 (kernel) */
#define GDT_ACCESS_DPL_RING3    (3 << 5)    /**< Descriptor Privilege Level = 3 (user) */
#define GDT_ACCESS_SYSTEM       (0 << 4)    /**< System segment (TSS, LDT) */
#define GDT_ACCESS_CODE_DATA    (1 << 4)    /**< Code or data segment */
#define GDT_ACCESS_EXEC         (1 << 3)    /**< Executable (code) segment */
#define GDT_ACCESS_DC           (1 << 2)    /**< Direction (data) / Conforming (code) */
#define GDT_ACCESS_RW           (1 << 1)    /**< Readable (code) / Writable (data) */
#define GDT_ACCESS_ACCESSED     (1 << 0)    /**< CPU sets this when segment is accessed */

/* Convenience: kernel/user code and data access bytes */
#define GDT_ACCESS_KCODE    (GDT_ACCESS_PRESENT | GDT_ACCESS_DPL_RING0 | \
                             GDT_ACCESS_CODE_DATA | GDT_ACCESS_EXEC | GDT_ACCESS_RW)
#define GDT_ACCESS_KDATA    (GDT_ACCESS_PRESENT | GDT_ACCESS_DPL_RING0 | \
                             GDT_ACCESS_CODE_DATA | GDT_ACCESS_RW)
#define GDT_ACCESS_UCODE    (GDT_ACCESS_PRESENT | GDT_ACCESS_DPL_RING3 | \
                             GDT_ACCESS_CODE_DATA | GDT_ACCESS_EXEC | GDT_ACCESS_RW)
#define GDT_ACCESS_UDATA    (GDT_ACCESS_PRESENT | GDT_ACCESS_DPL_RING3 | \
                             GDT_ACCESS_CODE_DATA | GDT_ACCESS_RW)
#define GDT_ACCESS_TSS      (GDT_ACCESS_PRESENT | GDT_ACCESS_DPL_RING0 | \
                             0x09)  /* 64-bit TSS (available), type=0x9 */

/* ==========================================================================
 * GDT Flag Nibble (bits [7:4] of the Flags byte, combined with limit[19:16])
 * ========================================================================== */

#define GDT_FLAG_GRANULARITY    (1 << 7)    /**< Limit in 4K pages (vs bytes) */
#define GDT_FLAG_PROTECTED      (1 << 6)    /**< 32-bit protected mode segment */
#define GDT_FLAG_LONG_MODE      (1 << 5)    /**< 64-bit code segment (CS only) */

/* 64-bit code segment flags: L=1 (long mode), G=1 (4K granularity) */
#define GDT_FLAGS_64BIT_CODE    (GDT_FLAG_LONG_MODE | GDT_FLAG_GRANULARITY)
/* Data segment flags: G=1, D/B=1 (32-bit default operand size) */
#define GDT_FLAGS_DATA          (GDT_FLAG_PROTECTED | GDT_FLAG_GRANULARITY)

/* ==========================================================================
 * GDT Entry Structure (8 bytes per normal descriptor)
 *
 * The x86 GDT descriptor format is non-intuitive because of its legacy
 * evolution from 286 → 386 → long mode.
 *
 * Byte layout:
 *   [0-1]  Limit bits [15:0]
 *   [2-4]  Base bits [23:0]
 *   [5]    Access byte
 *   [6]    Flags nibble (high 4 bits) + Limit bits [19:16] (low 4 bits)
 *   [7]    Base bits [31:24]
 * ========================================================================== */

typedef struct {
    uint16_t limit_low;     /**< Segment limit bits [15:0] */
    uint16_t base_low;      /**< Segment base bits [15:0] */
    uint8_t  base_mid;      /**< Segment base bits [23:16] */
    uint8_t  access;        /**< Access byte (type, DPL, present) */
    uint8_t  flags_limit;   /**< Flags [7:4] + Limit [3:0] bits [19:16] */
    uint8_t  base_high;     /**< Segment base bits [31:24] */
} PACKED gdt_entry_t;

/* ==========================================================================
 * TSS Descriptor (16 bytes — double GDT slot)
 *
 * The Task State Segment descriptor in 64-bit mode is 16 bytes because
 * the base address can be 64-bit. It occupies two consecutive GDT slots.
 * ========================================================================== */

typedef struct {
    uint16_t limit_low;
    uint16_t base_low;
    uint8_t  base_mid1;
    uint8_t  access;
    uint8_t  flags_limit;
    uint8_t  base_mid2;
    uint32_t base_high;     /**< Upper 32 bits of base address */
    uint32_t reserved;      /**< Must be zero */
} PACKED tss_descriptor_t;

/* ==========================================================================
 * Task State Segment (TSS)
 *
 * In 64-bit mode, the TSS is primarily used to hold:
 *   - RSP0: kernel stack pointer for ring-0 transitions (syscalls, interrupts)
 *   - RSP1, RSP2: stacks for ring-1 and ring-2 (rarely used in modern OSes)
 *   - IST1-IST7: Interrupt Stack Table entries (for NMI, DF, MCE, etc.)
 *   - I/O Permission Bitmap (IOPB) offset
 * ========================================================================== */

typedef struct {
    uint32_t reserved0;     /**< Reserved (must be zero) */
    uint64_t rsp0;          /**< Ring-0 stack pointer (used on syscall/interrupt) */
    uint64_t rsp1;          /**< Ring-1 stack pointer */
    uint64_t rsp2;          /**< Ring-2 stack pointer */
    uint64_t reserved1;
    uint64_t ist1;          /**< Interrupt Stack Table entry 1 (e.g. NMI stack) */
    uint64_t ist2;          /**< IST entry 2 (e.g. Double Fault stack) */
    uint64_t ist3;          /**< IST entry 3 */
    uint64_t ist4;          /**< IST entry 4 */
    uint64_t ist5;          /**< IST entry 5 */
    uint64_t ist6;          /**< IST entry 6 */
    uint64_t ist7;          /**< IST entry 7 */
    uint64_t reserved2;
    uint16_t reserved3;
    uint16_t iopb_offset;   /**< Offset of I/O permission bitmap from TSS base */
} PACKED tss_t;

/* ==========================================================================
 * GDT Descriptor Register (GDTR)
 *
 * Loaded by the LGDT instruction:
 *   limit: size of GDT in bytes minus 1
 *   base:  64-bit virtual address of the GDT
 * ========================================================================== */

typedef struct {
    uint16_t limit;         /**< GDT size in bytes - 1 */
    uint64_t base;          /**< Virtual address of the GDT */
} PACKED gdtr_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize and load the 64-bit GDT and TSS
 *
 * Sets up the GDT with kernel/user code and data segments plus the TSS.
 * Loads the GDT via LGDT and loads the TSS selector via LTR.
 * This function must be called early in kernel initialization.
 */
void gdt_init(void);

/**
 * @brief Set the kernel stack pointer in the TSS (RSP0)
 *
 * This must be updated on every context switch to point to the top of
 * the current task's kernel stack, so that hardware interrupts and
 * syscalls use the correct kernel stack.
 *
 * @param rsp0 Virtual address of the kernel stack top for the current task
 */
void gdt_set_kernel_stack(uint64_t rsp0);

#endif /* ARCH_X86_64_GDT_H */
