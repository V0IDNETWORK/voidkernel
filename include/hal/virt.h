/** @file Single CPU QEMU virt bring-up interface; no MMU or user mode yet. */
#ifndef HAL_VIRT_H
#define HAL_VIRT_H
#include <kernel/types.h>
#include <boot/fdt.h>
void port_putchar(char ch);
int port_getchar(void);
void port_puts(const char *s);
void port_number(uint64_t value, unsigned base);
void port_initialize(uint64_t dtb, uint64_t minimum_base, uint64_t minimum_end, fdt_layout_t *layout);
void port_irq_start(uint32_t timebase);
uint64_t port_ticks(void);
void port_exception_test(void);
NORETURN void port_shell(const char *arch);
#endif
