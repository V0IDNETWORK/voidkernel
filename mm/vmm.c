/**
 * @file mm/vmm.c
 * @brief Virtual Memory Manager — x86_64 4-level page table management
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <mm/vmm.h>
#include <mm/pmm.h>
#include <kernel/types.h>

/* ==========================================================================
 * EFER MSR — Extended Feature Enable Register
 * ========================================================================== */

#define EFER_MSR        0xC0000080
#define EFER_NXE        (1ULL << 11)    /**< No-Execute Enable bit */

/* ==========================================================================
 * Kernel Address Space State
 * ========================================================================== */

/** The kernel's permanent virtual address space */
static vmm_space_t kernel_space;

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Allocate a zeroed page table (PML4, PDPT, PD, or PT)
 *
 * @return Physical address of the new table, or 0 on failure
 */
static phys_addr_t alloc_table(void)
{
    phys_addr_t phys = pmm_alloc_frame();
    if (phys == 0) return 0;

    /* Zero the table — all entries start as not-present */
    uint64_t *table = (uint64_t *)phys;   /* Identity-mapped in Stage 1 */
    for (uint64_t i = 0; i < 512; i++) {
        table[i] = 0;
    }
    return phys;
}

/**
 * @brief Get or create a child table entry
 *
 * Given a pointer to a page table entry in a parent table, either:
 *   - Returns the existing child table address (if the entry is present)
 *   - Allocates a new child table and installs it in parent[index]
 *
 * @param parent_entry  Pointer to the 64-bit entry in the parent table
 * @param flags         Flags to set on the entry if creating new
 * @return              Physical address of child table, or 0 on failure
 */
