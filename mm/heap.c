#include <mm/heap.h>
#include <hal/cpu.h>
#define HEAP_MAGIC 0x564F494448454150ULL
typedef struct block { uint64_t magic; size_t size; struct block *next; bool free; } block_t;
_Static_assert(sizeof(block_t) % 16 == 0, "aligned payload required");
static block_t *first;
static uintptr_t begin, end;
status_t heap_init(void *memory, size_t size)
{
    if (!memory || ((uintptr_t)memory & 15) || size < sizeof(block_t) + 16 ||
        size > SIZE_MAX - (uintptr_t)memory) { return STATUS_INVALID; }
    begin = (uintptr_t)memory; end = begin + size;
    first = memory; *first = (block_t){HEAP_MAGIC, (size - sizeof(block_t)) & ~(size_t)15, NULL, true};
    return STATUS_OK;
}
void *heap_alloc(size_t size)
{
    if (!size || size > SIZE_MAX - 15) { return NULL; }
    size = (size + 15) & ~(size_t)15;
    uint64_t flags = cpu_irq_save();
    for (block_t *b = first; b; b = b->next) {
        if (!b->free || b->size < size) { continue; }
        if (b->size - size >= sizeof(block_t) + 16) {
            block_t *split = (block_t *)((uint8_t *)(b + 1) + size);
            *split = (block_t){HEAP_MAGIC, b->size - size - sizeof(block_t), b->next, true};
            b->next = split; b->size = size;
        }
        b->free = false; cpu_irq_restore(flags); return b + 1;
    }
    cpu_irq_restore(flags); return NULL;
}
void heap_free(void *memory)
{
    uintptr_t ptr = (uintptr_t)memory;
    if (!ptr || ptr < begin + sizeof(block_t) || ptr >= end || (ptr & 15)) { return; }
    uint64_t flags = cpu_irq_save();
    for (block_t *b = first; b; b = b->next) {
        if (b + 1 == memory) { b->free = true; break; }
    }
    for (block_t *b = first; b && b->next;) {
        if (b->free && b->next->free) {
            block_t *next = b->next;
            b->size += sizeof(block_t) + next->size; b->next = next->next;
        } else { b = b->next; }
    }
    cpu_irq_restore(flags);
}
size_t heap_available(void)
{
    size_t size = 0; uint64_t flags = cpu_irq_save();
    for (block_t *b = first; b; b = b->next) { if (b->free) { size += b->size; } }
    cpu_irq_restore(flags); return size;
}
