# Interrupt controllers, timers and multicore

Status: designed / research; implementation is limited to the current state below.

## Current state
PC IDT/PIC/PIT work in one-CPU QEMU tests. APIC, ACPI enumeration, ARM GIC/timer and AP startup are absent or stubs.

## Required research
Intel/AMD APIC/x2APIC and ACPI MADT; GICv3/generic timer/PSCI; memory ordering, per-CPU storage and TLB shootdowns. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Interrupt domains and clocks use architecture callbacks and explicit mask/ack/EOI order. One owner per IRQ; per-CPU scheduler state.

## Exact files and components affected
arch/x86_64/cpu/idt.c; arch/x86_64/cpu/smp.c; drivers/timer/timer.c; new drivers/acpi/; new arch/aarch64/irq/; include/hal/cpu.h. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Define IRQ registration lifecycle; spurious PIC tests; ACPI parser; APIC/IOAPIC; ARM GIC/timer; core startup/online barriers; IPI queues; TLB shootdown acknowledgement; CPU affinity.

## Dependencies
memory-protection, scheduling and validated firmware discovery.

## Security implications
Bound descriptor counts and IRQ IDs; dedicated fault stacks; no untrusted MMIO pointers or AP executing uninitialized data.

## Testing requirements
Exception injection, IRQ storms, timer progress with scheduling, 1/2/4/8 CPUs, core start timeout, shootdown race tests.

## Acceptance criteria
Every online core has stacks/tables; no duplicate IRQ ownership; cross-core map invalidation completes; time is monotonic.

## Potential failure scenarios
AP never starts, spurious IRQ incorrectly EOId, stuck shootdown, shared CPU state, NMI while logging.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
