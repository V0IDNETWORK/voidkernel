# Native gaming and optional translation

Status: designed / research; implementation is limited to the current state below.

## Current state
No graphics/audio/gamepad runtime or tested games.

## Required research
Vulkan/OpenGL driver contracts, audio/input latency, shader caches; Wine/Proton/DirectX translation; vendor Steam/anti-cheat limitations. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Native software-rendered game tests first, GPU/backend support second, foreign compatibility third; gaming packages removable.

## Exact files and components affected
new profiles/gaming/; new tests/bench/graphics/; new services/audio/; new drivers/input/gamepad.c; new runtimes/graphics/; new runtimes/wine/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Gamepad events; low-latency audio; frame pacing; graphics conformance; shader compilation; launcher sandbox; explicit per-game native/translated support matrix.

## Dependencies
graphics-input, native-runtime, hardware-drivers, media/audio, compatibility-runtimes for foreign games.

## Security implications
Games and launchers are unprivileged; no automatic kernel anti-cheat driver loading; vendor security/DRM restrictions respected.

## Testing requirements
FPS/frame-time tails, input latency, audio underruns, shader stutter, memory/CPU/GPU load and recovery from game crash.

## Acceptance criteria
Named native games run with repeatable metrics; translated claims require the actual title/version/provider and documented anti-cheat limitations.

## Potential failure scenarios
Unimplemented GPU extension, shader cache mismatch, frame pacing stalls, vendor runtime unavailable, translated code exhausts memory.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
