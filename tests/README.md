# VoidKernel Test Suite

## Status

The test framework is planned for **Stage 2** (Memory Management).

Current testing is done via QEMU (`make run`) and inspecting serial/VGA output.

---

## Planned Test Categories

### Unit Tests (Stage 2)

Isolated tests for individual kernel functions that can run in a minimal
kernel environment:

```
tests/unit/
├── mm/
│   ├── test_pmm_alloc.c        PMM: alloc/free, double-free, OOM
│   ├── test_pmm_bitmap.c       Bitmap operations
│   └── test_vmm_map.c          Page table walk correctness
├── lib/
│   ├── test_string.c           memcpy, strcpy, etc.
│   └── test_printf.c           kprintf format specifiers
└── fs/
    └── test_vfs_path.c         Path resolution
```

### Integration Tests (Stage 5)

Tests that require multiple subsystems to work together:

```
tests/integration/
├── test_proc_lifecycle.c       create → schedule → exit → zombie → cleanup
├── test_sched_fairness.c       Round-robin fairness over N processes
└── test_syscall_basic.c        Syscall dispatch correctness
```

### Boot Tests (Current)

Manual verification checklist after `make run`:

- [ ] Serial output appears in terminal
- [ ] VGA banner displays correctly
- [ ] GDT loads (no triple fault)
- [ ] IDT loads (no triple fault)
- [ ] PMM reports correct free memory
- [ ] Timer IRQ fires (uptime counter increments)
- [ ] Keyboard input echoes to screen
- [ ] No kernel panic during init

---

## Running Tests

```bash
# Build and run in QEMU (current manual testing)
make run

# Future: automated test target
make test
```

---

## Adding Tests

Until the test framework exists, document any new test scenarios here
and add them to the manual verification checklist above.

Contributions to the test framework are welcome — see [CONTRIBUTING.md](../CONTRIBUTING.md).
