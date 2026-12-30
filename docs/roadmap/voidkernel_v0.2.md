# v0.2: protected foundations on x86_64 and ARM64

## Current state
The repaired bootstrap is QEMU-tested. x86 is still low identity RWX; ARM64
is serial-only with interrupts masked. Scheduling and user processes are inactive.

## Required research
Paging and CPU ABI specifications, exception recovery, FDT/ACPI discovery,
GIC/APIC/timer semantics and architecture-specific cache/TLB maintenance.

## Architectural decisions
Keep one shared ownership/accounting model and independent page/context
backends. Security-sensitive mapping changes are transactional. No user
execution until protected memory and context switches pass both port gates.

## Exact files and components affected
`mm/`, `include/mm/`, `include/hal/`, `arch/x86_64/mm/`, `arch/aarch64/`,
`kernel/boot_info.c`, new `kernel/fdt.c`, `proc/process.c`,
`sched/scheduler.c`, `linker.ld`, `tests/unit/mm/`, `tests/integration/`.

## Implementation tasks
Implement section permissions, null/stack guards and CR0.WP; physical direct
map and allocation above 1 GiB; correct VMM ownership/rollback; bounded
reclaiming heap; ARM FDT/vectors/GIC/timer/MMU; assembly context switching
and thread trampoline; two-thread lifecycle and wait/wake tests.

## Dependencies
Foundation repair, memory-protection, arm64-foundation, scheduling and
single-core interrupts-smp specifications. Keep firmware regression suite.

## Security implications
Untrusted execution remains disabled. Detect permission faults, double free,
table lifetime errors, invalid frame aliases and stack overflow before
enabling higher-level services. Distinguish local IRQ exclusion from SMP locks.

## Testing requirements
Model/unit/ASan/fuzz tests, QEMU BIOS/UEFI/ARM, 128 MiB and 2/4/8 GiB,
allocation failure injection, register preservation and repeated thread exit.

## Acceptance criteria
Both ports enforce tested RO/NX/user/guard mappings; safe high-memory
allocation and teardown; two threads run/preempt/wake/exit leak-free.
No prototype is labelled a verified process scheduler from compilation alone.

## Potential failure scenarios
Kernel lost during CR3/TTBR switch, mismatched device attributes, stale TLB,
context ABI corruption, uninitialized exception stack or lost timer owner.

## Rollback strategy
Keep previous boot artifacts and hashes. Revert each feature activation and
dependent changes if its matrix fails; use disposable VM images only.
