# Kernel design

## Implemented foundation

`include/kernel/types.h` contains compiler-derived freestanding types and
limits, not x86 instructions. `include/hal/cpu.h` selects CPU-local IRQ and
wait primitives; x86 ports live in `include/arch/x86_64/io.h`. These are a
partial HAL, not a cross-platform driver framework.

`kernel/boot_info.c` translates Multiboot2 into `boot_info_t`: at most 128
memory regions and 32 reservations. Unknown tags are skipped with bounds;
malformed records fail closed. PMM manages at most the first mapped 1 GiB
with independent eligibility and allocation maps. Initialization is boot-only.
Allocation is linear first fit, locally IRQ protected, and not safe for SMP.
Deallocation requires alignment and allocator ownership. Frame contents are
unspecified and callers must zero frames before crossing a trust boundary.

`mm/vmm.c` adopts boot CR3 and enables NX support. Huge-page mutations are
rejected, and mapping cannot silently replace existing leaf mappings. Other
VMM operations remain incomplete: no direct map, address-space activation
test, TLB shootdown, effective-parent-permission query or atomic map rollback.
`kernel/init.c` starts only verified foundation dependencies. Prototypes build
through `make prototypes`; none participates in trusted application execution.

## Required next contracts

| Interface | Contract | Failure behavior |
|---|---|---|
| `vm_space` | Architecture-neutral regions, explicit frame/object references, W^X | All-or-nothing map; no stale translations after rollback |
| `thread` | Saved CPU context, guarded stack, FP ownership, runnable state | Cannot free current stack; dying thread hands off to reaper |
| `scheduler` | Run queue membership belongs to exactly one CPU/queue | No blocking while IRQ lock held; no switching before EOI contract |
| `irq_domain` | Register/mask/ack/unmask order; bounded dispatch | Unhandled/spurious interrupts counted and isolated |
| `clock` | Monotonic ticks distinct from wall time | Overflow-safe deadlines, no sleep with interrupts unintentionally disabled |
| `uaccess` | Copy bounded user buffers with checked ranges and fault fixups | Partial-copy semantics explicit; no kernel pointer dereference from ABI |
| `object/handle` | Generation + type + rights + reference lifetime | Invalid/stale handles fail without releasing another object |
| `ipc` | Bounded messages and explicit handle/shared-buffer transfer | Cancellation, sender death, quota and timeout tested |

Define lock classes and order before SMP: address-space locks, object-table
locks, scheduler/CPU-local locks, driver queues. Avoid locks across user copies
or callbacks; no sleeping allocation in IRQ context. Start with spinlocks and
IRQ-safe sections, then mutexes/semaphores with ownership and wait queues.
Deadlock diagnostics must report lock identity, owner, waiters and acquisition
site. Real-time scheduling requires measured worst-case interrupt and lock
latency, not simply a priority field.

Each subsystem exposes error codes, ownership documentation and an explicit
status gate. Specifications: `docs/roadmap/specs/`, especially memory,
scheduling, IPC, native runtime and architecture foundations.
