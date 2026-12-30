/**
 * @file arch/x86_64/cpu/gdt.c
 * @brief Global Descriptor Table (GDT) implementation for x86_64
 *
 * This module initializes the 64-bit GDT with the following segments:
 *
 *   [0] Null descriptor       — Required by x86 spec, selectors can't be 0
 *   [1] Kernel code (ring 0)  — CS selector for kernel-mode execution
 *   [2] Kernel data (ring 0)  — DS/SS selector for kernel-mode data
 *   [3] User code   (ring 3)  — CS selector for user-mode execution
 *   [4] User data   (ring 3)  — DS/SS selector for user-mode data
 *   [5] TSS lo                — Low 64 bits of TSS descriptor
 *   [6] TSS hi                — High 64 bits of TSS descriptor
 *
 * After setting up the GDT, we load it using LGDT and then reload all
 * segment registers (including CS via a far return trick).
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <arch/x86_64/gdt.h>
#include <kernel/types.h>

/* ==========================================================================
 * Static GDT Storage
 *
 * The GDT must remain in memory forever — the CPU reads it on every
 * memory access to check segment permissions. So we make it static.
 * ========================================================================== */

/** The actual GDT table — 7 entries (last two are TSS, taking two slots) */
static gdt_entry_t      gdt_table[GDT_ENTRY_COUNT] ALIGNED(16);

/** The TSS for the boot CPU (CPU 0) */
static tss_t            boot_tss ALIGNED(16);

/** The GDTR register value — passed to LGDT */
gdtr_t                  gdtr; /* Referenced by gdt.asm. */
static uint8_t nmi_stack[16384] ALIGNED(16);
static uint8_t df_stack[16384] ALIGNED(16);
static uint8_t mce_stack[16384] ALIGNED(16);
extern uint8_t kernel_stack_top[];

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Construct a normal 8-byte GDT descriptor
 *
 * Encodes the base, limit, access, and flags into the non-intuitive
 * legacy GDT descriptor format. In 64-bit mode, base and limit are
 * largely ignored for code/data segments (CPU uses flat 64-bit addressing),
 * but they must be set up correctly for the TSS.
 *
 * @param base   32-bit base address of the segment
 * @param limit  20-bit segment limit (in units of bytes or 4K pages)
 * @param access Access byte (privilege, type, present flags)
 * @param flags  Flag nibble (granularity, size, long mode)
 * @return       Populated gdt_entry_t
 */
static gdt_entry_t gdt_make_entry(uint32_t base, uint32_t limit,
                                   uint8_t access, uint8_t flags)
{
    gdt_entry_t entry;

    /* Split the limit into low 16 bits and high 4 bits */
    entry.limit_low   = (uint16_t)(limit & 0xFFFF);
    entry.flags_limit = (uint8_t)((flags & 0xF0) | ((limit >> 16) & 0x0F));

    /* Split the base address into three parts */
    entry.base_low    = (uint16_t)(base & 0xFFFF);
    entry.base_mid    = (uint8_t)((base >> 16) & 0xFF);
    entry.base_high   = (uint8_t)((base >> 24) & 0xFF);

    entry.access = access;

    return entry;
}

/**
 * @brief Install a 16-byte TSS descriptor into two consecutive GDT slots
 *
 * The 64-bit TSS descriptor extends the normal 8-byte descriptor with
 * an additional 8-byte upper half containing bits [63:32] of the base
 * address (and reserved zeros).
 *
 * @param gdt_index  Index into gdt_table for the low 8 bytes (high is +1)
 * @param tss        Pointer to the TSS structure to install
 */
static void gdt_install_tss(uint32_t gdt_index, tss_t *tss)
{
    uint64_t base  = (uint64_t)tss;
    uint32_t limit = (uint32_t)(sizeof(tss_t) - 1);

    /* Low 8 bytes: standard descriptor with type=0x9 (64-bit available TSS) */
    tss_descriptor_t *desc = (tss_descriptor_t *)&gdt_table[gdt_index];
    desc->limit_low   = (uint16_t)(limit & 0xFFFF);
    desc->base_low    = (uint16_t)(base & 0xFFFF);
    desc->base_mid1   = (uint8_t)((base >> 16) & 0xFF);
    desc->access      = GDT_ACCESS_TSS;
    desc->flags_limit = (uint8_t)((limit >> 16) & 0x0F); /* Byte granularity. */
    desc->base_mid2   = (uint8_t)((base >> 24) & 0xFF);

    /* High 8 bytes: upper 32 bits of base, rest reserved */
    desc->base_high = (uint32_t)((base >> 32) & 0xFFFFFFFF);
    desc->reserved  = 0;
}

/* ==========================================================================
 * Assembly Helper (defined in gdt.asm)
 *
 * After loading the GDTR with LGDT, we must reload all segment registers
 * so they hold values from the new GDT. CS cannot be directly loaded with
 * MOV — it requires a far jump or far return. We handle this in assembly.
 * ========================================================================== */

