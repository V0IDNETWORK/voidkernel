/** @file Boot protocol adapter output. All ranges are physical and half-open. */
#ifndef BOOT_INFO_H
#define BOOT_INFO_H
#include <kernel/types.h>
#define BOOT_MAX_REGIONS 128
#define BOOT_MAX_RESERVED 32
#define BOOT_INFO_MAX_BYTES (1024U * 1024U)
#define BOOT_MEMORY_AVAILABLE 1U
#define BOOT_MEMORY_RESERVED 2U
typedef struct {
    uint64_t base;
    uint64_t length;
    uint32_t type;
} boot_region_t;
typedef struct {
    uint64_t address;
    uint32_t pitch, width, height;
    uint8_t red, green, blue;
    bool valid;
} boot_framebuffer_t;
typedef struct {
    boot_framebuffer_t framebuffer;
    boot_region_t regions[BOOT_MAX_REGIONS];
    boot_region_t reserved[BOOT_MAX_RESERVED];
    size_t region_count;
    size_t reserved_count;
    uint32_t source_bytes;
    bool efi;
    bool text_console;
} boot_info_t;
/** Parse an accessible byte span. On error output is zeroed and unusable. */
status_t boot_parse_multiboot2(const void *data, size_t accessible, boot_info_t *out);
/** Append a reservation; rejects wraparound and a full reservation table. */
status_t boot_reserve(boot_info_t *info, uint64_t base, uint64_t length);
#endif
