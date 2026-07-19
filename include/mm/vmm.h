/**
 * @file include/mm/vmm.h
 * @brief Virtual Memory Manager (VMM) — page table management for x86_64
 *
 * The VMM manages virtual address spaces using x86_64 4-level paging:
 *
 *   Virtual Address (48-bit canonical):
 *   [47:39] PML4 index (9 bits) → Page Map Level 4
 *   [38:30] PDPT index (9 bits) → Page Directory Pointer Table
 *   [29:21] PD   index (9 bits) → Page Directory
 *   [20:12] PT   index (9 bits) → Page Table
 *   [11:0]  Page offset (12 bits)
 *
 * Each level table has 512 entries of 8 bytes = 4 KiB per table.
 *
 * The kernel maps itself in the lower half (0x0000_0000_0010_0000+)
 * for Stage 1. Higher-half mapping (0xFFFF_8000_0000_0000+) is Stage 6.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef MM_VMM_H
#define MM_VMM_H

#include <kernel/types.h>
#include <mm/pmm.h>

/* ==========================================================================
 * Page Table Entry Flags (bits in a 64-bit PTE)
 * ========================================================================== */

#define PTE_PRESENT     (1ULL << 0)     /**< Page is present in memory */
#define PTE_WRITABLE    (1ULL << 1)     /**< Page is writable */
#define PTE_USER        (1ULL << 2)     /**< Page accessible from ring 3 */
#define PTE_WRITE_THRU  (1ULL << 3)     /**< Write-through caching */
#define PTE_NO_CACHE    (1ULL << 4)     /**< Disable caching for this page */
#define PTE_ACCESSED    (1ULL << 5)     /**< Set by CPU on read access */
#define PTE_DIRTY       (1ULL << 6)     /**< Set by CPU on write access */
#define PTE_HUGE        (1ULL << 7)     /**< 2MB page (in PD) or 1GB (in PDPT) */
#define PTE_GLOBAL      (1ULL << 8)     /**< Global page (not flushed from TLB) */
#define PTE_NO_EXEC     (1ULL << 63)    /**< No-execute (NX) bit */

/** Physical address mask — bits [51:12] of a PTE hold the frame address */
#define PTE_ADDR_MASK   0x000FFFFFFFFFF000ULL

/** Flags mask — lower 12 bits and bit 63 */
#define PTE_FLAGS_MASK  (~PTE_ADDR_MASK)

/* Convenient flag combinations */
#define PTE_KERNEL_RO   (PTE_PRESENT)                          /**< Kernel read-only */
#define PTE_KERNEL_RW   (PTE_PRESENT | PTE_WRITABLE)          /**< Kernel read-write */
#define PTE_KERNEL_CODE (PTE_PRESENT)                          /**< Kernel executable */
#define PTE_USER_RO     (PTE_PRESENT | PTE_USER)              /**< User read-only */
#define PTE_USER_RW     (PTE_PRESENT | PTE_WRITABLE | PTE_USER) /**< User read-write */
#define PTE_MMIO        (PTE_PRESENT | PTE_WRITABLE | PTE_NO_CACHE) /**< MMIO region */

/* ==========================================================================
 * Page Table Index Extraction
 * ========================================================================== */

/** Extract the PML4 index from a virtual address */
#define VA_PML4_IDX(va)  (((uint64_t)(va) >> 39) & 0x1FF)

/** Extract the PDPT index from a virtual address */
#define VA_PDPT_IDX(va)  (((uint64_t)(va) >> 30) & 0x1FF)

/** Extract the PD index from a virtual address */
#define VA_PD_IDX(va)    (((uint64_t)(va) >> 21) & 0x1FF)

/** Extract the PT index from a virtual address */
#define VA_PT_IDX(va)    (((uint64_t)(va) >> 12) & 0x1FF)

/** Extract the page offset from a virtual address */
#define VA_OFFSET(va)    ((uint64_t)(va) & 0xFFF)

/* ==========================================================================
 * TLB Management
 * ========================================================================== */

/**
 * @brief Invalidate a single TLB entry for the given virtual address
 *
 * Must be called after modifying a page table entry that maps a page
 * which may be cached in the TLB.
 *
 * @param vaddr Virtual address whose TLB entry should be invalidated
 */
static inline void tlb_flush_page(virt_addr_t vaddr) {
    __asm__ volatile("invlpg (%0)" :: "r"(vaddr) : "memory");
}

/**
 * @brief Flush the entire TLB by reloading CR3
 *
 * This invalidates all non-global TLB entries. Used after a full
 * page table switch (e.g., context switch).
 */
