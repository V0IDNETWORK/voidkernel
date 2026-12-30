/**
 * @file include/arch/x86_64/idt.h
 * @brief Interrupt Descriptor Table (IDT) definitions for x86_64
 *
 * The IDT maps interrupt/exception vectors (0-255) to handler functions.
 * When the CPU receives an interrupt or exception, it:
 *   1. Looks up the vector number in the IDT
 *   2. Reads the gate descriptor
 *   3. Switches to the specified privilege level (ring 0 for kernel)
 *   4. Optionally switches stacks (using IST from TSS)
 *   5. Pushes an error frame onto the stack
 *   6. Jumps to the handler address in the gate descriptor
 *
 * IDT Layout:
 *   Vectors   0 -  31: CPU exceptions (DE, NMI, BP, OF, UD, NM, DF, TS, ...)
 *   Vectors  32 - 47:  Hardware IRQs (remapped PIC: IRQ0=32, IRQ7=39, IRQ8=40)
 *   Vectors  48 - 255: Available for software interrupts
 *   Vector  0x80 (128): Syscall interrupt (legacy int 0x80 interface)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef ARCH_X86_64_IDT_H
#define ARCH_X86_64_IDT_H

#include <kernel/types.h>

/* ==========================================================================
 * CPU Exception Vectors (Intel reserved: 0-31)
 * ========================================================================== */

#define EXCEPTION_DE    0   /**< Divide Error */
#define EXCEPTION_DB    1   /**< Debug Exception */
#define EXCEPTION_NMI   2   /**< Non-Maskable Interrupt */
#define EXCEPTION_BP    3   /**< Breakpoint (INT3) */
#define EXCEPTION_OF    4   /**< Overflow (INTO) */
#define EXCEPTION_BR    5   /**< Bound Range Exceeded */
#define EXCEPTION_UD    6   /**< Invalid Opcode */
#define EXCEPTION_NM    7   /**< Device Not Available (FPU/SSE) */
#define EXCEPTION_DF    8   /**< Double Fault */
#define EXCEPTION_TS    10  /**< Invalid TSS */
#define EXCEPTION_NP    11  /**< Segment Not Present */
#define EXCEPTION_SS    12  /**< Stack Segment Fault */
#define EXCEPTION_GP    13  /**< General Protection Fault */
#define EXCEPTION_PF    14  /**< Page Fault */
#define EXCEPTION_MF    16  /**< x87 Floating Point Exception */
#define EXCEPTION_AC    17  /**< Alignment Check */
#define EXCEPTION_MC    18  /**< Machine Check */
#define EXCEPTION_XM    19  /**< SIMD Floating Point Exception */
#define EXCEPTION_VE    20  /**< Virtualization Exception */
#define EXCEPTION_CP    21  /**< Control Protection Exception */

/* ==========================================================================
 * Hardware IRQ Vectors (PIC remapped to 32-47)
 * ========================================================================== */

#define IRQ_BASE        32  /**< First IRQ vector (IRQ0 → INT 32) */
#define IRQ_COUNT       16  /**< 16 IRQ lines (two 8259A PICs) */

#define IRQ_TIMER       (IRQ_BASE + 0)  /**< PIT timer (IRQ0) */
#define IRQ_KEYBOARD    (IRQ_BASE + 1)  /**< PS/2 keyboard (IRQ1) */
#define IRQ_CASCADE     (IRQ_BASE + 2)  /**< PIC cascade (internal) */
#define IRQ_COM2        (IRQ_BASE + 3)  /**< Serial COM2 (IRQ3) */
#define IRQ_COM1        (IRQ_BASE + 4)  /**< Serial COM1 (IRQ4) */
#define IRQ_LPT2        (IRQ_BASE + 5)  /**< LPT2 printer (IRQ5) */
#define IRQ_FLOPPY      (IRQ_BASE + 6)  /**< Floppy disk (IRQ6) */
#define IRQ_LPT1        (IRQ_BASE + 7)  /**< LPT1 printer/spurious (IRQ7) */
#define IRQ_RTC         (IRQ_BASE + 8)  /**< Real Time Clock (IRQ8) */
#define IRQ_MOUSE       (IRQ_BASE + 12) /**< PS/2 mouse (IRQ12) */
#define IRQ_FPU         (IRQ_BASE + 13) /**< FPU error (IRQ13) */
#define IRQ_ATA_PRIMARY (IRQ_BASE + 14) /**< ATA primary (IRQ14) */
#define IRQ_ATA_SECOND  (IRQ_BASE + 15) /**< ATA secondary (IRQ15) */

/** Software syscall vector (legacy int 0x80) */
#define SYSCALL_VECTOR  0x80

/* ==========================================================================
 * IDT Gate Types
 * ========================================================================== */

#define IDT_GATE_TYPE_INTERRUPT 0xE /**< Interrupt gate: clears IF on entry */
#define IDT_GATE_TYPE_TRAP      0xF /**< Trap gate: does NOT clear IF */

