/**
 * @file include/sched/scheduler.h
 * @brief Process scheduler interface — round-robin with priorities
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef SCHED_SCHEDULER_H
#define SCHED_SCHEDULER_H

#include <kernel/types.h>
#include <arch/x86_64/idt.h>
#include <proc/process.h>

/* ==========================================================================
 * Scheduling Constants
 * ========================================================================== */

#define SCHED_TIME_SLICE_DEFAULT    10      /**< Default ticks per time slice */
#define SCHED_TIME_SLICE_IDLE       1       /**< Idle process gets minimal time */
#define SCHED_PRIORITY_MIN          0       /**< Highest priority */
#define SCHED_PRIORITY_MAX          255     /**< Lowest priority (idle) */
#define SCHED_PRIORITY_DEFAULT      5       /**< Normal user process priority */
#define SCHED_PRIORITY_KERNEL       1       /**< Kernel thread priority */

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the scheduler subsystem
 *
 * Sets up the run queue and registers the timer callback.
 * Must be called after proc_init() and timer_init().
 */
void sched_init(void);

/**
 * @brief Add a process to the run queue
 *
 * @param proc  Process to make runnable (must be in READY state)
 */
void sched_enqueue(process_t *proc);

/**
 * @brief Remove a process from the run queue
 *
 * @param proc  Process to remove
 */
void sched_dequeue(process_t *proc);

/**
 * @brief Voluntarily yield the CPU to the next runnable process
 *
 * The calling process is placed back at the end of its priority queue.
 */
void sched_yield(void);

/**
 * @brief Sleep the current process until a specific tick
 *
 * Marks the process as SLEEPING and yields. The scheduler will
 * wake it when timer_get_ticks() >= wake_tick.
 *
 * @param wake_tick  Tick count at which to wake
 */
void sched_sleep_until(uint64_t wake_tick);

/**
 * @brief Sleep the current process for a given number of milliseconds
 *
 * @param ms  Milliseconds to sleep
 */
void sched_sleep_ms(uint64_t ms);

/**
 * @brief Wake a sleeping process
 *
 * @param proc  Process to wake (must be in SLEEPING state)
 */
void sched_wake(process_t *proc);

/**
 * @brief Perform a context switch from one process to another
 *
 * Saves the current CPU context into `from->context` and
 * restores the context from `to->context`.
 *
 * @param from  Process being preempted
 * @param to    Process to run next
 */
void sched_switch(process_t *from, process_t *to);

/**
 * @brief Timer tick callback — called on every IRQ0
 *
 * Decrements the current process's time slice and preempts if expired.
 *
 * @param frame  Interrupt frame (passed from timer IRQ handler)
 */
void sched_tick(interrupt_frame_t *frame);

/**
 * @brief Get scheduler statistics (for debugging)
 */
typedef struct {
    uint64_t total_switches;    /**< Total context switches since boot */
    uint64_t idle_ticks;        /**< Ticks spent in idle process */
    uint32_t runnable_count;    /**< Currently runnable processes */
} sched_stats_t;

void sched_get_stats(sched_stats_t *stats);

#endif /* SCHED_SCHEDULER_H */
