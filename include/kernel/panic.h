/**
 * @file include/kernel/panic.h
 * @brief Kernel panic interface
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef KERNEL_PANIC_H
#define KERNEL_PANIC_H

#include <kernel/types.h>
#include <arch/x86_64/idt.h>

/**
 * @brief Trigger a kernel panic — non-recoverable fatal error
 *
 * Prints the message, dumps registers if a frame is available,
 * disables interrupts, and halts the CPU.
 *
 * @param frame  Interrupt frame (may be NULL if called outside ISR)
 * @param fmt    printf-style message
 * @param ...    Format arguments
 */
NORETURN void kernel_panic(interrupt_frame_t *frame, const char *fmt, ...);

/** Convenience macro — includes function name and line */
#define PANIC(fmt, ...) \
    kernel_panic(NULL, "PANIC at %s:%d: " fmt, __func__, __LINE__, ##__VA_ARGS__)

/** Panic macro with interrupt frame */
#define PANIC_FRAME(frame, fmt, ...) \
    kernel_panic(frame, "PANIC at %s:%d: " fmt, __func__, __LINE__, ##__VA_ARGS__)

/** Assertion — panics if condition is false */
#define ASSERT(cond) \
    do { if (!(cond)) PANIC("Assertion failed: " #cond); } while(0)

#endif /* KERNEL_PANIC_H */
