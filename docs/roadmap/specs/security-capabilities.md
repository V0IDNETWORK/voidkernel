# Capabilities, identity and protection policy

Status: designed / research; implementation is limited to the current state below.

## Current state
No user separation or capability engine exists; unsafe syscall prototype remains DPL0/unlinked.

## Required research
Object capability semantics, attenuation/revocation, credentials, executable policy, entropy, established crypto libraries, secure boot and authenticated updates. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Native typed generation handles and least privilege; POSIX permission personality above native objects; separate policy broker.

## Exact files and components affected
new include/kernel/object.h; new kernel/object.c; new kernel/handle.c; sys/syscall.c; new services/identity/; new services/policy/; new services/keystore/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Define rights matrix/lifetimes; handle tables; bounded user-copy; per-account quotas; policy decisions; audit logs; authentication; keystore and exploit mitigations with prerequisites.

## Dependencies
memory-protection, scheduling and native-runtime entry design.

## Security implications
No raw kernel pointer ABI; no ambient AI/driver/app admin rights; key material isolated and zeroized; cryptanalysis excluded.

## Testing requirements
Stale/forged handle corpus, permission attenuation, revocation races, cross-process memory denial, log redaction and quota exhaustion.

## Acceptance criteria
An unprivileged process cannot acquire or use ungranted objects; policy denial is consistent across runtimes and IPC.

## Potential failure scenarios
Handle generation reuse, confused deputy, permission retained after revoke, entropy unavailable, audit log leaking secrets.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
