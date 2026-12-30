# Protected memory, reclaiming allocators and ownership

Status: designed / research; implementation is limited to the current state below.

## Current state
IRQ-safe bootstrap PMM owns frames below 1 GiB. VMM is x86-specific; identity leaves remain RWX/null mapped. Heap free is a no-op prototype.

## Required research
x86 section permissions/CR0.WP; ARM64 MAIR/TTBR/TCR; direct-map design; sparse/buddy/slab metadata; COW references, reclaim and NUMA. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Abstract R/W/X/user/device flags, own frame references explicitly, use transactional map operations and reject aliases that weaken W^X.

## Exact files and components affected
mm/pmm.c; mm/vmm.c; lib/mem.c; include/mm/; linker.ld; arch/x86_64/mm/; new arch/aarch64/mm/; new tests/unit/mm/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Replace huge bootstrap leaves where needed; unmap zero/stack guards; direct-map usable RAM; allocate above 1 GiB; implement bounded reclaiming heap; define address-space ownership; add shared memory/COW/demand paging only after reference accounting.

## Dependencies
Boot normalized memory and architecture exception handling.

## Security implications
No user frame before zeroing; safe page-table teardown; no stale mappings after rollback; DMA pins constrain reclaim.

## Testing requirements
Page-table model, permission faults, overflow/alignment/OOM injection, randomized allocate/free, 2/4/8 GiB guests, shared/COW lifetime.

## Acceptance criteria
Text is RO/executable, data NX, guards fault; all RAM access stays mapped; no leak after repeated map/unmap; both architecture suites pass.

## Potential failure scenarios
Partial map failure, COW refcount underflow, freeing live tables, stale TLB, reclaim under IRQ lock.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
