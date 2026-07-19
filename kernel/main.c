/**
 * @file kernel/main.c
 * @brief Kernel main entry point — kernel_main()
 *
 * This function is called by the boot assembly (boot.asm) after
 * the CPU is in 64-bit long mode with an initial stack.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <kernel/log.h>
#include <kernel/panic.h>
#include <drivers/vga.h>
#include <drivers/keyboard.h>
#include <drivers/timer.h>
#include <proc/process.h>
#include <sched/scheduler.h>
#include <kernel/types.h>

/* Declared in init.c */
void kernel_init(uint64_t mb2_phys);

/* ==========================================================================
 * Simple interactive shell (early boot shell — for testing)
 * ========================================================================== */

/**
 * @brief Minimal boot shell — demonstrates keyboard + VGA working together
 *
 * This will be replaced by a proper userspace shell in Stage 7.
 */
static void boot_shell(void)
{
    klog(LOG_INFO, "[SHELL] VoidKernel early boot shell\n");
    klog(LOG_INFO, "[SHELL] Type characters to echo. No commands yet.\n");
    klog(LOG_INFO, "[SHELL] Uptime counter: %lu ms\n", timer_get_ms());

    vga_set_color(VGA_COLOR_LIGHT_GREEN, VGA_COLOR_BLACK);
    klog_raw("voidkernel> ");
    vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK);

    for (;;) {
        char c = keyboard_getc();

        if (c == '\n' || c == '\r') {
            klog_raw("\n");
            vga_set_color(VGA_COLOR_LIGHT_GREEN, VGA_COLOR_BLACK);
            klog_raw("voidkernel> ");
            vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK);
        } else if (c != 0) {
            /* Echo the character */
            char buf[2] = { c, '\0' };
            klog_raw(buf);
        }

        /* Periodic uptime display every ~5 seconds */
        static uint64_t last_uptime = 0;
        uint64_t now = timer_get_ms();
        if (now - last_uptime >= 5000) {
            last_uptime = now;
            klog(LOG_DEBUG, "\n[uptime: %lu ms, ticks: %lu]\n",
                 timer_get_ms(), timer_get_ticks());
            vga_set_color(VGA_COLOR_LIGHT_GREEN, VGA_COLOR_BLACK);
            klog_raw("voidkernel> ");
            vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK);
        }
    }
}

/* ==========================================================================
 * Kernel Main Entry Point
 * ========================================================================== */

/**
 * @brief kernel_main — called from boot.asm after entering 64-bit mode
 *
 * @param mb2_phys  Physical address of Multiboot2 information structure
 *                  (passed via RDI by the boot assembly)
 */
void kernel_main(uint64_t mb2_phys)
{
    /* Initialize all subsystems */
    kernel_init(mb2_phys);

    /* Log final boot info */
    KLOG_INFO("Kernel image: [0x%lx - 0x%lx]",
              (uint64_t)0x100000,
              (uint64_t)0x100000 + 0x200000);  /* Approximate */

    KLOG_INFO("Boot CPU: x86_64, Long Mode active, NX enabled");
    KLOG_INFO("Uptime: %lu ms", timer_get_ms());

    /* Enter the early boot shell */
    boot_shell();

    /* Should never reach here */
    PANIC("kernel_main() returned unexpectedly");
}
