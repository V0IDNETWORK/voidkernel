#include <assert.h>
#include <stdio.h>
#include <mm/heap.h>
#include <fs/ramfs.h>
#include <lib/string.h>
static uint8_t arena[4 * 1024 * 1024] ALIGNED(16);
int main(void)
{
    assert(heap_init(arena, sizeof(arena)) == STATUS_OK);
    size_t available = heap_available();
    void *a = heap_alloc(1), *b = heap_alloc(1000);
    assert(a && b && !((uintptr_t)a & 15));
    heap_free((uint8_t *)a + 16); heap_free(a); heap_free(a); heap_free(b);
    assert(heap_available() == available); assert(!heap_alloc(SIZE_MAX));
    ramfs_init();
    int n = ramfs_create("/home/test.txt", false); assert(n > 0);
    assert(ramfs_write((unsigned)n, 0, "abc", 3) == STATUS_OK);
    assert(ramfs_write((unsigned)n, RAMFS_MAX_FILE, "x", 1) == STATUS_INVALID);
    assert(ramfs_write((unsigned)n, SIZE_MAX, "x", 1) == STATUS_INVALID);
    assert(ramfs_copy("/home/test.txt", "/home/copy.txt") == STATUS_OK);
    int copy = ramfs_lookup("/home/copy.txt"); assert(copy > 0);
    assert(!memcmp(ramfs_node((unsigned)copy)->data, "abc", 3));
    assert(ramfs_move("/home/copy.txt", "/home/moved.txt") == STATUS_OK);
    assert(ramfs_lookup("/home/copy.txt") < 0);
    assert(ramfs_remove("/home") == STATUS_BUSY);
    assert(ramfs_create("/home/sub", true) > 0);
    assert(ramfs_move("/home", "/home/sub/invalid") == STATUS_INVALID);
    assert(ramfs_lookup("/home/../../") == 0);
    assert(ramfs_create("/home/..", false) == STATUS_INVALID);
    assert(ramfs_remove("/home/test.txt") == STATUS_OK);
    ramfs_init();
    puts("PASS: heap alignment/coalescing/invalid-free and RAMFS bounds/copy/move/tree invariants");
    return 0;
}
