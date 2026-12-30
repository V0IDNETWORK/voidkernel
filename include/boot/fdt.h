/** @file Bounded subset of flattened device tree metadata for QEMU virt ports. */
#ifndef BOOT_FDT_H
#define BOOT_FDT_H
#include <kernel/types.h>
typedef struct { uint64_t ram_base, ram_size; uint32_t timebase_hz, total_bytes; } fdt_layout_t;
status_t fdt_layout(const void *data, size_t accessible, fdt_layout_t *out);
#endif
