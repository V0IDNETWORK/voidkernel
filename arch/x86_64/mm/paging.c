/**
 * @file arch/x86_64/mm/paging.c
 * @brief x86_64 paging utilities — CR3, TLB, and PCID management
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <mm/vmm.h>
#include <arch/x86_64/paging.h>
#include <kernel/types.h>

/* ==========================================================================
 * CR0 / CR4 Bit Definitions
 * ========================================================================== */

#define CR0_WP      (1ULL << 16)   /**< Write-Protect: ring 0 respects RO pages */
#define CR4_PSE     (1ULL << 4)    /**< Page Size Extension: 4MB pages in 32-bit */
#define CR4_PAE     (1ULL << 5)    /**< Physical Address Extension */
#define CR4_PGE     (1ULL << 7)    /**< Page Global Enable */
#define CR4_PCIDE   (1ULL << 17)   /**< PCID enable (requires CPUID support) */
#define CR4_SMEP    (1ULL << 20)   /**< Supervisor Mode Execution Prevention */
#define CR4_SMAP    (1ULL << 21)   /**< Supervisor Mode Access Prevention */

/* ==========================================================================
 * CR Register Access
 * ========================================================================== */

static inline uint64_t read_cr0(void) {
    uint64_t v; __asm__ volatile("mov %%cr0, %0" : "=r"(v)); return v;
}
static inline void write_cr0(uint64_t v) {
    __asm__ volatile("mov %0, %%cr0" :: "r"(v) : "memory");
}
static inline uint64_t read_cr4(void) {
    uint64_t v; __asm__ volatile("mov %%cr4, %0" : "=r"(v)); return v;
}
static inline void write_cr4(uint64_t v) {
    __asm__ volatile("mov %0, %%cr4" :: "r"(v) : "memory");
}

/* ==========================================================================
 * CPUID Helper
 * ========================================================================== */

static inline void cpuid(uint32_t leaf, uint32_t *eax, uint32_t *ebx,
                          uint32_t *ecx, uint32_t *edx)
{
    __asm__ volatile("cpuid"
        : "=a"(*eax), "=b"(*ebx), "=c"(*ecx), "=d"(*edx)
        : "0"(leaf), "2"(0));
}

/* ==========================================================================
 * Paging Feature Detection
 * ========================================================================== */

typedef struct {
    bool has_pge;       /**< Page Global Enable */
    bool has_smep;      /**< Supervisor Mode Execution Prevention */
    bool has_smap;      /**< Supervisor Mode Access Prevention */
    bool has_pcid;      /**< Process Context Identifiers */
    bool has_nx;        /**< No-Execute (NX/XD) bit */
    bool has_1gb;       /**< 1 GiB huge pages */
} paging_features_t;

static paging_features_t paging_features;

/**
 * @brief Detect available paging-related CPU features
 */
static void detect_paging_features(void)
{
    uint32_t eax, ebx, ecx, edx;

    /* CPUID leaf 1: standard features */
    cpuid(1, &eax, &ebx, &ecx, &edx);
    paging_features.has_pge  = (edx >> 13) & 1;
    paging_features.has_pcid = (ecx >> 17) & 1;
    paging_features.has_smep = false;   /* Check with leaf 7 */
    paging_features.has_smap = false;

    /* CPUID leaf 7: extended features */
    cpuid(7, &eax, &ebx, &ecx, &edx);
    paging_features.has_smep = (ebx >> 7) & 1;
    paging_features.has_smap = (ebx >> 20) & 1;

    /* CPUID leaf 0x80000001: extended function */
    cpuid(0x80000001, &eax, &ebx, &ecx, &edx);
    paging_features.has_nx  = (edx >> 20) & 1;
    paging_features.has_1gb = (edx >> 26) & 1;
}

/* ==========================================================================
 * Public: Paging Initialization
 * ========================================================================== */

/**
 * @brief Configure CPU paging hardware features
 *
 * Called once during kernel_init() after VMM is set up.
 * Enables: WP, PGE, and optionally SMEP/SMAP.
 */
void paging_init_cpu(void)
{
    detect_paging_features();

    /* Enable Write-Protect in CR0:
     * Prevents kernel from accidentally writing to read-only pages.
     * This is a crucial security feature. */
    uint64_t cr0 = read_cr0();
    cr0 |= CR0_WP;
    write_cr0(cr0);

    uint64_t cr4 = read_cr4();

    /* Enable Page Global Extension (PGE):
     * Global pages (PTE_GLOBAL) are not flushed from TLB on CR3 reload.
     * Use for kernel mappings that are shared across all address spaces. */
    if (paging_features.has_pge) {
        cr4 |= CR4_PGE;
    }

    /* Enable SMEP (Supervisor Mode Execution Prevention):
     * Prevents kernel from executing code in user-space pages.
     * Mitigates ret2user attacks. Stage 6 security feature. */
    if (paging_features.has_smep) {
        cr4 |= CR4_SMEP;
    }

    /* Enable SMAP (Supervisor Mode Access Prevention):
     * Prevents kernel from accessing user-space memory without STAC/CLAC.
     * Stage 6 security feature. */
    if (paging_features.has_smap) {
        cr4 |= CR4_SMAP;
    }

    write_cr4(cr4);
}

/**
 * @brief Flush the entire TLB (reload CR3)
 */
void paging_flush_tlb(void)
{
    tlb_flush_all();
}

/**
 * @brief Flush TLB entry for a single virtual address
 *
 * @param vaddr  Virtual address to invalidate
 */
void paging_flush_tlb_page(virt_addr_t vaddr)
{
    tlb_flush_page(vaddr);
}

/**
 * @brief Check whether the CPU supports 1 GiB huge pages
 *
 * @return true if 1 GiB pages are supported
 */
bool paging_has_1gb_pages(void)
{
    return paging_features.has_1gb;
}

/**
 * @brief Check whether SMEP is enabled
 *
 * @return true if SMEP is active
 */
bool paging_smep_enabled(void)
{
    return (read_cr4() & CR4_SMEP) != 0;
}

/**
 * @brief Check whether SMAP is enabled
 *
 * @return true if SMAP is active
 */
bool paging_smap_enabled(void)
{
    return (read_cr4() & CR4_SMAP) != 0;
}

/**
 * @brief Temporarily allow kernel access to user memory (STAC)
 *
 * Must be paired with paging_smap_disable_access().
 * Only callable when SMAP is enabled.
 */
void paging_smap_enable_access(void)
{
    if (paging_features.has_smap) {
        __asm__ volatile("stac" ::: "memory", "cc");
    }
}

/**
 * @brief Restore SMAP protection after user memory access (CLAC)
 */
void paging_smap_disable_access(void)
{
    if (paging_features.has_smap) {
        __asm__ volatile("clac" ::: "memory", "cc");
    }
}
