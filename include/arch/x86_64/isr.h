/**
 * @file include/arch/x86_64/isr.h
 * @brief ISR (Interrupt Service Routine) interface declarations
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef ARCH_X86_64_ISR_H
#define ARCH_X86_64_ISR_H

#include <arch/x86_64/idt.h>
#include <kernel/types.h>

/* ==========================================================================
 * Exception Names (for panic messages)
 * ========================================================================== */

/** Human-readable names for CPU exception vectors 0-31 */
extern const char *exception_names[32];

/* ==========================================================================
 * Exception-Specific Handlers
 *
 * These can be registered via idt_register_handler() to handle specific
 * exceptions beyond the generic panic. For example, the VMM registers
 * a Page Fault handler to implement demand paging.
 * ========================================================================== */

/**
 * @brief Default exception handler — triggers kernel panic
 *
 * Installed for all unhandled CPU exceptions.
 * Prints the exception name, error code, and register dump.
 *
 * @param frame  Interrupt frame
 */
void isr_default_exception(interrupt_frame_t *frame);

/**
 * @brief Page Fault (#PF) handler — used by VMM for demand paging
 *
 * The faulting virtual address is in CR2.
 * Error code bits:
 *   Bit 0 (P)  — 0=not-present fault, 1=protection violation
 *   Bit 1 (W)  — 0=read fault, 1=write fault
 *   Bit 2 (U)  — 0=kernel mode fault, 1=user mode fault
 *   Bit 3 (R)  — reserved bit violation
 *   Bit 4 (I)  — 0=data fault, 1=instruction fetch fault
 *
 * @param frame  Interrupt frame (frame->error_code contains PF error code)
 */
void isr_page_fault(interrupt_frame_t *frame);

/**
 * @brief Double Fault (#DF) handler — always fatal
 *
 * A double fault occurs when the CPU cannot handle an exception.
 * This always results in a kernel panic. Uses IST2 (dedicated stack)
 * so it executes safely even if the kernel stack is corrupted.
 *
 * @param frame  Interrupt frame
 */
void isr_double_fault(interrupt_frame_t *frame);

/**
 * @brief General Protection Fault (#GP) handler
 *
 * The GPF is the "catch-all" protection exception. Causes include:
 * - Segment violations
 * - Privilege violations
 * - Null segment selector use
 * - I/O port access without permission
 *
 * @param frame  Interrupt frame (error_code = segment selector or 0)
 */
void isr_general_protection(interrupt_frame_t *frame);

/**
 * @brief Breakpoint (#BP) handler — INT3 instruction
 *
 * Used by the kernel debugger and assertion mechanisms.
 * Does NOT panic by default; instead notifies the debugger.
 *
 * @param frame  Interrupt frame (RIP points to instruction after INT3)
 */
void isr_breakpoint(interrupt_frame_t *frame);

/**
 * @brief Install all ISR-level exception handlers
 *
 * Called during idt_init() after the IDT is loaded.
 * Registers C-level handlers for commonly-needed exceptions.
 */
void isr_install_handlers(void);

/**
 * @brief Read the CR2 register (faulting virtual address for #PF)
 *
 * @return Current value of CR2
 */
static inline uint64_t isr_read_cr2(void)
{
    uint64_t cr2;
    __asm__ volatile("mov %%cr2, %0" : "=r"(cr2));
    return cr2;
}

#endif /* ARCH_X86_64_ISR_H */
