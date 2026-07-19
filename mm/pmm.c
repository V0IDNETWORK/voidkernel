/**
 * @file mm/pmm.c
 * @brief Physical Memory Manager — bitmap-based frame allocator
 *
 * Design decisions:
 *
 *   - BITMAP: One bit per 4 KiB frame. Bit=0 means FREE, Bit=1 means USED.
 *     A 64-bit uint64_t word covers 64 frames = 256 KiB of physical memory.
 *     For 4 GiB of RAM: bitmap size = 4 GiB / 4 KiB / 8 = 131072 bytes = 128 KiB.
 *
 *   - BITMAP STORAGE: The bitmap itself is placed at the first suitable
 *     physical address after the kernel image. It is then marked as used.
 *
 *   - FIRST-FIT: pmm_alloc_frame() uses a first-fit search. This is O(n)
 *     in the worst case but simple and sufficient for early boot.
 *     A future improvement would maintain a free-list or buddy system.
 *
 *   - SAFETY: All public functions validate inputs. Double-free and
 *     out-of-range accesses are detected and ignored with a warning.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <mm/pmm.h>
#include <kernel/types.h>

/* ==========================================================================
 * Multiboot2 Tag Types
 * ========================================================================== */

#define MB2_TAG_TYPE_MMAP   6   /**< Memory map tag type */
#define MB2_TAG_ALIGN       8   /**< All Multiboot2 tags are 8-byte aligned */

/* ==========================================================================
 * PMM Internal State
 * ========================================================================== */

/** Bits per bitmap word (uint64_t) */
#define BITS_PER_WORD   64

/** Maximum physical memory supported: 512 GiB (covers all practical hardware) */
#define PMM_MAX_PHYS    (512ULL * 1024 * 1024 * 1024)

/** Maximum number of frames */
#define PMM_MAX_FRAMES  (PMM_MAX_PHYS / PAGE_SIZE)

/** Maximum bitmap size in bytes */
#define PMM_BITMAP_SIZE (PMM_MAX_FRAMES / 8)

/** Maximum bitmap size in uint64_t words */
#define PMM_BITMAP_WORDS (PMM_BITMAP_SIZE / sizeof(uint64_t))

/* The bitmap is placed statically in BSS.
 * This reserves 512 GiB / 4 KiB / 8 = 16 MiB of BSS.
 * We declare it as a flat array and only use up to pmm_total_frames bits. */
static uint64_t pmm_bitmap[PMM_BITMAP_WORDS];

/** Total number of physical page frames discovered */
static uint64_t pmm_total_frames = 0;

/** Number of currently free frames */
static uint64_t pmm_free_count = 0;

/** Physical address of the kernel image start (exported from linker script) */
extern uint64_t __kernel_start;

/** Physical address of the kernel image end (exported from linker script) */
extern uint64_t __kernel_end;

/* ==========================================================================
 * Bitmap Manipulation Macros
 * ========================================================================== */

/** Get the word index in the bitmap for frame number pfn */
#define BITMAP_WORD(pfn)    ((pfn) / BITS_PER_WORD)

/** Get the bit index within the word for frame number pfn */
#define BITMAP_BIT(pfn)     ((pfn) % BITS_PER_WORD)

/** Test if frame pfn is marked as used (bit=1) */
#define BITMAP_TEST(pfn)    \
    ((pmm_bitmap[BITMAP_WORD(pfn)] >> BITMAP_BIT(pfn)) & 1ULL)

/** Set frame pfn as used (bit=1) */
#define BITMAP_SET(pfn)     \
    (pmm_bitmap[BITMAP_WORD(pfn)] |= (1ULL << BITMAP_BIT(pfn)))

/** Clear frame pfn as free (bit=0) */
#define BITMAP_CLEAR(pfn)   \
    (pmm_bitmap[BITMAP_WORD(pfn)] &= ~(1ULL << BITMAP_BIT(pfn)))

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Mark a range of physical frames as USED in the bitmap
 *
 * @param base   Physical base address (will be page-aligned down)
 * @param length Number of bytes to mark as used
 */
static void pmm_mark_used(phys_addr_t base, uint64_t length)
{
    /* Align base down to page boundary */
    uint64_t start_pfn = PHYS_TO_PFN(base);
    /* Align end up to page boundary */
    uint64_t end_pfn   = PHYS_TO_PFN(ALIGN_UP(base + length, PAGE_SIZE));

    for (uint64_t pfn = start_pfn; pfn < end_pfn && pfn < pmm_total_frames; pfn++) {
        if (!BITMAP_TEST(pfn)) {
            BITMAP_SET(pfn);
            if (pmm_free_count > 0) {
                pmm_free_count--;
            }
        }
    }
}

