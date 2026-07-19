/**
 * @file include/arch/x86_64/smp.h
 * @brief Symmetric Multi-Processing (SMP) preparation for x86_64
 *
 * This header defines the data structures and interfaces needed for
 * future SMP support. The actual SMP implementation will be completed
 * in Stage 5 (Scheduler) when per-CPU data and inter-processor
 * interrupts (IPIs) are added.
 *
 * SMP Architecture Overview:
 *
 *   On a multi-core x86_64 system:
 *     - One CPU is designated the BSP (Bootstrap Processor)
 *     - All other CPUs are APs (Application Processors)
 *     - The BSP performs all initialization; it then wakes APs via IPIs
 *     - Each CPU has a unique APIC ID (used for routing interrupts)
 *     - Each CPU needs its own: GDT, TSS, IDT, kernel stack, per-CPU data
 *
 *   Wake-up sequence (INIT-SIPI-SIPI):
 *     1. BSP sends INIT IPI to AP (via LAPIC ICR)
 *     2. BSP waits 10 ms
 *     3. BSP sends STARTUP IPI (SIPI) with trampoline page number
 *     4. AP starts executing at 0x000VV000 (real mode trampoline)
 *     5. Trampoline transitions AP to long mode and calls ap_main()
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef ARCH_X86_64_SMP_H
#define ARCH_X86_64_SMP_H

#include <kernel/types.h>

/* ==========================================================================
 * SMP Limits
 * ========================================================================== */

/** Maximum number of logical CPUs supported */
#define SMP_MAX_CPUS        64

/** Trampoline code physical page (must be below 1 MiB for real-mode APs) */
#define SMP_TRAMPOLINE_PAGE 0x08   /**< Physical address: 0x8000 */
#define SMP_TRAMPOLINE_ADDR (SMP_TRAMPOLINE_PAGE << 12)

/* ==========================================================================
 * LAPIC (Local APIC) Register Offsets
 * LAPIC is memory-mapped at LAPIC_BASE_ADDR (read from ACPI MADT)
 * ========================================================================== */

#define LAPIC_ID            0x020   /**< Local APIC ID register */
#define LAPIC_VERSION       0x030   /**< APIC version */
#define LAPIC_TPR           0x080   /**< Task Priority Register */
#define LAPIC_EOI           0x0B0   /**< End of Interrupt */
#define LAPIC_SVR           0x0F0   /**< Spurious Vector Register */
#define LAPIC_ICR_LOW       0x300   /**< Interrupt Command Register (low) */
#define LAPIC_ICR_HIGH      0x310   /**< Interrupt Command Register (high) */
#define LAPIC_TIMER         0x320   /**< Timer LVT register */
#define LAPIC_TIMER_INIT    0x380   /**< Timer initial count */
#define LAPIC_TIMER_CURRENT 0x390   /**< Timer current count */
#define LAPIC_TIMER_DIV     0x3E0   /**< Timer divide config */

/** Spurious Vector Register: enable APIC + set spurious vector to 0xFF */
#define LAPIC_SVR_ENABLE    (1 << 8)
#define LAPIC_SPURIOUS_VEC  0xFF

/* ICR delivery modes */
#define ICR_FIXED           0x00000   /**< Fixed delivery (direct) */
#define ICR_LOWEST          0x00100   /**< Lowest priority */
#define ICR_SMI             0x00200   /**< SMI */
#define ICR_NMI             0x00400   /**< NMI */
#define ICR_INIT            0x00500   /**< INIT */
#define ICR_STARTUP         0x00600   /**< Startup (SIPI) */

/** ICR destination shorthand */
#define ICR_DEST_SELF       0x40000
#define ICR_DEST_ALL        0x80000
#define ICR_DEST_ALL_EX     0xC0000

/* ==========================================================================
 * Per-CPU Data Structure
 *
 * Each logical CPU has its own instance of this structure.
 * In x86_64, the GS base MSR points to the per-CPU data for the current CPU.
 * This allows efficient access via gs:0, gs:8, etc.
 * ========================================================================== */

typedef struct cpu_data {
    /* Self-pointer — must be at offset 0 for gs-relative access */
    struct cpu_data    *self;           /**< Points to this structure (gs:0) */

    /* CPU identity */
    uint32_t            cpu_id;         /**< Logical CPU index (0 = BSP) */
    uint32_t            apic_id;        /**< Hardware LAPIC ID */

    /* Current state */
    void               *current_proc;   /**< Currently running process (typed as void* to avoid circular dep) */
    uint64_t            kernel_stack;   /**< Per-CPU kernel stack top */

    /* Statistics */
    uint64_t            total_ticks;    /**< Timer ticks on this CPU */
    uint64_t            idle_ticks;     /**< Ticks spent idle */
    uint64_t            context_switches; /**< Context switches on this CPU */

    /* Spinlock nesting depth (to prevent deadlocks) */
    uint32_t            lock_depth;

    /* Padding to cache line boundary (64 bytes) */
    uint8_t             _pad[4];

} ALIGNED(64) cpu_data_t;

