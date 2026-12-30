/** @file Bootstrap entry contract. */
#ifndef KERNEL_INIT_H
#define KERNEL_INIT_H
#include <kernel/types.h>
#include <boot/info.h>
void kernel_init(uint64_t boot_data);
NORETURN void kernel_main(uint64_t boot_data);
const boot_info_t *kernel_boot_info(void);
#endif
