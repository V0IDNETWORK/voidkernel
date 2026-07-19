/**
 * @file include/drivers/keyboard.h
 * @brief PS/2 keyboard driver
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef DRIVERS_KEYBOARD_H
#define DRIVERS_KEYBOARD_H

#include <kernel/types.h>

/* PS/2 controller I/O ports */
#define PS2_DATA_PORT   0x60    /**< PS/2 data port (read/write) */
#define PS2_STATUS_PORT 0x64    /**< PS/2 status register (read) */
#define PS2_CMD_PORT    0x64    /**< PS/2 command register (write) */

/* PS/2 status register bits */
#define PS2_STATUS_OUTPUT_FULL  0x01    /**< Output buffer full (data ready to read) */
#define PS2_STATUS_INPUT_FULL   0x02    /**< Input buffer full (busy) */

/* Special scancodes */
#define SCANCODE_EXTENDED   0xE0    /**< Extended scancode prefix */
#define SCANCODE_RELEASE    0x80    /**< Key release flag (bit 7) */

/* Key modifiers */
#define KBD_MOD_LSHIFT  (1 << 0)
#define KBD_MOD_RSHIFT  (1 << 1)
#define KBD_MOD_LCTRL   (1 << 2)
#define KBD_MOD_RCTRL   (1 << 3)
#define KBD_MOD_LALT    (1 << 4)
#define KBD_MOD_RALT    (1 << 5)
#define KBD_MOD_CAPS    (1 << 6)
#define KBD_MOD_NUM     (1 << 7)

#define KBD_MOD_SHIFT   (KBD_MOD_LSHIFT | KBD_MOD_RSHIFT)
#define KBD_MOD_CTRL    (KBD_MOD_LCTRL  | KBD_MOD_RCTRL)
#define KBD_MOD_ALT     (KBD_MOD_LALT   | KBD_MOD_RALT)

/** Keyboard event — represents a single key press or release */
typedef struct {
    uint8_t  scancode;      /**< Raw PS/2 scancode (Set 1) */
    char     ascii;         /**< ASCII character (0 if non-printable) */
    uint16_t modifiers;     /**< Active modifiers (KBD_MOD_*) */
    bool     pressed;       /**< true = key down, false = key up */
} kbd_event_t;

/**
 * @brief Initialize the PS/2 keyboard driver
 *
 * Registers the IRQ1 handler and flushes the PS/2 output buffer.
 */
void keyboard_init(void);

/**
 * @brief Check if a key event is available in the buffer
 * @return true if kbd_poll() will return a valid event
 */
bool keyboard_has_event(void);

/**
 * @brief Poll for the next key event (non-blocking)
 *
 * @param event  Output event structure
 * @return       true if an event was available, false if buffer empty
 */
bool keyboard_poll(kbd_event_t *event);

/**
 * @brief Block until a key is pressed, then return its ASCII value
 *
 * @return ASCII character of the pressed key (0 for non-printable)
 */
char keyboard_getc(void);

#endif /* DRIVERS_KEYBOARD_H */
