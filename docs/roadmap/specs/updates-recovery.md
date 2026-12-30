# Packages, secure updates and recovery

Status: designed / research; implementation is limited to the current state below.

## Current state
No native installer, package manager, signed update chain or recovery environment.

## Required research
Authenticated manifests/dependency resolution, A/B or transactional root, boot trust and revocation, key management, power-loss recovery and per-device firmware formats. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Owner-controlled trust roots, staged packages and atomic activation. Recovery is independently bootable and version-compatible with rollback policy.

## Exact files and components affected
new services/packages/; new services/update/; new user/recovery/; new tools/image_builder.py; new boot/recovery/; new sdk/package-schema.json. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Manifest schema; verified staging; dependency/rights plan; package database transaction; update slots; rollback/health counter; offline recovery; storage encryption lifecycle.

## Dependencies
storage-filesystems, security-capabilities, boot-firmware and native-runtime.

## Security implications
Established signature/hash libraries only; prevent path traversal/replay; no post-install script gets ambient admin; authorization for sensitive changes.

## Testing requirements
Corrupt/signed-wrong metadata, dependency cycle, disk full, interrupted activation, old-key revocation, failed health check and recovery without GUI.

## Acceptance criteria
Power cut at every update phase leaves bootable old or new state; unauthorized package cannot gain rights; rollback policy and recovery documented.

## Potential failure scenarios
Both slots invalid, trusted key lost, downgrade blocked without viable recovery, database/content mismatch.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
