# IPC, init and core services

Status: designed / research; implementation is limited to the current state below.

## Current state
No IPC or user service manager exists. Logging is synchronous kernel output.

## Required research
Bounded IPC queues, call/reply/cancel, shared buffer ownership, service identity, dependency cycles, crash restart and monotonic deadlines. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Keep message protocols versioned and capability-mediated. Separate kernel wait/transfer mechanisms from user init/log/config/device/resource policy.

## Exact files and components affected
new kernel/ipc.c; new include/kernel/ipc.h; new services/init/; new services/log/; new services/config/; new services/device/; new services/time/; new services/monitor/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Messages and wait sets; rights transfer; shared buffers; init dependency graph; service registration; logging/config/time/user/resource monitors; restart with state validation.

## Dependencies
native-runtime, scheduling and security-capabilities.

## Security implications
Bounded message sizes/queues and charging; validate sender identity; no arbitrary service impersonation; privileged config changes require grants.

## Testing requirements
Sender/receiver death, cancellation/timeouts, backpressure, denied transfer, dependency cycles, repeated service crashes and recovery.

## Acceptance criteria
Independent service starts, answers IPC, crashes and restarts without leaking handles or making the kernel unresponsive.

## Potential failure scenarios
Reply to recycled endpoint, service cycle, queue exhaustion, unbounded restart loop, shared-buffer lifetime mismatch.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
