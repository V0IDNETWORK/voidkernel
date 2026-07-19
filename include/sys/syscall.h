/**
 * @file include/sys/syscall.h
 * @brief System call interface — kernel side dispatch table
 *
 * System calls allow user-space programs to request kernel services.
 * VoidKernel supports two mechanisms:
 *
 *   1. SYSCALL/SYSRET instruction (fast path — Stage 7)
 *   2. INT 0x80 (legacy compatibility — currently implemented)
 *
 * Calling convention (INT 0x80, System V-inspired):
 *   RAX = syscall number
 *   RDI = argument 1
 *   RSI = argument 2
 *   RDX = argument 3
 *   R10 = argument 4
 *   R8  = argument 5
 *   R9  = argument 6
 *   Return value in RAX (negative = error code)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef SYS_SYSCALL_H
#define SYS_SYSCALL_H

#include <kernel/types.h>
#include <arch/x86_64/idt.h>

/* ==========================================================================
 * Syscall Numbers
 *
 * These must match the numbers used by userspace programs.
 * Based loosely on Linux syscall numbers for future compatibility.
 * ========================================================================== */

#define SYS_READ        0   /**< read(fd, buf, count) */
#define SYS_WRITE       1   /**< write(fd, buf, count) */
#define SYS_OPEN        2   /**< open(path, flags, mode) */
#define SYS_CLOSE       3   /**< close(fd) */
#define SYS_STAT        4   /**< stat(path, statbuf) */
#define SYS_FSTAT       5   /**< fstat(fd, statbuf) */
#define SYS_SEEK        8   /**< lseek(fd, offset, whence) */
#define SYS_MMAP        9   /**< mmap(addr, len, prot, flags, fd, off) */
#define SYS_MUNMAP      11  /**< munmap(addr, len) */
#define SYS_BRK         12  /**< brk(addr) — heap management */
#define SYS_EXIT        60  /**< exit(code) */
#define SYS_GETPID      39  /**< getpid() */
#define SYS_FORK        57  /**< fork() */
#define SYS_EXECVE      59  /**< execve(path, argv, envp) */
#define SYS_WAIT        61  /**< wait4(pid, status, options, rusage) */
#define SYS_SLEEP       35  /**< nanosleep(req, rem) */
#define SYS_YIELD       24  /**< sched_yield() */
#define SYS_UNAME       63  /**< uname(buf) */
#define SYS_GETTIME     96  /**< gettimeofday(tv, tz) */
#define SYS_PUTS       200  /**< VoidKernel debug: puts(str) to serial */

#define SYSCALL_MAX     256  /**< Dispatch table size */

/* ==========================================================================
 * Syscall Handler Type
 * ========================================================================== */

/**
 * @brief Type for a syscall handler function
 *
 * @param a1-a6  Arguments from user-space registers
 * @return       Return value (placed in RAX by syscall stub)
 */
typedef int64_t (*syscall_fn_t)(uint64_t a1, uint64_t a2, uint64_t a3,
                                 uint64_t a4, uint64_t a5, uint64_t a6);

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the syscall subsystem
 *
 * Registers the INT 0x80 handler with the IDT.
 * Populates the syscall dispatch table.
 */
void syscall_init(void);

/**
 * @brief INT 0x80 dispatch handler — called from IDT
 *
 * Reads RAX (syscall number) from the interrupt frame,
 * dispatches to the appropriate handler, and places the
 * return value back into RAX.
 *
 * @param frame  Interrupt frame pushed by isr128
 */
void syscall_dispatch(interrupt_frame_t *frame);

#endif /* SYS_SYSCALL_H */
