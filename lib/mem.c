/**
 * @file lib/mem.c
 * @brief Kernel memory utilities — early heap and slab skeleton
 *
 * Provides a simple bump allocator for early boot use, before a full
 * slab allocator is available (Stage 2). All allocations are backed
 * by pmm_alloc_frame() and are never freed individually.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <lib/mem.h>
#include <mm/pmm.h>
#include <lib/string.h>
#include <kernel/types.h>

/* ==========================================================================
 * Bump Allocator State
 * ========================================================================== */

/** Current bump pointer (physical address of next free byte) */
static phys_addr_t bump_ptr  = 0;

/** End of the current bump region */
static phys_addr_t bump_end  = 0;

/** Total bytes allocated via bump allocator */
static uint64_t    bump_used = 0;

/* Number of pages to reserve per bump region extension */
#define BUMP_RESERVE_PAGES  16   /**< 64 KiB per region extension */

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Extend the bump region by allocating more physical frames
 *
 * @return STATUS_OK on success, STATUS_NO_MEMORY if PMM is exhausted
 */
static status_t bump_extend(void)
{
    phys_addr_t base = pmm_alloc_frames(BUMP_RESERVE_PAGES);
    if (base == 0) return STATUS_NO_MEMORY;

    bump_ptr = base;
    bump_end = base + BUMP_RESERVE_PAGES * PAGE_SIZE;
    return STATUS_OK;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the early memory allocator
 */
void mem_init(void)
{
    bump_ptr  = 0;
    bump_end  = 0;
    bump_used = 0;
}

/**
 * @brief Allocate size bytes from the bump allocator (identity-mapped)
 *
 * Allocations are aligned to 16 bytes by default.
 * This allocator never frees — use only for permanent kernel structures.
 *
 * @param size   Number of bytes to allocate
 * @param align  Alignment (must be power of 2; 0 or 1 = no alignment)
 * @return       Pointer to allocated memory, or NULL on failure
 */
void *kmalloc_early(size_t size, size_t align)
{
    if (size == 0) return NULL;

    /* Default alignment */
    if (align < 16) align = 16;

    /* Extend bump region if needed */
    if (bump_ptr == 0 || (bump_ptr + size + align > bump_end)) {
        /* Check if the requested size exceeds one reserve block */
        uint64_t pages_needed = (size + align + PAGE_SIZE - 1) / PAGE_SIZE;
        if (pages_needed < BUMP_RESERVE_PAGES) pages_needed = BUMP_RESERVE_PAGES;

        phys_addr_t base = pmm_alloc_frames(pages_needed);
        if (base == 0) return NULL;

        bump_ptr = base;
        bump_end = base + pages_needed * PAGE_SIZE;
    }

    /* Align the pointer */
    phys_addr_t aligned = ALIGN_UP(bump_ptr, (phys_addr_t)align);

    if (aligned + size > bump_end) {
        if (bump_extend() != STATUS_OK) return NULL;
        aligned = ALIGN_UP(bump_ptr, (phys_addr_t)align);
    }

    bump_ptr   = aligned + size;
    bump_used += size;

    /* Zero the allocated region */
    memset((void *)aligned, 0, size);

    return (void *)aligned;
}

/**
 * @brief Allocate and zero size bytes (convenience wrapper)
 *
 * @param size  Number of bytes to allocate
 * @return      Zeroed allocation, or NULL on failure
 */
void *kzalloc_early(size_t size)
{
    return kmalloc_early(size, 16);
}

/**
 * @brief Return total bytes allocated by the early allocator
 *
 * @return Bytes allocated
 */
uint64_t mem_early_used(void)
{
    return bump_used;
}

/* ==========================================================================
 * Future: Slab Allocator Stubs (Stage 2)
 *
 * These will replace kmalloc_early() once the virtual memory manager
 * and higher-half kernel mapping are complete.
 * ========================================================================== */

/**
 * @brief Allocate kernel memory (general purpose)
 *
 * Currently delegates to the early bump allocator.
 * Will be replaced with slab/buddy allocator in Stage 2.
 *
 * @param size  Bytes to allocate
 * @return      Pointer to memory, or NULL on failure
 */
void *kmalloc(size_t size)
{
    return kmalloc_early(size, 16);
}

/**
 * @brief Allocate zeroed kernel memory
 *
 * @param size  Bytes to allocate
 * @return      Zeroed pointer, or NULL on failure
 */
void *kzalloc(size_t size)
{
    return kzalloc_early(size);
}

/**
 * @brief Free kernel memory
 *
 * Currently a no-op (bump allocator cannot free individual allocations).
 * Will be implemented with slab allocator in Stage 2.
 *
 * @param ptr  Pointer to free (ignored)
 */
void kfree(void *ptr)
{
    /* TODO Stage 2: slab allocator free */
    (void)ptr;
}

/**
 * @brief Reallocate kernel memory
 *
 * Currently allocates new block and copies (no shrinking possible).
 *
 * @param ptr      Old pointer
 * @param old_size Old allocation size
 * @param new_size New allocation size
 * @return         New pointer, or NULL on failure
 */
void *krealloc(void *ptr, size_t old_size, size_t new_size)
{
    void *new_ptr = kmalloc(new_size);
    if (!new_ptr) return NULL;

    if (ptr && old_size > 0) {
        size_t copy_size = old_size < new_size ? old_size : new_size;
        memcpy(new_ptr, ptr, copy_size);
    }

    /* kfree(ptr) — no-op for now */
    return new_ptr;
}
