#include <boot/fdt.h>
#include <lib/string.h>
static uint32_t be32(const uint8_t *p)
{ return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3]; }
static uint64_t cells(const uint8_t *p, unsigned n)
{ return n == 2 ? (uint64_t)be32(p) << 32 | be32(p + 4) : be32(p); }
static bool within(size_t at, size_t bytes, size_t limit)
{ return at <= limit && bytes <= limit - at; }
status_t fdt_layout(const void *data, size_t accessible, fdt_layout_t *out)
{
    if (!out) { return STATUS_INVALID; }
    memset(out, 0, sizeof(*out));
    if (!data || accessible < 40) { return STATUS_INVALID; }
    const uint8_t *p = data;
    uint32_t total = be32(p + 4), structure = be32(p + 8), strings = be32(p + 12);
    uint32_t str_size = be32(p + 32), struct_size = be32(p + 36);
    if (be32(p) != 0xD00DFEED || total < 40 || total > accessible || total > 1024 * 1024 ||
        be32(p + 20) < 17 || be32(p + 24) > 17 || structure < 40 || strings < 40 || (structure & 3) ||
        !within(structure, struct_size, total) || !within(strings, str_size, total)) { return STATUS_INVALID; }
    uint32_t at = structure, end = structure + struct_size;
    unsigned depth = 0, address_cells = 2, size_cells = 2;
    bool memory = false, cpus = false, found = false;
    fdt_layout_t result = {.total_bytes = total};
    while (within(at, 4, end)) {
        uint32_t token = be32(p + at); at += 4;
        if (token == 1) {
            size_t length = strnlen((const char *)p + at, end - at);
            if (length == end - at || depth >= 32) { return STATUS_INVALID; }
            if (depth == 1) {
                memory = !strncmp((const char *)p + at, "memory@", 7) || !strcmp((const char *)p + at, "memory");
                cpus = !strcmp((const char *)p + at, "cpus");
            }
            size_t step = ALIGN_UP(length + 1, 4U);
            if (!within(at, step, end)) { return STATUS_INVALID; }
            at += (uint32_t)step; ++depth;
        } else if (token == 2) {
            if (!depth) { return STATUS_INVALID; }
            if (depth == 2) { memory = false; cpus = false; }
            --depth;
        } else if (token == 3) {
            if (!depth || !within(at, 8, end)) { return STATUS_INVALID; }
            uint32_t bytes = be32(p + at), name = be32(p + at + 4); at += 8;
            if (name >= str_size || !within(at, ALIGN_UP((uint64_t)bytes, 4ULL), end)) { return STATUS_INVALID; }
            const char *property = (const char *)p + strings + name;
            if (strnlen(property, str_size - name) == str_size - name) { return STATUS_INVALID; }
            if (depth == 1 && !strcmp(property, "#address-cells")) {
                if (bytes != 4 || be32(p + at) < 1 || be32(p + at) > 2) { return STATUS_NOT_IMPL; }
                address_cells = be32(p + at);
            } else if (depth == 1 && !strcmp(property, "#size-cells")) {
                if (bytes != 4 || be32(p + at) < 1 || be32(p + at) > 2) { return STATUS_NOT_IMPL; }
                size_cells = be32(p + at);
            } else if (depth == 2 && memory && !strcmp(property, "reg")) {
                if (found || bytes < (address_cells + size_cells) * 4) { return STATUS_INVALID; }
                result.ram_base = cells(p + at, address_cells);
                result.ram_size = cells(p + at + address_cells * 4, size_cells);
                if (!result.ram_size || result.ram_size > UINT64_MAX - result.ram_base) { return STATUS_INVALID; }
                found = true;
            } else if (depth == 2 && cpus && !strcmp(property, "timebase-frequency")) {
                if (bytes != 4) { return STATUS_INVALID; }
                result.timebase_hz = be32(p + at);
            }
            at += (uint32_t)ALIGN_UP((uint64_t)bytes, 4ULL);
        } else if (token == 9) {
            if (depth || !found) { return STATUS_INVALID; }
            *out = result; return STATUS_OK;
        } else if (token != 4) { return STATUS_INVALID; }
    }
    return STATUS_INVALID;
}