static inline void tlb_flush_all(void) {
    uint64_t cr3;
    __asm__ volatile("mov %%cr3, %0" : "=r"(cr3));
    __asm__ volatile("mov %0, %%cr3" :: "r"(cr3) : "memory");
}

/* ==========================================================================
 * CR3 Operations
 * ========================================================================== */

/**
 * @brief Load a new PML4 table address into CR3
 * @param pml4_phys Physical address of the PML4 table
 */
static inline void vmm_set_cr3(phys_addr_t pml4_phys) {
    __asm__ volatile("mov %0, %%cr3" :: "r"(pml4_phys) : "memory");
}

/**
 * @brief Read the current CR3 (physical address of active PML4)
 * @return Physical address of the current PML4 table
 */
static inline phys_addr_t vmm_get_cr3(void) {
    uint64_t cr3;
    __asm__ volatile("mov %%cr3, %0" : "=r"(cr3));
    return (phys_addr_t)(cr3 & PTE_ADDR_MASK);
}

/* ==========================================================================
 * Address Space Type
 * ========================================================================== */

/**
 * @brief Represents a virtual address space (one per process)
 *
 * Contains the physical address of the PML4 root table for this address space.
 */
typedef struct {
    phys_addr_t pml4_phys;  /**< Physical address of the PML4 table */
} vmm_space_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the VMM
 *
 * Enables the NX (No-Execute) bit in the EFER MSR and sets up
 * the kernel's permanent page tables.
 */
void vmm_init(void);

/**
 * @brief Create a new, empty virtual address space
 *
 * Allocates a PML4 table and initializes it with kernel mappings.
 *
 * @return Pointer to a new vmm_space_t, or NULL on allocation failure
 */
vmm_space_t *vmm_create_space(void);

/**
 * @brief Destroy a virtual address space
 *
 * Frees all page tables and physical frames mapped by user-space
 * mappings in this address space.
 *
 * @param space  Address space to destroy
 */
void vmm_destroy_space(vmm_space_t *space);

/**
 * @brief Map a single virtual page to a physical frame
 *
 * Creates the necessary page table entries (allocating intermediate tables
 * as needed) to map vaddr → paddr with the given flags.
 *
 * @param space  Address space to map into (NULL = kernel space)
 * @param vaddr  Virtual address to map (must be page-aligned)
 * @param paddr  Physical address to map to (must be page-aligned)
 * @param flags  Page table entry flags (PTE_*)
 * @return       STATUS_OK on success, error code otherwise
 */
status_t vmm_map_page(vmm_space_t *space, virt_addr_t vaddr,
                       phys_addr_t paddr, uint64_t flags);

/**
 * @brief Unmap a single virtual page
 *
 * Removes the page table entry for vaddr and flushes the TLB.
 * Does NOT free the underlying physical frame.
 *
 * @param space  Address space
 * @param vaddr  Virtual address to unmap
 * @return       STATUS_OK on success
 */
status_t vmm_unmap_page(vmm_space_t *space, virt_addr_t vaddr);

/**
 * @brief Map a range of virtual pages to a range of physical frames
 *
 * Calls vmm_map_page() for each page in the range [vaddr, vaddr+size).
 * Physical addresses are mapped as vaddr+i → paddr+i for identity or
 * offset mappings.
 *
 * @param space  Address space
 * @param vaddr  Virtual base address
 * @param paddr  Physical base address
 * @param size   Size of mapping in bytes (will be rounded up to page boundary)
 * @param flags  Page flags
 * @return       STATUS_OK on success
 */
status_t vmm_map_range(vmm_space_t *space, virt_addr_t vaddr,
                        phys_addr_t paddr, uint64_t size, uint64_t flags);

/**
 * @brief Look up the physical address mapped to a virtual address
 *
 * Walks the page tables to find the PTE for vaddr.
 *
 * @param space   Address space (NULL = kernel)
 * @param vaddr   Virtual address to look up
 * @param paddr   Output: physical address (or 0 if not mapped)
 * @param flags   Output: PTE flags (or 0 if not mapped)
 * @return        STATUS_OK if mapped, STATUS_NOT_FOUND if not mapped
 */
status_t vmm_query(vmm_space_t *space, virt_addr_t vaddr,
                   phys_addr_t *paddr, uint64_t *flags);

/**
 * @brief Switch to a different virtual address space
 *
 * Loads the PML4 physical address into CR3.
 *
 * @param space  Address space to switch to (NULL = kernel space)
 */
void vmm_switch_space(vmm_space_t *space);

/**
 * @brief Get the kernel's virtual address space
 * @return Pointer to the kernel vmm_space_t
 */
vmm_space_t *vmm_kernel_space(void);

#endif /* MM_VMM_H */
