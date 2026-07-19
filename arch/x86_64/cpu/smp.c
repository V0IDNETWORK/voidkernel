/**
 * @file arch/x86_64/cpu/smp.c
 * @brief SMP initialization stubs — fully implemented in Stage 5
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <arch/x86_64/smp.h>
#include <kernel/types.h>
#include <lib/string.h>

/* ==========================================================================
 * Per-CPU Data Table
 * ========================================================================== */

static cpu_data_t cpu_table[SMP_MAX_CPUS];
static uint32_t   cpu_count_online = 1;    /* BSP is always online */
static bool       smp_initialized  = false;

/* ==========================================================================
 * BSP Initialization (Stage 1 — single CPU)
 * ========================================================================== */

void smp_init(void)
{
    /* Zero all CPU data */
    memset(cpu_table, 0, sizeof(cpu_table));

    /* Initialize BSP (CPU 0) */
    cpu_data_t *bsp    = &cpu_table[0];
    bsp->self          = bsp;
    bsp->cpu_id        = 0;
    bsp->apic_id       = 0;    /* Will be read from LAPIC when APIC is init'd */
    bsp->current_proc  = NULL;
    bsp->kernel_stack  = 0;
    bsp->lock_depth    = 0;

    /* Point GS base at BSP's per-CPU data */
    smp_set_gs_base((uint64_t)bsp);

    cpu_count_online = 1;
    smp_initialized  = true;
}

void smp_start_aps(void)
{
    /* TODO Stage 5: INIT-SIPI-SIPI sequence
     *
     * 1. Install trampoline at SMP_TRAMPOLINE_ADDR (real-mode entry for APs)
     * 2. For each AP in ACPI MADT:
     *    a. Set up per-CPU data (cpu_table[n])
     *    b. Allocate kernel stack
     *    c. Send INIT IPI via LAPIC ICR
     *    d. Wait 10ms
     *    e. Send SIPI with trampoline page number
     *    f. Wait up to 200ms for AP to report SMP_STATE_ONLINE
     * 3. Log number of CPUs started
     */
}

uint32_t smp_cpu_count(void)
{
    return cpu_count_online;
}

uint32_t smp_current_cpu_id(void)
{
    if (!smp_initialized) return 0;
    cpu_data_t *cpu = smp_current_cpu();
    return cpu ? cpu->cpu_id : 0;
}

cpu_data_t *smp_current_cpu(void)
{
    if (!smp_initialized) return &cpu_table[0];
    /* Read the self-pointer from GS:0 */
    cpu_data_t *cpu;
    __asm__ volatile("mov %%gs:0, %0" : "=r"(cpu));
    return cpu;
}

cpu_data_t *smp_get_cpu(uint32_t cpu_id)
{
    if (cpu_id >= SMP_MAX_CPUS) return NULL;
    if (cpu_table[cpu_id].self == NULL) return NULL;
    return &cpu_table[cpu_id];
}

void smp_send_ipi(uint32_t apic_id, uint8_t vector, uint32_t delivery)
{
    /* TODO Stage 5: write to LAPIC ICR to send IPI
     * ICR_HIGH[31:24] = apic_id (destination)
     * ICR_LOW  = delivery | vector
     */
    (void)apic_id; (void)vector; (void)delivery;
}

void smp_send_ipi_all(uint8_t vector)
{
    /* TODO Stage 5: use ICR shorthand ICR_DEST_ALL_EX for broadcast */
    (void)vector;
}
