# ARM64 platform parity

Status: designed / research; implementation is limited to the current state below.

## Current state
QEMU virt raw Image, PL011, stack/BSS and DTB header are tested. No usable ARM64 shared PMM/VM/scheduler or phone port yet.

## Required research
FDT bounds/reservations/address cells; AAPCS64; EL1/EL2 entry; GICv3, generic timer, PSCI, cache/TLB ordering and platform MMIO. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
First-class ARM64 feature gates run alongside x86. QEMU addresses are temporary platform constants, not common-kernel assumptions.

## Exact files and components affected
arch/aarch64/boot/entry.S; arch/aarch64/main.c; arch/aarch64/linker.ld; new kernel/fdt.c; include/boot/info.h; new arch/aarch64/mm/; new arch/aarch64/irq/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Validate complete FDT; discover memory/devices/reserved ranges; normalize EL; install vectors; timer/GIC; MMU permissions; common allocation tests; context switching; PSCI negotiation.

## Dependencies
boot-firmware and memory-protection designs; accessible ARM architecture documentation.

## Security implications
No DTB-controlled arbitrary MMIO access; correct device-memory attributes; privilege transition preserves no unintended EL2 authority.

## Testing requirements
Malformed FDT corpus, raw/firmware entry variants, IRQ/fault/MMU tests, 128 MiB and 2/4 GiB QEMU, same shared PMM suite.

## Acceptance criteria
ARM64 passes the same protected memory/timer/thread gates as x86 before higher-level shared services are declared portable.

## Potential failure scenarios
Wrong exception level, bad address-cell width, cache incoherence, unreserved firmware memory, missing PSCI method.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
