/** @file Bounded Multiboot2-to-common boot adapter. No hardware instructions. */
#include <boot/info.h>
#include <lib/string.h>

static uint32_t read32(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 |
           (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static uint64_t read64(const uint8_t *p)
{
    return read32(p) | (uint64_t)read32(p + 4) << 32;
}

status_t boot_reserve(boot_info_t *info, uint64_t base, uint64_t length)
{
    if (!info || length == 0 || base > UINT64_MAX - length) {
        return STATUS_INVALID;
    }
    if (info->reserved_count >= BOOT_MAX_RESERVED) {
        return STATUS_OVERFLOW;
    }
    info->reserved[info->reserved_count++] =
        (boot_region_t){base, length, BOOT_MEMORY_RESERVED};
    return STATUS_OK;
}

static status_t parse(const uint8_t *data, size_t available, boot_info_t *out)
{
    if (available < 16) { return STATUS_INVALID; }
    uint32_t total = read32(data);
    if (total < 16 || total > available || total > BOOT_INFO_MAX_BYTES ||
        (total & 7) || read32(data + 4) != 0) {
        return STATUS_INVALID;
    }
    bool saw_map = false;
    for (size_t offset = 8; offset <= total - 8;) {
        const uint8_t *tag = data + offset;
        uint32_t type = read32(tag);
        uint32_t size = read32(tag + 4);
        if (size < 8 || size > total - offset) { return STATUS_INVALID; }
        size_t step = ((size_t)size + 7) & ~(size_t)7;
        if (step > total - offset) { return STATUS_INVALID; }
        if (type == 0) {
            if (size != 8 || offset + 8 != total || !saw_map) {
                return STATUS_INVALID;
            }
            out->source_bytes = total;
            return STATUS_OK;
        }
        if (type == 6) {
            if (saw_map || size < 16) { return STATUS_INVALID; }
            uint32_t stride = read32(tag + 8);
            if (stride < 24 || read32(tag + 12) != 0 ||
                (size - 16) % stride != 0) { return STATUS_INVALID; }
            size_t count = (size - 16) / stride;
            if (count == 0 || count > BOOT_MAX_REGIONS) { return STATUS_OVERFLOW; }
            for (size_t i = 0; i < count; ++i) {
                const uint8_t *entry = tag + 16 + i * stride;
                uint64_t base = read64(entry);
                uint64_t length = read64(entry + 8);
                if (length == 0 || base > UINT64_MAX - length) { return STATUS_INVALID; }
                out->regions[out->region_count++] = (boot_region_t){
                    base, length, read32(entry + 16) == 1 ?
                    BOOT_MEMORY_AVAILABLE : BOOT_MEMORY_RESERVED};
            }
            saw_map = true;
        } else if (type == 3) {
            if (size < 17 || tag[size - 1] != 0) { return STATUS_INVALID; }
            uint64_t start = read32(tag + 8), end = read32(tag + 12);
            if (end <= start) { return STATUS_INVALID; }
            status_t status = boot_reserve(out, start, end - start);
            if (status != STATUS_OK) { return status; }
        } else if (type == 12 || type == 20) {
            if (size != 16) { return STATUS_INVALID; }
            out->efi = true;
        } else if (type == 11 || type == 19) {
            if (size != 12) { return STATUS_INVALID; }
            out->efi = true;
        } else if (type == 18) {
            /* Active EFI boot services require a different memory lifecycle. */
            return STATUS_NOT_IMPL;
        } else if (type == 8) {
            if (size < 32) { return STATUS_INVALID; }
            out->text_console = tag[29] == 2 && read64(tag + 8) == 0xB8000 &&
                                read32(tag + 20) == 80 && read32(tag + 24) == 25;
        }
        offset += step;
    }
    return STATUS_INVALID;
}

status_t boot_parse_multiboot2(const void *data, size_t accessible, boot_info_t *out)
{
    if (!out) { return STATUS_INVALID; }
    memset(out, 0, sizeof(*out));
    if (!data) { return STATUS_INVALID; }
    status_t status = parse(data, accessible, out);
    if (status != STATUS_OK) { memset(out, 0, sizeof(*out)); }
    return status;
}
