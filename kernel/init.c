/** @file Validated single-CPU x86 bootstrap. Copyright V0IDNETWORK. MIT. */
#include <kernel/init.h>
#include <kernel/log.h>
#include <kernel/panic.h>
#include <boot/info.h>
#include <hal/cpu.h>
#include <arch/x86_64/gdt.h>
#include <arch/x86_64/idt.h>
#include <arch/x86_64/isr.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <drivers/serial.h>
#include <drivers/vga.h>
#include <drivers/timer.h>
#include <drivers/keyboard.h>
#include <drivers/display.h>
#include <drivers/mouse.h>
#include <kernel/desktop.h>
#include <mm/heap.h>
#include <fs/ramfs.h>
#include <proc/user.h>
#include <drivers/pci.h>
extern uint8_t __kernel_start[], __kernel_end[];
static boot_info_t boot_info;

void kernel_init(uint64_t boot_data)
{
    cpu_disable_interrupts();
    if (serial_init(COM1_BASE) != STATUS_OK) {
        for (;;) { cpu_halt(); }
    }
    log_init(LOG_DEBUG);
    klog_raw("VOIDKERNEL:EARLY arch=x86_64\n");
    gdt_init();
    idt_init();
    isr_install_handlers();
    if (!IS_ALIGNED(boot_data, 8) || boot_data < PAGE_SIZE ||
        boot_data > PMM_BOOTSTRAP_LIMIT - 8) { PANIC("Invalid boot pointer"); }
    status_t status = boot_parse_multiboot2((const void *)boot_data,
                                           PMM_BOOTSTRAP_LIMIT - boot_data, &boot_info);
    if (status != STATUS_OK) { PANIC("Invalid Multiboot2 information: %d", status); }
    if (boot_info.text_console) { vga_init(); }
    if (boot_reserve(&boot_info, 0, 0x100000) != STATUS_OK ||
        boot_reserve(&boot_info, (uint64_t)__kernel_start,
                     (uint64_t)__kernel_end - (uint64_t)__kernel_start) != STATUS_OK ||
        boot_reserve(&boot_info, boot_data, boot_info.source_bytes) != STATUS_OK) {
        PANIC("Boot reservation capacity exceeded");
    }
    status = pmm_init(&boot_info, PMM_BOOTSTRAP_LIMIT);
    if (status != STATUS_OK) { PANIC("No safe bootstrap RAM: %d", status); }
    vmm_init(); /* Adopts existing supervisor-only identity map; not isolation. */
    phys_addr_t heap = pmm_alloc_frames(1024);
    if (!heap || heap_init((void *)heap, 1024 * PAGE_SIZE) != STATUS_OK) { PANIC("Cannot initialize heap"); }
    ramfs_init();
    user_runtime_init();
    pci_scan();
    KLOG_INFO("VOIDKERNEL:PCI_OK devices=%lu", (uint64_t)pci_count());
    if (display_init(&boot_info.framebuffer)) { desktop_splash(); }
    pmm_stats_t stats;
    pmm_get_stats(&stats);
    KLOG_INFO("PMM usable=%lu KiB free=%lu KiB mapped_limit=%lu MiB",
              stats.total_bytes / 1024, stats.free_bytes / 1024,
              (uint64_t)PMM_BOOTSTRAP_LIMIT / (1024 * 1024));
    KLOG_INFO("Kernel physical=[%lx,%lx) bytes=%lu", (uint64_t)__kernel_start,
              (uint64_t)__kernel_end, (uint64_t)__kernel_end - (uint64_t)__kernel_start);
    timer_init(); /* Sole owner of IRQ0. Scheduler prototype is not activated. */
    keyboard_init();
    canvas_t *screen = display_canvas();
    bool pointer = screen && mouse_init(screen->width, screen->height);
    KLOG_INFO("VOIDKERNEL:MOUSE_%s", pointer ? "READY" : "UNAVAILABLE");
    KLOG_INFO("VOIDKERNEL:BOOT_READY arch=x86_64 firmware=%s",
              boot_info.efi ? "UEFI" : "BIOS");
    cpu_enable_interrupts();
}

const boot_info_t *kernel_boot_info(void) { return &boot_info; }
