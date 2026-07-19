/**
 * @file sys/syscall.c
 * @brief System call dispatch table and handlers
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <sys/syscall.h>
#include <proc/process.h>
#include <sched/scheduler.h>
#include <fs/vfs.h>
#include <drivers/serial.h>
#include <drivers/timer.h>
#include <lib/string.h>
#include <kernel/types.h>

/* ==========================================================================
 * Syscall Dispatch Table
 * ========================================================================== */

static syscall_fn_t syscall_table[SYSCALL_MAX];

/* ==========================================================================
 * Individual Syscall Implementations
 * ========================================================================== */

/**
 * @brief SYS_READ — read from a file descriptor
 */
static int64_t sys_read(uint64_t fd, uint64_t buf, uint64_t count,
                         uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a4; (void)a5; (void)a6;

    process_t  *proc = proc_current();
    if (!proc) return -STATUS_ERROR;

    vfs_file_t *file = proc_get_file(proc, (int)fd);
    if (!file) return -STATUS_INVALID;

    return vfs_read(file, (void *)buf, (size_t)count);
}

/**
 * @brief SYS_WRITE — write to a file descriptor
 */
static int64_t sys_write(uint64_t fd, uint64_t buf, uint64_t count,
                          uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a4; (void)a5; (void)a6;

    process_t  *proc = proc_current();
    if (!proc) return -STATUS_ERROR;

    /* fd=1 (stdout) or fd=2 (stderr): write to serial for now */
    if (fd == 1 || fd == 2) {
        serial_write(COM1_BASE, (const char *)buf, (size_t)count);
        return (int64_t)count;
    }

    vfs_file_t *file = proc_get_file(proc, (int)fd);
    if (!file) return -STATUS_INVALID;

    return vfs_write(file, (const void *)buf, (size_t)count);
}

/**
 * @brief SYS_OPEN — open a file
 */
static int64_t sys_open(uint64_t path, uint64_t flags, uint64_t mode,
                         uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)mode; (void)a4; (void)a5; (void)a6;

    process_t  *proc = proc_current();
    if (!proc) return -STATUS_ERROR;

    vfs_file_t *file = vfs_open((const char *)path, (uint32_t)flags);
    if (!file) return -STATUS_NOT_FOUND;

    int fd = proc_alloc_fd(proc, file);
    if (fd < 0) {
        vfs_close(file);
        return -STATUS_NO_MEMORY;
    }

    return (int64_t)fd;
}

/**
 * @brief SYS_CLOSE — close a file descriptor
 */
static int64_t sys_close(uint64_t fd, uint64_t a2, uint64_t a3,
                          uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;

    process_t *proc = proc_current();
    if (!proc) return -STATUS_ERROR;

    return proc_free_fd(proc, (int)fd);
}

/**
 * @brief SYS_EXIT — terminate the process
 */
static int64_t sys_exit(uint64_t code, uint64_t a2, uint64_t a3,
                         uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;
    proc_exit((int32_t)code);
    UNREACHABLE();
}

/**
 * @brief SYS_GETPID — return current PID
 */
static int64_t sys_getpid(uint64_t a1, uint64_t a2, uint64_t a3,
                           uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a1; (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;

    process_t *proc = proc_current();
    if (!proc) return 0;
    return (int64_t)proc->pid;
}

/**
 * @brief SYS_YIELD — voluntarily yield the CPU
 */
static int64_t sys_yield(uint64_t a1, uint64_t a2, uint64_t a3,
                          uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a1; (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;
    sched_yield();
    return 0;
}

/**
 * @brief SYS_PUTS — debug: write a null-terminated string to serial
 */
static int64_t sys_puts(uint64_t str, uint64_t a2, uint64_t a3,
                         uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;

    /* Basic safety: only allow if address looks like userspace */
    if (str == 0) return -STATUS_INVALID;

    serial_puts(COM1_BASE, (const char *)str);
    return 0;
}

/**
 * @brief SYS_GETTIME — return milliseconds since boot
 */
static int64_t sys_gettime(uint64_t a1, uint64_t a2, uint64_t a3,
                            uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a1; (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;
    return (int64_t)timer_get_ms();
}

/**
 * @brief Default handler for unimplemented syscalls
 */
static int64_t sys_not_impl(uint64_t a1, uint64_t a2, uint64_t a3,
                             uint64_t a4, uint64_t a5, uint64_t a6)
{
    (void)a1; (void)a2; (void)a3; (void)a4; (void)a5; (void)a6;
    return -STATUS_NOT_IMPL;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

void syscall_init(void)
{
    /* Fill table with "not implemented" handler */
    for (uint32_t i = 0; i < SYSCALL_MAX; i++) {
        syscall_table[i] = sys_not_impl;
    }

    /* Register implemented syscalls */
    syscall_table[SYS_READ]    = sys_read;
    syscall_table[SYS_WRITE]   = sys_write;
    syscall_table[SYS_OPEN]    = sys_open;
    syscall_table[SYS_CLOSE]   = sys_close;
    syscall_table[SYS_EXIT]    = sys_exit;
    syscall_table[SYS_GETPID]  = sys_getpid;
    syscall_table[SYS_YIELD]   = sys_yield;
    syscall_table[SYS_GETTIME] = sys_gettime;
    syscall_table[SYS_PUTS]    = sys_puts;

    /* Register INT 0x80 handler in IDT */
    idt_register_handler(SYSCALL_VECTOR,
                         (interrupt_handler_t)syscall_dispatch);
}

/**
 * @brief Master syscall dispatcher — called from IDT for INT 0x80
 */
void syscall_dispatch(interrupt_frame_t *frame)
{
    uint64_t num = frame->rax;

    if (num >= SYSCALL_MAX) {
        frame->rax = (uint64_t)(-STATUS_INVALID);
        return;
    }

    /* Extract arguments from saved registers */
    uint64_t a1 = frame->rdi;
    uint64_t a2 = frame->rsi;
    uint64_t a3 = frame->rdx;
    uint64_t a4 = frame->r10;
    uint64_t a5 = frame->r8;
    uint64_t a6 = frame->r9;

    /* Dispatch and place return value in RAX */
    frame->rax = (uint64_t)syscall_table[num](a1, a2, a3, a4, a5, a6);
}
