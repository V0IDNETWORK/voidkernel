/**
 * @file kernel/elf.c
 * @brief ELF64 executable loader
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <kernel/elf.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <lib/string.h>
#include <kernel/types.h>

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Validate an ELF64 header
 */
status_t elf_validate(const elf64_ehdr_t *ehdr)
{
    if (!ehdr) return STATUS_INVALID;

    /* Check magic */
    if (ehdr->e_ident[EI_MAG0] != ELF_MAGIC0 ||
        ehdr->e_ident[EI_MAG1] != ELF_MAGIC1 ||
        ehdr->e_ident[EI_MAG2] != ELF_MAGIC2 ||
        ehdr->e_ident[EI_MAG3] != ELF_MAGIC3) {
        return STATUS_INVALID;
    }

    /* Must be 64-bit */
    if (ehdr->e_ident[EI_CLASS] != ELFCLASS64) {
        return STATUS_INVALID;
    }

    /* Must be little-endian */
    if (ehdr->e_ident[EI_DATA] != ELFDATA2LSB) {
        return STATUS_INVALID;
    }

    /* Must be current version */
    if (ehdr->e_version != EV_CURRENT) {
        return STATUS_INVALID;
    }

    /* Must be x86_64 */
    if (ehdr->e_machine != EM_X86_64) {
        return STATUS_INVALID;
    }

    /* Must be executable or shared object */
    if (ehdr->e_type != ET_EXEC && ehdr->e_type != ET_DYN) {
        return STATUS_INVALID;
    }

    /* Entry point must be non-zero for executables */
    if (ehdr->e_type == ET_EXEC && ehdr->e_entry == 0) {
        return STATUS_INVALID;
    }

    return STATUS_OK;
}

/**
 * @brief Get the ELF64 header from binary data
 */
const elf64_ehdr_t *elf_get_header(const void *data, size_t size)
{
    if (!data || size < sizeof(elf64_ehdr_t)) return NULL;
    return (const elf64_ehdr_t *)data;
}

/**
 * @brief Convert ELF segment permission flags to VMM PTE flags
 */
uint64_t elf_flags_to_pte(uint32_t elf_flags)
{
    uint64_t pte = PTE_PRESENT | PTE_USER;

    if (elf_flags & PF_W) {
        pte |= PTE_WRITABLE;
    }

    /* NX bit: set if NOT executable */
    if (!(elf_flags & PF_X)) {
        pte |= PTE_NO_EXEC;
    }

    return pte;
}

/**
 * @brief Load an ELF64 binary into a virtual address space
 */
status_t elf_load(const void *data, size_t size,
                   vmm_space_t *space, elf_load_result_t *result)
{
    if (!data || !space || !result) return STATUS_INVALID;

    const elf64_ehdr_t *ehdr = elf_get_header(data, size);
    if (!ehdr) return STATUS_INVALID;

    status_t s = elf_validate(ehdr);
    if (s != STATUS_OK) return s;

    /* Initialize result */
    result->entry       = ehdr->e_entry;
    result->load_base   = UINT64_MAX;
    result->load_end    = 0;
    result->phdr_vaddr  = 0;
    result->phdr_count  = ehdr->e_phnum;
    result->phdr_size   = ehdr->e_phentsize;

    /* Bounds check: program header table must fit within data */
    if (ehdr->e_phoff + (uint64_t)ehdr->e_phnum * ehdr->e_phentsize > size) {
        return STATUS_INVALID;
    }

    const uint8_t *bytes = (const uint8_t *)data;

    /* Walk program headers */
    for (uint16_t i = 0; i < ehdr->e_phnum; i++) {
        const elf64_phdr_t *phdr = (const elf64_phdr_t *)
            (bytes + ehdr->e_phoff + (uint64_t)i * ehdr->e_phentsize);

        if (phdr->p_type == PT_PHDR) {
            result->phdr_vaddr = phdr->p_vaddr;
        }

        if (phdr->p_type != PT_LOAD) {
            continue;   /* Skip non-loadable segments */
        }

        if (phdr->p_memsz == 0) {
            continue;   /* Nothing to load */
        }

        /* Validate segment bounds */
        if (phdr->p_offset + phdr->p_filesz > size) {
            return STATUS_INVALID;
        }

        /* Track load extents */
        if (phdr->p_vaddr < result->load_base) {
            result->load_base = phdr->p_vaddr;
        }
        uint64_t seg_end = phdr->p_vaddr + phdr->p_memsz;
        if (seg_end > result->load_end) {
            result->load_end = seg_end;
        }

        /* Calculate number of pages needed for this segment */
        uint64_t vaddr_aligned = ALIGN_DOWN(phdr->p_vaddr, PAGE_SIZE);
        uint64_t vend_aligned  = ALIGN_UP(phdr->p_vaddr + phdr->p_memsz, PAGE_SIZE);
        uint64_t pages_needed  = (vend_aligned - vaddr_aligned) / PAGE_SIZE;

        /* Allocate physical frames for this segment */
        phys_addr_t phys_base = pmm_alloc_frames(pages_needed);
        if (phys_base == 0) {
            return STATUS_NO_MEMORY;
        }

        /* Zero the entire physical region (handles BSS) */
        memset((void *)phys_base, 0, pages_needed * PAGE_SIZE);

        /* Copy file data into the physical region */
        if (phdr->p_filesz > 0) {
            /* Offset within the first frame due to alignment */
            uint64_t page_offset = phdr->p_vaddr - vaddr_aligned;
            const void *src = bytes + phdr->p_offset;
            void *dst = (void *)(phys_base + page_offset);
            memcpy(dst, src, (size_t)phdr->p_filesz);
        }

        /* Map each page into the virtual address space */
        uint64_t pte_flags = elf_flags_to_pte(phdr->p_flags);

        for (uint64_t pg = 0; pg < pages_needed; pg++) {
            virt_addr_t  vaddr = vaddr_aligned + pg * PAGE_SIZE;
            phys_addr_t  paddr = phys_base    + pg * PAGE_SIZE;

            s = vmm_map_page(space, vaddr, paddr, pte_flags);
            if (s != STATUS_OK) {
                pmm_free_frames(phys_base, pages_needed);
                return s;
            }
        }
    }

    if (result->load_base == UINT64_MAX) {
        /* No PT_LOAD segments found */
        return STATUS_INVALID;
    }

    return STATUS_OK;
}
