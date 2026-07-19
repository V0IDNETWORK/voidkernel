/**
 * @file include/mm/pmm.h
 * @brief Physical Memory Manager (PMM) — bitmap allocator
 *
 * The PMM manages physical memory frames (pages). It uses a bitmap
 * where each bit represents one 4 KiB physical page frame:
 *   Bit = 0 → frame is FREE
 *   Bit = 1 → frame is USED/RESERVED
 *
 * The PMM reads the Multiboot2 memory map to discover usable RAM,
 * marks the kernel image and reserved regions as used, and provides
 * alloc/free operations.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef MM_PMM_H
#define MM_PMM_H

#include <kernel/types.h>

/* ==========================================================================
 * Multiboot2 Memory Map Constants
 * ========================================================================== */

/** Multiboot2 memory type: usable RAM */
#define MMAP_TYPE_AVAILABLE     1
/** Multiboot2 memory type: reserved by BIOS/firmware */
#define MMAP_TYPE_RESERVED      2
/** Multiboot2 memory type: ACPI reclaimable memory */
#define MMAP_TYPE_ACPI_RECLAIM  3
/** Multiboot2 memory type: ACPI NVS memory (must be preserved across S3) */
#define MMAP_TYPE_ACPI_NVS      4
/** Multiboot2 memory type: bad memory (hardware defect) */
#define MMAP_TYPE_BADRAM        5

/* ==========================================================================
 * Multiboot2 Structures
 * ========================================================================== */

/** One entry in the Multiboot2 memory map */
typedef struct {
    uint64_t base;      /**< Physical base address of this memory region */
    uint64_t length;    /**< Length of this region in bytes */
    uint32_t type;      /**< Memory type (MMAP_TYPE_*) */
    uint32_t reserved;  /**< Reserved, must be ignored */
} PACKED mmap_entry_t;

/** Multiboot2 tag header (common prefix for all Multiboot2 tags) */
typedef struct {
    uint32_t type;      /**< Tag type */
    uint32_t size;      /**< Total size of this tag including header */
} PACKED mb2_tag_header_t;

/** Multiboot2 memory map tag (type = 6) */
typedef struct {
    uint32_t type;          /**< Tag type = 6 */
    uint32_t size;          /**< Total tag size */
    uint32_t entry_size;    /**< Size of each mmap_entry_t (usually 24) */
    uint32_t entry_version; /**< Version (0) */
    mmap_entry_t entries[]; /**< Flexible array of memory map entries */
} PACKED mb2_mmap_tag_t;

/** Multiboot2 info structure header */
typedef struct {
    uint32_t total_size;    /**< Total size of all Multiboot2 tags */
    uint32_t reserved;      /**< Must be zero */
} PACKED mb2_info_t;

/* ==========================================================================
 * PMM Statistics
 * ========================================================================== */

typedef struct {
    uint64_t total_frames;      /**< Total physical frames discovered */
    uint64_t free_frames;       /**< Currently free frames */
    uint64_t used_frames;       /**< Currently allocated frames */
    uint64_t reserved_frames;   /**< Frames reserved (kernel, BIOS, MMIO) */
    uint64_t total_bytes;       /**< Total physical RAM in bytes */
    uint64_t free_bytes;        /**< Free RAM in bytes */
} pmm_stats_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the physical memory manager
 *
 * Parses the Multiboot2 memory map to discover usable RAM,
 * builds a bitmap covering all physical memory, and marks
 * reserved/kernel regions as used.
 *
 * @param mb2_info  Physical address of the Multiboot2 information structure
 */
void pmm_init(uint64_t mb2_info);

/**
 * @brief Allocate a single physical frame (4 KiB)
 *
 * Finds the first free frame in the bitmap, marks it as used,
 * and returns its physical address.
 *
 * @return Physical address of the allocated frame, or 0 on failure
 */
phys_addr_t pmm_alloc_frame(void);

/**
 * @brief Allocate N contiguous physical frames
 *
 * Searches the bitmap for a run of N consecutive free frames.
 * This is less efficient for large N; use with care.
 *
 * @param count  Number of contiguous frames to allocate
 * @return       Physical address of the first frame, or 0 on failure
 */
phys_addr_t pmm_alloc_frames(uint64_t count);

/**
 * @brief Free a single physical frame
 *
 * Marks the frame containing the given physical address as free.
 *
 * @param addr  Physical address of the frame to free (will be page-aligned)
 */
void pmm_free_frame(phys_addr_t addr);

/**
 * @brief Free N contiguous physical frames
 *
 * @param addr   Physical address of the first frame
 * @param count  Number of frames to free
 */
void pmm_free_frames(phys_addr_t addr, uint64_t count);

/**
 * @brief Query PMM statistics
 *
 * @param stats  Output structure to fill with current PMM stats
 */
void pmm_get_stats(pmm_stats_t *stats);

/**
 * @brief Check whether a physical address is free
 *
 * @param addr  Physical address to check
 * @return      true if the frame is free, false if used/reserved
 */
bool pmm_is_free(phys_addr_t addr);

#endif /* MM_PMM_H */
