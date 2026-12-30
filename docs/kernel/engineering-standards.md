# Engineering status and API standards

Use separate evidence labels: **Research**, **Designed**, **Prototype**,
**Implemented**, **Unit tested**, **Integration tested**, **Hardware verified**,
**Production-ready**. These are gates, not synonyms. A component can be unit
tested while a related device path remains a prototype; state the tested scope.

Research identifies questions/sources. Designed names interfaces/invariants.
Prototype may be incomplete. Implemented means the stated contract exists.
Unit tests validate isolated logic; integration tests execute cooperating
components. Emulator integration does not establish physical-hardware support.
Production-ready requires supported configurations, sustained reliability,
security review, deployment/recovery and maintenance ownership. No current
component has passed the last two gates.

Pin language mode and target ABI. Freestanding GNU C17 is the baseline;
compiler builtins may supply required types/variadics. No libc assumptions,
floating point/SIMD in scheduled kernel code, recursion/VLA or implicit
architecture fallbacks. APIs document ownership, context (boot/thread/IRQ),
locking, lifetime, bounded sizes, error codes and partial-failure semantics.
Use negative status codes consistently; never negate an already negative
status into apparent success. Validate sizes with subtraction before pointer
arithmetic. `volatile` is MMIO visibility, not an SMP synchronization primitive.

Changes include a current-state check, written contract, minimum correct
implementation, targeted tests, build/QEMU checks, limitations and rollback.
Do not add unrelated hosted libraries or replace understanding with mock
hardware. Keep test-only sinks, models and fault injectors clearly labelled.

Versioning: preserve existing 0.1.0 historical claims as unverified history;
current changes are Unreleased. A release number does not certify support.
Dependency/source manifests and evidence accompany releases. Add a tested
failure path and resource cleanup before making a new subsystem reachable.
