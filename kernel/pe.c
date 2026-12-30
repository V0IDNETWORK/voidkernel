/** @file PE32+ x64 subset. No casts of untrusted bytes to packed structs. */
#include <kernel/pe.h>
#include <lib/string.h>
static uint16_t r16(const uint8_t *p) { return (uint16_t)p[0] | (uint16_t)p[1] << 8; }
static uint32_t r32(const uint8_t *p) { return (uint32_t)r16(p) | (uint32_t)r16(p + 2) << 16; }
static uint64_t r64(const uint8_t *p) { return r32(p) | (uint64_t)r32(p + 4) << 32; }
static void w64(uint8_t *p, uint64_t value)
{ for (unsigned n = 0; n < 8; ++n) { p[n] = (uint8_t)(value >> (n * 8)); } }
static bool within(size_t at, size_t bytes, size_t limit)
{ return at <= limit && bytes <= limit - at; }
static bool ascii(const uint8_t *image, uint32_t size, uint32_t at, unsigned max)
{
    for (unsigned n = 0; n < max; ++n) {
        if (!within(at, 1, size)) { return false; }
        if (!image[at]) { return true; }
        if (image[at] < 32 || image[at] > 126) { return false; }
        ++at;
    }
    return false;
}
status_t pe_parse(const void *data, size_t size, pe_info_t *out)
{
    if (!out) { return STATUS_INVALID; }
    memset(out, 0, sizeof(*out));
    if (!data || size < 64 || size > 65536) { return STATUS_INVALID; }
    const uint8_t *p = data;
    if (r16(p) != 0x5A4D) { return STATUS_INVALID; }
    uint32_t pe = r32(p + 60);
    if (pe < 64 || !within(pe, 24, size) || r32(p + pe) != 0x4550) { return STATUS_INVALID; }
    uint16_t n = r16(p + pe + 6), optional = r16(p + pe + 20);
    if (r16(p + pe + 4) != 0x8664) { return STATUS_NOT_IMPL; }
    size_t opt = pe + 24;
    if (!n || n > PE_MAX_SECTIONS || optional < 112 || !within(opt, optional, size) ||
        r16(p + opt) != 0x20B || !within(opt + optional, (size_t)n * 40, size)) { return STATUS_INVALID; }
    uint32_t image = r32(p + opt + 56), headers = r32(p + opt + 60), count = r32(p + opt + 108);
    if (!image || image > PE_MAX_IMAGE || (image & 4095) || !headers || headers > size ||
        headers > image || headers < opt + optional + (size_t)n * 40 || count > 16 ||
        count > (optional - 112U) / 8 || r32(p + opt + 32) != 4096) { return STATUS_INVALID; }
    uint32_t file_alignment = r32(p + opt + 36);
    if (file_alignment < 512 || file_alignment > 65536 ||
        (file_alignment & (file_alignment - 1)) || headers % file_alignment) { return STATUS_INVALID; }
    pe_info_t info = {.preferred = r64(p + opt + 24), .image_size = image,
        .header_size = headers, .entry = r32(p + opt + 16), .section_count = n,
        .dll = (r16(p + pe + 22) & 0x2000) != 0};
    for (unsigned i = 0; i < count; ++i) {
        uint32_t rva = r32(p + opt + 112 + i * 8), bytes = r32(p + opt + 116 + i * 8);
        /* Certificate directory contains a file offset rather than an RVA. */
        if (!!rva != !!bytes || (i != 4 && !within(rva, bytes, image)) ||
            (i == 4 && !within(rva, bytes, size))) { return STATUS_INVALID; }
        info.directory[i][0] = rva; info.directory[i][1] = bytes;
    }
    if (info.directory[9][1] || info.directory[14][1] || info.directory[13][1]) { return STATUS_NOT_IMPL; }
    bool executable_entry = info.dll && info.entry == 0;
    for (unsigned i = 0; i < n; ++i) {
        const uint8_t *s = p + opt + optional + i * 40;
        uint32_t rva = r32(s + 12), raw_size = r32(s + 16), raw = r32(s + 20);
        uint32_t bytes = MAX(r32(s + 8), raw_size), flags = r32(s + 36);
        if (!bytes || (rva & 4095) || rva < ALIGN_UP(headers, 4096U) ||
            !within(rva, ALIGN_UP(bytes, 4096ULL), image) ||
            (raw_size && (raw < headers || raw % file_alignment ||
                          raw_size % file_alignment || !within(raw, raw_size, size))) ||
            ((flags & 0xA0000000U) == 0xA0000000U)) { return STATUS_INVALID; }
        for (unsigned j = 0; j < i; ++j) {
            const pe_section_t *other = &info.sections[j];
            if (rva < other->rva + ALIGN_UP(other->size, 4096U) && other->rva < rva + ALIGN_UP(bytes, 4096U)) {
                return STATUS_INVALID;
            }
        }
        info.sections[i] = (pe_section_t){rva, bytes, raw, raw_size, flags};
        if (info.entry >= rva && info.entry - rva < bytes && (flags & 0x20000000U)) { executable_entry = true; }
    }
    if (!executable_entry) { return STATUS_INVALID; }
    *out = info; return STATUS_OK;
}
status_t pe_materialize(const void *file, size_t size, const pe_info_t *info, void *image, size_t capacity)
{
    if (!file || !info || !image || capacity < info->image_size || info->header_size > size ||
        info->section_count > PE_MAX_SECTIONS) { return STATUS_INVALID; }
    memset(image, 0, info->image_size); memcpy(image, file, info->header_size);
    for (unsigned n = 0; n < info->section_count; ++n) {
        const pe_section_t *s = &info->sections[n];
        if (!within(s->raw, s->raw_size, size) || !within(s->rva, s->raw_size, info->image_size)) { return STATUS_INVALID; }
        if (s->raw_size) { memcpy((uint8_t *)image + s->rva, (const uint8_t *)file + s->raw, s->raw_size); }
    }
    return STATUS_OK;
}
status_t pe_relocate(void *data, const pe_info_t *info, uint64_t base)
{
    uint8_t *image = data;
    if (!image || !info || base > UINT64_MAX - info->image_size) { return STATUS_INVALID; }
    if (base == info->preferred) { return STATUS_OK; }
    uint32_t at = info->directory[5][0], size = info->directory[5][1];
    if (!size) { return STATUS_NOT_IMPL; }
    if (!within(at, size, info->image_size)) { return STATUS_INVALID; }
    uint32_t end = at + size;
    while (at < end) {
        if (!within(at, 8, end)) { return STATUS_INVALID; }
        uint32_t page = r32(image + at), bytes = r32(image + at + 4);
        if ((page & 4095) || bytes < 8 || (bytes & 1) || !within(at, bytes, end)) { return STATUS_INVALID; }
        for (uint32_t n = 8; n < bytes; n += 2) {
            uint16_t item = r16(image + at + n); unsigned type = item >> 12;
            if (!type) { continue; }
            if (type != 10 || !within(page, item & 4095U, info->image_size)) { return STATUS_INVALID; }
            uint32_t target = page + (item & 4095U);
            if (!within(target, 8, info->image_size)) { return STATUS_INVALID; }
            uint64_t value = r64(image + target);
            if (value < info->preferred || value - info->preferred >= info->image_size) { return STATUS_INVALID; }
            w64(image + target, base + (value - info->preferred));
        }
        at += bytes;
    }
    return STATUS_OK;
}
uint64_t pe_export(const void *data, const pe_info_t *info, uint64_t base, const char *name, unsigned ordinal)
{
    const uint8_t *image = data;
    if (!image || !info) { return 0; }
    uint32_t ex = info->directory[0][0], size = info->directory[0][1];
    if (size < 40 || !within(ex, size, info->image_size)) { return 0; }
    uint32_t first = r32(image + ex + 16), functions = r32(image + ex + 20), names = r32(image + ex + 24);
    uint32_t ftab = r32(image + ex + 28), ntab = r32(image + ex + 32), otab = r32(image + ex + 36);
    if (functions > 256 || names > 256 || !within(ftab, functions * 4, info->image_size) ||
        !within(ntab, names * 4, info->image_size) || !within(otab, names * 2, info->image_size)) { return 0; }
    unsigned index = functions;
    if (name) {
        for (unsigned n = 0; n < names; ++n) {
            uint32_t str = r32(image + ntab + n * 4);
            if (!ascii(image, info->image_size, str, 128)) { return 0; }
            if (!strcmp((const char *)image + str, name)) { index = r16(image + otab + n * 2); break; }
        }
    } else if (ordinal >= first && ordinal - first < functions) { index = ordinal - first; }
    if (index >= functions) { return 0; }
    uint32_t target = r32(image + ftab + index * 4);
    if (!target || (target >= ex && target - ex < size)) { return 0; }
    for (unsigned n = 0; n < info->section_count; ++n) {
        const pe_section_t *s = &info->sections[n];
        if (target >= s->rva && target - s->rva < s->size && (s->flags & 0x20000000U)) { return base + target; }
    }
    return 0;
}
static bool kernel32_name(const char *s)
{
    const char *target = "kernel32.dll";
    while (*s && *target) {
        char c = *s++;
        if (c >= 'A' && c <= 'Z') { c = (char)(c + 'a' - 'A'); }
        if (c != *target++) { return false; }
    }
    return !*s && !*target;
}
status_t pe_bind(void *data, const pe_info_t *info, const void *dll, const pe_info_t *dll_info, uint64_t dll_base)
{
    uint8_t *image = data;
    if (!image || !info || !dll || !dll_info) { return STATUS_INVALID; }
    uint32_t at = info->directory[1][0], size = info->directory[1][1];
    if (!size) { return STATUS_OK; }
    if (!within(at, size, info->image_size)) { return STATUS_INVALID; }
    for (unsigned n = 0; n < 64 && (uint64_t)n * 20 + 20 <= size; ++n) {
        const uint8_t *desc = image + at + n * 20;
        uint32_t thunk = r32(desc), name = r32(desc + 12), iat = r32(desc + 16);
        if (!r32(desc) && !r32(desc + 4) && !r32(desc + 8) && !name && !iat) { return STATUS_OK; }
        if (!ascii(image, info->image_size, name, 128)) { return STATUS_INVALID; }
        if (!kernel32_name((const char *)image + name)) { return STATUS_NOT_IMPL; }
        if (!thunk) { thunk = iat; }
        bool ended = false;
        for (unsigned i = 0; i < 512; ++i) {
            if (!within(thunk, 8, info->image_size) || !within(iat, 8, info->image_size)) { return STATUS_INVALID; }
            uint64_t value = r64(image + thunk);
            if (!value) { ended = true; break; }
            const char *symbol = NULL; unsigned ordinal = (unsigned)value & 65535;
            if (!(value & (1ULL << 63))) {
                if (value > UINT32_MAX - 2U || !ascii(image, info->image_size, (uint32_t)value + 2, 128)) { return STATUS_INVALID; }
                symbol = (const char *)image + value + 2;
            }
            uint64_t address = pe_export(dll, dll_info, dll_base, symbol, ordinal);
            if (!address) { return STATUS_NOT_IMPL; }
            w64(image + iat, address); thunk += 8; iat += 8;
        }
        if (!ended) { return STATUS_INVALID; }
    }
    return STATUS_INVALID;
}
