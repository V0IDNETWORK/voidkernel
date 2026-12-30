# Performance, pressure and 2 GiB budgets

Status: designed / research; implementation is limited to the current state below.

## Current state
Bootstrap image/metadata size known; full idle RAM, syscall/IPC/app/storage/network/graphics/energy metrics unavailable.

## Required research
Unique resident accounting, per-object charging, latency distributions, calibrated counters, demand paging/reclaim, cache and NUMA effects. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
256–512 MiB minimal idle-system design goal on 2 GiB devices; security/correctness remain independent gates; optional profiles lazy-load.

## Exact files and components affected
new kernel/accounting.c; new services/monitor/; new tests/bench/; new tools/benchmark_report.py; VOIDKERNEL_PERFORMANCE_ENGINEERING.md. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Live frame/heap/table/DMA accounting; repeatable boot milestones; syscall/context/IPC microbenchmarks; pressure reclamation/OOM policy; application and I/O workloads; energy tests.

## Dependencies
Relevant functional subsystem and stable measurement clocks.

## Security implications
Benchmarks never disable bounds/isolation to improve scores; unprivileged accounts cannot exhaust critical service reserves.

## Testing requirements
2/4/8/16 GiB workloads, low-end dual-core, ARM boards; cold/warm caches; 30+ samples and p50/p95/p99/max; repeated app exits.

## Acceptance criteria
Publish raw samples/environment and budgets; minimal user-space idle fits agreed 256–512 MiB target or records quantified blockers; pressure remains responsive/correct.

## Potential failure scenarios
Shared pages double-counted, host TCG time sold as native speed, pinned buffers omitted, OOM kills policy broker.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
