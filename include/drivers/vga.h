/**
 * @file include/drivers/vga.h
 * @brief VGA text mode driver interface (80×25, 16 colors)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef DRIVERS_VGA_H
#define DRIVERS_VGA_H

#include <kernel/types.h>

/* ==========================================================================
 * VGA Constants
 * ========================================================================== */

#define VGA_COLS        80          /**< Text columns */
#define VGA_ROWS        25          /**< Text rows */
#define VGA_MEMORY      0xB8000ULL  /**< Physical address of VGA text buffer */

/** VGA CRTC I/O ports for hardware cursor */
#define VGA_CRTC_CMD    0x3D4
#define VGA_CRTC_DATA   0x3D5
#define VGA_CRTC_CURSOR_HIGH 0x0E  /**< Cursor position high byte register */
#define VGA_CRTC_CURSOR_LOW  0x0F  /**< Cursor position low byte register */

/* ==========================================================================
 * VGA Colors
 * ========================================================================== */

typedef enum {
    VGA_COLOR_BLACK         = 0,
    VGA_COLOR_BLUE          = 1,
    VGA_COLOR_GREEN         = 2,
    VGA_COLOR_CYAN          = 3,
    VGA_COLOR_RED           = 4,
    VGA_COLOR_MAGENTA       = 5,
    VGA_COLOR_BROWN         = 6,
    VGA_COLOR_LIGHT_GREY    = 7,
    VGA_COLOR_DARK_GREY     = 8,
    VGA_COLOR_LIGHT_BLUE    = 9,
    VGA_COLOR_LIGHT_GREEN   = 10,
    VGA_COLOR_LIGHT_CYAN    = 11,
    VGA_COLOR_LIGHT_RED     = 12,
    VGA_COLOR_LIGHT_MAGENTA = 13,
    VGA_COLOR_YELLOW        = 14,
    VGA_COLOR_WHITE         = 15,
} vga_color_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize VGA text mode driver
 *
 * Clears the screen and sets default colors (white on black).
 * Moves cursor to (0, 0).
 */
void vga_init(void);

/**
 * @brief Clear the screen and reset cursor to (0, 0)
 */
void vga_clear(void);

/**
 * @brief Set the foreground and background colors for subsequent output
 *
 * @param fg  Foreground color (text color)
 * @param bg  Background color
 */
void vga_set_color(vga_color_t fg, vga_color_t bg);

/**
 * @brief Move the cursor to the specified position
 *
 * @param col  Column (0-79)
 * @param row  Row (0-24)
 */
void vga_set_cursor(uint8_t col, uint8_t row);

/**
 * @brief Write a single character to the screen at the current cursor position
 *
 * Handles: '\n' (newline), '\r' (carriage return), '\t' (tab), '\b' (backspace).
 * Scrolls the screen when the last row is exceeded.
 *
 * @param c  Character to write
 */
void vga_putc(char c);

/**
 * @brief Write a null-terminated string to the screen
 *
 * @param str  String to write
 */
void vga_puts(const char *str);

/**
 * @brief Write N bytes to the screen
 *
 * @param buf  Buffer to write
 * @param len  Number of bytes
 */
void vga_write(const char *buf, size_t len);

/**
 * @brief Get current cursor position
 *
 * @param col  Output: current column
 * @param row  Output: current row
 */
void vga_get_cursor(uint8_t *col, uint8_t *row);

#endif /* DRIVERS_VGA_H */
