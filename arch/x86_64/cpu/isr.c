/**
 * @file arch/x86_64/cpu/isr.c
 * @brief C-level ISR exception handlers
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <arch/x86_64/isr.h>
#include <arch/x86_64/idt.h>
#include <kernel/panic.h>
#include <kernel/log.h>
#include <lib/stdio.h>
#include <kernel/types.h>
#include <hal/cpu.h>

/* ==========================================================================
 * Exception Names Table
 * ========================================================================== */

const char *exception_names[32] = {
    [0]  = "Divide Error (#DE)",
    [1]  = "Debug Exception (#DB)",
    [2]  = "Non-Maskable Interrupt (NMI)",
    [3]  = "Breakpoint (#BP)",
    [4]  = "Overflow (#OF)",
    [5]  = "Bound Range Exceeded (#BR)",
    [6]  = "Invalid Opcode (#UD)",
    [7]  = "Device Not Available (#NM)",
    [8]  = "Double Fault (#DF)",
    [9]  = "Coprocessor Segment Overrun",
    [10] = "Invalid TSS (#TS)",
    [11] = "Segment Not Present (#NP)",
    [12] = "Stack Segment Fault (#SS)",
    [13] = "General Protection Fault (#GP)",
    [14] = "Page Fault (#PF)",
    [15] = "Reserved",
    [16] = "x87 FPU Exception (#MF)",
    [17] = "Alignment Check (#AC)",
    [18] = "Machine Check (#MC)",
    [19] = "SIMD Floating-Point Exception (#XM)",
    [20] = "Virtualization Exception (#VE)",
    [21] = "Control Protection Exception (#CP)",
    [22] = "Reserved",
    [23] = "Reserved",
    [24] = "Reserved",
    [25] = "Reserved",
    [26] = "Reserved",
    [27] = "Reserved",
    [28] = "Reserved",
    [29] = "Reserved",
    [30] = "Security Exception (#SX)",
    [31] = "Reserved",
};

/* ==========================================================================
 * Exception Handlers
 * ========================================================================== */

/**
 * @brief Default exception handler — panic with register dump
 */
void isr_default_exception(interrupt_frame_t *frame)
{
    uint64_t vec = frame->vector;
    const char *name = (vec < 32) ? exception_names[vec] : "Unknown";

    kernel_panic(frame,
        "Unhandled CPU exception %lu: %s\n"
        "  Error code: 0x%lx\n"
        "  RIP: 0x%lx  CS: 0x%lx\n",
        vec, name,
        frame->error_code,
        frame->rip, frame->cs);
}

/**
 * @brief Page Fault handler
 */
void isr_page_fault(interrupt_frame_t *frame)
{
    uint64_t cr2 = isr_read_cr2();
    uint64_t err = frame->error_code;

    /* Decode error code flags */
    bool present   = (err & (1 << 0)) != 0;   /* P: protection violation vs not-present */
    bool write     = (err & (1 << 1)) != 0;   /* W: write fault */
    bool user      = (err & (1 << 2)) != 0;   /* U: occurred in user mode */
    bool reserved  = (err & (1 << 3)) != 0;   /* R: reserved bit violation */
    bool exec      = (err & (1 << 4)) != 0;   /* I: instruction fetch */

    /* TODO Stage 6: Demand paging — attempt to resolve by allocating a frame
     *   if (!present && is_valid_user_region(cr2)) {
     *       allocate_and_map_page(cr2);
     *       return;   // Resume execution
     *   }
     */

    kernel_panic(frame,
        "Page Fault at virtual address 0x%lx\n"
        "  Cause: %s %s from %s%s%s\n"
        "  Error code: 0x%lx\n"
        "  RIP: 0x%lx",
        cr2,
        write    ? "write to"     : "read from",
        present  ? "(protection)" : "(not present)",
        user     ? "user mode"    : "kernel mode",
        exec     ? ", instruction fetch" : "",
        reserved ? ", reserved bit"      : "",
        err,
        frame->rip);
}

/**
 * @brief Double Fault handler — always fatal, executes on dedicated IST stack
 */
void isr_double_fault(interrupt_frame_t *frame)
{
    kernel_panic(frame,
        "Double Fault (#DF) — CPU cannot handle nested exception\n"
        "  This is usually caused by a corrupted kernel stack or\n"
        "  an exception occurring during another exception handler.\n"
        "  Error code: 0x%lx (always 0 for DF)\n"
        "  RIP at fault: 0x%lx",
        frame->error_code,
        frame->rip);
}

/**
 * @brief General Protection Fault handler
 */
void isr_general_protection(interrupt_frame_t *frame)
{
    uint64_t err = frame->error_code;

    /* The error code encodes the selector that caused the fault (if any) */
    bool external   = (err & 1) != 0;
    uint8_t tbl     = (uint8_t)((err >> 1) & 0x3);   /* 0=GDT, 1=IDT, 2=LDT, 3=IDT */
    uint16_t index  = (uint16_t)(err >> 3);

    const char *tbl_name = (tbl == 0) ? "GDT" :
                           (tbl == 1) ? "IDT" :
                           (tbl == 2) ? "LDT" : "IDT";

    if (err != 0) {
        kernel_panic(frame,
            "General Protection Fault (#GP)\n"
            "  Selector: index=%u, table=%s, external=%s\n"
            "  Error code: 0x%lx\n"
            "  RIP: 0x%lx",
            index, tbl_name, external ? "yes" : "no",
            err, frame->rip);
    } else {
        kernel_panic(frame,
            "General Protection Fault (#GP)\n"
            "  No specific selector (null descriptor, privilege violation,\n"
            "  or segment limit exceeded)\n"
            "  RIP: 0x%lx",
            frame->rip);
    }
}

/**
 * @brief Breakpoint (INT3) handler
 *
 * In the future, this will notify the kernel debugger.
 * For now, log the breakpoint and continue execution.
 */
void isr_breakpoint(interrupt_frame_t *frame)
{
    /* RIP points to instruction AFTER INT3 (INT3 is a 1-byte instruction) */
    KLOG_WARN("Breakpoint hit at RIP=0x%lx (returning)", frame->rip - 1);
    /* Do NOT panic — allow execution to continue */
}

/* ==========================================================================
 * Handler Installation
 * ========================================================================== */

/**
 * @brief Install C-level handlers for key exceptions
 */
void isr_install_handlers(void)
{
    /* Breakpoint — non-fatal, returns */
    idt_register_handler(EXCEPTION_BP,  isr_breakpoint);

    /* Page Fault — may be recoverable (demand paging) */
    idt_register_handler(EXCEPTION_PF,  isr_page_fault);

    /* Double Fault — always fatal, uses IST2 */
    idt_register_handler(EXCEPTION_DF,  isr_double_fault);

    /* General Protection Fault — always fatal */
    idt_register_handler(EXCEPTION_GP,  isr_general_protection);

    /* All other exceptions: install generic handler */
    for (uint8_t v = 0; v < 32; v++) {
        if (v == EXCEPTION_BP || v == EXCEPTION_PF ||
            v == EXCEPTION_DF || v == EXCEPTION_GP) {
            continue;   /* Already registered above */
        }
        idt_register_handler(v, isr_default_exception);
    }
}
