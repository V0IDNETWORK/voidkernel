> [Current engineering gates](docs/kernel/engineering-standards.md) supersede contradictory historical examples. No physical support or protected userspace is claimed.

# Contributing to VoidKernel

Thank you for your interest in contributing to VoidKernel. This document describes the process, standards, and expectations for contributors.

---

## AI Collaboration Policy

This project is developed with AI as an active engineering collaborator. Contributors are welcome and encouraged to use AI tools (Claude, Copilot, ChatGPT, etc.) during development. All AI-assisted contributions must be:

- Reviewed and understood by the human contributor
- Correctly attributed (mention AI assistance in the PR description)
- Tested to the extent possible before submission

---

## Getting Started

### 1. Fork and Clone

```bash
git clone https://github.com/V0IDNETWORK/voidkernel.git
cd voidkernel
```

### 2. Set Up the Build Environment

```bash
# Check dependencies
bash scripts/check_deps.sh

# Install cross-compiler (one-time setup)
make check
make all prototypes
make test

# Build
make

# Build ISO and test in QEMU
make iso && make run
```

### 3. Find Something to Work On

- Check open [Issues](https://github.com/V0IDNETWORK/voidkernel/issues)
- Look at the [ROADMAP.md](ROADMAP.md) for planned features
- Fix a bug, improve documentation, or write tests

---

## Development Workflow

### Branch Naming

```
feature/short-description    # New feature
fix/short-description        # Bug fix
docs/short-description       # Documentation only
refactor/short-description   # Code refactoring
test/short-description       # Test additions
```

### Commit Messages

Follow the Conventional Commits format:

```
type(scope): short description

Longer explanation if needed.

Fixes #123
```

Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`

Examples:
```
feat(mm): implement slab allocator for kernel heap
fix(idt): correct spurious IRQ7 handling for master PIC
docs(vfs): add mount point resolution explanation
```

### Submitting a Pull Request

1. Ensure `make` succeeds with no errors
2. Ensure `make iso` produces a bootable image
3. Test in QEMU (`make run`) — kernel must boot without panic
4. All functions must have documentation comments
5. No magic numbers — use named constants
6. Run `make check` to verify tool availability

---

## Code Standards

### GNU C17 Standards

All C code targets the GNU C17 standard (`-std=gnu17`). Use GNU C17 features freely.

```c
// Good
_Static_assert(sizeof(uint64_t) == 8, "uint64_t must be 8 bytes");

// Good — GNU C17 typeof
typeof(x) y = x;
```

### Naming Conventions

| Entity | Convention | Example |
|--------|-----------|---------|
| Functions | `module_verb_noun()` | `pmm_alloc_frame()` |
| Types | `name_t` | `process_t`, `phys_addr_t` |
| Constants | `MODULE_CONSTANT` | `PAGE_SIZE`, `IRQ_TIMER` |
| Structs | `snake_case_t` | `interrupt_frame_t` |
| Enums | `name_t` values with `PREFIX_VALUE` | `LOG_INFO`, `VFS_TYPE_FILE` |
| Macros | `UPPER_CASE` | `ALIGN_UP`, `ARRAY_SIZE` |
| Static vars | `snake_case` | `current_proc`, `tick_count` |

### Function Documentation

Every public function must have a Doxygen-style comment:

```c
/**
 * @brief One-line description of what the function does
 *
 * Optional longer description explaining context, algorithm, or caveats.
 *
 * @param name  Description of parameter
 * @return      Description of return value
 */
status_t module_do_thing(uint64_t param);
```

### Header Guards

All headers must use include guards:

```c
#ifndef MODULE_SUBSYSTEM_H
#define MODULE_SUBSYSTEM_H

// ... content ...

#endif /* MODULE_SUBSYSTEM_H */
```

### No Magic Numbers

```c
// BAD
outb(0x20, 0x20);

// GOOD
outb(PIC1_CMD, PIC_EOI);
```

### Error Handling

All functions that can fail must return `status_t` or a signed type where negative = error:

```c
status_t result = pmm_init(mb2_phys);
if (result != STATUS_OK) {
    PANIC("PMM initialization failed: %d", result);
}
```

### No `printf` — Use `kprintf`

The kernel has no libc. Use the kernel's own formatted output:

```c
kprintf("Allocated frame at 0x%lx\n", phys_addr);
KLOG_INFO("PMM: %lu MiB free", free_mb);
```

### Assembly Files

- Use NASM syntax (not AT&T)
- Comment every non-obvious instruction
- Document the full register contract at the top of each function

---

## Testing

### Manual Testing

```bash
make iso && make run
```

Verify:
- Kernel boots without panic
- VGA output is correct
- Serial output appears in terminal
- Keyboard echoes input

### QEMU GDB Debugging

```bash
make debug
```

Then in GDB:
```
(gdb) break kernel_main
(gdb) continue
(gdb) info registers
```

---

## Code Review Criteria

PRs are reviewed for:

- **Correctness** — Does it work? Are edge cases handled?
- **Safety** — No NULL dereferences, no buffer overflows, no double-frees
- **Documentation** — All public functions documented
- **Style** — Follows naming and formatting conventions
- **Simplicity** — Is this the clearest way to write this code?
- **No regressions** — Existing functionality must still work

---

## Communication

- **GitHub Issues** — Bug reports and feature requests
- **Pull Requests** — Code contributions
- **Telegram** — [@voidxMaster](https://t.me/voidxMaster)
- **Email** — ilianothingg@gmail.com

---

## License

By contributing, you agree that your contributions will be licensed under the MIT License. See [LICENSE](LICENSE) for details.
