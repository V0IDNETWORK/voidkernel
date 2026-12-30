# Threads, scheduler and synchronization

Status: designed / research; implementation is limited to the current state below.

## Current state
Scheduler prototype is excluded. Inline assembly context switch, free-slot states and wake handling are not reliable.

## Required research
SysV AMD64/AAPCS64 saved state; interrupt-return scheduling; FP/SIMD ownership; wait queues, priorities, fairness and real-time latency. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Keep architecture context switching in dedicated assembly. Separate processes from threads and local IRQ protection from SMP locks.

## Exact files and components affected
proc/process.c; sched/scheduler.c; include/proc/process.h; include/sched/scheduler.h; new arch/x86_64/cpu/context.asm; new arch/aarch64/cpu/context.S; new kernel/lock.c. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Repair free slots; entry trampoline/return-to-exit; two kernel threads; wait/wake/deadlines; run-queue membership; reaper; mutex/semaphore ownership; priority inheritance and affinity after baseline.

## Dependencies
memory-protection and interrupts-smp single-core subset.

## Security implications
Cannot switch to a missing kernel mapping, reuse a current stack or block while holding IRQ locks; bound thread/resource counts.

## Testing requirements
Register sentinels, 100000 yields, timer preemption, wake ordering, concurrent enqueue rejection, exit/reap leak checks, priority inversion.

## Acceptance criteria
Both architectures preserve state under yield/preempt; PIT/generic clock still advances; sleepers wake and dying threads release all resources.

## Potential failure scenarios
Switch before EOI, stale queue links, lost wake, FP state disclosure, IRQ state accidentally enabled in locked region.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
