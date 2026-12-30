/**
 * @file arch/x86_64/cpu/idt.c
 * @brief Interrupt Descriptor Table (IDT) implementation
 *
 * This module:
 *   1. Defines the 256-entry IDT
 *   2. Sets up gate descriptors for all CPU exceptions
 *   3. Remaps the 8259A PIC and installs IRQ handlers
 *   4. Installs the legacy syscall gate (INT 0x80)
 *   5. Provides the interrupt dispatch mechanism for C handlers
 *
 * PIC Remapping:
 *   By default, the 8259A PICs map IRQ0-7 to INT 8-15 and IRQ8-15 to INT 70-77h.
 *   This conflicts with CPU exceptions (0-31). We remap:
 *     Master PIC: IRQ 0-7  → INT 32-39
 *     Slave PIC:  IRQ 8-15 → INT 40-47
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <arch/x86_64/idt.h>
#include <arch/x86_64/gdt.h>
#include <kernel/types.h>
#include <proc/user.h>
#include <arch/x86_64/io.h>
#include <hal/cpu.h>

/* ==========================================================================
 * PIC (8259A) I/O Port Addresses
 * ========================================================================== */

#define PIC1_CMD    0x20    /**< Master PIC command port */
#define PIC1_DATA   0x21    /**< Master PIC data/mask port */
#define PIC2_CMD    0xA0    /**< Slave PIC command port */
#define PIC2_DATA   0xA1    /**< Slave PIC data/mask port */

#define PIC_EOI     0x20    /**< End-of-Interrupt command */

/* Initialization Command Word 1 (ICW1) */
#define ICW1_ICW4   0x01    /**< ICW4 will be sent */
#define ICW1_SINGLE 0x02    /**< Single PIC (no cascade) */
#define ICW1_INIT   0x10    /**< Initialization command */

/* Initialization Command Word 4 (ICW4) */
#define ICW4_8086   0x01    /**< 8086/88 mode (vs MCS-80/85) */

/* ==========================================================================
 * IDT Storage
 * ========================================================================== */

/** The 256-entry IDT — must remain valid forever */
static idt_gate_t idt_table[256] ALIGNED(16);

/** The IDTR register value — passed to LIDT */
static idtr_t     idtr;

/** C-level handler table — one per vector */
static interrupt_handler_t handlers[256];

/* ==========================================================================
 * ISR Stub Declarations (defined in isr.asm)
 *
 * Each stub pushes a vector number and (for non-error-code exceptions,
 * also a dummy error code of 0), saves all GPRs, then calls interrupt_dispatch.
 * ========================================================================== */

/* CPU exceptions (vectors 0-31) */
extern void isr0(void);   extern void isr1(void);   extern void isr2(void);
extern void isr3(void);   extern void isr4(void);   extern void isr5(void);
extern void isr6(void);   extern void isr7(void);   extern void isr8(void);
extern void isr9(void);   extern void isr10(void);  extern void isr11(void);
extern void isr12(void);  extern void isr13(void);  extern void isr14(void);
extern void isr15(void);  extern void isr16(void);  extern void isr17(void);
extern void isr18(void);  extern void isr19(void);  extern void isr20(void);
extern void isr21(void);  extern void isr22(void);  extern void isr23(void);
extern void isr24(void);  extern void isr25(void);  extern void isr26(void);
extern void isr27(void);  extern void isr28(void);  extern void isr29(void);
extern void isr30(void);  extern void isr31(void);

/* Hardware IRQs (vectors 32-47) */
extern void irq0(void);   extern void irq1(void);   extern void irq2(void);
extern void irq3(void);   extern void irq4(void);   extern void irq5(void);
extern void irq6(void);   extern void irq7(void);   extern void irq8(void);
extern void irq9(void);   extern void irq10(void);  extern void irq11(void);
extern void irq12(void);  extern void irq13(void);  extern void irq14(void);
extern void irq15(void);

/* Syscall gate */
extern void isr128(void);

/* Spurious interrupt handler */
extern void isr255(void);

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Set one IDT gate descriptor
 *
 * @param vector     IDT index (0-255)
 * @param handler    Address of the ISR stub
 * @param selector   Code segment selector (GDT_SELECTOR_KCODE)
 * @param ist        IST index (0 = legacy stack, 1-7 = IST from TSS)
 * @param type_attr  Gate type and attributes (present, DPL, type)
 */
