/** @file Restricted, bounded PE32+ metadata and image preparation. */
#ifndef KERNEL_PE_H
#define KERNEL_PE_H
#include <kernel/types.h>
#define PE_MAX_SECTIONS 32
#define PE_MAX_IMAGE (1024U * 1024U)
typedef struct { uint32_t rva, size, raw, raw_size, flags; } pe_section_t;
typedef struct {
    uint64_t preferred;
    uint32_t image_size, header_size, entry, directory[16][2];
    unsigned section_count;
    bool dll;
    pe_section_t sections[PE_MAX_SECTIONS];
} pe_info_t;
status_t pe_parse(const void *data, size_t size, pe_info_t *out);
status_t pe_materialize(const void *file, size_t size, const pe_info_t *info, void *image, size_t capacity);
status_t pe_relocate(void *image, const pe_info_t *info, uint64_t base);
status_t pe_bind(void *image, const pe_info_t *info, const void *dll, const pe_info_t *dll_info, uint64_t dll_base);
uint64_t pe_export(const void *image, const pe_info_t *info, uint64_t base, const char *name, unsigned ordinal);
#endif
