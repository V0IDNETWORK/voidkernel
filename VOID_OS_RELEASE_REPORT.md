# Release decision: publication blocked

> Historical checkpoint. The January 1 GNOME image and later diagnostic tests
> supersede the capacity/no-image observations below. See the
> [development publication record](reports/VOID_OS_PUBLICATION_EVIDENCE.md) and
> [current Stable decision](reports/VOID_OS_RELEASE_CERTIFICATION.md).

## Latest decision: 2027-01-01 continuation

NO-GO remains. The prior missing-file blocker is resolved in source, with actual
signed package install/remove and cancellation/retry tests in disposable storage.
New capacity guards reject unsafe staging; no new ISO or production release
signature was made. The preserved historical ISO was BIOS-booted to its prior
Plasma desktop, not certified as the new GNOME product.

Current evidence and blockers: `reports/VOID_OS_RELEASE_CERTIFICATION.md`,
`reports/VOID_OS_APP_CENTER_REPORT.md`, `reports/VOID_OS_ISO_BUILD_REPORT.md`,
`reports/VOID_OS_VM_TEST_REPORT.md` and `VOID_OS_TEST_REPORT.md`. Roughly 2.8 GB
physical free space is insufficient for the 53.5 GB conservative build/test
reservation; GNOME/Telegram/Tor prerequisites and final-image tests remain open.
No tag, upload, Stable label, hardware certification or fabricated benchmark.

The following sections are the retained previous research/checker cycle, not an
assertion that its missing-file observation remains current.

## Prior-cycle release record

Decision date: 2027-01-01.
Recommendation: BLOCKED - CRITICAL ISSUES REMAIN.
No Stable label or public-release approval.

## Identity

- Project: VOID OS / V0IDNETWORK, source development track.
- Existing source configuration: 0.2 development; no new release version assigned.
- Source HEAD: `736c64f6808a285d498a2290b376c8db4e5d9f3d` plus preserved pre-existing work and this cycle's patch.
- Build identifier/date: no new ISO build; research/checker cycle 2027-01-01.
- Desktop target: x86_64. No ARM/mobile product support certified.

## Implemented and verified this cycle

- Persistent research registry, source policy, searchable topic index, six original
  reports covering ten read upstream/distribution pages, comparison backlog and ADR.
- Offline provenance/structure checker with regression coverage and CI commands.
- Current release checker requires schema 2, supported-harness QEMU storage/device/
  boot/UEFI configuration, strict exit types, noncontradictory details and selected
  critical measurement/account/package evidence schemas.
- Host regression suite: 107 passed, four explicitly skipped; see test report.

## Partially implemented / not established

The broader requested GNOME desktop, complete application centers, graphical
installer, privacy applications, driver management, unified package ecosystem,
mobile platform and production release acceptance are not completed by this cycle.
Research comparison is bounded: most requested distributions remain pending.
No fresh VOID performance measurements were taken.

## Artifacts

No ISO, release checksum or signature was generated, modified or newly boot-tested.
Existing historical ISO preserved:
`build/linux/void-os-linux-x86_64-20261230.iso` (1,912,870,912 bytes when inspected).
Its filename, prior reports or checksum files are not fresh validation. This cycle
provides no newly verified ISO SHA256 to advertise.

## Blocking issues / resources

1. Missing `userland/void_apps/center.py` required by current staging launcher map.
2. New GNOME/installer work lacks final-artifact boot and installation evidence.
3. Host storage headroom fluctuated around 1-2 GB: not safe for large ISO rebuilds.
4. Current checkout is dirty and includes preserved prior changes; source/ISO
   provenance checks cannot treat it as a clean immutable release input.
5. Physical hardware, encrypted/manual/offline install, recovery, browser/messenger
   operation, sustained stability, signatures, advisory review, full licensing/
   corresponding-source review and complete accessibility checks remain open.

JSON schemas and consistency checks cannot authenticate fabricated reports or prove
all guest assertions. The QEMU policy intentionally accepts only the current harness
configuration; changing that harness requires updating the policy and regressions.

## Review

Fresh-context internal adversarial review identified boot/media/firmware consistency,
critical-detail and research-structure gaps; fixes and regressions were added.
The reviewer independently reran the final 15 release and eight research tests and
confirmed the enumerated residual reproductions now reject.
This is internal, not independent external certification. A follow-up review is
recorded in `research/research-reports/internal-review.md`.

## Changes attributable to this cycle

Modified: `README.md`, `.github/workflows/build.yml`,
`tools/void_release_check.py`, `tests/test_release_check.py`.
Added implementation: `tools/void_research_check.py`, `tests/test_research_check.py`.
Added research: files under `research/`, indexed by `research/README.md` and
`research/research-index.md`. Added current-state, architecture, security, hardware,
build-pipeline and performance baseline reports, plus feature-gap/parity and
test/release reports.
Existing distro, desktop, installer and untracked application changes were preserved;
they are not claimed as implementation authored in this cycle.

## Required next gate

Resolve staging and storage, freeze exact package/source inputs, finish GNOME
integration, rebuild both images on safe storage, boot each final image in BIOS/UEFI,
install/restore on disposable disks, verify signatures and licenses, then physical
hardware/accessibility/stability tests and independent release review. No publication
is authorized by this report.
