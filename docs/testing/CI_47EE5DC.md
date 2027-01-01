# GitHub Actions failure at 47ee5dc

The complete `foundation` job log for workflow run `53158154709`, job
`164612368070`, records checkout of commit
`47ee5dc7f4454ba2f4aa96c93bcee5184f856c8d`. The preserved log contains
128,799 bytes and 1,127 lines, from runner setup through post-job cleanup.
Its SHA-256 is
`afa47aea91fd2cda3433bd1522a53cf7b01356fd4d111fc1ca3cc7bae59d7ac0`.
The release evidence bundle preserves the log and a structured error extraction.

## Actual failure

At 15:33:12 UTC on January 1, 2027, GCC reported:

```text
kernel/desktop.c:621:64: error: array subscript 8 is above array bounds of
window_t[8] [-Werror=array-bounds=]
```

The diagnostic occurs in `pointer()`, inlined into `desktop_run()`. The
subsequent `make` failure building `build/gcc/kernel/desktop.c.o` causes the
workflow step to exit with code 2. The later action-runtime deprecation warning
is unrelated to this failure.

## Root cause and correction

Window painting and pointer hit testing both used the values stored in `zorder`
as unchecked subscripts into `windows`. Initialization uses valid indices, but
the local lookup had no enforceable bounds contract. Optimized GCC compilation
rejects the possible out-of-range access. This diagnostic is not evidence that
memory corruption was observed in a running guest.

Both paths now use a shared checked lookup. The window and ordering arrays derive
their size from the tool catalog, and reverse traversal derives its bound from
the actual array length. Compiler warnings remain errors.

`tests/host_desktop_bounds.c` includes the real desktop implementation and checks
all valid tool indices, the first two invalid indices, and `UINT32_MAX`.
`tests/run_host_tests.py` compiles and runs this regression under GCC and Clang
with AddressSanitizer and UndefinedBehaviorSanitizer.

## Verification

The original committed desktop source reproduced the GCC error with the original
Makefile optimization and warning flags. The corrected source compiled with the
same flags. Both sanitizer regressions passed. Fresh native validation also
passed all 26 recorded stages: three architecture builds and boot checks, BIOS
and UEFI graphical scenarios, independent GCC compilation, host sanitizers,
static analysis, three 10,000-input parser fuzz runs, negative boot checks,
documentation, file review and shell checks.

These local results do not establish remote CI success or Linux desktop image
acceptance. Public release completion separately requires the final GitHub
Actions run, fresh ISO installation and recovery, matching embedded source,
uploaded asset integrity and anonymous download verification. Their final
results belong in the release evidence accompanying the exact published image.
