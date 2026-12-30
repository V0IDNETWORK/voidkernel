# Optional local intelligence

Status: designed / research; implementation is limited to the current state below.

## Current state
No model runtime or AI system service exists; AI collaboration occurs outside the OS.

## Required research
Portable local inference dependencies, CPU/GPU/NPU budgets, log redaction, tool authorization and measurable diagnostic accuracy. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Optional unprivileged service communicates through audited policy broker; no direct kernel, keystore, package or driver authority.

## Exact files and components affected
new services/assistant/; new services/policy/ai_requests.c; new runtimes/inference/; new tests/security/ai_permissions/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Read-only diagnostic snapshots; explicit action schema; broker authorization; cancellation/quotas; local runtime loading; model provenance and privacy controls.

## Dependencies
ipc-services, security-capabilities, application-runtime and optional accelerator drivers.

## Security implications
Prompt/model/log contents are untrusted; independently validate actions; no unrestricted shell or hidden credential access; sensitive operations require explicit consent.

## Testing requirements
Malicious log/prompt text, denied/revoked grants, model crash, memory pressure, authorization replay and secret redaction.

## Acceptance criteria
Assistant can explain bounded logs offline; cannot execute a privileged action without separate valid authorization; Core boots with assistant absent.

## Potential failure scenarios
Model invents action, log injection, stale authorization, runaway model allocation, GPU/thermal overload.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
