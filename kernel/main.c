/** @file Kernel entry and executable bootstrap invariants. */
#include <kernel/init.h>
#include <kernel/log.h>
#include <kernel/panic.h>
#include <hal/cpu.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <drivers/timer.h>
#include <drivers/keyboard.h>

NORETURN void kernel_main(uint64_t boot_data)
{
    kernel_init(boot_data);
    pmm_stats_t before, after;
    pmm_get_stats(&before);
    phys_addr_t frame = pmm_alloc_frames(2);
    ASSERT(frame != 0 && frame + 2 * PAGE_SIZE <= PMM_BOOTSTRAP_LIMIT);
    volatile uint64_t *probe = (volatile uint64_t *)frame;
    probe[0] = 0x564F49444B45524EULL;
    probe[PAGE_SIZE / sizeof(uint64_t)] = ~probe[0];
    ASSERT(probe[0] == 0x564F49444B45524EULL);
    ASSERT(probe[PAGE_SIZE / sizeof(uint64_t)] == ~probe[0]);
    pmm_free_frames(frame, 2);
    pmm_get_stats(&after);
    ASSERT(before.free_frames == after.free_frames);
    KLOG_INFO("VOIDKERNEL:PMM_OK");
    ASSERT(vmm_map_page(NULL, 0x200000, frame, PTE_KERNEL_RW) == STATUS_BUSY);
    ASSERT(vmm_unmap_page(NULL, 0x100000) == STATUS_NOT_IMPL);
    phys_addr_t translation = 0;
    ASSERT(vmm_query(NULL, 0x102345, &translation, NULL) == STATUS_OK);
    ASSERT(translation == 0x102345);
    KLOG_INFO("VOIDKERNEL:VMM_GUARDS_OK");
    __asm__ volatile("int3");
    KLOG_INFO("VOIDKERNEL:EXCEPTION_OK");
    while (timer_get_ticks() < 3) { cpu_halt(); }
    KLOG_INFO("VOIDKERNEL:TIMER_OK ticks=%lu", timer_get_ticks());
    klog_raw("VOIDKERNEL:IDLE_READY\nvoidkernel> ");
    for (;;) {
        char c = keyboard_getc();
        char echo[] = {c, 0};
        klog_raw(echo);
        if (c == '\n') { klog_raw("voidkernel> "); }
    }
}
