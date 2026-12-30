# Everyday and creative applications

Status: designed / research; implementation is limited to the current state below.

## Current state
No browser/file manager/PDF/office/media/creative applications; no production graphics/audio services.

## Required research
Browser and document-engine dependencies, codec licenses, color/font/RTL shaping, audio clocks, AV sync and GPU acceleration. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Optional user packages and isolated parsers; common file/media/capture APIs; accessible UI without terminal requirements.

## Exact files and components affected
new services/media/; new services/audio/; new user/file_manager/; new user/viewer/; new user/toolkit/; new profiles/creator/; new profiles/desktop/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Native file/image/document apps; audio/video pipeline; browser port; notifications/accounts/backup/printing/Bluetooth; capture/edit/render clients; Persian/RTL and accessibility.

## Dependencies
graphics-input, storage, networking, native runtime and packages.

## Security implications
Document/media parsers bounded and sandboxed; mic/camera/screen grants separate; cloud credentials not in general app logs.

## Testing requirements
Corrupt files, audio underruns, AV sync, export round trips, color fixtures, screen reader/keyboard/RTL workflows, client crash and pressure.

## Acceptance criteria
Each claimed everyday/creative workflow completes a real task with correct output and no privilege escalation; supported codecs/apps explicitly listed.

## Potential failure scenarios
Malicious parser input, lost edits on disk full, AV drift, unreadable RTL, inaccessible controls, GPU reset losing buffers.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
