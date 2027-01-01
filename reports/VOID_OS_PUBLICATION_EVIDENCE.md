# January 1, 2027 development publication evidence

The maintainer requests a real public GitHub release of the project and a
downloadable operating-system image. The publication target is tag
`desktop-gnome-dev-2027.01.01` in `V0IDNETWORK/voidkernel`. It remains a development
prerelease; the historical [Stable decision](VOID_OS_RELEASE_CERTIFICATION.md)
remains NO-GO. This document defines the required evidence and does not assert
publication or final acceptance before those checks succeed.

## Source and CI

The complete failed GitHub Actions log for commit `47ee5dc` identifies a GCC
array-bounds error in the research desktop's indirect window lookup. The source
fix validates window indices and adds a sanitizer regression; warning flags and
the failing build gate remain enabled. Publication requires a successful actual
GitHub Actions run for the final source, not only a local targeted compilation.

The same source checkpoint preserves the portal's 3D core and repository/tools
showcase, bilingual interface and supplied brand artwork. Its production build,
documentation/configuration checks and local HTTP checks have separate evidence.
Python verification records host checks and target Qt/media reruns so missing
host dependencies are not counted as executed tests.

## Image, acceptance and downloads

The publication workflow freezes the reviewed source and rebuilds the GNOME
image. Only a successful embedded-source/provenance check establishes that the
image corresponds to the source checkpoint identified by the release tag. The
final ISO size, SHA-256 and constituent details belong in the release's
`manifest.json` and `SHA256SUMS.txt`; this source document does not predict them.

Fresh acceptance must cover live use, whole-disk virtual installation, boot of
the installed system, package/profile/collection operations, failed-update
recovery, offline restore and the recovered boot for those exact ISO bytes. A
resumed diagnostic run does not replace a successful fresh sequence.

Two consecutive raw ISO parts allow distribution through GitHub release assets.
Publication requires matching local ISO, each part, reassembled ISO and uploaded
asset hashes. The public release page and downloads must then work without
authentication. A Draft, source-only upload or successful API update alone is
not completion. See the [download instructions](../docs/releases/2027-01-01-gnome-development.md).

Local records are preserved under ignored `build/publication-20270101/`,
including the original failed CI log, regression evidence,
`recheck-python/{python-results,target-results,portal-results}.json`, native build
and boot checks, fresh acceptance reports, source inventories, and the final
GitHub release/asset/download verification records. The release evidence bundle
must retain the reports and hashes for the actual final candidate.

## Historical candidate and limits

The original GNOME candidate's SHA-256 was
`106fd9af34246537647eca1d1d9056082307f328c0fe1c29e2dae10fa6ca74c8`.
It was built from a working tree based on `736c64f`; its original failed
installation/provenance gate and diagnostic mirror failures remain historical
evidence. That hash and those results cannot stand in for a new clean rebuild.

Earlier component reports describe their original checkpoints, including the
historical Stable NO-GO decision. No production signing key or external approval
is supplied by this development publication. Checksums establish integrity, not
a release signing identity. Physical hardware, Secure Boot and full Stable
certification remain outside the demonstrated virtual development scope.
