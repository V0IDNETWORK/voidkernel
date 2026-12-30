/** @file Single-hart QEMU virt S-mode: SBI timer IRQs, traps, flat memory and RAMFS shell. */
#include <kernel/types.h>
#include <hal/cpu.h>
#include <hal/virt.h>
#define UART ((volatile uint8_t *)0x10000000ULL)
extern const uint8_t riscv_vector[];
static volatile uint64_t ticks;
static uint64_t interval;
void riscv_trap(void);
NORETURN void riscv64_main(uint64_t hart, uint64_t dtb);
void port_putchar(char ch) { while (!(UART[5] & 0x20)) { cpu_pause(); } UART[0] = (uint8_t)ch; }
int port_getchar(void) { return UART[5] & 1 ? UART[0] : -1; }
uint64_t port_ticks(void) { return ticks; }
static void next_timer(void)
{
    uint64_t now; __asm__ volatile("rdtime %0" : "=r"(now));
    register uint64_t a0 __asm__("a0") = now + interval;
    register uint64_t a1 __asm__("a1") = 0;
    register uint64_t a6 __asm__("a6") = 0;
    register uint64_t a7 __asm__("a7") = 0x54494D45;
    __asm__ volatile("ecall" : "+r"(a0), "+r"(a1) : "r"(a6), "r"(a7) : "memory");
    if ((int64_t)a0 < 0) { port_puts("VOIDKERNEL:PORT_PANIC SBI timer unavailable\n"); for (;;) { cpu_halt(); } }
}
void riscv_trap(void)
{
    uint64_t cause, pc;
    __asm__ volatile("csrr %0, scause; csrr %1, sepc" : "=r"(cause), "=r"(pc));
    if (cause == (1ULL << 63 | 5)) { ++ticks; next_timer(); return; }
    if (cause == 3) {
        uint16_t instruction = *(const volatile uint16_t *)pc;
        pc += (instruction & 3) == 3 ? 4 : 2; __asm__ volatile("csrw sepc, %0" :: "r"(pc)); return;
    }
    port_puts("VOIDKERNEL:PORT_PANIC RISC-V trap cause="); port_number(cause, 16); port_putchar('\n');
    for (;;) { cpu_halt(); }
}
void port_irq_start(uint32_t timebase)
{
    if (timebase < 100) { port_puts("VOIDKERNEL:PORT_PANIC Invalid DTB timebase\n"); for (;;) { cpu_halt(); } }
    interval = timebase / 100;
    __asm__ volatile("csrw stvec, %0" :: "r"(riscv_vector));
    next_timer(); __asm__ volatile("csrs sie, %0" :: "r"(1ULL << 5)); cpu_enable_interrupts();
}
void port_exception_test(void)
{ __asm__ volatile("ebreak"); port_puts("VOIDKERNEL:PORT_EXCEPTION_OK\n"); }
NORETURN void riscv64_main(uint64_t hart, uint64_t dtb)
{
    port_puts("VOIDKERNEL:EARLY arch=riscv64 mode=S hart="); port_number(hart, 10); port_putchar('\n');
    fdt_layout_t layout; port_initialize(dtb, 0x80000000ULL, 0x88000000ULL, &layout);
    port_irq_start(layout.timebase_hz); port_exception_test();
    while (ticks < 3) { cpu_halt(); }
    port_puts("VOIDKERNEL:PORT_IRQ_OK timer=SBI ticks="); port_number(ticks, 10); port_putchar('\n');
    port_shell("riscv64");
}