static phys_addr_t get_or_create_table(uint64_t *parent_entry, uint64_t flags)
{
    if (*parent_entry & PTE_HUGE) { return 0; }
    if (*parent_entry & PTE_PRESENT) {
        /* Entry already exists — return its physical address */
        return (phys_addr_t)(*parent_entry & PTE_ADDR_MASK);
    }

    /* Allocate a new table */
    phys_addr_t new_table = alloc_table();
    if (new_table == 0) return 0;

    /* Install it in the parent with the requested flags */
    *parent_entry = new_table | flags;

    return new_table;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Enable the NX bit and initialize the kernel address space
 */
void vmm_init(void)
{
    /* Enable No-Execute bit in EFER */
    uint32_t efer_lo, efer_hi;
    __asm__ volatile(
        "rdmsr"
        : "=a"(efer_lo), "=d"(efer_hi)
        : "c"(EFER_MSR)
    );
    efer_lo |= (uint32_t)EFER_NXE;
    __asm__ volatile(
        "wrmsr"
        :: "c"(EFER_MSR), "a"(efer_lo), "d"(efer_hi)
    );

    /* Read the current CR3 (set up by the bootloader) */
    kernel_space.pml4_phys = vmm_get_cr3();
}

/**
 * @brief Create a new virtual address space
 */
vmm_space_t *vmm_create_space(void)
{
    /* Allocate the vmm_space_t structure
     * TODO: use slab allocator when available */
    phys_addr_t space_phys = pmm_alloc_frame();
    if (space_phys == 0) return NULL;

    vmm_space_t *space = (vmm_space_t *)space_phys;

    /* Allocate PML4 */
    phys_addr_t pml4_phys = alloc_table();
    if (pml4_phys == 0) {
        pmm_free_frame(space_phys);
        return NULL;
    }

    space->pml4_phys = pml4_phys;

    /* This kernel lives in low memory. Give each process a private PDPT,
     * sharing only the supervisor bootstrap RAM and framebuffer subtrees. */
    uint64_t *new_pml4 = (uint64_t *)pml4_phys;
    uint64_t *kernel_pml4 = (uint64_t *)kernel_space.pml4_phys;
    phys_addr_t pdpt_phys = alloc_table();
    if (!pdpt_phys) { pmm_free_frame(pml4_phys); pmm_free_frame(space_phys); return NULL; }
    new_pml4[0] = pdpt_phys | PTE_PRESENT | PTE_WRITABLE | PTE_USER;
    uint64_t *new_pdpt = (uint64_t *)pdpt_phys;
    uint64_t *kernel_pdpt = (uint64_t *)(kernel_pml4[0] & PTE_ADDR_MASK);
    new_pdpt[0] = kernel_pdpt[0] & ~PTE_USER;
    new_pdpt[1] = kernel_pdpt[1] & ~PTE_USER;
    for (unsigned n = 256; n < 512; ++n) { new_pml4[n] = kernel_pml4[n]; }

    return space;
}

/**
 * @brief Destroy a virtual address space and free all user-space tables
 */
void vmm_destroy_space(vmm_space_t *space)
{
    if (space == NULL || space->pml4_phys == 0) return;
    if (space == &kernel_space || space->pml4_phys == vmm_get_cr3()) { return; }

    uint64_t *pml4 = (uint64_t *)space->pml4_phys;

    /* Free user-space entries (indices 0-255) */
    for (uint64_t i4 = 0; i4 < 256; i4++) {
        if (!(pml4[i4] & PTE_PRESENT)) continue;

        uint64_t *pdpt = (uint64_t *)(pml4[i4] & PTE_ADDR_MASK);

        for (uint64_t i3 = 0; i3 < 512; i3++) {
            if (i4 == 0 && i3 < 2) { continue; } /* Shared kernel subtrees. */
            if (!(pdpt[i3] & PTE_PRESENT)) continue;
            if (pdpt[i3] & PTE_HUGE) {
                /* 1GB page — no sub-tables */
                /* Mapped data is owned by the process, not by the table walker. */
                continue;
            }

            uint64_t *pd = (uint64_t *)(pdpt[i3] & PTE_ADDR_MASK);

            for (uint64_t i2 = 0; i2 < 512; i2++) {
                if (!(pd[i2] & PTE_PRESENT)) continue;
                if (pd[i2] & PTE_HUGE) {
                    /* 2MB page */
                    /* Mapped data is owned by the process. */
                    continue;
                }

                uint64_t *pt = (uint64_t *)(pd[i2] & PTE_ADDR_MASK);
                for (uint64_t i1 = 0; i1 < 512; i1++) {
                    if (pt[i1] & PTE_PRESENT) {
                        /* We do NOT free the underlying physical frames here —
                         * that is the responsibility of the process manager.
                         * We only free the page table itself. */
                    }
                }
                pmm_free_frame(pd[i2] & PTE_ADDR_MASK);   /* Free PT */
            }
            pmm_free_frame(pdpt[i3] & PTE_ADDR_MASK);     /* Free PD */
        }
        pmm_free_frame(pml4[i4] & PTE_ADDR_MASK);         /* Free PDPT */
    }

    pmm_free_frame(space->pml4_phys);                     /* Free PML4 */
    space->pml4_phys = 0;
    pmm_free_frame((phys_addr_t)space);
}

/**
 * @brief Map a single virtual page → physical frame
 */
status_t vmm_map_page(vmm_space_t *space, virt_addr_t vaddr,
                       phys_addr_t paddr, uint64_t flags)
{
    if ((flags & PTE_USER) && (!space || space == &kernel_space || vaddr < 0x100000000ULL ||
        vaddr >= 0x800000000000ULL || ((flags & PTE_WRITABLE) && !(flags & PTE_NO_EXEC)))) {
        return STATUS_PERM;
    }
    if (!IS_ALIGNED(vaddr, PAGE_SIZE) || !IS_ALIGNED(paddr, PAGE_SIZE)) {
        return STATUS_INVALID;
    }
    if (((vaddr >> 47) != 0 && (vaddr >> 47) != 0x1FFFF) ||
        (paddr & ~PTE_ADDR_MASK) || !(flags & PTE_PRESENT) ||
        (flags & (PTE_ADDR_MASK | PTE_HUGE))) { return STATUS_INVALID; }

    phys_addr_t pml4_phys = (space != NULL) ? space->pml4_phys
                                             : kernel_space.pml4_phys;

    uint64_t *pml4 = (uint64_t *)pml4_phys;

    /* --- Walk / create PML4 → PDPT --- */
    uint64_t i4 = VA_PML4_IDX(vaddr);
    phys_addr_t pdpt_phys = get_or_create_table(
        &pml4[i4],
        PTE_PRESENT | PTE_WRITABLE | (flags & PTE_USER)
    );
    if (pdpt_phys == 0) return STATUS_NO_MEMORY;

    uint64_t *pdpt = (uint64_t *)pdpt_phys;

    /* --- Walk / create PDPT → PD --- */
    uint64_t i3 = VA_PDPT_IDX(vaddr);
    if (pdpt[i3] & PTE_HUGE) { return STATUS_BUSY; }
    phys_addr_t pd_phys = get_or_create_table(
        &pdpt[i3],
        PTE_PRESENT | PTE_WRITABLE | (flags & PTE_USER)
    );
    if (pd_phys == 0) return STATUS_NO_MEMORY;

    uint64_t *pd = (uint64_t *)pd_phys;

    /* --- Walk / create PD → PT --- */
    uint64_t i2 = VA_PD_IDX(vaddr);
    if (pd[i2] & PTE_HUGE) { return STATUS_BUSY; }
    phys_addr_t pt_phys = get_or_create_table(
        &pd[i2],
        PTE_PRESENT | PTE_WRITABLE | (flags & PTE_USER)
    );
    if (pt_phys == 0) return STATUS_NO_MEMORY;

    uint64_t *pt = (uint64_t *)pt_phys;

    /* --- Install the actual PTE --- */
    uint64_t i1 = VA_PT_IDX(vaddr);
    if (pt[i1] & PTE_PRESENT) { return STATUS_EXISTS; }
    pt[i1] = (paddr & PTE_ADDR_MASK) | flags;

    /* Flush TLB for this virtual address */
    tlb_flush_page(vaddr);

    return STATUS_OK;
}

/**
 * @brief Unmap a single virtual page
 */
status_t vmm_unmap_page(vmm_space_t *space, virt_addr_t vaddr)
{
    if (!IS_ALIGNED(vaddr, PAGE_SIZE) ||
        ((vaddr >> 47) != 0 && (vaddr >> 47) != 0x1FFFF)) { return STATUS_INVALID; }
    phys_addr_t pml4_phys = (space != NULL) ? space->pml4_phys
                                             : kernel_space.pml4_phys;

    uint64_t *pml4 = (uint64_t *)pml4_phys;
    uint64_t i4 = VA_PML4_IDX(vaddr);
    if (!(pml4[i4] & PTE_PRESENT)) return STATUS_NOT_FOUND;

    uint64_t *pdpt = (uint64_t *)(pml4[i4] & PTE_ADDR_MASK);
    uint64_t i3 = VA_PDPT_IDX(vaddr);
    if (!(pdpt[i3] & PTE_PRESENT)) return STATUS_NOT_FOUND;
    if (pdpt[i3] & PTE_HUGE) { return STATUS_NOT_IMPL; }

    uint64_t *pd = (uint64_t *)(pdpt[i3] & PTE_ADDR_MASK);
    uint64_t i2 = VA_PD_IDX(vaddr);
    if (!(pd[i2] & PTE_PRESENT)) return STATUS_NOT_FOUND;
    if (pd[i2] & PTE_HUGE) { return STATUS_NOT_IMPL; }

    uint64_t *pt = (uint64_t *)(pd[i2] & PTE_ADDR_MASK);
    uint64_t i1 = VA_PT_IDX(vaddr);
    if (!(pt[i1] & PTE_PRESENT)) return STATUS_NOT_FOUND;

    pt[i1] = 0;   /* Clear the PTE */
    tlb_flush_page(vaddr);

    return STATUS_OK;
}

/**
 * @brief Map a range of pages
 */
status_t vmm_map_range(vmm_space_t *space, virt_addr_t vaddr,
                        phys_addr_t paddr, uint64_t size, uint64_t flags)
{
    if (!size || size > UINT64_MAX - (PAGE_SIZE - 1) ||
        vaddr > UINT64_MAX - (size - 1) || paddr > UINT64_MAX - (size - 1)) {
        return STATUS_INVALID;
    }
    uint64_t pages = ALIGN_UP(size, PAGE_SIZE) / PAGE_SIZE;

    for (uint64_t i = 0; i < pages; i++) {
        status_t s = vmm_map_page(space,
                                   vaddr + i * PAGE_SIZE,
                                   paddr + i * PAGE_SIZE,
                                   flags);
        if (s != STATUS_OK) return s;
    }

    return STATUS_OK;
}

/**
 * @brief Walk the page tables to find the physical address for a virtual address
 */
status_t vmm_query(vmm_space_t *space, virt_addr_t vaddr,
                   phys_addr_t *out_paddr, uint64_t *out_flags)
{
    if ((vaddr >> 47) != 0 && (vaddr >> 47) != 0x1FFFF) { return STATUS_INVALID; }
    phys_addr_t pml4_phys = (space != NULL) ? space->pml4_phys
                                             : kernel_space.pml4_phys;

    uint64_t *pml4 = (uint64_t *)pml4_phys;
    uint64_t i4 = VA_PML4_IDX(vaddr);
    if (!(pml4[i4] & PTE_PRESENT)) return STATUS_NOT_FOUND;

    uint64_t *pdpt = (uint64_t *)(pml4[i4] & PTE_ADDR_MASK);
    uint64_t i3 = VA_PDPT_IDX(vaddr);
    if (!(pdpt[i3] & PTE_PRESENT)) return STATUS_NOT_FOUND;
    if (pdpt[i3] & PTE_HUGE) {
        /* 1GB page */
        if (out_paddr) *out_paddr = (pdpt[i3] & (PTE_ADDR_MASK & ~(PAGE_SIZE_1G - 1))) + (vaddr & (PAGE_SIZE_1G - 1));
        if (out_flags) *out_flags = pdpt[i3] & PTE_FLAGS_MASK;
        return STATUS_OK;
    }

    uint64_t *pd = (uint64_t *)(pdpt[i3] & PTE_ADDR_MASK);
    uint64_t i2 = VA_PD_IDX(vaddr);
    if (!(pd[i2] & PTE_PRESENT)) return STATUS_NOT_FOUND;
    if (pd[i2] & PTE_HUGE) {
        /* 2MB page */
        if (out_paddr) *out_paddr = (pd[i2] & (PTE_ADDR_MASK & ~(PAGE_SIZE_2M - 1))) + (vaddr & (PAGE_SIZE_2M - 1));
        if (out_flags) *out_flags = pd[i2] & PTE_FLAGS_MASK;
        return STATUS_OK;
    }

    uint64_t *pt = (uint64_t *)(pd[i2] & PTE_ADDR_MASK);
    uint64_t i1 = VA_PT_IDX(vaddr);
    if (!(pt[i1] & PTE_PRESENT)) return STATUS_NOT_FOUND;

    if (out_paddr) *out_paddr = (pt[i1] & PTE_ADDR_MASK) + VA_OFFSET(vaddr);
    if (out_flags) *out_flags = pt[i1] & PTE_FLAGS_MASK;

    return STATUS_OK;
}

/**
 * @brief Load an address space into CR3
 */
void vmm_switch_space(vmm_space_t *space)
{
    phys_addr_t pml4 = (space != NULL) ? space->pml4_phys
                                       : kernel_space.pml4_phys;
    vmm_set_cr3(pml4);
}

/**
 * @brief Return a pointer to the kernel address space
 */
vmm_space_t *vmm_kernel_space(void)
{
    return &kernel_space;
}
