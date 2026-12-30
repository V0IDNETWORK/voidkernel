# Technical debt register

Order is dependency-driven; none of these rows is satisfied by writing an API.

| Priority | Debt / consequence | Exit criterion | Specification |
|---|---|---|---|
| P0 | Bootstrap RWX/null mapping and no direct map | RO text, NX data, null/stack guards, PMM beyond 1 GiB with fault tests on both architectures | memory-protection |
| P0 | Unusable process/scheduler context prototype | Two kernel threads run, preserve registers, exit safely, survive preemption | scheduling |
| P0 | No ARM64 exceptions/MMU/FDT parser | Real DTB validation, GICv3, timer, EL1 vector table and same allocation tests | arm64-foundation |
| P0 | Unsafe ELF/syscall prototypes | Transactional loader, executable/user bounds, copy-in/out with fault recovery | native-runtime |
| P1 | No reclaiming heap, locks or lock ordering | Bounded allocations, ownership, stress tests, IRQ-safe locking and allocation failure recovery | memory-protection |
| P1 | No IRQ controller abstraction / PCI / ACPI / DMA | Enumerate QEMU devices without bus-mastering unsafe memory | hardware-drivers |
| P1 | VFS lifetime, permission and parser gaps | RAM filesystem + mount lifecycle + hostile paths tested | storage-filesystems |
| P1 | No IPC/capability/resource control | Handles cannot exceed granted rights; teardown revokes references | ipc-services |
| P1 | CI runs only locally so far | Remote pipeline observed passing; digest-pinned actions/tool image and evidence artifacts | testing-infrastructure |
| P2 | UART/keyboard init and log recursion limits | Device timeout and reentrant panic tests, no duplicate IRQ ownership | hardware-drivers |
| P2 | ARM64 UART/RAM addresses hardcoded for virt | FDT discovers real MMIO, RAM, reserved ranges and topology | arm64-foundation |
| P2 | No power/thermal/wakeup model | Suspend/resume cycles and fault transitions on one selected board | power-mobile |
| P2 | Original cross builder downloads unverified archives | Authenticated pinned source manifest before source bootstrap is used | toolchain-ecosystem |
| P3 | Compatibility, GPU, desktop/mobile, SDK and apps absent | Feature-specific conformance on selected targets | runtime/graphics specs |

Specification names resolve under `docs/roadmap/specs/`. Original binaries
were not available, so preservation is against source/build observations,
not against assumed historical working behavior. No Git metadata was supplied;
this session cannot produce an attributable commit or evaluate prior diffs.
