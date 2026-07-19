/**
 * @file include/lib/mem.h
 * @brief Kernel memory allocation interface
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef LIB_MEM_H
#define LIB_MEM_H

#include <kernel/types.h>

/**
 * @brief Initialize the early memory allocator
 */
void mem_init(void);

/**
 * @brief Early bump allocator — permanent allocations only
 *
 * @param size   Bytes to allocate
 * @param align  Alignment (power of 2)
 * @return       Pointer, or NULL on failure
 */
void *kmalloc_early(size_t size, size_t align);

/**
 * @brief Early zeroed allocator
 *
 * @param size  Bytes to allocate
 * @return      Zeroed pointer, or NULL on failure
 */
void *kzalloc_early(size_t size);

/**
 * @brief General-purpose kernel allocator (delegates to early allocator now)
 *
 * @param size  Bytes to allocate
 * @return      Pointer, or NULL on failure
 */
void *kmalloc(size_t size);

/**
 * @brief Zeroed general-purpose kernel allocator
 *
 * @param size  Bytes to allocate
 * @return      Zeroed pointer, or NULL on failure
 */
void *kzalloc(size_t size);

/**
 * @brief Free kernel memory (no-op until Stage 2 slab allocator)
 *
 * @param ptr  Pointer to free
 */
void kfree(void *ptr);

/**
 * @brief Resize a kernel allocation
 *
 * @param ptr       Existing pointer
 * @param old_size  Previous allocation size
 * @param new_size  New size
 * @return          New pointer, or NULL on failure
 */
void *krealloc(void *ptr, size_t old_size, size_t new_size);

/**
 * @brief Return total bytes allocated by the early allocator
 */
uint64_t mem_early_used(void);

#endif /* LIB_MEM_H */
