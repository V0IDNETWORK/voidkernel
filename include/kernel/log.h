/**
 * @file include/kernel/log.h
 * @brief Kernel logging subsystem
 *
 * Provides printf-style logging with severity levels.
 * Output goes to both VGA (if initialized) and serial COM1.
 *
 * Usage:
 *   klog(LOG_INFO, "Initialized PMM: %d MiB free\n", free_mb);
 *   KLOG_INFO("GDT loaded successfully");
 *   KLOG_ERR("Failed to allocate frame");
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef KERNEL_LOG_H
#define KERNEL_LOG_H

#include <kernel/types.h>

/* ==========================================================================
 * Log Levels
 * ========================================================================== */

typedef enum {
    LOG_DEBUG   = 0,    /**< Verbose debug information */
    LOG_INFO    = 1,    /**< General informational messages */
    LOG_OK      = 2,    /**< Success/completion messages */
    LOG_WARN    = 3,    /**< Non-fatal warnings */
    LOG_ERROR   = 4,    /**< Errors that allow continued operation */
    LOG_CRIT    = 5,    /**< Critical errors — system may be unstable */
} log_level_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the logging subsystem
 *
 * Must be called after serial_init() and vga_init().
 * Sets the minimum log level (messages below this are suppressed).
 *
 * @param min_level  Minimum severity level to output
 */
void log_init(log_level_t min_level);

/**
 * @brief Write a formatted log message
 *
 * @param level   Severity level
 * @param fmt     printf-style format string
 * @param ...     Format arguments
 */
void klog(log_level_t level, const char *fmt, ...) PRINTF_FMT(2, 3);

/**
 * @brief Write a raw string to all log outputs (no level prefix)
 *
 * @param str  String to write
 */
void klog_raw(const char *str);

/* Convenience macros — automatically include source file and line */
#define KLOG_DEBUG(fmt, ...) klog(LOG_DEBUG, "[DBG] " fmt "\n", ##__VA_ARGS__)
#define KLOG_INFO(fmt, ...)  klog(LOG_INFO,  "[INF] " fmt "\n", ##__VA_ARGS__)
#define KLOG_OK(fmt, ...)    klog(LOG_OK,    "[OK ] " fmt "\n", ##__VA_ARGS__)
#define KLOG_WARN(fmt, ...)  klog(LOG_WARN,  "[WRN] " fmt "\n", ##__VA_ARGS__)
#define KLOG_ERR(fmt, ...)   klog(LOG_ERROR, "[ERR] " fmt "\n", ##__VA_ARGS__)
#define KLOG_CRIT(fmt, ...)  klog(LOG_CRIT,  "[!!!] " fmt "\n", ##__VA_ARGS__)

#endif /* KERNEL_LOG_H */
