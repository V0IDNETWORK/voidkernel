/**
 * @file include/arch/x86_64/paging.h
 * @brief x86_64 CPU paging feature management
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef ARCH_X86_64_PAGING_H
#define ARCH_X86_64_PAGING_H

#include <kernel/types.h>
#include <mm/vmm.h>

/**
 * @brief Initialize CPU paging features (WP, PGE, SMEP, SMAP)
 */
void paging_init_cpu(void);

/**
 * @brief Flush the full TLB
 */
void paging_flush_tlb(void);

/**
 * @brief Flush one TLB entry by virtual address
 * @param vaddr Virtual address
 */
void paging_flush_tlb_page(virt_addr_t vaddr);

/** @brief Check CPU support for 1 GiB huge pages */
bool paging_has_1gb_pages(void);

/** @brief Check if SMEP is currently enabled */
bool paging_smep_enabled(void);

/** @brief Check if SMAP is currently enabled */
bool paging_smap_enabled(void);

/** @brief Allow kernel to read/write user pages (STAC) */
void paging_smap_enable_access(void);

/** @brief Restore SMAP protection (CLAC) */
void paging_smap_disable_access(void);

#endif /* ARCH_X86_64_PAGING_H */
