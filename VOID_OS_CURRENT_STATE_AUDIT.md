# VOID OS current-state audit

> Historical checkpoint. A later January 1 GNOME candidate now exists. See the
> [development publication record](reports/VOID_OS_PUBLICATION_EVIDENCE.md) for
> the selected image, provenance limits and incomplete runtime acceptance.

## Latest continuation: 2027-01-01

The prior-cycle snapshot below is retained for history, not the latest blocker
list. The missing Center is now implemented in `userland/void_apps/center.py` and
`center_backend.py` with real Pacman/VPM/VPK integration. Signed tree installation,
collection cancellation/retry and ownership-safe removal were executed in a
disposable overlay. Target Qt runtime tests and a real metadata render also ran.
Full evidence and limits: `reports/VOID_OS_APP_CENTER_REPORT.md`.

Current staging metadata has 768 installed packages; GNOME Shell, Telegram and
torbrowser-launcher are absent, not merely unverified launchers. The historical
Plasma ISO booted to its graphical desktop, but no new GNOME ISO was built. New
preflight proves insufficient backing storage before modifying staging: roughly
2.8 GB free versus a 53.5 GB conservative build/test reservation. Details:
`reports/VOID_OS_ISO_BUILD_REPORT.md`. No cleanup, reset, tag or publication occurred.

The architecture remains conditionally Arch-derived, with a separate research
kernel: `research/DISTRIBUTION_BASE_DECISION.md`. Current release remains NO-GO.

## Prior-cycle snapshot

Inspected: 2027-01-01. Scope: source-level architecture, selected critical build,
installer/package/release flows, current Git state and host regression tests.
This is not an exhaustive code or deployed-system security certification.

## Evidence boundary

HEAD at start: `736c64f` (existing history includes `e0f3061`, `0294c37`). Existing
uncommitted distro/desktop/installer work and untracked applications/tests were
present before this cycle and preserved. No commit, branch or deletion was made.

| Layer | Observed implementation | Verification boundary |
|---|---|---|
| Research kernel | Makefile, architecture ports, independent boot/tests | Not Linux ABI; no new kernel boot run |
| Linux target | Arch bootstrap/root, Pacman, Linux LTS, systemd | Existing root present in Ubuntu WSL |
| Desktop | Prior Plasma/KWin; in-progress GNOME/GDM staging | RC5 Plasma evidence cannot prove new GNOME |
| Services | NetworkManager/resolved, nftables, AppArmor configuration | Configuration is not fresh runtime proof |
| Packages | VPM/VPK plans, signatures, ownership, recovery checks | Local regressions; package availability != usability |
| Installer | Destructive engine, console wizard, in-progress Qt GUI | Disposable host fixtures; no new installation |
| Live media | SquashFS/GRUB export; in-progress two-edition build | No new ISO built or booted |
| Shared core | Headless contracts, settings, themes, adapters | Existing regression tests executed |
| Supply chain | SBOM, source inventory, release signing/check tools | Release approval still incomplete |

## High-impact observations

1. Release checker accepted older schema 1 without newer failed-update recovery
   evidence. Fixed this cycle; historical reports are not current approval.
2. Result coercion and ambiguous QEMU argument representations weakened local
   evidence checks. Fixed and regression-tested this cycle.
3. GUI launcher table requires `void_apps/center.py`, absent during inspection.
   Staging correctly raises on missing modules; do not bypass that guard.
4. Desktop profile includes Plasma while the requested GNOME profile is added.
   Deduplicate only after GNOME acceptance; do not remove working fallback blindly.
5. Host C: has roughly 1.5 GB free. WSL's virtual filesystem reports much larger
   logical capacity but shares host storage. No large rebuild attempted.

## Delivered in this cycle

Source-backed research foundation, offline provenance validation, stricter release
checks, regression tests and CI integration. See `research/research-index.md`,
`VOID_OS_TEST_REPORT.md`, `VOID_OS_RELEASE_REPORT.md`. This is not the requested
finished distribution; outstanding desktop, hardware and release work is explicit.
