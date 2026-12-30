/** @file Validated Multiboot RGB framebuffer, mapped outside bootstrap RAM. */
#include <drivers/display.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <lib/string.h>
#include <kernel/log.h>
static canvas_t screen;
static boot_framebuffer_t format;
static volatile uint32_t *video;
bool display_init(const boot_framebuffer_t *info)
{
    if (!info || !info->valid) { return false; }
    uint64_t bytes = (uint64_t)info->pitch * info->height;
    uint64_t offset = info->address & (PAGE_SIZE - 1);
    uint64_t span = ALIGN_UP(bytes + offset, PAGE_SIZE);
    uint64_t base = info->address & ~(uint64_t)(PAGE_SIZE - 1);
    for (uint64_t n = 0; n < span; n += PAGE_SIZE) {
        if (vmm_map_page(NULL, 0x40000000ULL + n, base + n,
                         PTE_MMIO | PTE_NO_EXEC) != STATUS_OK) { return false; }
    }
    size_t pages = ALIGN_UP((size_t)info->width * info->height * 4, PAGE_SIZE) / PAGE_SIZE;
    phys_addr_t buffer = pmm_alloc_frames(pages);
    if (!buffer) { return false; }
    screen = (canvas_t){(uint32_t *)buffer, info->width, info->height, info->width};
    format = *info;
    video = (volatile uint32_t *)(0x40000000ULL + offset);
    memset(screen.pixels, 0, pages * PAGE_SIZE);
    KLOG_INFO("VOIDKERNEL:FRAMEBUFFER_OK width=%u height=%u bpp=32", info->width, info->height);
    return true;
}
canvas_t *display_canvas(void) { return video ? &screen : NULL; }
void display_present(void)
{
    if (!video) { return; }
    for (unsigned y = 0; y < screen.height; ++y) {
        volatile uint32_t *row = video + (size_t)y * (format.pitch / 4);
        for (unsigned x = 0; x < screen.width; ++x) {
            uint32_t p = screen.pixels[(size_t)y * screen.width + x];
            row[x] = ((p >> 16) & 255U) << format.red |
                     ((p >> 8) & 255U) << format.green | (p & 255U) << format.blue;
        }
    }
}
