/**
 * @file include/kernel/types.h
 * @brief VoidKernel fundamental type definitions
 *
 * This header defines the canonical types used throughout the kernel.
 * All kernel code must use these types rather than raw C types,
 * to ensure consistent sizing and semantics across all subsystems.
 *
 * We do NOT include any standard library headers — the kernel has no
 * access to libc. These types are defined explicitly.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef KERNEL_TYPES_H
#define KERNEL_TYPES_H

/* ==========================================================================
 * Fixed-Width Integer Types
 * These mirror <stdint.h> but are defined independently for the kernel
 * ========================================================================== */

typedef unsigned char       uint8_t;
typedef unsigned short      uint16_t;
typedef unsigned int        uint32_t;
typedef unsigned long long  uint64_t;

typedef signed char         int8_t;
typedef signed short        int16_t;
typedef signed int          int32_t;
typedef signed long long    int64_t;

/* ==========================================================================
 * Size and Pointer Types
 * ========================================================================== */

typedef uint64_t    size_t;         /**< Unsigned size type (64-bit on x86_64) */
typedef int64_t     ssize_t;        /**< Signed size type */
typedef uint64_t    uintptr_t;      /**< Unsigned integer large enough for a pointer */
typedef int64_t     intptr_t;       /**< Signed integer large enough for a pointer */
typedef int64_t     ptrdiff_t;      /**< Difference between two pointers */

/* ==========================================================================
 * Physical and Virtual Address Types
 *
 * Using distinct types for physical vs virtual addresses prevents accidental
 * mixing of address spaces — a common source of bugs in kernel code.
 * ========================================================================== */

typedef uint64_t    phys_addr_t;    /**< Physical memory address */
typedef uint64_t    virt_addr_t;    /**< Virtual memory address */

/* ==========================================================================
 * Boolean Type
 * ========================================================================== */

typedef uint8_t     bool;
#define true        ((bool)1)
#define false       ((bool)0)

/* ==========================================================================
 * NULL Pointer
 * ========================================================================== */

#define NULL        ((void*)0)

/* ==========================================================================
 * Kernel Status / Error Codes
 *
 * All functions that can fail return a status_t.
 * Negative values indicate errors; zero indicates success.
 * ========================================================================== */

typedef int32_t status_t;

#define STATUS_OK           ( 0)    /**< Success */
#define STATUS_ERROR        (-1)    /**< Generic error */
#define STATUS_INVALID      (-2)    /**< Invalid argument */
#define STATUS_NO_MEMORY    (-3)    /**< Out of memory */
#define STATUS_NOT_FOUND    (-4)    /**< Resource not found */
#define STATUS_BUSY         (-5)    /**< Resource busy */
#define STATUS_TIMEOUT      (-6)    /**< Operation timed out */
#define STATUS_PERM         (-7)    /**< Permission denied */
#define STATUS_NOT_IMPL     (-8)    /**< Not yet implemented */
#define STATUS_EXISTS       (-9)    /**< Already exists */
#define STATUS_OVERFLOW     (-10)   /**< Buffer overflow */

/* ==========================================================================
 * Useful Macros
 * ========================================================================== */

/** Compute the number of elements in a statically-sized array */
#define ARRAY_SIZE(arr)         (sizeof(arr) / sizeof((arr)[0]))

/** Align a value up to the nearest multiple of align (must be power of 2) */
#define ALIGN_UP(val, align)    (((val) + (align) - 1) & ~((align) - 1))

/** Align a value down to the nearest multiple of align (must be power of 2) */
#define ALIGN_DOWN(val, align)  ((val) & ~((align) - 1))

/** Check if a value is aligned to align (must be power of 2) */
#define IS_ALIGNED(val, align)  (((val) & ((align) - 1)) == 0)

/** Minimum of two values */
#define MIN(a, b)               ((a) < (b) ? (a) : (b))

/** Maximum of two values */
#define MAX(a, b)               ((a) > (b) ? (a) : (b))

/** Clamp val between lo and hi */
#define CLAMP(val, lo, hi)      (MIN(MAX((val), (lo)), (hi)))

/** Mark a variable as unused (suppress compiler warning) */
#define UNUSED(x)               ((void)(x))

/** Mark a code path as unreachable */
#define UNREACHABLE()           __builtin_unreachable()

/** Compiler barrier — prevents reordering across this point */
#define BARRIER()               __asm__ volatile("" ::: "memory")

/** Memory fence — full serialization */
#define MFENCE()                __asm__ volatile("mfence" ::: "memory")

/* ==========================================================================
 * Attribute Macros
 * ========================================================================== */

/** Function never returns */
#define NORETURN                __attribute__((noreturn))

/** Function with printf-like format checking */
#define PRINTF_FMT(fmt, args)   __attribute__((format(printf, fmt, args)))

