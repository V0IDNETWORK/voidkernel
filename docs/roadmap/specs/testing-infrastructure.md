# Testing, fuzzing and release evidence

Status: designed / research; implementation is limited to the current state below.

## Current state
Local host sanitizers, QEMU tests, parser fuzzing and fail-closed CI exist. Remote CI and physical testing unobserved.

## Required research
QEMU machine version pinning, KVM/TCG variance, GDB automation, fault injection, corpus coverage and build provenance. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Separate unit/integration/emulator/hardware/release gates; missing tools or unsupported tests are visible failures/skips, not successes.

## Exact files and components affected
tests/; .github/workflows/build.yml; tools/; new tests/integration/; new tests/stress/; new tests/faults/; docs/testing/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Pin release environment/actions; test harness self-tests and negative cases; fault injection; page/resource accounting; coverage artifacts; device-specific runners and release checklist.

## Dependencies
Each feature supplies contracts and observable assertions.

## Security implications
Untrusted test binaries/images run in isolated guests; network disabled by default; no host devices passed through; no hidden credentials in logs.

## Testing requirements
Intentionally broken kernel/empty serial/early QEMU exit must fail; check stale logs, timeout cleanup and CI artifact capture.

## Acceptance criteria
Clean builds and meaningful assertions pass on matrix; a deliberately failing guest is rejected; evidence identifies exact artifacts and environment.

## Potential failure scenarios
Pipeline masks return code, cached log passes, orphaned emulator, firmware variables leak between tests.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
