/**
 * @file drivers/timer/timer.c
 * @brief PIT 8253/8254 timer driver
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <drivers/timer.h>
#include <arch/x86_64/idt.h>
#include <kernel/types.h>
#include <arch/x86_64/io.h>
#include <hal/cpu.h>

/** Global tick counter — incremented on every IRQ0 */
static volatile uint64_t tick_count = 0, idle_count = 0;
static volatile bool is_idle;

/**
 * @brief IRQ0 handler — called on every PIT tick
 */
void timer_irq_handler(interrupt_frame_t *frame)
{
    (void)frame;
    tick_count++;
    if (is_idle) { ++idle_count; }
}

/**
 * @brief Configure PIT channel 0 to fire at TIMER_HZ
 */
void timer_init(void)
{
    /* Calculate the divisor: PIT_BASE_FREQ / desired_hz
     * For 100 Hz: 1193182 / 100 = 11931 */
    uint16_t divisor = (uint16_t)(PIT_BASE_FREQ / TIMER_HZ);

    /* Send command: channel 0, lo/hi byte access, mode 2 (rate gen), binary */
    outb(PIT_CMD, PIT_CH0_SEL | PIT_ACCESS_LOHI | PIT_MODE_RATE | PIT_BINARY);

    /* Send divisor low byte, then high byte */
    outb(PIT_CH0_DATA, (uint8_t)(divisor & 0xFF));
    outb(PIT_CH0_DATA, (uint8_t)((divisor >> 8) & 0xFF));

    /* Register the IRQ handler for timer (IRQ0 = vector IRQ_TIMER) */
    idt_register_handler(IRQ_TIMER, (interrupt_handler_t)timer_irq_handler);

    tick_count = 0;
}

uint64_t timer_get_ticks(void)
{
    return tick_count;
}

uint64_t timer_get_ms(void)
{
    return (tick_count * 1000) / TIMER_HZ;
}

void timer_sleep_ms(uint64_t ms)
{
    uint64_t start = timer_get_ms();
    while ((timer_get_ms() - start) < ms) {
        cpu_pause();
    }
}

uint64_t timer_idle_ticks(void) { return idle_count; }
void timer_mark_idle(bool idle) { is_idle = idle; }
