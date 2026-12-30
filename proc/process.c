/**
 * @file proc/process.c
 * @brief Process Control Block management
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <proc/process.h>
#include <mm/pmm.h>
#include <mm/vmm.h>
#include <lib/string.h>
#include <kernel/types.h>
#include <hal/cpu.h>

/* ==========================================================================
 * Process Table
 * ========================================================================== */

/** Global process table — one slot per possible PID */
static process_t proc_table[PROC_MAX_PROCESSES];

/** PID counter — monotonically increasing */
static pid_t next_pid = 0;

/** Pointer to currently executing process (per-CPU in SMP) */
static process_t *current_proc = NULL;

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Allocate the next available PID
 *
 * @return  Next PID, or 0 on overflow (shouldn't happen in practice)
 */
static pid_t alloc_pid(void)
{
    pid_t pid = next_pid++;
    return pid;
}

/**
 * @brief Find a free slot in the process table
 *
 * @return  Pointer to a free process_t slot, or NULL if table is full
 */
static process_t *alloc_proc_slot(void)
{
    for (uint32_t i = 0; i < PROC_MAX_PROCESSES; i++) {
        if (proc_table[i].state == PROC_STATE_DEAD) {
            memset(&proc_table[i], 0, sizeof(process_t));
            return &proc_table[i];
        }
    }
    return NULL;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize process subsystem — create the idle process (PID 0)
 */
void proc_init(void)
{
    /* Zero the entire process table — DEAD state = slot available */
    memset(proc_table, 0, sizeof(proc_table));

    /* PID 0: the idle/boot process — this is "us" right now */
    process_t *idle = &proc_table[0];
    idle->pid     = alloc_pid();    /* PID 0 */
    idle->ppid    = 0;
    idle->priv    = PROC_PRIV_KERNEL;
    idle->state   = PROC_STATE_RUNNING;
    idle->priority = 255;           /* Lowest priority — only runs when idle */
    strncpy(idle->name, "idle", PROC_NAME_LEN - 1);

    /* The idle process uses the boot address space */
    idle->address_space = vmm_kernel_space();

    /* Stack is already set up by the bootloader — we note 0 for now */
    idle->kernel_stack_phys = 0;
    idle->kernel_stack_top  = 0;

    current_proc = idle;
}

/**
 * @brief Create a kernel thread
 */
process_t *proc_create_kernel(const char *name, void (*entry)(void *), void *arg)
{
    process_t *proc = alloc_proc_slot();
    if (!proc) return NULL;

    proc->pid    = alloc_pid();
    proc->ppid   = (current_proc) ? current_proc->pid : 0;
    proc->priv   = PROC_PRIV_KERNEL;
    proc->state  = PROC_STATE_EMBRYO;
    proc->priority = 1;
    proc->time_slice = 10;   /* 10 ticks default */

    strncpy(proc->name, name ? name : "kthread", PROC_NAME_LEN - 1);

    /* Use the kernel address space */
    proc->address_space = vmm_kernel_space();

    /* Allocate a kernel stack */
    phys_addr_t stack_phys = pmm_alloc_frames(PROC_KERNEL_STACK / PAGE_SIZE);
    if (stack_phys == 0) {
        proc->state = PROC_STATE_DEAD;
        return NULL;
    }

    proc->kernel_stack_phys = stack_phys;
    proc->kernel_stack_top  = (virt_addr_t)(stack_phys + PROC_KERNEL_STACK);

    /* Set up the initial CPU context to enter entry(arg) */
    proc->context.rip    = (uint64_t)entry;
    proc->context.rsp    = proc->kernel_stack_top - 8;  /* Leave space for alignment */
    proc->context.rbp    = 0;
    proc->context.rbx    = (uint64_t)arg;   /* First argument by convention */
    proc->context.rflags = 0x202;           /* IF=1, reserved bit 1=1 */
    proc->context.cs     = 0x08;            /* GDT_SELECTOR_KCODE */
    proc->context.ss     = 0x10;            /* GDT_SELECTOR_KDATA */

    proc->state = PROC_STATE_READY;
    return proc;
}

/**
 * @brief Create a user process with an empty address space
 */
process_t *proc_create_user(const char *name, pid_t ppid)
{
    process_t *proc = alloc_proc_slot();
    if (!proc) return NULL;

    proc->pid    = alloc_pid();
    proc->ppid   = ppid;
    proc->priv   = PROC_PRIV_USER;
    proc->state  = PROC_STATE_EMBRYO;
    proc->priority = 5;
    proc->time_slice = 10;

    strncpy(proc->name, name ? name : "user", PROC_NAME_LEN - 1);

    /* Create a new address space with kernel mappings inherited */
    proc->address_space = vmm_create_space();
    if (!proc->address_space) {
        proc->state = PROC_STATE_DEAD;
        return NULL;
    }

    /* Allocate kernel stack */
    phys_addr_t stack_phys = pmm_alloc_frames(PROC_KERNEL_STACK / PAGE_SIZE);
    if (stack_phys == 0) {
        vmm_destroy_space(proc->address_space);
        proc->state = PROC_STATE_DEAD;
        return NULL;
    }

    proc->kernel_stack_phys = stack_phys;
    proc->kernel_stack_top  = (virt_addr_t)(stack_phys + PROC_KERNEL_STACK);

    /* FDs: stdin, stdout, stderr will be set by the caller */
    memset(proc->fds, 0, sizeof(proc->fds));

    proc->state = PROC_STATE_EMBRYO;
    return proc;
}

/**
 * @brief Free all resources owned by a process
 */
void proc_destroy(process_t *proc)
{
    if (!proc) return;
    if (proc->state == PROC_STATE_RUNNING) return;   /* Cannot destroy self */

    /* Close all open file descriptors */
    for (int i = 0; i < PROC_MAX_FDS; i++) {
        if (proc->fds[i]) {
            vfs_close(proc->fds[i]);
            proc->fds[i] = NULL;
        }
    }

    /* Free kernel stack */
    if (proc->kernel_stack_phys != 0) {
        pmm_free_frames(proc->kernel_stack_phys, PROC_KERNEL_STACK / PAGE_SIZE);
        proc->kernel_stack_phys = 0;
    }

    /* Destroy user address space (not the kernel space) */
    if (proc->address_space && proc->address_space != vmm_kernel_space()) {
        vmm_destroy_space(proc->address_space);
        proc->address_space = NULL;
    }

    proc->state = PROC_STATE_DEAD;
}

/**
 * @brief Exit the current process
 */
NORETURN void proc_exit(int32_t code)
{
    if (current_proc) {
        current_proc->exit_code = code;
        current_proc->state     = PROC_STATE_ZOMBIE;
        /* TODO: notify parent via SIGCHLD / wake waiting parent */
    }

    /* Fall into scheduler — it will pick the next runnable process */
    /* For now, just halt */
    cpu_disable_interrupts();
    for (;;) cpu_halt();

    UNREACHABLE();
}

/**
 * @brief Look up a process by PID
 */
process_t *proc_get(pid_t pid)
{
    for (uint32_t i = 0; i < PROC_MAX_PROCESSES; i++) {
        if (proc_table[i].state != PROC_STATE_DEAD &&
            proc_table[i].pid == pid) {
            return &proc_table[i];
        }
    }
    return NULL;
}

/**
 * @brief Return the current process
 */
process_t *proc_current(void)
{
    return current_proc;
}

/**
 * @brief Set the current process (called by scheduler during context switch)
 */
void proc_set_current(process_t *proc)
{
    current_proc = proc;
}

/**
 * @brief Allocate a file descriptor in the process
 */
int proc_alloc_fd(process_t *proc, vfs_file_t *file)
{
    if (!proc || !file) return -1;

    for (int i = 0; i < PROC_MAX_FDS; i++) {
        if (proc->fds[i] == NULL) {
            proc->fds[i] = file;
            return i;
        }
    }
    return -1;   /* No free FD slots */
}

/**
 * @brief Release a file descriptor
 */
status_t proc_free_fd(process_t *proc, int fd)
{
    if (!proc || fd < 0 || fd >= PROC_MAX_FDS) return STATUS_INVALID;
    if (!proc->fds[fd]) return STATUS_NOT_FOUND;

    vfs_close(proc->fds[fd]);
    proc->fds[fd] = NULL;
    return STATUS_OK;
}

/**
 * @brief Get the file for an fd
 */
vfs_file_t *proc_get_file(process_t *proc, int fd)
{
    if (!proc || fd < 0 || fd >= PROC_MAX_FDS) return NULL;
    return proc->fds[fd];
}