static void idt_set_gate(uint8_t vector, uint64_t handler,
                          uint16_t selector, uint8_t ist, uint8_t type_attr)
{
    idt_gate_t *gate = &idt_table[vector];

    gate->offset_low  = (uint16_t)(handler & 0xFFFF);
    gate->selector    = selector;
    gate->ist         = ist & 0x07;    /* Lower 3 bits only */
    gate->type_attr   = type_attr;
    gate->offset_mid  = (uint16_t)((handler >> 16) & 0xFFFF);
    gate->offset_high = (uint32_t)((handler >> 32) & 0xFFFFFFFF);
    gate->reserved    = 0;
}

/**
 * @brief Build the type_attr byte for an interrupt gate
 * @param dpl  Descriptor Privilege Level (0=kernel, 3=user callable)
 * @return     Type attribute byte
 */
static inline uint8_t make_int_gate(uint8_t dpl)
{
    /* Bit 7: Present=1, Bits 6:5: DPL, Bit 4: 0, Bits 3:0: type=0xE (interrupt) */
    return (uint8_t)(0x80 | ((dpl & 0x03) << 5) | IDT_GATE_TYPE_INTERRUPT);
}

/**
 * @brief Build the type_attr byte for a trap gate
 * @param dpl  Descriptor Privilege Level
 * @return     Type attribute byte
 */
static inline uint8_t make_trap_gate(uint8_t dpl)
{
    return (uint8_t)(0x80 | ((dpl & 0x03) << 5) | IDT_GATE_TYPE_TRAP);
}

/**
 * @brief Remap the 8259A PIC
 *
 * Sends the initialization sequence to both PICs to remap:
 *   Master PIC: IRQ0-7 → INT 32-39
 *   Slave PIC:  IRQ8-15 → INT 40-47
 *
 * This avoids conflicts with CPU exception vectors 0-31.
 *
 * @param master_offset  New vector base for master PIC (should be 32)
 * @param slave_offset   New vector base for slave PIC (should be 40)
 */
static void pic_remap(uint8_t master_offset, uint8_t slave_offset)
{
    /* Save current IRQ masks */
    uint8_t mask1 = inb(PIC1_DATA);
    uint8_t mask2 = inb(PIC2_DATA);

    /* ICW1: Start initialization (cascade mode, ICW4 needed) */
    outb(PIC1_CMD,  ICW1_INIT | ICW1_ICW4);
    io_wait();
    outb(PIC2_CMD,  ICW1_INIT | ICW1_ICW4);
    io_wait();

    /* ICW2: Set vector offsets */
    outb(PIC1_DATA, master_offset);   /* Master: IRQ0 → INT master_offset */
    io_wait();
    outb(PIC2_DATA, slave_offset);    /* Slave:  IRQ8 → INT slave_offset */
    io_wait();

    /* ICW3: Configure cascade
     *   Master: slave attached to IRQ2 (bitmask: 0x04 = bit 2)
     *   Slave:  cascade identity (slave ID = 2) */
    outb(PIC1_DATA, 0x04);
    io_wait();
    outb(PIC2_DATA, 0x02);
    io_wait();

    /* ICW4: 8086 mode */
    outb(PIC1_DATA, ICW4_8086);
    io_wait();
    outb(PIC2_DATA, ICW4_8086);
    io_wait();

    /* Restore saved masks */
    outb(PIC1_DATA, mask1);
    outb(PIC2_DATA, mask2);
}

/**
 * @brief Mask (disable) a specific IRQ line
 * @param irq  IRQ number (0-15)
 */
static void pic_mask_irq(uint8_t irq)
{
    uint16_t port;
    uint8_t value;

    if (irq < 8) {
        port = PIC1_DATA;
    } else {
        port = PIC2_DATA;
        irq -= 8;
    }
    value = inb(port) | (uint8_t)(1 << irq);
    outb(port, value);
}

/**
 * @brief Unmask (enable) a specific IRQ line
 * @param irq  IRQ number (0-15)
 */
static void pic_unmask_irq(uint8_t irq)
{
    uint16_t port;
    uint8_t value;

    if (irq < 8) {
        port = PIC1_DATA;
    } else {
        port = PIC2_DATA;
        irq -= 8;
    }
    value = inb(port) & (uint8_t)~(1 << irq);
    outb(port, value);
}