/**
 * @brief Mark a range of physical frames as FREE in the bitmap
 *
 * @param base   Physical base address (will be page-aligned up)
 * @param length Number of bytes to mark as free
 */
static void pmm_mark_free(phys_addr_t base, uint64_t length)
{
    /* Align both ends inward to avoid partially-used frames */
    uint64_t start_pfn = PHYS_TO_PFN(ALIGN_UP(base, PAGE_SIZE));
    uint64_t end_pfn   = PHYS_TO_PFN(ALIGN_DOWN(base + length, PAGE_SIZE));

    for (uint64_t pfn = start_pfn; pfn < end_pfn && pfn < pmm_total_frames; pfn++) {
        if (BITMAP_TEST(pfn)) {
            BITMAP_CLEAR(pfn);
            pmm_free_count++;
        }
    }
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the physical memory manager from Multiboot2 info
 */
void pmm_init(uint64_t mb2_phys)
{
    mb2_info_t       *mb2  = (mb2_info_t *)mb2_phys;
    mb2_mmap_tag_t   *mmap = NULL;

    /* -----------------------------------------------------------------------
     * Step 1: Initialize the bitmap — mark everything as USED initially.
     * We will selectively free usable regions below.
     * ----------------------------------------------------------------------- */
    for (uint64_t i = 0; i < PMM_BITMAP_WORDS; i++) {
        pmm_bitmap[i] = ~0ULL;   /* All bits = 1 = USED */
    }

    /* -----------------------------------------------------------------------
     * Step 2: Walk Multiboot2 tags to find the memory map tag
     * Tags are stored sequentially after the mb2_info header, 8-byte aligned.
     * ----------------------------------------------------------------------- */
    uint64_t offset = sizeof(mb2_info_t);
    uint64_t total  = mb2->total_size;

    while (offset < total) {
        mb2_tag_header_t *tag = (mb2_tag_header_t *)(mb2_phys + offset);

        if (tag->type == 0) {
            break;  /* End tag */
        }

        if (tag->type == MB2_TAG_TYPE_MMAP) {
            mmap = (mb2_mmap_tag_t *)tag;
        }

        /* Advance to next tag (8-byte aligned) */
        offset += ALIGN_UP(tag->size, MB2_TAG_ALIGN);
    }

    if (mmap == NULL) {
        /* No memory map — cannot initialize PMM safely */
        return;
    }

    /* -----------------------------------------------------------------------
     * Step 3: Find highest physical address to size the bitmap
     * ----------------------------------------------------------------------- */
    uint64_t n_entries = (mmap->size - sizeof(mb2_mmap_tag_t)) / mmap->entry_size;
    uint64_t highest   = 0;

    for (uint64_t i = 0; i < n_entries; i++) {
        mmap_entry_t *e = (mmap_entry_t *)((uint8_t *)mmap->entries
                                            + i * mmap->entry_size);
        uint64_t top = e->base + e->length;
        if (top > highest) {
            highest = top;
        }
    }

    pmm_total_frames = PHYS_TO_PFN(ALIGN_UP(highest, PAGE_SIZE));
    if (pmm_total_frames > PMM_MAX_FRAMES) {
        pmm_total_frames = PMM_MAX_FRAMES;
    }

    pmm_free_count = 0;

    /* -----------------------------------------------------------------------
     * Step 4: Free all usable (AVAILABLE) regions
     * ----------------------------------------------------------------------- */
    for (uint64_t i = 0; i < n_entries; i++) {
        mmap_entry_t *e = (mmap_entry_t *)((uint8_t *)mmap->entries
                                            + i * mmap->entry_size);
        if (e->type == MMAP_TYPE_AVAILABLE) {
            pmm_mark_free(e->base, e->length);
        }
    }

    /* -----------------------------------------------------------------------
     * Step 5: Re-mark frame 0 (physical address 0x0000) as used
     * The zero page is reserved — NULL pointers should never be valid.
     * ----------------------------------------------------------------------- */
    BITMAP_SET(0);
    if (pmm_free_count > 0) pmm_free_count--;

    /* -----------------------------------------------------------------------
     * Step 6: Re-mark the kernel image as used
     * The kernel is loaded at __kernel_start and ends at __kernel_end.
     * ----------------------------------------------------------------------- */
    phys_addr_t kstart = (phys_addr_t)&__kernel_start;
    phys_addr_t kend   = (phys_addr_t)&__kernel_end;
    pmm_mark_used(kstart, kend - kstart);

    /* -----------------------------------------------------------------------
     * Step 7: Re-mark the Multiboot2 info structure as used
     * (So we don't accidentally overwrite it before we're done with it)
     * ----------------------------------------------------------------------- */
    pmm_mark_used(mb2_phys, mb2->total_size);

    /* -----------------------------------------------------------------------
     * Step 8: Re-mark the PMM bitmap itself as used
     * The bitmap is in BSS which is already covered by the kernel image,
     * but we mark it explicitly for clarity.
     * ----------------------------------------------------------------------- */
    pmm_mark_used((phys_addr_t)pmm_bitmap,
                  PMM_BITMAP_WORDS * sizeof(uint64_t));
}

/**
 * @brief Allocate a single physical frame (4 KiB) — first-fit
 */
phys_addr_t pmm_alloc_frame(void)
{
    if (pmm_free_count == 0) {
        return 0;   /* Out of memory */
    }

    /* Search bitmap word by word — skip fully-used words quickly */
    uint64_t total_words = BITMAP_WORD(pmm_total_frames - 1) + 1;

    for (uint64_t w = 0; w < total_words; w++) {
        if (pmm_bitmap[w] == ~0ULL) {
            continue;   /* All frames in this word are used */
        }

        /* Find first zero bit in this word */
        uint64_t word = pmm_bitmap[w];
        uint64_t bit  = __builtin_ctzll(~word);   /* ctz on inverted = first 0 */
        uint64_t pfn  = w * BITS_PER_WORD + bit;

        if (pfn >= pmm_total_frames) {
            break;
        }

        /* Mark as used */
        BITMAP_SET(pfn);
        pmm_free_count--;

        return PFN_TO_PHYS(pfn);
    }

    return 0;   /* Should not reach here if pmm_free_count > 0 */
}

/**
 * @brief Allocate N contiguous physical frames
 */
phys_addr_t pmm_alloc_frames(uint64_t count)
{
    if (count == 0 || pmm_free_count < count) {
        return 0;
    }

    /* Simple linear scan for a contiguous run */
    uint64_t run_start = 0;
    uint64_t run_len   = 0;

    for (uint64_t pfn = 0; pfn < pmm_total_frames; pfn++) {
        if (!BITMAP_TEST(pfn)) {
            if (run_len == 0) {
                run_start = pfn;
            }
            run_len++;
            if (run_len == count) {
                /* Found a sufficient run — mark all as used */
                for (uint64_t i = 0; i < count; i++) {
                    BITMAP_SET(run_start + i);
                }
                pmm_free_count -= count;
                return PFN_TO_PHYS(run_start);
            }
        } else {
            run_len = 0;   /* Reset run on used frame */
        }
    }

    return 0;   /* Could not find contiguous run */
}

/**
 * @brief Free a single physical frame
 */
void pmm_free_frame(phys_addr_t addr)
{
    uint64_t pfn = PHYS_TO_PFN(addr);

    if (pfn == 0 || pfn >= pmm_total_frames) {
        return;   /* Invalid address */
    }

    if (!BITMAP_TEST(pfn)) {
        return;   /* Double-free detected — silently ignore */
    }

    BITMAP_CLEAR(pfn);
    pmm_free_count++;
}

/**
 * @brief Free N contiguous physical frames
 */
void pmm_free_frames(phys_addr_t addr, uint64_t count)
{
    for (uint64_t i = 0; i < count; i++) {
        pmm_free_frame(addr + i * PAGE_SIZE);
    }
}

/**
 * @brief Fill a pmm_stats_t with current statistics
 */
void pmm_get_stats(pmm_stats_t *stats)
{
    if (stats == NULL) return;

    stats->total_frames    = pmm_total_frames;
    stats->free_frames     = pmm_free_count;
    stats->used_frames     = pmm_total_frames - pmm_free_count;
    stats->reserved_frames = 0;   /* Not separately tracked yet */
    stats->total_bytes     = pmm_total_frames * PAGE_SIZE;
    stats->free_bytes      = pmm_free_count   * PAGE_SIZE;
}

/**
 * @brief Check whether a physical address frame is free
 */
bool pmm_is_free(phys_addr_t addr)
{
    uint64_t pfn = PHYS_TO_PFN(addr);
    if (pfn >= pmm_total_frames) return false;
    return !BITMAP_TEST(pfn);
}
