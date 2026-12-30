/**
 * @file lib/string.c
 * @brief Kernel string and memory utility implementations
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <lib/string.h>
#include <kernel/types.h>

void *memset(void *dst, int val, size_t len)
{
    uint8_t *p = (uint8_t *)dst;
    uint8_t  v = (uint8_t)val;
    for (size_t i = 0; i < len; i++) p[i] = v;
    return dst;
}

void *memcpy(void *dst, const void *src, size_t len)
{
    uint8_t       *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    for (size_t i = 0; i < len; i++) d[i] = s[i];
    return dst;
}

void *memmove(void *dst, const void *src, size_t len)
{
    uint8_t       *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    if ((uintptr_t)d < (uintptr_t)s) {
        for (size_t i = 0; i < len; i++) d[i] = s[i];
    } else if ((uintptr_t)d > (uintptr_t)s) {
        for (size_t i = len; i > 0; i--) d[i - 1] = s[i - 1];
    }
    return dst;
}

int memcmp(const void *a, const void *b, size_t len)
{
    const uint8_t *pa = (const uint8_t *)a;
    const uint8_t *pb = (const uint8_t *)b;
    for (size_t i = 0; i < len; i++) {
        if (pa[i] != pb[i]) return (int)pa[i] - (int)pb[i];
    }
    return 0;
}

size_t strlen(const char *s)
{
    size_t n = 0;
    while (s[n]) n++;
    return n;
}

size_t strnlen(const char *s, size_t maxlen)
{
    size_t n = 0;
    while (n < maxlen && s[n]) n++;
    return n;
}

char *strcpy(char *dst, const char *src)
{
    char *r = dst;
    while ((*dst++ = *src++));
    return r;
}

char *strncpy(char *dst, const char *src, size_t n)
{
    size_t i;
    for (i = 0; i < n && src[i]; i++) dst[i] = src[i];
    for (; i < n; i++) dst[i] = '\0';
    return dst;
}

char *strcat(char *dst, const char *src)
{
    char *r = dst;
    while (*dst) dst++;
    while ((*dst++ = *src++));
    return r;
}

char *strncat(char *dst, const char *src, size_t n)
{
    char *r = dst;
    while (*dst) dst++;
    for (size_t i = 0; i < n && src[i]; i++) *dst++ = src[i];
    *dst = '\0';
    return r;
}

int strcmp(const char *a, const char *b)
{
    while (*a && *a == *b) { a++; b++; }
    return (unsigned char)*a - (unsigned char)*b;
}

int strncmp(const char *a, const char *b, size_t n)
{
    for (size_t i = 0; i < n; i++) {
        if (a[i] != b[i]) return (unsigned char)a[i] - (unsigned char)b[i];
        if (!a[i]) return 0;
    }
    return 0;
}

char *strchr(const char *s, int c)
{
    while (*s) {
        if (*s == (char)c) return (char *)s;
        s++;
    }
    return (c == '\0') ? (char *)s : NULL;
}

char *strrchr(const char *s, int c)
{
    const char *last = NULL;
    while (*s) {
        if (*s == (char)c) last = s;
        s++;
    }
    if (c == '\0') return (char *)s;
    return (char *)last;
}

char *strstr(const char *haystack, const char *needle)
{
    if (!*needle) return (char *)haystack;
    size_t nlen = strlen(needle);
    while (*haystack) {
        if (strncmp(haystack, needle, nlen) == 0) return (char *)haystack;
        haystack++;
    }
    return NULL;
}

/**
 * @brief Convert uint64_t to string in given base (2-16)
 */
void uint64_to_str(uint64_t n, char *buf, uint8_t base)
{
    static const char digits[] = "0123456789ABCDEF";
    char tmp[66];
    int  i = 0;

    if (base < 2 || base > 16) { buf[0] = '\0'; return; }

    if (n == 0) {
        buf[0] = '0'; buf[1] = '\0';
        return;
    }

    while (n > 0) {
        tmp[i++] = digits[n % base];
        n /= base;
    }

    /* Reverse */
    for (int j = 0; j < i; j++) {
        buf[j] = tmp[i - 1 - j];
    }
    buf[i] = '\0';
}

/**
 * @brief Convert int64_t to decimal string
 */
void int64_to_str(int64_t n, char *buf)
{
    if (n < 0) {
        *buf++ = '-';
        uint64_to_str((uint64_t)(-(n + 1)) + 1, buf, 10);
    } else {
        uint64_to_str((uint64_t)n, buf, 10);
    }
}
