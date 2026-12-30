/**
 * @file drivers/vga/vga.c
 * @brief VGA text mode 80×25 driver
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <drivers/vga.h>
#include <kernel/types.h>
#include <arch/x86_64/io.h>
static bool initialized;

/* ==========================================================================
 * VGA Buffer Entry
 *
 * Each cell in the VGA buffer is a 16-bit value:
 *   Bits [7:0]  = ASCII character
 *   Bits [11:8] = Foreground color (4-bit)
 *   Bits [15:12]= Background color (4-bit)
 * ========================================================================== */

/** Build a VGA cell entry from character and attribute byte */
static inline uint16_t vga_entry(char c, uint8_t attr)
{
    return (uint16_t)((uint16_t)attr << 8 | (uint8_t)c);
}

/** Build an attribute byte from foreground and background colors */
static inline uint8_t vga_attr(vga_color_t fg, vga_color_t bg)
{
    return (uint8_t)((uint8_t)bg << 4 | (uint8_t)fg);
}

/* ==========================================================================
 * Driver State
 * ========================================================================== */

/** Pointer to the VGA text buffer in memory */
static volatile uint16_t *vga_buf = (volatile uint16_t *)VGA_MEMORY;

/** Current cursor column (0-79) */
static uint8_t cursor_col = 0;

/** Current cursor row (0-24) */
static uint8_t cursor_row = 0;

/** Current text attribute byte */
static uint8_t current_attr;

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Update the hardware cursor position via CRTC registers
 */
static void update_hw_cursor(void)
{
    uint16_t pos = (uint16_t)(cursor_row * VGA_COLS + cursor_col);

    outb(VGA_CRTC_CMD,  VGA_CRTC_CURSOR_HIGH);
    outb(VGA_CRTC_DATA, (uint8_t)((pos >> 8) & 0xFF));

    outb(VGA_CRTC_CMD,  VGA_CRTC_CURSOR_LOW);
    outb(VGA_CRTC_DATA, (uint8_t)(pos & 0xFF));
}

/**
 * @brief Scroll the screen up by one row
 *
 * Copies rows 1-24 to rows 0-23 and clears row 24.
 */
static void scroll_up(void)
{
    /* Move all rows up by one */
    for (uint8_t row = 1; row < VGA_ROWS; row++) {
        for (uint8_t col = 0; col < VGA_COLS; col++) {
            vga_buf[(row - 1) * VGA_COLS + col] =
                vga_buf[row * VGA_COLS + col];
        }
    }

    /* Clear the last row */
    for (uint8_t col = 0; col < VGA_COLS; col++) {
        vga_buf[(VGA_ROWS - 1) * VGA_COLS + col] =
            vga_entry(' ', current_attr);
    }

    cursor_row = VGA_ROWS - 1;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize VGA driver — clear screen, set defaults
 */
void vga_init(void)
{
    initialized = true;
    current_attr = vga_attr(VGA_COLOR_WHITE, VGA_COLOR_BLACK);
    cursor_col = 0;
    cursor_row = 0;
    vga_clear();
}

/**
 * @brief Clear the screen and reset cursor
 */
void vga_clear(void)
{
    for (uint8_t row = 0; row < VGA_ROWS; row++) {
        for (uint8_t col = 0; col < VGA_COLS; col++) {
            vga_buf[row * VGA_COLS + col] = vga_entry(' ', current_attr);
        }
    }
    cursor_col = 0;
    cursor_row = 0;
    update_hw_cursor();
}

/**
 * @brief Set text colors
 */
void vga_set_color(vga_color_t fg, vga_color_t bg)
{
    current_attr = vga_attr(fg, bg);
}

/**
 * @brief Set hardware cursor position
 */
void vga_set_cursor(uint8_t col, uint8_t row)
{
    if (col >= VGA_COLS) col = VGA_COLS - 1;
    if (row >= VGA_ROWS) row = VGA_ROWS - 1;
    cursor_col = col;
    cursor_row = row;
    update_hw_cursor();
}

/**
 * @brief Get current cursor position
 */
void vga_get_cursor(uint8_t *col, uint8_t *row)
{
    if (col) *col = cursor_col;
    if (row) *row = cursor_row;
}

/**
 * @brief Write one character, handling special characters and scroll
 */
void vga_putc(char c)
{
    if (!initialized) { return; }
    switch (c) {
        case '\n':
            cursor_col = 0;
            cursor_row++;
            break;

        case '\r':
            cursor_col = 0;
            break;

        case '\t':
            /* Advance to next 8-column tab stop */
            cursor_col = (uint8_t)((cursor_col + 8) & ~7);
            break;

        case '\b':
            if (cursor_col > 0) {
                cursor_col--;
                vga_buf[cursor_row * VGA_COLS + cursor_col] =
                    vga_entry(' ', current_attr);
            }
            break;

        default:
            vga_buf[cursor_row * VGA_COLS + cursor_col] =
                vga_entry(c, current_attr);
            cursor_col++;
            break;
    }

    /* Wrap to next row on column overflow */
    if (cursor_col >= VGA_COLS) {
        cursor_col = 0;
        cursor_row++;
    }

    /* Scroll if we've gone past the last row */
    if (cursor_row >= VGA_ROWS) {
        scroll_up();
    }

    update_hw_cursor();
}

/**
 * @brief Write a null-terminated string
 */
void vga_puts(const char *str)
{
    for (size_t i = 0; str[i] != '\0'; i++) {
        vga_putc(str[i]);
    }
}

/**
 * @brief Write N bytes
 */
void vga_write(const char *buf, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        vga_putc(buf[i]);
    }
}
