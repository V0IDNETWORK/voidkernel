/**
 * @file sched/scheduler.c
 * @brief Round-robin scheduler with priority levels
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <sched/scheduler.h>
#include <proc/process.h>
#include <drivers/timer.h>
#include <arch/x86_64/idt.h>
#include <arch/x86_64/gdt.h>
#include <kernel/types.h>
#include <lib/string.h>

/* ==========================================================================
 * Run Queue
 *
 * Simple singly-linked list of READY processes.
 * Future: convert to multi-level feedback queue (MLFQ).
 * ========================================================================== */

static process_t *run_queue_head = NULL;
static process_t *run_queue_tail = NULL;
static uint32_t   run_queue_len  = 0;

/* Statistics */
static uint64_t total_switches = 0;
static uint64_t idle_ticks     = 0;

/* Forward declaration */
void proc_set_current(process_t *proc);

/* ==========================================================================
 * Run Queue Operations
 * ========================================================================== */

/**
 * @brief Append a process to the end of the run queue
 */
static void runq_push(process_t *proc)
{
    proc->next = NULL;
    proc->prev = run_queue_tail;

    if (run_queue_tail) {
        run_queue_tail->next = proc;
    } else {
        run_queue_head = proc;
    }
    run_queue_tail = proc;
    run_queue_len++;
}

/**
 * @brief Remove a process from the run queue (anywhere in list)
 */
static void runq_remove(process_t *proc)
{
    if (!proc) return;

    if (proc->prev) proc->prev->next = proc->next;
    else            run_queue_head = proc->next;

    if (proc->next) proc->next->prev = proc->prev;
    else            run_queue_tail = proc->prev;

    proc->next = NULL;
    proc->prev = NULL;

    if (run_queue_len > 0) run_queue_len--;
}

/**
 * @brief Pop the head of the run queue
 */
static process_t *runq_pop(void)
{
    if (!run_queue_head) return NULL;

    process_t *proc = run_queue_head;
    runq_remove(proc);
    return proc;
}

/* ==========================================================================
 * Context Switch (assembly helper)
 * ========================================================================== */

/**
 * @brief Low-level context switch — saves `from`, restores `to`
 *
 * Implemented in assembly to ensure precise register control.
 * We use a C implementation here that calls into the saved context.
 */
void sched_switch(process_t *from, process_t *to)
{
    if (!from || !to || from == to) return;

    /* Update TSS RSP0 to the new process's kernel stack top */
    gdt_set_kernel_stack(to->kernel_stack_top);

    /* Switch address spaces if different */
    if (from->address_space != to->address_space) {
        vmm_switch_space(to->address_space);
    }

    /* Update current process pointer */
    to->state = PROC_STATE_RUNNING;
    proc_set_current(to);

    total_switches++;

    /* The actual register save/restore is done via the interrupt frame
     * mechanism — the scheduler is called from sched_tick() which is an
     * IRQ handler, so registers are already saved on the stack.
     * Here we only need to switch the stack pointer.
     *
     * For a cooperative switch (sched_yield), we use inline assembly:
     */
    __asm__ volatile(
        /* Save callee-saved registers of 'from' */
        "mov %%rbx, %0\n"
        "mov %%rbp, %1\n"
        "mov %%r12, %2\n"
        "mov %%r13, %3\n"
        "mov %%r14, %4\n"
        "mov %%r15, %5\n"
        "mov %%rsp, %6\n"
        /* Save return address */
        "lea 1f(%%rip), %%rax\n"
        "mov %%rax, %7\n"

        /* Restore 'to' context */
        "mov %8,  %%rbx\n"
        "mov %9,  %%rbp\n"
        "mov %10, %%r12\n"
        "mov %11, %%r13\n"
        "mov %12, %%r14\n"
        "mov %13, %%r15\n"
        "mov %14, %%rsp\n"
        "jmp *%15\n"
        "1:\n"

        : "=m"(from->context.rbx),
          "=m"(from->context.rbp),
          "=m"(from->context.r12),
          "=m"(from->context.r13),
          "=m"(from->context.r14),
          "=m"(from->context.r15),
          "=m"(from->context.rsp),
          "=m"(from->context.rip)

        : "m"(to->context.rbx),
          "m"(to->context.rbp),
          "m"(to->context.r12),
          "m"(to->context.r13),
          "m"(to->context.r14),
          "m"(to->context.r15),
          "m"(to->context.rsp),
          "m"(to->context.rip)

        : "rax", "rcx", "rdx", "rsi", "rdi",
          "r8", "r9", "r10", "r11", "memory"
    );
}

