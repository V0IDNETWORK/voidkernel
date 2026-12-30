# Performance engineering

Performance is a design constraint with independent security and correctness
gates. Minimum product target: supported dual-core x86_64 or ARM64, 2 GiB
RAM, SSD/eMMC. Recommended 4–8 GiB; high-end 16+ GiB. These are product goals,
not currently verified desktop or phone support.

| Metric | Reproducible method | Initial target / status |
|---|---|---|
| Minimal idle RAM | Unique resident pages, shared counted once; separate cache/slab/DMA/firmware | 256–512 MiB goal; not measured, no user space |
| Kernel memory | Linker image/BSS, live heap/frame/stack/page-table accounting | Image measured; live full-system accounting pending |
| Boot/shutdown | Firmware-entry, kernel-ready, services-ready, interactive and durable-shutdown timestamps | Serial markers exist; host TCG time is diagnostic only |
| App start | Cold and warm launch to first responsive frame | Pending native processes and UI |
| Context switch / syscall / IPC | In-guest calibrated counter, batched tests, affinity, p50/p95/p99/max | Pending runnable protected tasks |
| Storage | Sequential/random, block size/queue depth, flush durability | No block driver; unmeasured |
| Network | Throughput/CPU per byte, drops, RTT and tail latency | No NIC/stack; unmeasured |
| Scheduling | Wake-to-run under CPU/I/O/IRQ load, starvation and priority inversion | Pending scheduler |
| Graphics/input | Frame-time distribution, missed deadlines, touch-to-photon | No compositor/GPU; unmeasured |
| Energy | External meter and battery telemetry under controlled workload | Physical hardware required; unmeasured |

Record image hash, source revision/manifest, compiler flags, CPU/firmware,
governor, memory, storage, temperature, emulator version/accelerator and
workload seed. Separate warm/cold caches and TCG/KVM/real results. Use at least
30 measured repetitions for stable microbenchmarks after warm-up; publish
distributions and raw samples, not only a best-case mean. Compare within a
fixed configuration. Changes need a hypothesized bottleneck and before/after
profile. No synthetic score is a universal performance ranking.

Architectural directions: lazy optional services, demand paging, shared
read-only runtime pages, reclaimable caches, bounded queues, zero-copy buffers
where ownership is clear, asynchronous I/O and event-driven waits. Measure
IPC copying versus mapping costs before moving services or optimizing paths.
Start with simple data structures; introduce per-CPU caches and NUMA policy
only after contention/locality measurements and correctness coverage.

Delivered change: remove the 16 MiB static PMM table in favor of 64 KiB
eligibility/ownership bitmaps capped to the bootstrap mapping, and replace
keyboard idle spinning with interrupt waits. This is a footprint/control-flow
improvement; battery and end-user responsiveness remain unmeasured.