/* ==========================================================================
 * IDT Gate Descriptor (8 bytes per entry)
 *
 * The x86_64 IDT descriptor format:
 *
 *   Bits [15:0]   — Handler address bits [15:0]
 *   Bits [31:16]  — Code segment selector (CS)
 *   Bits [34:32]  — IST index (0 = legacy stack, 1-7 = IST entry from TSS)
 *   Bits [39:35]  — Reserved (must be zero)
 *   Bits [43:40]  — Gate type (0xE = interrupt, 0xF = trap)
 *   Bit  [44]     — Must be zero for interrupt/trap gates
 *   Bits [46:45]  — DPL (ring level for software INT — use 3 for INT 0x80)
 *   Bit  [47]     — Present flag
 *   Bits [63:48]  — Handler address bits [31:16]
 *   Bits [95:64]  — Handler address bits [63:32]
 *   Bits [127:96] — Reserved (must be zero)
 * ========================================================================== */

typedef struct {
    uint16_t offset_low;    /**< Handler address bits [15:0] */
    uint16_t selector;      /**< Code segment selector (GDT_SELECTOR_KCODE) */
    uint8_t  ist;           /**< IST index [2:0], bits [7:3] reserved (0) */
    uint8_t  type_attr;     /**< Gate type | DPL | Present */
    uint16_t offset_mid;    /**< Handler address bits [31:16] */
    uint32_t offset_high;   /**< Handler address bits [63:32] */
    uint32_t reserved;      /**< Reserved, must be zero */
} PACKED idt_gate_t;

/* ==========================================================================
 * IDT Descriptor Register (IDTR)
 * ========================================================================== */

typedef struct {
    uint16_t limit;         /**< IDT size in bytes - 1 */
    uint64_t base;          /**< Virtual address of the IDT */
} PACKED idtr_t;

/* ==========================================================================
 * Interrupt Frame — CPU-pushed register state
 *
 * When an interrupt or exception occurs, the CPU automatically pushes
 * this frame onto the stack BEFORE jumping to the ISR handler.
 *
 * For exceptions with error codes (GP, PF, DF, etc.), the error code
 * is pushed between the return address and the CS/SS values.
 *
 * Our ISR stubs (in isr.asm) push a dummy error code (0) for exceptions
 * that don't have one, and also push all general-purpose registers.
 * ========================================================================== */

typedef struct {
    /* General-purpose registers (pushed by ISR stub in isr.asm) */
    uint64_t r15;
    uint64_t r14;
    uint64_t r13;
    uint64_t r12;
    uint64_t r11;
    uint64_t r10;
    uint64_t r9;
    uint64_t r8;
    uint64_t rsi;
    uint64_t rdi;
    uint64_t rbp;
    uint64_t rdx;
    uint64_t rcx;
    uint64_t rbx;
    uint64_t rax;

    /* Vector number and error code (pushed by ISR stub) */
    uint64_t vector;        /**< Interrupt vector number (0-255) */
    uint64_t error_code;    /**< Error code (0 for exceptions without one) */

    /* CPU-pushed interrupt frame */
    uint64_t rip;           /**< Return address */
    uint64_t cs;            /**< Code segment at time of interrupt */
    uint64_t rflags;        /**< RFLAGS at time of interrupt */
    uint64_t rsp;           /**< Stack pointer (pushed if privilege change) */
    uint64_t ss;            /**< Stack segment (pushed if privilege change) */
} PACKED interrupt_frame_t;

/* ==========================================================================
 * IST (Interrupt Stack Table) Assignments
 *
 * Critical exceptions use dedicated stacks to avoid stack corruption
 * (e.g., if RSP itself is corrupt when the fault occurs).
 * ========================================================================== */

#define IST_NONE    0   /**< Use current stack (or RSP0 from TSS on ring change) */
#define IST_NMI     1   /**< Dedicated NMI stack */
#define IST_DF      2   /**< Dedicated Double Fault stack */
#define IST_MCE     3   /**< Machine Check stack */

/* ==========================================================================
 * Public API
 * ========================================================================== */

/** Type for C-level interrupt handlers */
typedef void (*interrupt_handler_t)(interrupt_frame_t *frame);

/**
 * @brief Initialize the IDT with all 256 entries
 *
 * Sets up:
 *   - CPU exception handlers (vectors 0-31)
 *   - PIC IRQ handlers (vectors 32-47, after PIC remapping)
 *   - Syscall gate (vector 0x80)
 *   - Spurious interrupt handler (vector 255)
 *
 * Loads the IDT via LIDT and enables hardware interrupts (STI).
 */
void idt_init(void);
uint64_t interrupt_count(unsigned vector);

/**
 * @brief Register a C-level handler for a specific interrupt vector
 *
 * The handler will be called with a pointer to the interrupt frame.
 * Up to one C handler per vector (the latest registration wins).
 *
 * @param vector   Interrupt vector number (0-255)
 * @param handler  C function to call when this interrupt fires
 */
void idt_register_handler(uint8_t vector, interrupt_handler_t handler);

/**
 * @brief Master interrupt dispatcher — called by all ISR stubs in isr.asm
 *
 * This function dispatches to the appropriate C handler based on the vector
 * number in the interrupt frame, or invokes the default handler.
 *
 * @param frame  Pointer to the interrupt frame on the stack
 */
void interrupt_dispatch(interrupt_frame_t *frame);

#endif /* ARCH_X86_64_IDT_H */
