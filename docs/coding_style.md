> GNU C17 and explicit target ABI are current. [Engineering standards](kernel/engineering-standards.md) supersede contradictory examples. Compiler builtins can emit calls and require link verification.

# VoidKernel Coding Style Guide

## Philosophy

Code is read far more often than it is written. VoidKernel code must be:

1. **Self-documenting** — the code structure itself tells the story
2. **Explicitly correct** — no relying on undefined behavior or implementation details
3. **Minimally surprising** — follow conventions; avoid clever tricks
4. **Audit-ready** — security-critical code must be easy to review

---

## File Organization

Every source file must begin with a standard header block:

```c
/**
 * @file path/to/file.c
 * @brief One-line description of this module
 *
 * Optional extended description explaining the design rationale,
 * algorithm overview, or important constraints.
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */
```

File structure order (C files):
1. File header comment
2. `#include` — own header first, then other kernel headers, then lib
3. Constants and macros (`#define`)
4. Type definitions (`typedef struct { ... } name_t;`)
5. Static (file-local) variables
6. Static (file-local) helper functions
7. Public API implementations

---

## Naming Conventions

### Functions

Use the pattern `module_verb_noun()`:

```c
pmm_alloc_frame()       // Good
allocate_physical_mem() // Bad — no module prefix
pmm_alloc()             // Acceptable if context is clear
```

Special prefixes:
- `_module_name()` — internal helper (never exposed in header)
- `module_init()` — initialization function
- `module_get_*()` — getter
- `module_set_*()` — setter

### Types

All typedef'd types end with `_t`:

```c
typedef struct process process_t;
typedef uint64_t phys_addr_t;
typedef enum { LOG_INFO, LOG_WARN } log_level_t;
```

### Constants and Macros

All uppercase with underscores:

```c
#define PAGE_SIZE           4096ULL
#define IRQ_TIMER           32
#define GDT_SELECTOR_KCODE  0x08
```

### Variables

Lowercase with underscores:

```c
static uint64_t tick_count = 0;
process_t *current_proc = NULL;
phys_addr_t kernel_stack_phys;
```

---

## Formatting

### Indentation

4 spaces. Never tabs.

```c
void example(void) {
    if (condition) {
        do_something();
    }
}
```

### Braces

Always use braces, even for single-statement bodies:

```c
// GOOD
if (x > 0) {
    return x;
}

// BAD — omitting braces is a source of bugs
if (x > 0)
    return x;
```

### Line Length

Maximum 100 characters. Split long lines at logical points:

```c
// Good — split at function arguments
status_t result = vmm_map_page(space,
                                vaddr,
                                paddr,
                                PTE_PRESENT | PTE_WRITABLE);
```

### Pointer Declarations

Pointer `*` attaches to the variable name, not the type:

```c
// GOOD
char *ptr;
process_t *proc;

// BAD
char* ptr;
process_t* proc;
```

### Spacing

- One space after keywords: `if (`, `for (`, `while (`
- No space after function names: `memset(`, `pmm_alloc_frame(`
- Spaces around binary operators: `a + b`, `x == y`, `n * PAGE_SIZE`
- No space before `;`

```c
// Good
for (uint64_t i = 0; i < count; i++) {
    buf[i] = 0;
}

// Bad
for(uint64_t i=0;i<count;i++){
    buf[i]=0;
}
```

---

## Comments

### Function Documentation (Required for all public functions)

```c
/**
 * @brief Allocate N contiguous physical frames
 *
 * Searches the PMM bitmap for a run of N consecutive free frames.
 * This is O(n) in the number of frames; prefer pmm_alloc_frame()
 * for single allocations.
 *
 * @param count  Number of contiguous frames required (must be >= 1)
 * @return       Physical address of the first frame, or 0 on failure
 */
phys_addr_t pmm_alloc_frames(uint64_t count);
```

### Inline Comments

Use `//` for inline comments. Align them when commenting blocks:

