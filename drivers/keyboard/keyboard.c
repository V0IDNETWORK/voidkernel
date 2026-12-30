/**
 * @file drivers/keyboard/keyboard.c
 * @brief PS/2 keyboard driver (Set 1 scancodes)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <drivers/keyboard.h>
#include <arch/x86_64/idt.h>
#include <kernel/types.h>
#include <arch/x86_64/io.h>
#include <hal/cpu.h>

/* ==========================================================================
 * Scancode Set 1 → ASCII Lookup Tables
 * Index = scancode (make code), value = ASCII (0 = non-printable)
 * ========================================================================== */

static const char sc1_normal[128] = {
    0,    0,   '1', '2', '3', '4', '5', '6',   /* 0x00 - 0x07 */
    '7', '8', '9', '0', '-', '=',  '\b', '\t',  /* 0x08 - 0x0F */
    'q', 'w', 'e', 'r', 't', 'y', 'u', 'i',     /* 0x10 - 0x17 */
    'o', 'p', '[', ']', '\n', 0,  'a', 's',      /* 0x18 - 0x1F */
    'd', 'f', 'g', 'h', 'j', 'k', 'l', ';',     /* 0x20 - 0x27 */
    '\'', '`', 0,  '\\', 'z', 'x', 'c', 'v',    /* 0x28 - 0x2F */
    'b', 'n', 'm', ',', '.', '/', 0,  '*',       /* 0x30 - 0x37 */
    0,   ' ', 0,   0,   0,   0,   0,   0,        /* 0x38 - 0x3F */
    0,   0,   0,   0,   0,   0,   0,   '7',      /* 0x40 - 0x47 */
    '8', '9', '-', '4', '5', '6', '+', '1',      /* 0x48 - 0x4F */
    '2', '3', '0', '.', 0,   0,   0,   0,        /* 0x50 - 0x57 */
    0,   0,   0,   0,   0,   0,   0,   0,        /* 0x58 - 0x5F */
    0,   0,   0,   0,   0,   0,   0,   0,        /* 0x60 - 0x67 */
    0,   0,   0,   0,   0,   0,   0,   0,        /* 0x68 - 0x6F */
    0,   0,   0,   0,   0,   0,   0,   0,        /* 0x70 - 0x77 */
    0,   0,   0,   0,   0,   0,   0,   0,        /* 0x78 - 0x7F */
};

static const char sc1_shifted[128] = {
    0,    0,   '!', '@', '#', '$', '%', '^',
    '&', '*', '(', ')', '_', '+', '\b', '\t',
    'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I',
    'O', 'P', '{', '}', '\n', 0,  'A', 'S',
    'D', 'F', 'G', 'H', 'J', 'K', 'L', ':',
    '"', '~', 0,  '|', 'Z', 'X', 'C', 'V',
    'B', 'N', 'M', '<', '>', '?', 0,  '*',
    0,   ' ', 0,   0,   0,   0,   0,   0,
    [0x47] = '7', '8', '9', '-', '4', '5', '6', '+',
    '1', '2', '3', '0', '.',
};

/* ==========================================================================
 * Event Ring Buffer
 * ========================================================================== */

#define KBD_BUF_SIZE    64

static kbd_event_t kbd_buffer[KBD_BUF_SIZE];
static volatile uint32_t buf_head = 0;  /**< Read index */
static volatile uint32_t buf_tail = 0;  /**< Write index */

/** Current modifier state */
static volatile uint16_t modifiers = 0;

/** Next scancode is extended (E0 prefix received) */
static volatile bool extended = false;

/**
 * @brief Push an event into the ring buffer (called from IRQ handler)
 */
static void kbd_push_event(kbd_event_t *ev)
{
    uint32_t next = (buf_tail + 1) % KBD_BUF_SIZE;
    if (next == buf_head) return;   /* Buffer full — drop event */
    kbd_buffer[buf_tail] = *ev;
    buf_tail = next;
}

/* ==========================================================================
 * IRQ1 Handler
 * ========================================================================== */

/**
 * @brief Handle a PS/2 keyboard interrupt
 *
 * Reads the scancode from port 0x60, decodes it, and pushes events.
 */
