/** @file Architecture-selected CPU primitives. Single CPU only. */
#ifndef HAL_CPU_H
#define HAL_CPU_H
#include <kernel/types.h>
#if defined(VOIDKERNEL_HOST_TEST)
static inline uint64_t cpu_irq_save(void) { return 0; }
static inline void cpu_irq_restore(uint64_t flags) { (void)flags; }
#elif defined(__x86_64__)
static inline void cpu_disable_interrupts(void) { __asm__ volatile("cli" ::: "memory"); }
static inline void cpu_enable_interrupts(void) { __asm__ volatile("sti" ::: "memory"); }
static inline void cpu_halt(void) { __asm__ volatile("hlt" ::: "memory"); }
static inline void cpu_pause(void) { __asm__ volatile("pause" ::: "memory"); }
static inline uint64_t cpu_irq_save(void)
{
    uint64_t flags;
    __asm__ volatile("pushfq; popq %0; cli" : "=r"(flags) :: "memory");
    return flags;
}
static inline void cpu_irq_restore(uint64_t flags)
{
    if (flags & (1ULL << 9)) { cpu_enable_interrupts(); }
}
/* Caller disables IRQs before checking the condition to avoid lost wakeups. */
static inline void cpu_wait_interrupt(void) { __asm__ volatile("sti; hlt" ::: "memory"); }
#elif defined(__aarch64__)
static inline void cpu_disable_interrupts(void) { __asm__ volatile("msr daifset, #2" ::: "memory"); }
static inline void cpu_enable_interrupts(void) { __asm__ volatile("msr daifclr, #2" ::: "memory"); }
static inline void cpu_halt(void) { __asm__ volatile("wfi" ::: "memory"); }
static inline void cpu_pause(void) { __asm__ volatile("yield" ::: "memory"); }
static inline uint64_t cpu_irq_save(void)
{
    uint64_t flags;
    __asm__ volatile("mrs %0, daif; msr daifset, #2" : "=r"(flags) :: "memory");
    return flags;
}
static inline void cpu_irq_restore(uint64_t flags) { __asm__ volatile("msr daif, %0" :: "r"(flags) : "memory"); }
#elif defined(__riscv) && __riscv_xlen == 64
static inline void cpu_disable_interrupts(void) { __asm__ volatile("csrci sstatus, 2" ::: "memory"); }
static inline void cpu_enable_interrupts(void) { __asm__ volatile("csrsi sstatus, 2" ::: "memory"); }
static inline void cpu_halt(void) { __asm__ volatile("wfi" ::: "memory"); }
static inline void cpu_pause(void) { __asm__ volatile("nop" ::: "memory"); }
static inline uint64_t cpu_irq_save(void)
{
    uint64_t flags;
    __asm__ volatile("csrrci %0, sstatus, 2" : "=r"(flags) :: "memory");
    return flags;
}
static inline void cpu_irq_restore(uint64_t flags)
{
    if (flags & 2) { cpu_enable_interrupts(); }
}
#else
#error Unsupported CPU architecture
#endif
#endif
