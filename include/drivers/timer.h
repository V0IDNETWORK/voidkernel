/**
 * @file include/drivers/timer.h
 * @brief PIT (Programmable Interval Timer 8253/8254) driver
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef DRIVERS_TIMER_H
#define DRIVERS_TIMER_H

#include <kernel/types.h>
#include <arch/x86_64/idt.h>

/* PIT I/O ports */
#define PIT_CH0_DATA    0x40    /**< Channel 0 data port (IRQ0 timer) */
#define PIT_CH1_DATA    0x41    /**< Channel 1 (DRAM refresh, legacy) */
#define PIT_CH2_DATA    0x42    /**< Channel 2 (PC speaker) */
#define PIT_CMD         0x43    /**< Mode/command register (write-only) */

/* PIT input frequency in Hz */
#define PIT_BASE_FREQ   1193182UL   /**< 1.193182 MHz (14.318 MHz / 12) */

/* PIT command byte fields */
#define PIT_CH0_SEL     0x00    /**< Select channel 0 */
#define PIT_CH1_SEL     0x40    /**< Select channel 1 */
#define PIT_CH2_SEL     0x80    /**< Select channel 2 */
#define PIT_ACCESS_LOHI 0x30    /**< Access: low byte then high byte */
#define PIT_MODE_RATE   0x04    /**< Mode 2: rate generator */
#define PIT_MODE_SQUARE 0x06    /**< Mode 3: square wave generator */
#define PIT_BINARY      0x00    /**< Binary counting (not BCD) */

/** Target timer frequency in Hz */
#define TIMER_HZ        100     /**< 100 Hz = 10ms tick interval */

/**
 * @brief Initialize the PIT to fire IRQ0 at TIMER_HZ
 */
void timer_init(void);

/**
 * @brief Get the number of timer ticks since boot
 * @return Tick count (increments at TIMER_HZ)
 */
uint64_t timer_get_ticks(void);
uint64_t timer_idle_ticks(void);
void timer_mark_idle(bool idle);

/**
 * @brief Get elapsed milliseconds since boot
 * @return Milliseconds since timer_init()
 */
uint64_t timer_get_ms(void);

/**
 * @brief Spin for approximately ms milliseconds
 *
 * Busy-waits. Not suitable for long delays in production code,
 * but useful for early boot initialization sequences.
 *
 * @param ms  Number of milliseconds to sleep
 */
void timer_sleep_ms(uint64_t ms);

/**
 * @brief Timer IRQ handler — called from IDT on IRQ0
 * @param frame  Interrupt frame (unused but required by handler signature)
 */
void timer_irq_handler(interrupt_frame_t *frame);

#endif /* DRIVERS_TIMER_H */