/* ==========================================================================
 * Scheduler Core
 * ========================================================================== */

/**
 * @brief Pick the next process to run
 *
 * Simple round-robin: take from head of run queue.
 * If queue is empty, return the idle process (PID 0).
 *
 * @return  Next process to run
 */
static process_t *sched_pick_next(void)
{
    /* Wake up any sleeping processes whose timer has expired */
    /* TODO: use a sleep queue sorted by wake_tick */

    if (run_queue_len == 0) {
        /* No runnable processes — return idle (PID 0) */
        return proc_get(0);
    }

    return runq_pop();
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

void sched_init(void)
{
    run_queue_head = NULL;
    run_queue_tail = NULL;
    run_queue_len  = 0;
    total_switches = 0;
    idle_ticks     = 0;

    /* Register timer tick handler */
    idt_register_handler(IRQ_TIMER, (interrupt_handler_t)sched_tick);
}

void sched_enqueue(process_t *proc)
{
    if (!proc) return;
    proc->state = PROC_STATE_READY;
    runq_push(proc);
}

void sched_dequeue(process_t *proc)
{
    if (!proc) return;
    runq_remove(proc);
}

void sched_yield(void)
{
    process_t *current = proc_current();
    if (!current) return;

    process_t *next = sched_pick_next();
    if (!next || next == current) return;

    /* Re-enqueue current if still runnable */
    if (current->state == PROC_STATE_RUNNING) {
        current->state = PROC_STATE_READY;
        runq_push(current);
    }

    sched_switch(current, next);
}

void sched_sleep_until(uint64_t wake_tick)
{
    process_t *current = proc_current();
    if (!current) return;

    current->state     = PROC_STATE_SLEEPING;
    current->wake_tick = wake_tick;

    sched_yield();
}

void sched_sleep_ms(uint64_t ms)
{
    uint64_t wake_tick = timer_get_ticks() + (ms * TIMER_HZ / 1000);
    sched_sleep_until(wake_tick);
}

void sched_wake(process_t *proc)
{
    if (!proc || proc->state != PROC_STATE_SLEEPING) return;
    sched_enqueue(proc);
}

/**
 * @brief Timer tick — called from IRQ0 handler each tick
 */
void sched_tick(interrupt_frame_t *frame)
{
    (void)frame;

    process_t *current = proc_current();
    if (!current) return;

    /* Track idle time */
    if (current->pid == 0) {
        idle_ticks++;
    }

    current->cpu_time++;

    /* Decrement time slice */
    if (current->time_slice > 0) {
        current->time_slice--;
    }

    /* Wake sleeping processes whose time has come */
    /* TODO: maintain a proper sleep queue */

    /* Preempt if time slice exhausted */
    if (current->time_slice == 0) {
        current->time_slice = SCHED_TIME_SLICE_DEFAULT;

        process_t *next = sched_pick_next();
        if (next && next != current) {
            if (current->state == PROC_STATE_RUNNING) {
                current->state = PROC_STATE_READY;
                runq_push(current);
            }
            sched_switch(current, next);
        }
    }
}

void sched_get_stats(sched_stats_t *stats)
{
    if (!stats) return;
    stats->total_switches = total_switches;
    stats->idle_ticks     = idle_ticks;
    stats->runnable_count = run_queue_len;
}
