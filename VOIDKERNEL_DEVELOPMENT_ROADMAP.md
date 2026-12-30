# Development roadmap

This plan is ordered by acceptance gates, not promised calendar dates.
ARM64 and mobile requirements influence every shared interface. Current
iteration is a verified bootstrap repair; no complete OS has been delivered.

| Milestone | Deliverable | Gate |
|---|---|---|
| Foundation repair, current | Reproducible x86 BIOS/UEFI, normalized boot/PMM, ARM64 serial prototype, real tests | Local evidence in verification report; remote CI still unobserved |
| [v0.2](docs/roadmap/voidkernel_v0.2.md) | Protected memory and reliable CPU execution on both architectures | W^X/null/guards, ARM MMU/GIC/timer, two threads and safe switch |
| [v0.3](docs/roadmap/voidkernel_v0.3.md) | Native user execution, object rights, IPC, init and RAM filesystem | Hostile pointers/ELF cannot corrupt kernel; leak-free process lifecycle |
| [v0.4](docs/roadmap/voidkernel_v0.4.md) | Virtual storage/network/input/display, power abstractions, first board | Actual I/O/fault/reset tests; measured IPC/placement decision |
| Pre-1.0 platform | Writable storage, packages, networking, toolkit, developer SDK, phone board support | Per-feature specs; no runtime/phone claim without workload evidence |
| [v1.0 gate](docs/roadmap/voidkernel_v1.0.md) | Supported general-purpose configurations | Sustained reliability/security/recovery/performance on named devices |

## Next session, concrete work order

1. Review current diff against the archived input; establish a real Git
   repository/history only when appropriate to the user's source origin. Run
   `make check`, `make test` and prototype compilation. Confirm CI remotely
   when a repository is connected.
2. Implement x86 4 KiB bootstrap mappings with section permissions, unmapped
   zero/guard pages and CR0.WP. Design physical direct mapping and sparse
   frame metadata, then prove allocation above 1 GiB on 2/4/8 GiB guests.
3. In parallel design terms, advance ARM64 FDT/exception/GIC/timer/MMU to the
   same memory tests; do not stack higher-level features on serial-only boot.
4. Replace scheduler inline assembly with architecture-owned context switches
   and a thread-entry trampoline, IRQ/EOI contract and lifecycle tests. Fix
   process free-slot state, wake queues, teardown and frame ownership.
5. Implement bounded uaccess and transactional native ELF loading before
   enabling any DPL3/EL0 entry or syscall prototype.
6. Build handle rights, IPC and init/service failure recovery; only then add
   disk/network/graphics services, package installation and optional runtimes.

## Feature specifications

Every major feature family has a separate file under `docs/roadmap/specs/`
covering current state, research, decisions, exact affected components, tasks,
dependencies, security, tests, acceptance, failure scenarios and rollback:
boot-firmware; memory-protection; scheduling; interrupts-smp; arm64-foundation;
hardware-drivers; storage-filesystems; networking; security-capabilities;
ipc-services; native-runtime; toolchain-ecosystem; testing-infrastructure;
graphics-input; power-mobile; updates-recovery; compatibility-runtimes;
performance-budgets; ai-services; developer-profile; creative-everyday;
gaming-profile. Version documents sequence these feature gates.

No custom compiler, universal compatibility claim, AI kernel agent or large
GUI build is scheduled ahead of protected execution, ownership, tests and
recovery. Optional profiles remain removable packages with explicit budgets.
