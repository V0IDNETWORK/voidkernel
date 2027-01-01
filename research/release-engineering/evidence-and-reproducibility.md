# Release evidence and reproducibility

Date investigated: 2027-01-01. Version: unversioned documentation snapshot.
Source: Reproducible Builds SOURCE_DATE_EPOCH. Type: specification.
Architecture: architecture-independent; current VOID images target x86_64.

## Scope

Timestamp normalization and local acceptance integrity, not proven reproducible
VOID ISOs or independent release approval.

## Findings

SOURCE_DATE_EPOCH provides a centrally selected source-related Unix timestamp to
participating tools. It addresses timestamps, not all nondeterminism. Exact inputs,
package snapshots, build environments and repeated comparison remain necessary.

## Implementation

`distro/build_iso.py` reuses a configured root and records wall-clock metadata.
`tools/void_release_check.py` previously accepted schema 1 reports without newer
failed-update recovery evidence. This cycle requires schema 2, constrains QEMU to
the current harness's supported storage/device/firmware options, binds paired target
disks, and requires integer exit codes instead of accepting Python's `False == 0`.
Critical details and numeric summary consistency are checked. Recovery-chain checks
remain in force. This is not a general-purpose QEMU validator or test attestation.

## Compatibility

Historical reports remain historical, but obsolete schema 1 no longer satisfies
the current gate. `tools/linux_acceptance.py` already emits schema 2. Checker
changes do not modify ISO bytes or boot behavior.

## Security

JSON reports are not authenticated hardware attestations. Passing local checks
does not replace signatures, licensing, advisory review, physical tests, final
artifact boots or independent review. It does not approve a Stable label.

## Licensing

No upstream code was copied. SBOM license fields remain inventory, not legal
clearance or corresponding-source delivery.

## Recommendations

Separate development/testing/RC/Stable channels. Build exact inputs twice in clean
environments before claiming reproducibility. Sign immutable metadata after tests,
with independently distributed verification material.

## Unresolved questions

Snapshot repositories, final signatures, physical hardware, sustained stability,
reproducible environments and independent review remain outstanding.

## References

- https://reproducible-builds.org/docs/source-date-epoch/
