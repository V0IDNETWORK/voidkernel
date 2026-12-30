/** @file Coalescing first-fit heap. Single CPU; metadata is never exposed to users. */
#ifndef MM_HEAP_H
#define MM_HEAP_H
#include <kernel/types.h>
status_t heap_init(void *memory, size_t size);
void *heap_alloc(size_t size);
void heap_free(void *memory);
size_t heap_available(void);
#endif
