/**
 * @file lib/stdio.c
 * @brief Kernel formatted output — kprintf, ksnprintf
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <lib/stdio.h>
#include <lib/string.h>
#include <kernel/types.h>
#include <drivers/vga.h>
#include <drivers/serial.h>

/* ==========================================================================
 * Internal: Output sink — writes to both VGA and serial simultaneously
 * ========================================================================== */

static void sink_write(const char *buf, size_t len)
{
    vga_write(buf, len);
    serial_write(COM1_BASE, buf, len);
}

/* ==========================================================================
 * Internal: kvsnprintf core
 * ========================================================================== */

int kvsnprintf(char *buf, size_t size, const char *fmt, __builtin_va_list args)
{
    if (!fmt || (!buf && size != 0)) { return STATUS_INVALID; }
    size_t pos = 0;
    char   tmp[64];

#define EMIT(c)  do { if (buf && pos + 1 < size) buf[pos] = (c); pos++; } while(0)
#define EMITS(s) do { \
        const char *_s = (s); \
        size_t _len = strlen(_s); \
        if (padding == '0' && *_s == '-') { EMIT('-'); ++_s; } \
        for (size_t _k = _len; _k < width; ++_k) { EMIT(padding); } \
        while (*_s) { EMIT(*_s); _s++; } \
    } while(0)

    for (size_t i = 0; fmt[i]; i++) {
        if (fmt[i] != '%') {
            EMIT(fmt[i]);
            continue;
        }

        i++;
        char padding = ' ';
        size_t width = 0;
        if (fmt[i] == '0') { padding = '0'; ++i; }
        while (fmt[i] >= '0' && fmt[i] <= '9') {
            width = MIN(width * 10 + (size_t)(fmt[i] - '0'), (size_t)64);
            ++i;
        }
        bool is_long = false;

        /* Parse 'l' modifier */
        if (fmt[i] == 'l') {
            is_long = true;
            i++;
        }

        switch (fmt[i]) {
            case 'c': {
                char c = (char)__builtin_va_arg(args, int);
                EMIT(c);
                break;
            }

            case 's': {
                const char *s = __builtin_va_arg(args, const char *);
                if (!s) s = "(null)";
                EMITS(s);
                break;
            }

            case 'd': {
                if (is_long) {
                    int64_t n = __builtin_va_arg(args, int64_t);
                    int64_to_str(n, tmp);
                } else {
                    int32_t n = __builtin_va_arg(args, int32_t);
                    int64_to_str((int64_t)n, tmp);
                }
                EMITS(tmp);
                break;
            }

            case 'u': {
                if (is_long) {
                    uint64_t n = __builtin_va_arg(args, uint64_t);
                    uint64_to_str(n, tmp, 10);
                } else {
                    uint32_t n = __builtin_va_arg(args, uint32_t);
                    uint64_to_str((uint64_t)n, tmp, 10);
                }
                EMITS(tmp);
                break;
            }

            case 'x':
            case 'X': {
                if (is_long) {
                    uint64_t n = __builtin_va_arg(args, uint64_t);
                    uint64_to_str(n, tmp, 16);
                } else {
                    uint32_t n = __builtin_va_arg(args, uint32_t);
                    uint64_to_str((uint64_t)n, tmp, 16);
                }
                /* For 'x', convert to lowercase */
                if (fmt[i] == 'x') {
                    for (size_t k = 0; tmp[k]; k++) {
                        if (tmp[k] >= 'A' && tmp[k] <= 'F')
                            tmp[k] = (char)(tmp[k] - 'A' + 'a');
                    }
                }
                EMITS(tmp);
                break;
            }

            case 'p': {
                uint64_t n = (uint64_t)__builtin_va_arg(args, void *);
                EMIT('0'); EMIT('x');
                uint64_to_str(n, tmp, 16);
                /* Pad to 16 hex digits */
                size_t tlen = strlen(tmp);
                for (size_t k = tlen; k < 16; k++) EMIT('0');
                EMITS(tmp);
                break;
            }

            case '%':
                EMIT('%');
                break;

            case '\0':
                goto done;

            default:
                EMIT('%');
                if (is_long) EMIT('l');
                EMIT(fmt[i]);
                break;
        }
    }

done:
    if (buf && size > 0) {
        buf[pos < size ? pos : size - 1] = '\0';
    }

#undef EMIT
#undef EMITS
    return (int)pos;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

int kvprintf(const char *fmt, __builtin_va_list args)
{
    char buf[1024];
    int n = kvsnprintf(buf, sizeof(buf), fmt, args);
    /* Write actual characters (clamped to buffer) */
    size_t out_len = n > 0 ? MIN((size_t)n, sizeof(buf) - 1) : 0;
    sink_write(buf, out_len);
    return n;
}

int kprintf(const char *fmt, ...)
{
    __builtin_va_list args;
    __builtin_va_start(args, fmt);
    int n = kvprintf(fmt, args);
    __builtin_va_end(args);
    return n;
}

int ksnprintf(char *buf, size_t size, const char *fmt, ...)
{
    __builtin_va_list args;
    __builtin_va_start(args, fmt);
    int n = kvsnprintf(buf, size, fmt, args);
    __builtin_va_end(args);
    return n;
}
