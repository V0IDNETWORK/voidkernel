/**
 * @file kernel/log.c
 * @brief Kernel logging subsystem implementation
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <kernel/log.h>
#include <lib/stdio.h>
#include <lib/string.h>
#include <drivers/vga.h>
#include <drivers/serial.h>

static log_level_t min_log_level = LOG_DEBUG;

/** Color mapping per log level */
static const struct {
    vga_color_t fg;
    vga_color_t bg;
} level_colors[] = {
    [LOG_DEBUG] = { VGA_COLOR_DARK_GREY,     VGA_COLOR_BLACK },
    [LOG_INFO]  = { VGA_COLOR_WHITE,         VGA_COLOR_BLACK },
    [LOG_OK]    = { VGA_COLOR_LIGHT_GREEN,   VGA_COLOR_BLACK },
    [LOG_WARN]  = { VGA_COLOR_YELLOW,        VGA_COLOR_BLACK },
    [LOG_ERROR] = { VGA_COLOR_LIGHT_RED,     VGA_COLOR_BLACK },
    [LOG_CRIT]  = { VGA_COLOR_WHITE,         VGA_COLOR_RED   },
};

void log_init(log_level_t min_level)
{
    min_log_level = min_level;
}

void klog(log_level_t level, const char *fmt, ...)
{
    if (level < min_log_level) return;

    /* Set color for VGA output */
    if (level >= 0 && level < (log_level_t)(sizeof(level_colors) / sizeof(level_colors[0]))) {
        vga_set_color(level_colors[level].fg, level_colors[level].bg);
    }

    __builtin_va_list args;
    __builtin_va_start(args, fmt);
    kvprintf(fmt, args);
    __builtin_va_end(args);

    /* Restore default color */
    vga_set_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK);
}

void klog_raw(const char *str)
{
    vga_puts(str);
    serial_puts(COM1_BASE, str);
}
