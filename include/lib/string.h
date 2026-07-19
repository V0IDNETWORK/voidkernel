/**
 * @file include/lib/string.h
 * @brief Kernel string and memory utility functions
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef LIB_STRING_H
#define LIB_STRING_H

#include <kernel/types.h>

/* Memory functions */
void  *memset(void *dst, int val, size_t len);
void  *memcpy(void *dst, const void *src, size_t len);
void  *memmove(void *dst, const void *src, size_t len);
int    memcmp(const void *a, const void *b, size_t len);

/* String functions */
size_t strlen(const char *s);
size_t strnlen(const char *s, size_t maxlen);
char  *strcpy(char *dst, const char *src);
char  *strncpy(char *dst, const char *src, size_t n);
char  *strcat(char *dst, const char *src);
char  *strncat(char *dst, const char *src, size_t n);
int    strcmp(const char *a, const char *b);
int    strncmp(const char *a, const char *b, size_t n);
char  *strchr(const char *s, int c);
char  *strrchr(const char *s, int c);
char  *strstr(const char *haystack, const char *needle);

/* Number conversion */
void   uint64_to_str(uint64_t n, char *buf, uint8_t base);
void   int64_to_str(int64_t n, char *buf);

#endif /* LIB_STRING_H */
