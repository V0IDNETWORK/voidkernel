/**
 * @file kernel/panic.c
 * @brief Kernel panic — fatal error handler
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <kernel/panic.h>
#include <hal/cpu.h>
#include <kernel/log.h>
#include <lib/stdio.h>
#include <drivers/vga.h>
#include <drivers/serial.h>

/**
 * @brief Print a divider line to mark the panic output
 */
static void print_divider(void)
{
    klog_raw("============================================================\n");
}

/**
 * @brief Dump the register state from an interrupt frame
 */
static void dump_registers(interrupt_frame_t *frame)
{
    if (frame == NULL) return;

    klog_raw("\n--- REGISTER DUMP ---\n");
    kprintf("  RAX=%016lx  RBX=%016lx\n", frame->rax, frame->rbx);
    kprintf("  RCX=%016lx  RDX=%016lx\n", frame->rcx, frame->rdx);
    kprintf("  RSI=%016lx  RDI=%016lx\n", frame->rsi, frame->rdi);
    kprintf("  RBP=%016lx  RSP=%016lx\n", frame->rbp, frame->rsp);
    kprintf("  R8 =%016lx  R9 =%016lx\n", frame->r8,  frame->r9);
    kprintf("  R10=%016lx  R11=%016lx\n", frame->r10, frame->r11);
    kprintf("  R12=%016lx  R13=%016lx\n", frame->r12, frame->r13);
    kprintf("  R14=%016lx  R15=%016lx\n", frame->r14, frame->r15);
    kprintf("  RIP=%016lx  CS =%016lx\n", frame->rip, frame->cs);
    kprintf("  RFLAGS=%016lx\n",           frame->rflags);
    kprintf("  VECTOR=%lu  ERROR=%lu\n",   frame->vector, frame->error_code);
}

/**
 * @brief Trigger a kernel panic — halts the system
 */
NORETURN void kernel_panic(interrupt_frame_t *frame, const char *fmt, ...)
{
    /* Disable interrupts immediately */
    cpu_disable_interrupts();

    /* Switch to panic colors */
    vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_RED);

    print_divider();
    klog_raw("                   *** KERNEL PANIC ***\n");
    klog_raw("         VoidKernel has encountered a fatal error.\n");
    klog_raw("             The system cannot continue safely.\n");
    print_divider();
    klog_raw("\n");

    /* Print the panic message */
    __builtin_va_list args;
    __builtin_va_start(args, fmt);
    kvprintf(fmt, args);
    __builtin_va_end(args);
    klog_raw("\n");

    /* Dump registers if we have a frame */
    dump_registers(frame);

    klog_raw("\n");
    print_divider();
    klog_raw("System halted. Please report this bug.\n");
    klog_raw("  GitHub: https://github.com/V0IDNETWORK\n");
    klog_raw("  Email:  ilianothingg@gmail.com\n");
    print_divider();

    /* Halt forever */
    for (;;) {
        cpu_disable_interrupts();
        cpu_halt();
    }

    UNREACHABLE();
}