/* ==========================================================================
 * MSR Addresses for per-CPU data
 * ========================================================================== */

#define MSR_GS_BASE         0xC0000101  /**< GS.base MSR — current per-CPU ptr */
#define MSR_KERNEL_GS_BASE  0xC0000102  /**< KernelGSbase MSR — swapgs target */

/* ==========================================================================
 * SMP State
 * ========================================================================== */

typedef enum {
    SMP_STATE_OFFLINE  = 0,     /**< CPU not started */
    SMP_STATE_STARTING = 1,     /**< CPU is starting up (trampoline) */
    SMP_STATE_ONLINE   = 2,     /**< CPU is fully initialized and running */
    SMP_STATE_HALTED   = 3,     /**< CPU halted (panic or hotplug) */
} smp_cpu_state_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the SMP subsystem on the BSP
 *
 * Parses ACPI MADT to discover all CPUs and LAPIC IDs.
 * Initializes BSP's per-CPU data structure and maps LAPIC.
 * Does NOT start APs — call smp_start_aps() for that.
 *
 * Must be called after ACPI initialization.
 */
void smp_init(void);

/**
 * @brief Start all Application Processors
 *
 * Installs the trampoline code at SMP_TRAMPOLINE_ADDR and sends
 * INIT-SIPI-SIPI sequence to each AP. Waits for each AP to report
 * online before proceeding.
 *
 * Must be called after smp_init() and after the scheduler is ready.
 */
void smp_start_aps(void);

/**
 * @brief Get the number of online CPUs
 *
 * @return Number of CPUs currently online (>= 1, since BSP is always online)
 */
uint32_t smp_cpu_count(void);

/**
 * @brief Get the current CPU's ID (logical index)
 *
 * Uses the GS base MSR to read per-CPU data.
 *
 * @return Current CPU ID (0 = BSP)
 */
uint32_t smp_current_cpu_id(void);

/**
 * @brief Get the per-CPU data for the current CPU
 *
 * @return Pointer to cpu_data_t, or NULL if SMP not yet initialized
 */
cpu_data_t *smp_current_cpu(void);

/**
 * @brief Get the per-CPU data for a specific CPU
 *
 * @param cpu_id  Logical CPU index
 * @return        Pointer to cpu_data_t, or NULL if invalid
 */
cpu_data_t *smp_get_cpu(uint32_t cpu_id);

/**
 * @brief Read a 64-bit MSR
 *
 * @param msr  MSR address
 * @return     64-bit MSR value
 */
static inline uint64_t smp_read_msr(uint32_t msr) {
    uint32_t lo, hi;
    __asm__ volatile("rdmsr" : "=a"(lo), "=d"(hi) : "c"(msr));
    return ((uint64_t)hi << 32) | lo;
}

/**
 * @brief Write a 64-bit MSR
 *
 * @param msr    MSR address
 * @param value  Value to write
 */
static inline void smp_write_msr(uint32_t msr, uint64_t value) {
    uint32_t lo = (uint32_t)(value & 0xFFFFFFFF);
    uint32_t hi = (uint32_t)(value >> 32);
    __asm__ volatile("wrmsr" :: "c"(msr), "a"(lo), "d"(hi));
}

/**
 * @brief Set the GS base to point to per-CPU data
 *
 * @param cpu_data  Physical/virtual address of the cpu_data_t for this CPU
 */
static inline void smp_set_gs_base(uint64_t cpu_data_addr) {
    smp_write_msr(MSR_GS_BASE, cpu_data_addr);
}

/**
 * @brief Send an inter-processor interrupt (IPI) to a specific CPU
 *
 * @param apic_id   Destination APIC ID
 * @param vector    Interrupt vector to deliver
 * @param delivery  ICR delivery mode (ICR_FIXED, ICR_NMI, etc.)
 */
void smp_send_ipi(uint32_t apic_id, uint8_t vector, uint32_t delivery);

/**
 * @brief Send an IPI to all other CPUs (broadcast except self)
 *
 * @param vector    Interrupt vector to deliver
 */
void smp_send_ipi_all(uint8_t vector);

#endif /* ARCH_X86_64_SMP_H */
