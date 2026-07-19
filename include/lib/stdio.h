/**
 * @file include/lib/stdio.h
 * @brief Kernel printf-style formatted output
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef LIB_STDIO_H
#define LIB_STDIO_H

#include <kernel/types.h>

/**
 * @brief Kernel printf — outputs to VGA and serial simultaneously
 *
 * Supported format specifiers:
 *   %c  — character
 *   %s  — null-terminated string
 *   %d  — signed 32-bit decimal
 *   %u  — unsigned 32-bit decimal
 *   %ld — signed 64-bit decimal
 *   %lu — unsigned 64-bit decimal
 *   %x  — unsigned 32-bit hex (lowercase)
 *   %X  — unsigned 32-bit hex (uppercase)
 *   %lx — unsigned 64-bit hex
 *   %p  — pointer (hex with 0x prefix)
 *   %%  — literal percent
 *
 * @param fmt  Format string
 * @param ...  Arguments
 * @return     Number of characters written
 */
int kprintf(const char *fmt, ...) PRINTF_FMT(1, 2);

/**
 * @brief Write to a buffer (snprintf-style)
 *
 * @param buf   Output buffer
 * @param size  Maximum bytes to write (including null terminator)
 * @param fmt   Format string
 * @param ...   Arguments
 * @return      Number of characters that would have been written (excl. null)
 */
int ksnprintf(char *buf, size_t size, const char *fmt, ...) PRINTF_FMT(3, 4);

/**
 * @brief va_list variant of kprintf
 */
#include <stdarg.h>
int kvprintf(const char *fmt, __builtin_va_list args);

/**
 * @brief va_list variant of ksnprintf
 */
int kvsnprintf(char *buf, size_t size, const char *fmt, __builtin_va_list args);

#endif /* LIB_STDIO_H */
