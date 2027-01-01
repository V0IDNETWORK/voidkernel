# Build pipeline audit

> Historical checkpoint. The later January 1 GNOME candidate supersedes the
> capacity/no-image observations below. See the
> [development publication record](reports/VOID_OS_PUBLICATION_EVIDENCE.md).

Date: 2027-01-01.

Continuation: Center source now has real native-backend tests. New
`distro/build_space.py` refuses inadequate physical backing capacity before
staging. Measurements and the actual refused invocation are recorded in
`reports/VOID_OS_ISO_BUILD_REPORT.md`; no new ISO was built. CI now includes
Center contracts, but remote CI was not executed and is not desktop acceptance.

Current path: authenticated Arch bootstrap -> target package installation -> root
configuration -> source/installer/desktop staging -> initramfs + SquashFS -> GRUB
ISO -> manifest/checksums -> disposable QEMU install/recovery -> SBOM/source checks
-> separate signature and publication review.

Inspected: `distro/bootstrap.py`, `install_root.py`, `configure_root.py`,
`stage_installer.py`, `build_iso.py`, `tools/linux_acceptance.py`,
`tools/void_release_check.py`, `tools/void_release_sign.py`, `.github/workflows/build.yml`.

Preserved strengths: target-root package installation, bootstrap signature check,
atomic completed-file export, source inventory, ISO-byte binding and task-owned
virtual disks. Do not count checksum generation as a boot or installation test.

Gaps: mutable root/package inputs, wall-clock metadata, missing staged app, incomplete
GNOME acceptance, no fresh final artifact signatures or hardware review. Existing
CI focuses on kernel/foundation tests; this cycle adds research checks, not a claim
that hosted CI builds the entire Linux desktop distribution.

SOURCE_DATE_EPOCH guidance is researched, not globally implemented. Bit-for-bit
reproducibility needs pinned packages, tools, input root and two clean comparisons.
Low host storage blocks responsible large artifact generation in this cycle.
