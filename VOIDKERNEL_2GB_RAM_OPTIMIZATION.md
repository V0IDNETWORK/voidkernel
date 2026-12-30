# 2 GiB RAM engineering plan

The 2 GiB target constrains every service, cache and optional runtime from
the start. Booting a tiny kernel in a 2 GiB VM proves little about a complete
desktop. Current PMM intentionally cannot use memory above its 1 GiB mapping.
Fix direct-map/address-space design before claiming full capacity support.

Provisional minimal-system budget, to be revised using unique-resident-page
measurements rather than virtual reservations:

| Area | Planning budget |
|---|---|
| Kernel, tables, stacks and core drivers | 32 MiB |
| Core init/security/device/power/storage/network services | 64 MiB |
| Minimal compositor, terminal, input and text/UI resources | 128 MiB |
| Reclaimable caches and operating headroom | 32–288 MiB |
| Total minimal idle target | 256–512 MiB |

These are allocations for design review, not observations. Shared pages count
once. GPU buffers, firmware carveouts, page tables and pinned DMA buffers must
appear in accounting. AI models, IDEs, browsers, game runtimes and large media
applications are optional working sets with their own budgets.

Use lazy initialization, demand-loaded code/data, bounded slab caches and
reclaim watermarks. Under pressure reclaim clean cache, request service cache
trimming, throttle background work, then apply a deterministic per-account
out-of-memory policy. Never silently kill the authorization broker or discard
dirty filesystem state. A service restart needs transactional recovery.
Compressed memory/swap is research after anonymous/file-backed ownership and
reclaim are correct; it must not hide leaks. Sparse frame metadata or a
segmented allocator should scale beyond bootstrap memory without reserving a
workstation-sized table on mobile.

Acceptance: 2/4/8 GiB configurations boot and run the same minimal workload;
launch and terminate applications repeatedly without leaked pages; pressure
does not deadlock allocation or corrupt storage; latency and cache reclaim
are measured independently. Physical eMMC latency and thermal throttling need
real-device tests.
