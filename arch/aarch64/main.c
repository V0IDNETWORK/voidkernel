/** @file QEMU virt ARM64: EL1, GICv2, physical timer, flat memory and RAMFS shell. */
#include <kernel/types.h>
#include <hal/cpu.h>
#include <hal/virt.h>
#define UART ((volatile uint32_t *)0x09000000ULL)
#define GICD ((volatile uint32_t *)0x08000000ULL)
#define GICC ((volatile uint32_t *)0x08010000ULL)
extern const uint8_t arm_vectors[];
static volatile uint64_t ticks;
static uint64_t interval;
void arm_irq(void);
void arm_sync(void);
NORETURN void arm64_main(uint64_t dtb);
void port_putchar(char ch)
{ while (UART[0x18 / 4] & (1U << 5)) { cpu_pause(); } UART[0] = (uint32_t)ch; }
int port_getchar(void) { return UART[0x18 / 4] & (1U << 4) ? -1 : (int)(UART[0] & 255); }
uint64_t port_ticks(void) { return ticks; }
void arm_sync(void)
{
    uint64_t esr, pc;
    __asm__ volatile("mrs %0, esr_el1; mrs %1, elr_el1" : "=r"(esr), "=r"(pc));
    if ((esr >> 26) == 0x3C) { pc += 4; __asm__ volatile("msr elr_el1, %0" :: "r"(pc)); return; }
    port_puts("VOIDKERNEL:PORT_PANIC ARM exception esr="); port_number(esr, 16); port_putchar('\n');
    for (;;) { cpu_halt(); }
}
void arm_irq(void)
{
    uint32_t acknowledged = GICC[0x0C / 4], id = acknowledged & 1023;
    if (id == 30) {
        ++ticks; __asm__ volatile("msr cntp_tval_el0, %0; isb" :: "r"(interval));
    }
    if (id < 1020) { GICC[0x10 / 4] = acknowledged; __asm__ volatile("dsb sy" ::: "memory"); }
}
void port_irq_start(uint32_t timebase)
{
    (void)timebase; uint64_t frequency;
    __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(frequency)); interval = frequency / 100;
    __asm__ volatile("msr vbar_el1, %0; isb" :: "r"(arm_vectors));
    GICD[0x80 / 4] |= 1U << 30;
    ((volatile uint8_t *)GICD)[0x400 + 30] = 0x80;
    GICD[0x100 / 4] = 1U << 30;
    GICD[0] = 3; GICC[4 / 4] = 0xFF; GICC[0] = 7;
    __asm__ volatile("dsb sy; isb; msr cntp_tval_el0, %0; msr cntp_ctl_el0, %1; isb" :: "r"(interval), "r"(1ULL));
    cpu_enable_interrupts();
}
void port_exception_test(void)
{ __asm__ volatile("brk #0"); port_puts("VOIDKERNEL:PORT_EXCEPTION_OK\n"); }
NORETURN void arm64_main(uint64_t dtb)
{
    uint64_t el; __asm__ volatile("mrs %0, CurrentEL" : "=r"(el));
    port_puts("VOIDKERNEL:EARLY arch=aarch64 EL="); port_number((el >> 2) & 3, 10); port_putchar('\n');
    if (((el >> 2) & 3) != 1) { port_puts("VOIDKERNEL:PORT_PANIC EL1 required\n"); for (;;) { cpu_halt(); } }
    fdt_layout_t layout; port_initialize(dtb, 0x40000000ULL, 0x48000000ULL, &layout);
    port_irq_start(0); port_exception_test();
    while (ticks < 3) { cpu_halt(); }
    port_puts("VOIDKERNEL:PORT_IRQ_OK gic=v2 timer=physical ticks="); port_number(ticks, 10); port_putchar('\n');
    port_shell("aarch64");
}
