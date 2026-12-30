/** @file Physical allocator over normalized RAM. Copyright V0IDNETWORK. MIT. */
#include <mm/pmm.h>
#include <hal/cpu.h>
#include <lib/string.h>
#define MAX_FRAMES (PMM_BOOTSTRAP_LIMIT / PAGE_SIZE)
#define BITMAP_BYTES (MAX_FRAMES / 8)
/* Eligibility is separate from allocation ownership: reserved RAM cannot be freed. */
static uint8_t eligible[BITMAP_BYTES];
static uint8_t allocated[BITMAP_BYTES];
static uint64_t frame_limit, usable_count, free_count;
static bool bit(const uint8_t *map, uint64_t frame)
{
    return (map[frame / 8] & (1U << (frame % 8))) != 0;
}
static void set(uint8_t *map, uint64_t frame, bool value)
{
    uint8_t mask = (uint8_t)(1U << (frame % 8));
    if (value) { map[frame / 8] |= mask; }
    else { map[frame / 8] &= (uint8_t)~mask; }
}
static void mark_region(const boot_region_t *region, bool available, uint64_t ceiling)
{
    if (region->base >= ceiling) { return; }
    uint64_t end = MIN(region->base + region->length, ceiling);
    uint64_t first = region->base / PAGE_SIZE;
    uint64_t last = end / PAGE_SIZE;
    if (available) {
        if (region->base % PAGE_SIZE) { ++first; }
    } else if (end % PAGE_SIZE) { ++last; }
    for (uint64_t frame = first; frame < last; ++frame) {
        set(eligible, frame, available);
    }
}

status_t pmm_init(const boot_info_t *info, uint64_t mapped_limit)
{
    /* Reinitialization while frames are live is not supported. Boot-only API. */
    frame_limit = usable_count = free_count = 0;
    memset(eligible, 0, sizeof(eligible));
    memset(allocated, 0, sizeof(allocated));
    if (!info || !info->region_count || info->region_count > BOOT_MAX_REGIONS ||
        info->reserved_count > BOOT_MAX_RESERVED || mapped_limit < PAGE_SIZE) {
        return STATUS_INVALID;
    }
    uint64_t ceiling = ALIGN_DOWN(MIN(mapped_limit, PMM_BOOTSTRAP_LIMIT), PAGE_SIZE);
    for (size_t i = 0; i < info->region_count + info->reserved_count; ++i) {
        const boot_region_t *region = i < info->region_count ? &info->regions[i] :
                                      &info->reserved[i - info->region_count];
        if (!region->length || region->base > UINT64_MAX - region->length) {
            return STATUS_INVALID;
        }
    }
    for (size_t i = 0; i < info->region_count; ++i) {
        if (info->regions[i].type == BOOT_MEMORY_AVAILABLE) {
            mark_region(&info->regions[i], true, ceiling);
        }
    }
    /* Reserved descriptors win, independent of firmware descriptor order. */
    for (size_t i = 0; i < info->region_count; ++i) {
        if (info->regions[i].type != BOOT_MEMORY_AVAILABLE) {
            mark_region(&info->regions[i], false, ceiling);
        }
    }
    for (size_t i = 0; i < info->reserved_count; ++i) {
        mark_region(&info->reserved[i], false, ceiling);
    }
    set(eligible, 0, false);
    frame_limit = ceiling / PAGE_SIZE;
    for (uint64_t frame = 1; frame < frame_limit; ++frame) {
        if (bit(eligible, frame)) { ++usable_count; }
    }
    free_count = usable_count;
    return free_count ? STATUS_OK : STATUS_NO_MEMORY;
}

phys_addr_t pmm_alloc_frames(uint64_t count)
{
    uint64_t flags = cpu_irq_save();
    phys_addr_t result = 0;
    if (count && count <= free_count) {
        uint64_t run = 0;
        for (uint64_t frame = 1; frame < frame_limit; ++frame) {
            if (bit(eligible, frame) && !bit(allocated, frame)) { ++run; }
            else { run = 0; }
            if (run == count) {
                uint64_t first = frame + 1 - count;
                for (uint64_t i = first; i <= frame; ++i) { set(allocated, i, true); }
                free_count -= count;
                result = PFN_TO_PHYS(first);
                break;
            }
        }
    }
    cpu_irq_restore(flags);
    return result;
}
phys_addr_t pmm_alloc_frame(void) { return pmm_alloc_frames(1); }
void pmm_free_frames(phys_addr_t addr, uint64_t count)
{
    if (!IS_ALIGNED(addr, PAGE_SIZE) || !count) { return; }
    uint64_t first = PHYS_TO_PFN(addr);
    if (!first || first >= frame_limit || count > frame_limit - first) { return; }
    uint64_t flags = cpu_irq_save();
    for (uint64_t i = first; i < first + count; ++i) {
        if (bit(eligible, i) && bit(allocated, i)) {
            set(allocated, i, false);
            ++free_count;
        }
    }
    cpu_irq_restore(flags);
}
void pmm_free_frame(phys_addr_t addr) { pmm_free_frames(addr, 1); }
void pmm_get_stats(pmm_stats_t *stats)
{
    if (!stats) { return; }
    uint64_t flags = cpu_irq_save();
    *stats = (pmm_stats_t){usable_count, free_count, usable_count - free_count,
                         frame_limit - usable_count, usable_count * PAGE_SIZE,
                         free_count * PAGE_SIZE};
    cpu_irq_restore(flags);
}
bool pmm_is_free(phys_addr_t addr)
{
    uint64_t frame = PHYS_TO_PFN(addr);
    if (!IS_ALIGNED(addr, PAGE_SIZE) || !frame || frame >= frame_limit) { return false; }
    uint64_t flags = cpu_irq_save();
    bool result = bit(eligible, frame) && !bit(allocated, frame);
    cpu_irq_restore(flags);
    return result;
}