/** Pack a struct (no padding) */
#define PACKED                  __attribute__((packed))

/** Force inline */
#define ALWAYS_INLINE           __attribute__((always_inline)) inline

/** Prevent inlining */
#define NOINLINE                __attribute__((noinline))

/** Align a variable to N bytes */
#define ALIGNED(n)              __attribute__((aligned(n)))

/** Place in a specific section */
#define SECTION(s)              __attribute__((section(s)))

/** Weak symbol (can be overridden) */
#define WEAK                    __attribute__((weak))

/* ==========================================================================
 * Page Size Constants
 * ========================================================================== */

#define PAGE_SIZE               4096ULL     /**< Standard 4 KiB page size */
#define PAGE_SIZE_2M            0x200000ULL /**< 2 MiB huge page */
#define PAGE_SIZE_1G            0x40000000ULL /**< 1 GiB huge page */
#define PAGE_SHIFT              12          /**< log2(PAGE_SIZE) */

/** Convert physical page number to address */
#define PFN_TO_PHYS(pfn)        ((phys_addr_t)(pfn) << PAGE_SHIFT)

/** Convert physical address to page frame number */
#define PHYS_TO_PFN(addr)       ((uint64_t)(addr) >> PAGE_SHIFT)

/* ==========================================================================
 * I/O Port Access
 * Inline functions for x86 port I/O instructions
 * ========================================================================== */

/**
 * @brief Write a byte to an I/O port
 * @param port  I/O port number
 * @param value Byte to write
 */
static ALWAYS_INLINE void outb(uint16_t port, uint8_t value) {
    __asm__ volatile("outb %0, %1" : : "a"(value), "Nd"(port) : "memory");
}

/**
 * @brief Read a byte from an I/O port
 * @param port I/O port number
 * @return     Byte read from the port
 */
static ALWAYS_INLINE uint8_t inb(uint16_t port) {
    uint8_t value;
    __asm__ volatile("inb %1, %0" : "=a"(value) : "Nd"(port) : "memory");
    return value;
}

/**
 * @brief Write a word (16-bit) to an I/O port
 * @param port  I/O port number
 * @param value Word to write
 */
static ALWAYS_INLINE void outw(uint16_t port, uint16_t value) {
    __asm__ volatile("outw %0, %1" : : "a"(value), "Nd"(port) : "memory");
}

/**
 * @brief Read a word (16-bit) from an I/O port
 * @param port I/O port number
 * @return     Word read from the port
 */
static ALWAYS_INLINE uint16_t inw(uint16_t port) {
    uint16_t value;
    __asm__ volatile("inw %1, %0" : "=a"(value) : "Nd"(port) : "memory");
    return value;
}

/**
 * @brief Write a dword (32-bit) to an I/O port
 * @param port  I/O port number
 * @param value Dword to write
 */
static ALWAYS_INLINE void outl(uint16_t port, uint32_t value) {
    __asm__ volatile("outl %0, %1" : : "a"(value), "Nd"(port) : "memory");
}

/**
 * @brief Read a dword (32-bit) from an I/O port
 * @param port I/O port number
 * @return     Dword read from the port
 */
static ALWAYS_INLINE uint32_t inl(uint16_t port) {
    uint32_t value;
    __asm__ volatile("inl %1, %0" : "=a"(value) : "Nd"(port) : "memory");
    return value;
}

/**
 * @brief Small I/O delay — used after some port writes to let hardware settle
 */
static ALWAYS_INLINE void io_wait(void) {
    /* Writing to port 0x80 is a standard way to create a small I/O delay.
     * Port 0x80 is used by POST codes and is safe to write to. */
    outb(0x80, 0x00);
}

/* ==========================================================================
 * CPU Control Instructions
 * ========================================================================== */

/** Disable interrupts (CLI) */
static ALWAYS_INLINE void cpu_disable_interrupts(void) {
    __asm__ volatile("cli" ::: "memory");
}

/** Enable interrupts (STI) */
static ALWAYS_INLINE void cpu_enable_interrupts(void) {
    __asm__ volatile("sti" ::: "memory");
}

/** Halt the CPU until the next interrupt */
static ALWAYS_INLINE void cpu_halt(void) {
    __asm__ volatile("hlt" ::: "memory");
}

/** Pause hint for spin loops (improves performance on hyperthreading CPUs) */
static ALWAYS_INLINE void cpu_pause(void) {
    __asm__ volatile("pause" ::: "memory");
}

/** Read the Time Stamp Counter (cycle count since reset) */
static ALWAYS_INLINE uint64_t cpu_read_tsc(void) {
    uint32_t lo, hi;
    __asm__ volatile("rdtsc" : "=a"(lo), "=d"(hi));
    return ((uint64_t)hi << 32) | lo;
}

#endif /* KERNEL_TYPES_H */