/* ==========================================================================
 * Public API Implementation
 * ========================================================================== */

/**
 * @brief Initialize the IDT, remap PIC, and load IDTR
 */
void idt_init(void)
{
    /* ------------------------------------------------------------------
     * Step 1: Zero all IDT entries and handler table
     * ------------------------------------------------------------------ */
    __builtin_memset(idt_table, 0, sizeof(idt_table));
    __builtin_memset(handlers,  0, sizeof(handlers));

    /* ------------------------------------------------------------------
     * Step 2: Remap PIC before installing IRQ gates
     * This prevents spurious interrupts during the setup.
     * ------------------------------------------------------------------ */
    pic_remap(IRQ_BASE, IRQ_BASE + 8);

    /* Mask all IRQs initially — drivers will unmask theirs during init */
    for (uint8_t irq = 0; irq < IRQ_COUNT; ++irq) { pic_mask_irq(irq); }

    /* ------------------------------------------------------------------
     * Step 3: Install CPU exception handlers (vectors 0-31)
     *
     * All exceptions use the kernel code selector and the default
     * interrupt gate (clears IF to prevent nested exceptions).
     *
     * Critical exceptions (NMI, DF, MCE) use IST entries so they always
     * get a clean, dedicated stack even if RSP is corrupted.
     * ------------------------------------------------------------------ */

    uint8_t kgate = make_int_gate(0);  /* Ring-0 interrupt gate */

    idt_set_gate(0,  (uint64_t)isr0,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(1,  (uint64_t)isr1,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(2,  (uint64_t)isr2,   GDT_SELECTOR_KCODE, IST_NMI,  kgate); /* NMI */
    idt_set_gate(3,  (uint64_t)isr3,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(4,  (uint64_t)isr4,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(5,  (uint64_t)isr5,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(6,  (uint64_t)isr6,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(7,  (uint64_t)isr7,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(8,  (uint64_t)isr8,   GDT_SELECTOR_KCODE, IST_DF,   kgate); /* DF */
    idt_set_gate(9,  (uint64_t)isr9,   GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(10, (uint64_t)isr10,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(11, (uint64_t)isr11,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(12, (uint64_t)isr12,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(13, (uint64_t)isr13,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(14, (uint64_t)isr14,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(15, (uint64_t)isr15,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(16, (uint64_t)isr16,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(17, (uint64_t)isr17,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(18, (uint64_t)isr18,  GDT_SELECTOR_KCODE, IST_MCE,  kgate); /* MCE */
    idt_set_gate(19, (uint64_t)isr19,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(20, (uint64_t)isr20,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(21, (uint64_t)isr21,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(22, (uint64_t)isr22,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(23, (uint64_t)isr23,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(24, (uint64_t)isr24,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(25, (uint64_t)isr25,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(26, (uint64_t)isr26,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(27, (uint64_t)isr27,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(28, (uint64_t)isr28,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(29, (uint64_t)isr29,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(30, (uint64_t)isr30,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(31, (uint64_t)isr31,  GDT_SELECTOR_KCODE, IST_NONE, kgate);

    /* ------------------------------------------------------------------
     * Step 4: Install hardware IRQ handlers (vectors 32-47)
     * ------------------------------------------------------------------ */
    idt_set_gate(IRQ_TIMER,    (uint64_t)irq0,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(IRQ_KEYBOARD, (uint64_t)irq1,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 2,       (uint64_t)irq2,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 3,       (uint64_t)irq3,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 4,       (uint64_t)irq4,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 5,       (uint64_t)irq5,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 6,       (uint64_t)irq6,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 7,       (uint64_t)irq7,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 8,       (uint64_t)irq8,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 9,       (uint64_t)irq9,  GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 10,      (uint64_t)irq10, GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 11,      (uint64_t)irq11, GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 12,      (uint64_t)irq12, GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 13,      (uint64_t)irq13, GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 14,      (uint64_t)irq14, GDT_SELECTOR_KCODE, IST_NONE, kgate);
    idt_set_gate(32 + 15,      (uint64_t)irq15, GDT_SELECTOR_KCODE, IST_NONE, kgate);

    /* ------------------------------------------------------------------
     * Step 5: Syscall gate (INT 0x80) — must be callable from ring 3
     * Using a trap gate (does not clear IF) so the syscall can sleep
     * ------------------------------------------------------------------ */
    idt_set_gate(SYSCALL_VECTOR, (uint64_t)isr128,
                 GDT_SELECTOR_KCODE, IST_NONE, make_trap_gate(3));

    /* Spurious interrupt (vector 255) */
    idt_set_gate(255, (uint64_t)isr255, GDT_SELECTOR_KCODE, IST_NONE, kgate);

    /* ------------------------------------------------------------------
     * Step 6: Set up the IDTR and load it
     * ------------------------------------------------------------------ */
    idtr.limit = (uint16_t)(sizeof(idt_table) - 1);
    idtr.base  = (uint64_t)&idt_table[0];

    __asm__ volatile("lidt %0" :: "m"(idtr) : "memory");

    /* ------------------------------------------------------------------
     * Step 7: Enable timer and keyboard IRQs (others stay masked)
     * ------------------------------------------------------------------ */
    pic_unmask_irq(0);   /* IRQ0: timer */
    pic_unmask_irq(1);   /* IRQ1: keyboard */
    pic_unmask_irq(2);   /* IRQ2: cascade to slave PIC */
}

/**
 * @brief Register a C handler for a given interrupt vector
 */
void idt_register_handler(uint8_t vector, interrupt_handler_t handler)
{
    handlers[vector] = handler;
}

/**
 * @brief Send End-of-Interrupt to PIC(s)
 *
 * Must be called at the end of every hardware IRQ handler.
 * If the IRQ came from the slave PIC (IRQ8-15), we must acknowledge both.
 *
 * @param irq  The IRQ number (0-15), NOT the INT vector
 */
static void pic_send_eoi(uint8_t irq)
{
    if (irq >= 8) {
        outb(PIC2_CMD, PIC_EOI);   /* Acknowledge slave PIC */
    }
    outb(PIC1_CMD, PIC_EOI);       /* Acknowledge master PIC */
}

/**
 * @brief Names of CPU exceptions for panic messages
 */
static const char *exception_names[32] = {
    "Divide Error",
    "Debug Exception",
    "Non-Maskable Interrupt",
    "Breakpoint",
    "Overflow",
    "Bound Range Exceeded",
    "Invalid Opcode",
    "Device Not Available",
    "Double Fault",
    "Coprocessor Segment Overrun",
    "Invalid TSS",
    "Segment Not Present",
    "Stack Segment Fault",
    "General Protection Fault",
    "Page Fault",
    "Reserved",
    "x87 FPU Exception",
    "Alignment Check",
    "Machine Check",
    "SIMD Floating Point Exception",
    "Virtualization Exception",
    "Control Protection Exception",
    "Reserved", "Reserved", "Reserved", "Reserved",
    "Reserved", "Reserved", "Reserved", "Reserved",
    "Reserved", "Reserved"
};

/**
 * @brief Master interrupt dispatcher — called from all ISR stubs
 *
 * Routes the interrupt to the registered C handler, or handles it
 * with a default action (panic for exceptions, EOI for IRQs).
 *
 * @param frame  Pointer to the interrupt frame on the kernel stack
 */
static volatile uint64_t counts[256];
uint64_t interrupt_count(unsigned vector) { return vector < 256 ? counts[vector] : 0; }
void interrupt_dispatch(interrupt_frame_t *frame)
{
    uint64_t vector = frame->vector;
    if (vector >= 256) { return; }
    ++counts[vector];

    if (vector < 32 && user_interrupt(frame)) { return; }

    /* Call registered C handler if one exists */
    if (handlers[vector] != NULL) {
        handlers[vector](frame);
    }

    /* For hardware IRQs: send EOI */
    if (vector >= (uint64_t)IRQ_BASE && vector < (uint64_t)(IRQ_BASE + IRQ_COUNT)) {
        uint8_t irq = (uint8_t)(vector - IRQ_BASE);
        pic_send_eoi(irq);
        (void)user_interrupt(frame);
        return;
    }

    /* For CPU exceptions: if no handler registered, panic */
    if (vector < 32 && handlers[vector] == NULL) {
        /* TODO: call kernel_panic() — for now spin */
        (void)exception_names; /* suppress unused warning until panic is wired */
        cpu_disable_interrupts();
        for (;;) cpu_halt();
    }

    /* Syscall and other software interrupts: handled by registered handler */
}