/**
 * @brief Flush segment registers after loading new GDT
 *
 * Takes the new code selector and data selector, performs a far return
 * to reload CS, and then loads all other segment registers.
 *
 * @param code_selector  New CS value (kernel code segment selector)
 * @param data_selector  New DS/ES/FS/GS/SS value (kernel data segment)
 */
extern void gdt_flush(uint64_t code_selector, uint64_t data_selector);

/**
 * @brief Load the TSS selector into the TR (Task Register)
 * @param tss_selector   TSS selector value from GDT
 */
extern void tss_flush(uint16_t tss_selector);

/* ==========================================================================
 * Public API Implementation
 * ========================================================================== */

/**
 * @brief Initialize the 64-bit GDT and TSS
 *
 * This function:
 *   1. Sets up all GDT descriptors (null, kernel/user code/data, TSS)
 *   2. Initializes the boot CPU's TSS with sane defaults
 *   3. Loads the GDT via LGDT (via the gdt_flush assembly helper)
 *   4. Loads the TSS via LTR (via tss_flush)
 */
void gdt_init(void)
{
    /* ------------------------------------------------------------------
     * Step 1: Fill the GDT entries
     * ------------------------------------------------------------------ */

    /* [0] Null descriptor — all fields must be zero */
    gdt_table[0] = gdt_make_entry(0, 0, 0, 0);

    /* [1] Kernel code segment — ring 0, 64-bit
     *   In long mode, base/limit are ignored for code segments.
     *   The important bits are: P=1, DPL=0, L=1 (64-bit), G=1
     *   Limit is set to 0xFFFFF with G=1 → effectively covers all memory */
    gdt_table[1] = gdt_make_entry(0, 0xFFFFF, GDT_ACCESS_KCODE, GDT_FLAGS_64BIT_CODE);

    /* [2] Kernel data segment — ring 0, 32/64-bit
     *   In long mode, data segments are largely flat, but we still need P=1
     *   Note: for data segments, L bit is 0, D/B=1 (32-bit default) */
    gdt_table[2] = gdt_make_entry(0, 0xFFFFF, GDT_ACCESS_KDATA, GDT_FLAGS_DATA);

    /* [3] User code segment — ring 3, 64-bit
     *   Same as kernel code but DPL=3 (ring 3 / userspace) */
    gdt_table[3] = gdt_make_entry(0, 0xFFFFF, GDT_ACCESS_UCODE, GDT_FLAGS_64BIT_CODE);

    /* [4] User data segment — ring 3
     *   Same as kernel data but DPL=3 */
    gdt_table[4] = gdt_make_entry(0, 0xFFFFF, GDT_ACCESS_UDATA, GDT_FLAGS_DATA);

    /* ------------------------------------------------------------------
     * Step 2: Initialize the boot TSS
     *
     * The TSS needs to hold RSP0 — the kernel stack top that the CPU
     * switches to when an interrupt/syscall occurs in user mode.
     * We set it to 0 for now and update it before entering userspace.
     * ------------------------------------------------------------------ */
    __builtin_memset(&boot_tss, 0, sizeof(tss_t));

    /* IOPB offset: set beyond the TSS limit to disable I/O bitmap
     * (all I/O ports will be checked against CPL instead) */
    boot_tss.iopb_offset = (uint16_t)sizeof(tss_t);

    /* RSP0 will be set later by gdt_set_kernel_stack() */
    boot_tss.rsp0 = (uint64_t)kernel_stack_top;
    boot_tss.ist1 = (uint64_t)(nmi_stack + sizeof(nmi_stack));
    boot_tss.ist2 = (uint64_t)(df_stack + sizeof(df_stack));
    boot_tss.ist3 = (uint64_t)(mce_stack + sizeof(mce_stack));

    /* ------------------------------------------------------------------
     * Step 3: Install the TSS descriptor in GDT slots 5 and 6
     * ------------------------------------------------------------------ */
    gdt_install_tss(5, &boot_tss);

    /* ------------------------------------------------------------------
     * Step 4: Set up the GDTR and load it
     * ------------------------------------------------------------------ */
    gdtr.limit = (uint16_t)(sizeof(gdt_entry_t) * GDT_ENTRY_COUNT - 1);
    gdtr.base  = (uint64_t)&gdt_table[0];

    /* Load GDTR and reload all segment registers */
    gdt_flush(GDT_SELECTOR_KCODE, GDT_SELECTOR_KDATA);

    /* ------------------------------------------------------------------
     * Step 5: Load TSS into the Task Register (TR)
     * ------------------------------------------------------------------ */
    tss_flush(GDT_SELECTOR_TSS);
}

/**
 * @brief Update RSP0 in the TSS to the given kernel stack pointer
 *
 * Called on every context switch to point RSP0 to the new task's
 * kernel stack. This ensures that hardware interrupts occurring in
 * user mode use the correct per-task kernel stack.
 *
 * @param rsp0 Virtual address of the kernel stack top for the current task
 */
void gdt_set_kernel_stack(uint64_t rsp0)
{
    boot_tss.rsp0 = rsp0;
}
