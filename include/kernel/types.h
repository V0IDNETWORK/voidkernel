/** @file Freestanding types. Copyright (c) 2025 V0IDNETWORK. MIT. */
#ifndef KERNEL_TYPES_H
#define KERNEL_TYPES_H
typedef __UINT8_TYPE__ uint8_t;
typedef __UINT16_TYPE__ uint16_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;
typedef __INT8_TYPE__ int8_t;
typedef __INT16_TYPE__ int16_t;
typedef __INT32_TYPE__ int32_t;
typedef __INT64_TYPE__ int64_t;
typedef __SIZE_TYPE__ size_t;
typedef __PTRDIFF_TYPE__ ssize_t;
typedef __UINTPTR_TYPE__ uintptr_t;
typedef __INTPTR_TYPE__ intptr_t;
typedef __PTRDIFF_TYPE__ ptrdiff_t;
typedef uint64_t phys_addr_t;
typedef uint64_t virt_addr_t;
#if !defined(__STDC_VERSION__) || __STDC_VERSION__ < 202311L
typedef _Bool bool;
#define true 1
#define false 0
#endif
#ifndef NULL
#define NULL ((void *)0)
#endif
#define UINT32_MAX __UINT32_MAX__
#define UINT64_MAX __UINT64_MAX__
#define SIZE_MAX __SIZE_MAX__
typedef int32_t status_t;
#define STATUS_OK 0
#define STATUS_ERROR (-1)
#define STATUS_INVALID (-2)
#define STATUS_NO_MEMORY (-3)
#define STATUS_NOT_FOUND (-4)
#define STATUS_BUSY (-5)
#define STATUS_TIMEOUT (-6)
#define STATUS_PERM (-7)
#define STATUS_NOT_IMPL (-8)
#define STATUS_EXISTS (-9)
#define STATUS_OVERFLOW (-10)
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define ALIGN_UP(v, a) (((v) + (a) - 1) & ~((a) - 1))
#define ALIGN_DOWN(v, a) ((v) & ~((a) - 1))
#define IS_ALIGNED(v, a) (((v) & ((a) - 1)) == 0)
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define CLAMP(v, lo, hi) MIN(MAX((v), (lo)), (hi))
#define UNUSED(x) ((void)(x))
#define UNREACHABLE() __builtin_unreachable()
#define BARRIER() __asm__ volatile("" ::: "memory")
#define MFENCE() __atomic_thread_fence(__ATOMIC_SEQ_CST)
#define NORETURN __attribute__((noreturn))
#define PRINTF_FMT(f, a) __attribute__((format(printf, f, a)))
#define PACKED __attribute__((packed))
#define ALWAYS_INLINE __attribute__((always_inline)) inline
#define NOINLINE __attribute__((noinline))
#define ALIGNED(n) __attribute__((aligned(n)))
#define SECTION(s) __attribute__((section(s)))
#define WEAK __attribute__((weak))
#define PAGE_SIZE 4096ULL
#define PAGE_SIZE_2M 0x200000ULL
#define PAGE_SIZE_1G 0x40000000ULL
#define PAGE_SHIFT 12
#define PFN_TO_PHYS(p) ((phys_addr_t)(p) << PAGE_SHIFT)
#define PHYS_TO_PFN(a) ((uint64_t)(a) >> PAGE_SHIFT)
_Static_assert(sizeof(uint64_t) == 8, "64-bit physical addresses required");
_Static_assert(sizeof(uintptr_t) == sizeof(void *), "pointer width mismatch");
#endif
