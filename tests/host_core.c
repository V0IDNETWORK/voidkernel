/** @file Host-only tests of real parser, allocator and formatting code. */
#include <boot/info.h>
#include <mm/pmm.h>
#include <lib/string.h>
#include <lib/stdio.h>
#include <drivers/vga.h>
#include <drivers/serial.h>
#include <assert.h>
#include <stdio.h>

static size_t emitted;
/* Host sinks isolate formatting; they do not simulate or verify hardware. */
void vga_write(const char *buf, size_t len) { (void)buf; emitted += len; }
void serial_write(uint16_t base, const char *buf, size_t len)
{ (void)base; (void)buf; emitted += len; }
static void put32(uint8_t *p, uint32_t n)
{
    for (unsigned i = 0; i < 4; ++i) { p[i] = (uint8_t)(n >> (i * 8)); }
}
static void put64(uint8_t *p, uint64_t n)
{
    put32(p, (uint32_t)n); put32(p + 4, (uint32_t)(n >> 32));
}
static void valid_map(uint8_t *data)
{
    memset(data, 0, 80);
    put32(data, 56); put32(data + 8, 6); put32(data + 12, 40);
    put32(data + 16, 24); put64(data + 24, 0x100000);
    put64(data + 32, 0x400000); put32(data + 40, 1); put32(data + 52, 8);
}
static void test_boot(void)
{
    uint8_t data[80]; boot_info_t info;
    valid_map(data);
    assert(boot_parse_multiboot2(data, 56, &info) == STATUS_OK);
    assert(info.region_count == 1 && info.regions[0].base == 0x100000);
    for (size_t n = 0; n < 56; ++n) {
        assert(boot_parse_multiboot2(data, n, &info) != STATUS_OK);
        assert(info.region_count == 0);
    }
    put32(data + 12, 0);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put32(data + 16, 0);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put32(data + 16, 23);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put32(data + 16, 25);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put64(data + 24, UINT64_MAX - 1);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put32(data + 48, 99);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put32(data, 64); /* Bytes following an early terminator. */
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    /* Append a module at 48 and move terminator to 72. */
    valid_map(data); put32(data, 80); put32(data + 48, 3); put32(data + 52, 17);
    put32(data + 56, 0x200000); put32(data + 60, 0x204000);
    put32(data + 76, 8);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_OK);
    assert(info.reserved_count == 1 && info.reserved[0].length == 0x4000);
    valid_map(data); put32(data, 72); put32(data + 48, 12); put32(data + 52, 16);
    put32(data + 68, 8);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_OK && info.efi);
    put32(data + 52, 12);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    valid_map(data); put32(data, 80); put32(data + 48, 3); put32(data + 52, 17);
    put32(data + 56, 0x200000); put32(data + 60, 0x204000); put32(data + 76, 8);
    put32(data + 60, 0x1fffff);
    assert(boot_parse_multiboot2(data, sizeof(data), &info) == STATUS_INVALID);
    memset(&info, 0, sizeof(info));
    assert(boot_reserve(&info, UINT64_MAX, 1) == STATUS_INVALID);
    for (size_t i = 0; i < BOOT_MAX_RESERVED; ++i) {
        assert(boot_reserve(&info, i * PAGE_SIZE, PAGE_SIZE) == STATUS_OK);
    }
    assert(boot_reserve(&info, 1, 1) == STATUS_OVERFLOW);
}
static void test_pmm(void)
{
    boot_info_t info = {0};
    info.regions[0] = (boot_region_t){0, 16 * PAGE_SIZE, BOOT_MEMORY_AVAILABLE};
    info.regions[1] = (boot_region_t){4 * PAGE_SIZE + 1, 1, BOOT_MEMORY_RESERVED};
    info.region_count = 2;
    assert(boot_reserve(&info, 2 * PAGE_SIZE, PAGE_SIZE) == STATUS_OK);
    assert(pmm_init(&info, 16 * PAGE_SIZE) == STATUS_OK);
    pmm_stats_t before, after; pmm_get_stats(&before);
    assert(before.free_frames == 13);
    phys_addr_t first = pmm_alloc_frame();
    assert(first == PAGE_SIZE);
    pmm_free_frame(first + 1);
    assert(!pmm_is_free(first));
    pmm_free_frame(2 * PAGE_SIZE); /* A reservation is never owned. */
    pmm_free_frame(4 * PAGE_SIZE);
    pmm_free_frames(UINT64_MAX - PAGE_SIZE + 1, UINT64_MAX);
    pmm_get_stats(&after); assert(after.free_frames == 12);
    pmm_free_frame(first); pmm_free_frame(first);
    pmm_get_stats(&after); assert(after.free_frames == before.free_frames);
    assert(!pmm_alloc_frames(0) && !pmm_alloc_frames(UINT64_MAX));
    phys_addr_t frames[16]; size_t count = 0;
    phys_addr_t addr;
    while ((addr = pmm_alloc_frame()) != 0) {
        assert(count < 16 && addr < 16 * PAGE_SIZE); frames[count++] = addr;
    }
    assert(count == 13);
    for (size_t i = 0; i < count; ++i) { pmm_free_frame(frames[i]); }
    addr = pmm_alloc_frames(3); assert(addr == 5 * PAGE_SIZE);
    pmm_free_frames(addr, 3);
    /* Overlap and unaligned available regions are rounded inward. */
    info = (boot_info_t){0}; info.region_count = 1;
    info.regions[0] = (boot_region_t){PAGE_SIZE + 1, 3 * PAGE_SIZE, BOOT_MEMORY_AVAILABLE};
    assert(pmm_init(&info, 8 * PAGE_SIZE) == STATUS_OK);
    assert(pmm_alloc_frames(2) == 2 * PAGE_SIZE); assert(!pmm_alloc_frame());
    info.regions[0] = (boot_region_t){PMM_BOOTSTRAP_LIMIT, PAGE_SIZE, BOOT_MEMORY_AVAILABLE};
    assert(pmm_init(&info, 2 * PMM_BOOTSTRAP_LIMIT) == STATUS_NO_MEMORY);
    info.regions[0] = (boot_region_t){UINT64_MAX - 1, PAGE_SIZE, BOOT_MEMORY_AVAILABLE};
    assert(pmm_init(&info, PMM_BOOTSTRAP_LIMIT) == STATUS_INVALID);
    assert(!pmm_alloc_frame());
}
static void test_format(void)
{
    char buf[64];
    assert(ksnprintf(buf, sizeof(buf), "%016lx", (uint64_t)0x123) == 16);
    assert(strcmp(buf, "0000000000000123") == 0);
    assert(ksnprintf(buf, 4, "hello") == 5 && strcmp(buf, "hel") == 0);
    assert(ksnprintf(NULL, 0, "hello") == 5);
    emitted = 0; assert(kprintf("") == 0 && emitted == 0);
    assert(ksnprintf(buf, sizeof(buf), "%ld", (int64_t)(-__INT64_MAX__ - 1)) == 20);
    assert(strcmp(buf, "-9223372036854775808") == 0);
    char overlap[] = "abcdef"; memmove(overlap + 1, overlap, 5);
    assert(memcmp(overlap, "aabcde", 6) == 0);
}
int main(void)
{
    test_boot(); test_pmm(); test_format();
    puts("PASS: boot bounds, PMM ownership/exhaustion, formatting and memory regressions");
    return 0;
}