static void keyboard_irq_handler(interrupt_frame_t *frame)
{
    (void)frame;

    /* Read scancode from PS/2 data port */
    if ((inb(PS2_STATUS_PORT) & 0x21) != 1) { return; }
    uint8_t sc = inb(PS2_DATA_PORT);

    /* Handle extended prefix */
    if (sc == SCANCODE_EXTENDED) {
        extended = true;
        return;
    }

    bool released = (sc & SCANCODE_RELEASE) != 0;
    uint8_t make  = sc & ~SCANCODE_RELEASE;   /* Strip release bit */

    kbd_event_t event;
    event.scancode  = sc;
    event.pressed   = !released;
    event.modifiers = modifiers;
    event.ascii     = 0;

    /* Print Screen uses extended fake Shift codes; preserve real modifiers. */
    if (extended && (make == 0x2A || make == 0x36)) {
        extended = false;
        return;
    }

    /* Update modifier state */
    switch (make) {
        case 0x2A: /* Left Shift */
            if (released) modifiers &= ~KBD_MOD_LSHIFT;
            else          modifiers |=  KBD_MOD_LSHIFT;
            event.modifiers = modifiers;
            kbd_push_event(&event);
            extended = false;
            return;

        case 0x36: /* Right Shift */
            if (released) modifiers &= ~KBD_MOD_RSHIFT;
            else          modifiers |=  KBD_MOD_RSHIFT;
            event.modifiers = modifiers;
            kbd_push_event(&event);
            extended = false;
            return;

        case 0x1D: /* Ctrl (L or R depending on extended) */
            if (extended) {
                if (released) modifiers &= ~KBD_MOD_RCTRL;
                else          modifiers |=  KBD_MOD_RCTRL;
            } else {
                if (released) modifiers &= ~KBD_MOD_LCTRL;
                else          modifiers |=  KBD_MOD_LCTRL;
            }
            event.modifiers = modifiers;
            kbd_push_event(&event);
            extended = false;
            return;

        case 0x38: /* Alt (L or R depending on extended) */
            if (extended) {
                if (released) modifiers &= ~KBD_MOD_RALT;
                else          modifiers |=  KBD_MOD_RALT;
            } else {
                if (released) modifiers &= ~KBD_MOD_LALT;
                else          modifiers |=  KBD_MOD_LALT;
            }
            event.modifiers = modifiers;
            kbd_push_event(&event);
            extended = false;
            return;

        case 0x3A: /* Caps Lock */
            if (!released) {
                modifiers ^= KBD_MOD_CAPS;   /* Toggle on press */
            }
            event.modifiers = modifiers;
            kbd_push_event(&event);
            extended = false;
            return;
    }

    /* Translate to ASCII if it's a make code (key press) */
    if (!released && make < 128) {
        bool shift_active = (modifiers & KBD_MOD_SHIFT) != 0;
        bool caps_active  = (modifiers & KBD_MOD_CAPS)  != 0;

        char c;
        if (extended) {
            /* E0 navigation codes overlap the numeric keypad make codes. */
            c = make == 0x1C ? '\n' : make == 0x35 ? '/' : 0;
        } else {
            c = shift_active ? sc1_shifted[make] : sc1_normal[make];
        }

        /* Caps lock flips case of alphabetic characters */
        if (caps_active && c >= 'a' && c <= 'z') {
            c = (char)(c - 'a' + 'A');
        } else if (caps_active && c >= 'A' && c <= 'Z' && shift_active) {
            c = (char)(c - 'A' + 'a');
        }

        event.ascii = c;
    }

    kbd_push_event(&event);
    extended = false;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

void keyboard_init(void)
{
    /* Flush any pending data in the PS/2 output buffer */
    while (inb(PS2_STATUS_PORT) & PS2_STATUS_OUTPUT_FULL) {
        inb(PS2_DATA_PORT);
    }

    /* Register IRQ1 handler */
    idt_register_handler(IRQ_KEYBOARD,
                         (interrupt_handler_t)keyboard_irq_handler);

    modifiers  = 0;
    extended   = false;
    buf_head   = 0;
    buf_tail   = 0;
}

bool keyboard_has_event(void)
{
    return buf_head != buf_tail;
}

bool keyboard_poll(kbd_event_t *event)
{
    if (!event) { return false; }
    uint64_t flags = cpu_irq_save();
    if (buf_head == buf_tail) { cpu_irq_restore(flags); return false; }

    *event   = kbd_buffer[buf_head];
    buf_head = (buf_head + 1) % KBD_BUF_SIZE;
    cpu_irq_restore(flags);
    return true;
}

char keyboard_getc(void)
{
    kbd_event_t event;
    for (;;) {
        cpu_disable_interrupts();
        if (keyboard_poll(&event)) {
            if (event.pressed && event.ascii != 0) {
                cpu_enable_interrupts();
                return event.ascii;
            }
        }
        /* One event may remain after consuming a release/modifier event. */
        if (keyboard_has_event()) { cpu_enable_interrupts(); continue; }
        cpu_wait_interrupt();
    }
}
