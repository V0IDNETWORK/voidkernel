---
name: Bug Report
about: Report a bug in VoidKernel
title: '[BUG] '
labels: bug
assignees: ''
---

## Bug Description

A clear and concise description of the bug.

## Steps to Reproduce

1. Build with `make iso`
2. Run with `make run`
3. Observe: ...

## Expected Behavior

What you expected to happen.

## Actual Behavior

What actually happened. Include:
- Any panic message / register dump
- Serial output (`make run` captures serial to stdout)
- VGA screenshot if relevant

## Environment

- **Host OS:** (e.g. Ubuntu 24.04)
- **GCC version:** `x86_64-elf-gcc --version`
- **NASM version:** `nasm --version`
- **QEMU version:** `qemu-system-x86_64 --version`
- **Commit hash:** `git rev-parse HEAD`

## Kernel Panic Output

If the kernel panicked, paste the full output:

```
============================================================
                   *** KERNEL PANIC ***
...
--- REGISTER DUMP ---
  RAX=...
```

## Additional Context

Any other relevant information. Did this work before? What changed?
