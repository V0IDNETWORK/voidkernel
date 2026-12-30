# v1.0: supported independent platform release gate

This is an acceptance vision, not a dated delivery promise.

## Current state
Bootstrap repair only; no complete independent operating environment yet.

## Required research
Sustained security/reliability testing, driver/firmware licenses, application
runtime dependencies, deployment/update/recovery and accessible user workflows.

## Architectural decisions
One native core with removable Core/Desktop/Developer/Security/Creator/Gaming/
Mobile profiles. Support is an exact device and workload matrix; ARM64 and
mobile remain required architecture directions, not automatic phone promises.

## Exact files and components affected
Kernel/arch/HAL, `drivers/`, `fs/`, `net/`, `services/`, `user/`, `sdk/`,
`runtimes/`, `profiles/`, `tools/image_builder.py`, `tests/`, package manifests
and all hardware compatibility/release evidence records.

## Implementation tasks
Complete tested protected execution, services, persistent storage, networking,
packages/recovery, accessible desktop/touch experiences, SDK and selected
application workloads. Add optional runtimes, creative and gaming components
only when their explicit dependency and conformance gates pass.

## Dependencies
v0.2/v0.3/v0.4 and all applicable feature specifications; security, performance
and compatibility requirements are independent gates.

## Security implications
Least privilege, W^X, safe user-copy, key lifecycle, authenticated updates,
per-app/device isolation and privacy/audit policy must be demonstrable.
No security research or AI profile has ambient administrator authority.

## Testing requirements
Named x86_64/ARM64 devices and virtual profiles; soak/stress/fault campaigns;
power-loss storage/update tests; mobile suspend/thermal/permissions; 2/4/8 GiB
real workloads; app crash recovery; accessibility/RTL and SDK conformance.

## Acceptance criteria
Documented reproducible installation/recovery; measured idle/workload budgets
and latency; reliable native applications; supported hardware evidence; no
unqualified Linux/Windows/Android/gaming compatibility or production claims.
Production readiness needs an explicit reviewed threat model, incident/update
process and sustained test results, not this version number.

## Potential failure scenarios
Unrecoverable update, filesystem corruption, app escape, thermal failure,
driver instability, unsupported proprietary runtime or 2 GiB memory pressure.

## Rollback strategy
Authenticated known-good release/slot and recoverable data migration path;
verify rollback and key-revocation policy under interruption before release.
