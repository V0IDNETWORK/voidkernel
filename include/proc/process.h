/**
 * @file include/proc/process.h
 * @brief Process abstraction — PCB, states, lifecycle
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef PROC_PROCESS_H
#define PROC_PROCESS_H

#include <kernel/types.h>
#include <mm/vmm.h>
#include <fs/vfs.h>

/* ==========================================================================
 * Limits
 * ========================================================================== */

#define PROC_MAX_PROCESSES  256     /**< Maximum concurrent processes */
#define PROC_MAX_FDS        64      /**< File descriptors per process */
#define PROC_NAME_LEN       64      /**< Maximum process name length */
#define PROC_KERNEL_STACK   0x4000  /**< 16 KiB kernel stack per process */

/* ==========================================================================
 * Process States (state machine)
 * ========================================================================== */

typedef enum {
    PROC_STATE_EMBRYO   = 0,    /**< Being created, not yet runnable */
    PROC_STATE_READY    = 1,    /**< Runnable, waiting for CPU */
    PROC_STATE_RUNNING  = 2,    /**< Currently executing on a CPU */
    PROC_STATE_SLEEPING = 3,    /**< Blocked waiting for event/I/O */
    PROC_STATE_ZOMBIE   = 4,    /**< Exited, waiting for parent to wait() */
    PROC_STATE_DEAD     = 5,    /**< Fully cleaned up, slot free */
} proc_state_t;

/* ==========================================================================
 * Privilege Level
 * ========================================================================== */

typedef enum {
    PROC_PRIV_KERNEL = 0,   /**< Kernel process (ring 0) */
    PROC_PRIV_USER   = 3,   /**< User process (ring 3) */
} proc_priv_t;

/* ==========================================================================
 * CPU Register Context
 *
 * Saved when a process is preempted or sleeps.
 * Restored when the process is scheduled back in.
 *
 * For a kernel thread: only callee-saved registers need to be preserved
 * (caller-saved registers are on the C call stack already).
 * ========================================================================== */

typedef struct {
    /* Callee-saved registers (System V AMD64 ABI) */
    uint64_t rbx;
    uint64_t rbp;
    uint64_t r12;
    uint64_t r13;
    uint64_t r14;
    uint64_t r15;

    /* Instruction pointer and stack pointer */
    uint64_t rip;
    uint64_t rsp;

    /* Segment registers (mostly constant, but saved for completeness) */
    uint64_t cs;
    uint64_t ss;
    uint64_t rflags;
} cpu_context_t;

/* ==========================================================================
 * Process Control Block (PCB)
 *
 * The central data structure for a process. Contains all information
 * the kernel needs to manage, schedule, and track a process.
 * ========================================================================== */

typedef uint32_t pid_t;     /**< Process identifier type */

typedef struct process {
    /* --- Identity --- */
    pid_t           pid;                    /**< Process ID (unique) */
    pid_t           ppid;                   /**< Parent PID */
    char            name[PROC_NAME_LEN];    /**< Process name */
    proc_priv_t     priv;                   /**< Privilege level */

    /* --- State --- */
    proc_state_t    state;                  /**< Current process state */
    int32_t         exit_code;              /**< Exit code (valid when ZOMBIE) */

    /* --- Scheduling --- */
    uint32_t        priority;               /**< Scheduling priority (0=highest) */
    uint64_t        time_slice;             /**< Remaining ticks in this time slice */
    uint64_t        cpu_time;               /**< Total CPU ticks consumed */
    uint64_t        wake_tick;              /**< For sleeping: tick to wake at */

    /* --- Memory --- */
    vmm_space_t    *address_space;          /**< Virtual address space */
    phys_addr_t     kernel_stack_phys;      /**< Physical addr of kernel stack */
    virt_addr_t     kernel_stack_top;       /**< Virtual addr of kernel stack top */

    /* --- CPU Context (saved on context switch) --- */
    cpu_context_t   context;               /**< Saved register state */

    /* --- File Descriptors --- */
    vfs_file_t     *fds[PROC_MAX_FDS];    /**< Open file descriptor table */

    /* --- Links (for scheduler queues) --- */
    struct process *next;                   /**< Next process in list */
    struct process *prev;                   /**< Previous process in list */

} process_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the process management subsystem
 *
 * Creates the idle process (PID 0) for the boot CPU.
 */
void proc_init(void);

/**
 * @brief Create a new kernel thread
 *
 * @param name    Process name (for debugging)
 * @param entry   Entry point function
 * @param arg     Argument passed to entry function
 * @return        New process, or NULL on failure
 */
process_t *proc_create_kernel(const char *name,
                               void (*entry)(void *), void *arg);

/**
 * @brief Create a new user process (empty address space)
 *
 * @param name    Process name
 * @param ppid    Parent process ID
 * @return        New process, or NULL on failure
 */
process_t *proc_create_user(const char *name, pid_t ppid);

/**
 * @brief Destroy a process and free all its resources
 *
 * @param proc  Process to destroy (must not be RUNNING)
 */
void proc_destroy(process_t *proc);

/**
 * @brief Terminate the current process with an exit code
 *
 * @param code  Exit status code
 */
NORETURN void proc_exit(int32_t code);

/**
 * @brief Get a process by PID
 *
 * @param pid  Process ID to look up
 * @return     Process structure, or NULL if not found
 */
process_t *proc_get(pid_t pid);

/**
 * @brief Get the currently running process
 *
 * @return  Pointer to the current process_t, or NULL in early boot
 */
process_t *proc_current(void);
void proc_set_current(process_t *proc);

/**
 * @brief Allocate a file descriptor slot in the process
 *
 * @param proc  Process to allocate in
 * @param file  File to associate
 * @return      File descriptor number, or -1 on failure
 */
int proc_alloc_fd(process_t *proc, vfs_file_t *file);

/**
 * @brief Release a file descriptor
 *
 * @param proc  Process
 * @param fd    File descriptor to close
 * @return      STATUS_OK on success
 */
status_t proc_free_fd(process_t *proc, int fd);

/**
 * @brief Get the file associated with a file descriptor
 *
 * @param proc  Process
 * @param fd    File descriptor number
 * @return      vfs_file_t*, or NULL if invalid fd
 */
vfs_file_t *proc_get_file(process_t *proc, int fd);

#endif /* PROC_PROCESS_H */
