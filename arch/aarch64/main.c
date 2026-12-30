/** @file QEMU virt ARM64 bring-up. No MMU, interrupts, processes or phone drivers. */
#include <kernel/types.h>
#include <hal/cpu.h>
#include <lib/string.h>
#define VIRT_UART_BASE 0x09000000ULL
static void serial_char(char c)
{
    volatile uint32_t *uart = (volatile uint32_t *)VIRT_UART_BASE;
    while (uart[0x18 / 4] & (1U << 5)) { cpu_pause(); }
    uart[0] = (uint32_t)c;
}
static void serial_text(const char *s)
{
    for (size_t i = 0; i < strlen(s); ++i) { serial_char(s[i]); }
}
NORETURN void arm64_main(uint64_t dtb);
NORETURN void arm64_main(uint64_t dtb)
{
    uint64_t el;
    __asm__ volatile("mrs %0, CurrentEL" : "=r"(el));
    serial_text("VOIDKERNEL:EARLY arch=aarch64 EL=");
    serial_char((char)('0' + ((el >> 2) & 3)));
    serial_text("\n");
    /* QEMU with an ELF -kernel uses the generic loader contract. It does not
     * promise x0=DTB. Raw images use the documented Linux boot contract. */
    if (dtb >= 0x40000000ULL && dtb < 0x48000000ULL - 8 && !(dtb & 7)) {
        const volatile uint8_t *fdt = (const volatile uint8_t *)dtb;
        if (fdt[0] == 0xd0 && fdt[1] == 0x0d && fdt[2] == 0xfe && fdt[3] == 0xed) {
            serial_text("VOIDKERNEL:DTB_HEADER_OK\n");
        }
    }
    serial_text("VOIDKERNEL:BOOT_READY arch=aarch64 platform=qemu-virt\n");
    serial_text("VOIDKERNEL:IDLE_READY\n");
    for (;;) { cpu_halt(); }
}
