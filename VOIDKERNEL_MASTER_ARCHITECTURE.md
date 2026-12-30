# VOIDKERNEL master architecture

Decision record, 2026-12-29. Target architecture is designed; only components
listed in [current state](VOIDKERNEL_CURRENT_STATE.md) have implementation evidence.

## Kernel choice

Use a statically composed modular monolithic kernel during the foundation
milestones. Keep scheduler, address spaces, interrupts, capability enforcement
and bounded IPC in the trusted core. Use explicit interfaces so device and
policy services can later move into separate processes. Such migration needs
measured IPC, mapping, DMA and recovery semantics; calling the present kernel
hybrid would not establish those properties. Revisit placement with profiles
after v0.4, not with architecture labels as a performance prediction.

```mermaid
flowchart TB
    apps["Native apps, developer tools, everyday apps and optional runtimes"]
    experiences["Desktop, laptop, tablet and touch-first mobile experiences"]
    services["Init, packages, identity, storage, network, display, power, policy"]
    abi["Versioned handles, IPC, shared buffers, quotas and system calls"]
    core["Threads, VM, frame ownership, interrupts, capabilities, clocks"]
    hal["CPU and platform adapters: x86_64 PC, ARM64 virt/boards; later RISC-V"]
    hardware["Firmware, CPUs, memory, buses, devices and DMA isolation"]
    apps --> abi
    experiences --> services
    services --> abi
    abi --> core
    core --> hal
    hal --> hardware
```

This diagram is the destination, not the implemented call graph. Kernel
privilege is not granted by the profile or by the identity of an AI tool.

## Contracts

Physical frames have explicit ownership and reservations; virtual mappings
carry abstract R/W/X/user/device attributes translated by each architecture.
Boot adapters return bounded memory/device/firmware descriptors. The common
kernel never programs PCI ports, APIC MSRs or GIC registers directly. CPU
context, MMIO ordering, page size and TLB invalidation are architecture-owned.

Processes own address spaces, handle tables and resource accounts; threads
own schedulable state and kernel stacks. Capability handles contain rights
to objects, with generation checks, transfer attenuation and explicit
revocation/lifetime rules. POSIX descriptors are a user-space personality
over native handles, not a reason to expose kernel pointers.

Drivers declare probe identifiers, resources, DMA requirements, interrupts,
power domains and error/unbind behavior. A driver restart is possible only
after quiescing DMA and outstanding operations. Core console/interrupt/memory
drivers initially remain trusted. Optional parsers, media and compatibility
runtimes belong outside the kernel.

## Product composition

Core, Desktop, Developer, Security, Creator, Gaming and Mobile are package and
policy profiles of the same kernel/ABI/services. Desktop/laptop/tablet/phone
are device experiences, not incompatible OS forks. Headless Core works without
a compositor, AI model, compatibility runtime or telemetry daemon. ARM64 gets
the same acceptance milestones as x86_64, while each device has its own
hardware evidence.

Minimal idle-system goal is 256–512 MiB on 2 GiB machines, with per-service
budgets, reclaimable caches and demand-loaded optional features. The present
245,760-byte x86 image footprint is an early kernel measurement, not an idle
desktop measurement. Security, throughput, latency, battery and compatibility
have separate benchmarks and release gates.

## Architecture decision log

| Decision | Why | Reconsider when |
|---|---|---|
| Existing kernel evolves incrementally | Preserves code knowledge and testable baseline | Evidence shows a core invariant cannot be repaired economically |
| LLVM bare-metal cross compilation | Same target-aware toolchain for x86 and ARM64 | GCC cross build with authenticated sources is reproducible |
| Explicit GNU C17 baseline | Avoid compiler-default/C23 keyword ambiguity | Dedicated C23 matrix passes with documented required features |
| Boot protocol adapters | PC Multiboot2 and ARM DTB have distinct contracts | A shared versioned native boot protocol is specified and validated |
| No dynamic kernel modules yet | No stable lifecycle, permissions or signing path | Driver framework and unload safety tests exist |
| User-space compatibility broker | API/ABI conversion and hostile parsers need isolation | Never move compatibility emulation into ring 0 by default |
| No custom language/compiler yet | No native runtime/ABI/libc to target | Self-hosted toolchain exposes measurable unmet requirements |

References: [architecture research](docs/research/kernel-architectures.md),
[roadmap](VOIDKERNEL_DEVELOPMENT_ROADMAP.md), [security model](VOIDKERNEL_SECURITY_MODEL.md).
