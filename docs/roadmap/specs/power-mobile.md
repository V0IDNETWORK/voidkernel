# Mobile power, thermal and device lifecycle

Status: designed / research; implementation is limited to the current state below.

## Current state
Idle waits exist; no battery, DVFS, thermal, suspend or phone controller support.

## Required research
ACPI power and ARM PSCI; OPP/DVFS, PMIC/regulators/clocks, thermal zones, wake sources, eMMC/display/touch/radio dependencies. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Common power/device graph with board adapters, user policy and kernel safety limits. No phone-specific register code in shared scheduler.

## Exact files and components affected
new include/hal/power.h; new drivers/power/; new drivers/thermal/; new services/power/; new services/lifecycle/; new arch/aarch64/platform/; docs/drivers/hardware-compatibility.json. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Power domains; clock/regulator/reset ordering; battery/thermal telemetry; safe shutdown; wake sources; suspend/resume; foreground/background budgets; touchscreen/sensor/radio integration per board.

## Dependencies
hardware-drivers, interrupts-smp, scheduling and ipc-services.

## Security implications
Thermal cutoffs cannot be overridden by apps; wake locks are revocable rights with quotas; vendor modem/DMA stays isolated.

## Testing requirements
Dependency cycles, invalid telemetry, thermal threshold/hysteresis, repeated suspend/resume, wake storms, low battery/power loss on exact hardware.

## Acceptance criteria
One board survives 100 suspend/resume cycles and safe thermal/low-battery transitions; physical energy measurements back battery claims.

## Potential failure scenarios
Suspend with outstanding DMA, lost touch/radio after resume, false sensor data, runaway background work, regulator sequencing damage risk.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