```c
outb(PIC1_CMD,  ICW1_INIT | ICW1_ICW4);  // Begin initialization
io_wait();
outb(PIC2_CMD,  ICW1_INIT | ICW1_ICW4);  // Both PICs
io_wait();
```

### Section Dividers

Use `/* === */` dividers to separate major sections within a file:

```c
/* ==========================================================================
 * Section Name
 * ========================================================================== */
```

---

## Constants — Never Magic Numbers

Every numeric literal must have a named constant:

```c
// BAD
outb(0x20, 0x20);
if (pfn >= 131072) { ... }

// GOOD
outb(PIC1_CMD, PIC_EOI);
if (pfn >= PMM_MAX_FRAMES) { ... }
```

Exceptions: `0`, `1`, `-1` are acceptable in obvious arithmetic contexts.

---

## Error Handling

All functions that can fail must return `status_t` or a signed value:

```c
// Functions that allocate return pointer or NULL
phys_addr_t pmm_alloc_frame(void);   // Returns 0 on failure

// Functions with multiple failure modes return status_t
status_t vmm_map_page(vmm_space_t *space, virt_addr_t v,
                       phys_addr_t p, uint64_t flags);
```

Always check return values:

```c
phys_addr_t frame = pmm_alloc_frame();
if (frame == 0) {
    return STATUS_NO_MEMORY;
}
```

Use `ASSERT()` for invariants that must never be violated:

```c
ASSERT(proc != NULL);
ASSERT(IS_ALIGNED(addr, PAGE_SIZE));
```

---

## Memory Safety Rules

1. **No stack buffers larger than 512 bytes** — use heap (when available)
2. **Validate all pointer arguments** before dereferencing
3. **Zero memory after freeing** for security-sensitive structures
4. **No pointer arithmetic beyond array bounds** — use indexed access
5. **Never cast away `const`**
6. **Never use `void *` arithmetic** — cast to `uint8_t *` first

---

## Assembly Style

```asm
; =============================================================================
; function_name(arg1: reg, arg2: reg) -> return: reg
;
; Description of what this function does.
; Register contract: which registers are modified, which are preserved.
; =============================================================================
global function_name
function_name:
    ; Comment every non-obvious instruction
    mov rax, rdi        ; rax = first argument
    add rax, rsi        ; rax += second argument
    ret
```

- NASM syntax only (not AT&T)
- Label names use `snake_case`
- Local labels use `.label_name` (dot prefix)
- Every function must document its register contract

---

## Forbidden Patterns

```c
// 1. No variable-length arrays (VLAs) — stack size must be known at compile time
void bad(int n) {
    char buf[n];   // FORBIDDEN
}

// 2. No recursion in kernel code — stack depth must be bounded
void bad_recursive(int n) {
    if (n > 0) bad_recursive(n - 1);   // FORBIDDEN
}

// 3. No floating point — the kernel does not save/restore FPU state
float bad = 3.14f;   // FORBIDDEN

// 4. No C standard library — use kernel equivalents
#include <stdio.h>   // FORBIDDEN
printf("...");       // Use kprintf() instead

// 5. No dynamic memory before kmalloc exists
malloc(100);         // FORBIDDEN — use pmm_alloc_frame()

// 6. No compiler builtins that assume libc (except explicitly allowed ones)
__builtin_printf("...");   // FORBIDDEN
__builtin_memset(...)      // ALLOWED (no libc dependency)
```

---

## Allowed Compiler Builtins

These GCC/Clang builtins are explicitly permitted in kernel code:

```c
__builtin_memset()      // Memory fill
__builtin_memcpy()      // Memory copy
__builtin_va_start()    // Variadic argument handling
__builtin_va_arg()      // Variadic argument read
__builtin_va_end()      // Variadic cleanup
__builtin_unreachable() // Mark unreachable code paths
__builtin_ctzll()       // Count trailing zeros (used in PMM bitmap)
__builtin_expect()      // Branch prediction hints
```
