/**
 * @file kernel/init.c
 * @brief Kernel subsystem initialization sequence
 *
 * Controls the order in which all kernel subsystems are brought online.
 * The ordering is critical — some subsystems depend on others being ready.
 *
 * Initialization order:
 *   1.  Serial driver  — output channel for all subsequent messages
 *   2.  VGA driver     — visual output
 *   3.  Logging        — structured log output
 *   4.  GDT            — 64-bit segment descriptors + TSS
 *   5.  IDT + ISRs     — interrupt handling infrastructure
 *   6.  PMM            — physical memory management
 *   7.  VMM            — virtual memory / paging
 *   8.  Timer (PIT)    — system clock, tick counter
 *   9.  Keyboard       — PS/2 keyboard input
 *   10. VFS            — virtual filesystem
 *   11. Process mgr    — process control blocks
 *   12. Scheduler      — CPU scheduling
 *   13. Syscall layer  — user-kernel interface
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <kernel/log.h>
#include <kernel/panic.h>
#include <arch/x86_64/gdt.h>
#include <arch/x86_64/idt.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <drivers/serial.h>
#include <drivers/vga.h>
#include <drivers/timer.h>
#include <drivers/keyboard.h>
#include <fs/vfs.h>
#include <proc/process.h>
#include <sched/scheduler.h>
#include <sys/syscall.h>
#include <kernel/types.h>

/* ==========================================================================
 * Internal: Print a banner on boot
 * ========================================================================== */

static void print_boot_banner(void)
{
    vga_set_color(VGA_COLOR_LIGHT_CYAN, VGA_COLOR_BLACK);
    klog_raw(
        "\n"
        "  ██╗   ██╗ ██████╗ ██╗██████╗ ██╗  ██╗███████╗██████╗ ███╗   ██╗███████╗██╗\n"
        "  ██║   ██║██╔═══██╗██║██╔══██╗██║ ██╔╝██╔════╝██╔══██╗████╗  ██║██╔════╝██║\n"
        "  ██║   ██║██║   ██║██║██║  ██║█████╔╝ █████╗  ██████╔╝██╔██╗ ██║█████╗  ██║\n"
        "  ╚██╗ ██╔╝██║   ██║██║██║  ██║██╔═██╗ ██╔══╝  ██╔══██╗██║╚██╗██║██╔══╝  ██║\n"
        "   ╚████╔╝ ╚██████╔╝██║██████╔╝██║  ██╗███████╗██║  ██║██║ ╚████║███████╗███████╗\n"
        "    ╚═══╝   ╚═════╝ ╚═╝╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝╚══════╝\n"
        "\n"
    );
    vga_set_color(VGA_COLOR_DARK_GREY, VGA_COLOR_BLACK);
    klog_raw("  x86_64 Kernel  |  Stage 1: Foundation  |  V0IDNETWORK x AI\n");
    klog_raw("  https://github.com/V0IDNETWORK  |  https://voidnetwork.ir\n");
    klog_raw("\n");
    vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK);
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize all kernel subsystems in dependency order
 *
 * @param mb2_phys  Physical address of Multiboot2 info structure
 */
void kernel_init(uint64_t mb2_phys)
{
    /* ------------------------------------------------------------------
     * Stage 1: Serial port — must be first (no other output yet)
     * ------------------------------------------------------------------ */
    status_t serial_ok = serial_init(COM1_BASE);
    (void)serial_ok;   /* Non-fatal if COM1 not present (e.g., headless QEMU) */

    /* ------------------------------------------------------------------
     * Stage 2: VGA text mode
     * ------------------------------------------------------------------ */
    vga_init();

    /* ------------------------------------------------------------------
     * Stage 3: Logging subsystem
     * ------------------------------------------------------------------ */
    log_init(LOG_DEBUG);

    /* Print the boot banner */
    print_boot_banner();

    /* ------------------------------------------------------------------
     * Stage 4: GDT — reload segment descriptors, set up TSS
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing GDT...");
    gdt_init();
    KLOG_OK("GDT loaded (kernel/user code+data, TSS)");

    /* ------------------------------------------------------------------
     * Stage 5: IDT + ISRs + PIC remapping
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing IDT...");
    idt_init();
    KLOG_OK("IDT loaded, PIC remapped (IRQ→INT 32-47)");

    /* ------------------------------------------------------------------
     * Stage 6: Physical Memory Manager
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing PMM...");
    pmm_init(mb2_phys);

    pmm_stats_t pmm_stats;
    pmm_get_stats(&pmm_stats);
    KLOG_OK("PMM initialized: %lu MiB total, %lu MiB free",
            pmm_stats.total_bytes  / (1024 * 1024),
            pmm_stats.free_bytes   / (1024 * 1024));

    /* ------------------------------------------------------------------
     * Stage 7: Virtual Memory Manager
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing VMM...");
    vmm_init();
    KLOG_OK("VMM initialized, NX bit enabled");

    /* ------------------------------------------------------------------
     * Stage 8: PIT Timer
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing PIT timer at %d Hz...", TIMER_HZ);
    timer_init();
    KLOG_OK("PIT timer initialized (%d ms tick interval)", 1000 / TIMER_HZ);

    /* ------------------------------------------------------------------
     * Stage 9: PS/2 Keyboard
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing PS/2 keyboard...");
    keyboard_init();
    KLOG_OK("Keyboard driver ready");

    /* ------------------------------------------------------------------
     * Stage 10: Enable interrupts
     * (Done after all handlers are registered)
     * ------------------------------------------------------------------ */
    KLOG_INFO("Enabling hardware interrupts...");
    cpu_enable_interrupts();
    KLOG_OK("Interrupts enabled");

    /* ------------------------------------------------------------------
     * Stage 11: Virtual Filesystem
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing VFS...");
    vfs_init();
    KLOG_OK("VFS initialized");

    /* ------------------------------------------------------------------
     * Stage 12: Process Manager
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing process manager...");
    proc_init();
    KLOG_OK("Process manager initialized (idle PID=0 created)");

    /* ------------------------------------------------------------------
     * Stage 13: Scheduler
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing scheduler...");
    sched_init();
    KLOG_OK("Scheduler initialized (round-robin, %d tick slice)",
            SCHED_TIME_SLICE_DEFAULT);

    /* ------------------------------------------------------------------
     * Stage 14: Syscall layer
     * ------------------------------------------------------------------ */
    KLOG_INFO("Initializing syscall layer...");
    syscall_init();
    KLOG_OK("Syscall layer ready (INT 0x80, %d handlers)", SYSCALL_MAX);

    /* ------------------------------------------------------------------
     * Done — print summary
     * ------------------------------------------------------------------ */
    vga_set_color(VGA_COLOR_LIGHT_GREEN, VGA_COLOR_BLACK);
    klog_raw("\n========================================\n");
    klog_raw("  VoidKernel Stage 1 boot complete!\n");
    klog_raw("========================================\n\n");
    vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK);
}
