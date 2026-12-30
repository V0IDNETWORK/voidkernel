/** @file Single-hart QEMU virt bootstrap. No MMU, IRQs or user runtime. */
#include <kernel/types.h>
#include <hal/cpu.h>
#define VIRT_UART_BASE 0x10000000ULL
#define VIRT_RAM_START 0x80000000ULL
#define VIRT_RAM_MIN_END 0x88000000ULL
static void serial_char(char c)
{
    volatile uint8_t *uart = (volatile uint8_t *)VIRT_UART_BASE;
    while (!(uart[5] & (1U << 5))) { cpu_pause(); }
    uart[0] = (uint8_t)c;
}
static void serial_text(const char *text)
{
    while (*text) { serial_char(*text++); }
}
NORETURN void riscv64_main(uint64_t hart, uint64_t dtb);
NORETURN void riscv64_main(uint64_t hart, uint64_t dtb)
{
    serial_text("VOIDKERNEL:EARLY arch=riscv64 mode=S hart=");
    serial_char(hart < 10 ? (char)('0' + hart) : '?');
    serial_text("\n");
    /* Only the header in the minimum supported 128 MiB virt RAM is read.
     * This is not a complete FDT parser or hardware discovery contract. */
    if (dtb >= VIRT_RAM_START && dtb <= VIRT_RAM_MIN_END - 8 && !(dtb & 7)) {
        const volatile uint8_t *fdt = (const volatile uint8_t *)dtb;
        if (fdt[0] == 0xd0 && fdt[1] == 0x0d && fdt[2] == 0xfe && fdt[3] == 0xed) {
            serial_text("VOIDKERNEL:DTB_HEADER_OK\n");
        }
    }
    serial_text("VOIDKERNEL:BOOT_READY arch=riscv64 platform=qemu-virt\n");
    serial_text("VOIDKERNEL:IDLE_READY\n");
    for (;;) { cpu_halt(); }
}
