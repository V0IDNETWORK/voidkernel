# VOID Application Center implementation evidence

Date: 2027-01-01. Source HEAD: `736c64f6808a285d498a2290b376c8db4e5d9f3d` plus
preserved working changes and this cycle's patch. This is not a release certificate.

## Recovery and implementation

The launchers referenced `userland/void_apps/center.py`, but that file was absent
and had no matching history in the inspected Git refs. The evidence establishes
an unresolved implementation reference, not why an author omitted it.

Created `center.py` and `center_backend.py` in that directory. They use the existing
PySide6 dark components, Pacman metadata and VPM/VPK transaction engine. Search,
installed inventory, details, cached update discovery, source-policy inspection,
individual install/remove and optional collections are real backend integrations.
Full upgrade delegates to existing snapshot-gated `pacman -Syu`, not a second
solver or unsafe partial upgrade. No new privileged daemon or foreign repo exists.

The GUI stays unprivileged. Fixed argv invokes the installed root-owned helper
through pkexec, with isolated Python mode. Existing staging sets root ownership;
source-checkout helpers cannot mutate the host. Effective signature policy,
transaction locking, ownership and failure recovery stay in VPM/VPK.

## Cancellation and failure handling

The initial internal review found unknown questions could strand the GUI and
collection cancellation could poison ownership state. A supervised native runner
now accepts explicit cancellation throughout preparation, even at unsupported
questions, before a package commit is approved. Known
final confirmations require an explicit response. Answered prompts are consumed.
Explicit pre-approval cancellation records a cancelled outcome and restores the
collection journal. Uncertain post-approval failure blocks automatic retry.
Metadata/cache writes may precede commitment; cancellation is not rollback.

An actual first overlay run exposed fragmented Pacman output: the `:: ` prefix
arrived before the removal question. That attempt failed, its evidence was kept,
and drove a fragmentation regression. A further review exposed that timing-based
question guessing could interrupt ordinary approved progress. That heuristic was
removed entirely, not tuned: only exact known final questions enable approval,
while preparation has an explicit cancel action. Slow fragments and progress
headings now have real-process regressions. Parser fixtures alone were insufficient.

## Actual native transaction test

Used a private mount/PID namespace and disposable OverlayFS upper/work directories
over `/var/tmp/void-os/root.x86_64`. No physical disk was attached. Only synthetic
null/random device nodes were exposed. The normal signature policy was retained.

Final execution actually:

1. Confirmed `tree` absent.
2. Declined `security.integrity` before approval; ownership returned to idle.
3. Retried and installed signed `tree 2.3.2-1` through VPK/Pacman.
4. Verified installed metadata, removed the owned collection, verified tree absent.
5. Verified pre-existing `coreutils 9.12-3` remained installed.
6. Installed and removed tree directly through the Center backend as well.

Pacman output records keyring, integrity, conflict and disk-space checks and actual
package writes/hooks. The original staging root still reported tree absent.
This tests the actual native backend, not a pretend success process. It does not
test the graphical polkit authentication/session boundary or a complete OS install.

## GUI and metadata evidence

The target PySide6 runtime executed 26/26 Center/capacity tests offscreen. Target package
metadata: Python 3.14.10-1, PySide6/qt6-base 6.12.1-2, Pacman
7.1.0.r9.g54d9411-4; raw query: `build/app-center-runtime-versions-20270101.txt`.
A real render used
15,676 entries from the cached target repositories; 768 were installed. Metadata
showed Firefox installed, but GNOME Shell, Telegram and torbrowser-launcher absent.
Availability in a repository is not application usability.

A single offscreen table population took 0.2284 seconds; this is a developer UI
measurement on this host, not GNOME performance, boot time or a minimum-RAM result.
The screenshot was inspected for real content and coherent dark controls.

## Local evidence

- `build/app-center-native-overlay-final-20270101.json` and matching log.
- `build/app-center-native-overlay-20270101.json`: initial failed removal attempt.
- `build/app-center-native-overlay-attempt2-20270101.json`: successful collection retest.
- `build/center-overlay-smoke-20270101.py`: local disposable harness, not shipped tooling.
- `build/app-center-package-metadata-20270101.json` and `build/app-center-real-catalog-20270101.json`.
- `build/app-center-target-runtime-20270101.png` and `build/app-center-render-20270101.log`.
- `build/app-center-target-qt-tests-20270101.log`; `tests/test_app_center.py`.

Ignored local evidence is not signed/public release provenance. User guide:
`../docs/VOID_APP_CENTER.md`. Source/runtime research:
`../research/package-management/app-center-runtime.md`.

## Not complete

Graphical repository editing is deliberately not offered. The provenance page
shows policy rather than claiming all artifacts are safe. AppStream screenshots,
rich application taxonomy, additional package domains, localization, full upgrade/
restore and final GNOME/polkit integration remain incomplete or untested. The
Center is a working native foundation, not the entire requested software store.
