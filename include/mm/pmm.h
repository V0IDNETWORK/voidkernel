/** @file Bootstrap frame allocator. Single CPU, IRQ-safe; no SMP claim. */
#ifndef MM_PMM_H
#define MM_PMM_H
#include <boot/info.h>
/* Must match the x86 bootstrap identity mapping, until a direct map exists. */
#define PMM_BOOTSTRAP_LIMIT PAGE_SIZE_1G
typedef struct {
    uint64_t total_frames, free_frames, used_frames, reserved_frames;
    uint64_t total_bytes, free_bytes;
} pmm_stats_t;
/** Initialize eligible frames below mapped_limit, honoring every reservation. */
status_t pmm_init(const boot_info_t *info, uint64_t mapped_limit);
/** Allocate owned, aligned frames; zero means failure. Contents are unspecified. */
phys_addr_t pmm_alloc_frame(void);
phys_addr_t pmm_alloc_frames(uint64_t count);
/** Only owned frames can be freed; invalid, reserved and repeated frees are ignored. */
void pmm_free_frame(phys_addr_t addr);
void pmm_free_frames(phys_addr_t addr, uint64_t count);
void pmm_get_stats(pmm_stats_t *stats);
bool pmm_is_free(phys_addr_t addr);
#endif
