# Display, compositor, toolkit and input

Status: designed / research; implementation is limited to the current state below.

## Current state
VGA prototype and inactive framebuffer renderer exist. No display server, compositor, GPU or mobile input stack.

## Required research
GOP/simple framebuffer, VirtIO GPU/input, buffer/fence APIs, font shaping/bidi, display timing, touch/gesture/accessibility and real GPU interfaces. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Keep compositor/window policy/toolkit outside kernel. Separate scanout from GPU rendering; surface/input handles enforce focus and capture rights.

## Exact files and components affected
drivers/framebuffer/framebuffer.c; new drivers/virtio/gpu.c; new drivers/input/; new services/display/; new services/input/; new user/toolkit/; new user/terminal/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Bound framebuffer metadata; software surfaces; event routing; window manager/compositor; terminal/launcher; touch IDs/rotation/keyboard; fonts/Persian RTL/accessibility; GPU backend later.

## Dependencies
hardware-drivers, native-runtime, ipc-services and shared memory.

## Security implications
Untrusted surfaces cannot read others; lock-screen/trusted prompts separate; validate all dimensions/strides/fences; capture needs explicit grants.

## Testing requirements
Malformed modes, resize/rotation/hotplug, multitouch cancellation, keyboard focus, bidi/shaping fixtures, accessibility flows, client crash/reset.

## Acceptance criteria
Native software-rendered clients display and receive only focused input; crashing client cannot stop compositor; measured frame/input tails.

## Potential failure scenarios
Stride overflow, stale shared buffer, gesture delivered across focus boundary, GPU fence deadlock, blocked accessibility route.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
