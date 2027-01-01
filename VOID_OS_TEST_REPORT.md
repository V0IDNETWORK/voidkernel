# VOID OS test report

> Historical checkpoint. The later January 1 GNOME candidate verification is
> recorded in the [development release notes](docs/releases/2027-01-01-gnome-development.md).

## Continuation evidence: 2027-01-01

The 111-test result below is historical. Current broad execution discovered 137
tests: 129 passed, eight skipped, zero failures/errors. Four new GUI skips were
separately executed in the target Qt runtime, whose focused suite passed 26/26.
The four prior environment-dependent skips remain unverified, not passed.
Elapsed unittest runtime: 10.102 seconds broad and 4.503 seconds focused; these
are test durations, not OS benchmarks. The focused suite overlaps the broad run;
do not add their pass counts as unique tests.
Logs: `build/app-center-unit-tests-20270101.log`,
`build/app-center-validation-20270101.json` and
`build/app-center-target-qt-tests-20270101.log`.

Real signed Pacman package changes also ran, through the actual Center backend,
inside a disposable OverlayFS mount/PID namespace: collection decline/retry,
install/remove, retained coreutils, and direct package install/remove. No physical
disk was exposed. An initial split removal-prompt failure was preserved, fixed
and retested; parser fixtures alone had missed it. See
`reports/VOID_OS_APP_CENTER_REPORT.md` for evidence and limitations.

A historical BIOS image boot reached Plasma/SDDM and was visually inspected.
This does not count as current GNOME, installer or installed-system acceptance.
No new OS performance, physical hardware or long-duration stability result exists.
Current build entry point exited 2 at the capacity guard, before staging or
creating candidate directories. No new ISO was built or boot-tested.

Final research structure validation passed (13 sources, eight reports); the older
documentation checker passed 100 docs/26 specs. AST parsing passed seven touched
Python modules; native smoke source hashes still match. Native package descriptors
in the original staging root were unchanged. No-clobber artifact export passed
both a regression and a real bounded output-filesystem check. Windows Git
`git diff --check` passed. One WSL Git invocation lacked safe-directory context
and failed; repeating with the explicit project context worked. Remote CI was not run.

Early new-test iterations exposed a nonserializable mock, target-loader child
environment issues and the actual fragmented prompt bug. These were fixed rather
than hidden or counted as passes. Final scope is bounded; no Stable certification.

## Prior-cycle test record

Date: 2027-01-01. Environment: Ubuntu under WSL on Windows; current source checkout,
not an installed VOID guest. No disk partitioning or image boot occurred.

## Executed

Command: `python3 -B -m unittest discover -s tests -p 'test_*.py' -v`.
Final broad run: 111 tests, 107 passed, 4 skipped, 0 failures/errors; exit code 0.
Unittest elapsed 7.398 seconds; outer captured process elapsed 8.632 seconds.
These durations measure test execution, not operating-system performance.

Enabled the read-only target Pacman database check using
`/var/tmp/void-os/root.x86_64/var/lib/pacman/sync`. Exercised the target's actual
pacman-conf through its loader and library directory; no package transaction
or repository mutation was performed on the host.

Coverage includes existing installer guards, recovery path safety, boot-mode
source contracts, package ownership/failed transactions, actual signature-policy
parser, disposable-key release signing, SBOM, shared core and parser tests.
Boot-mode tests use fake tool fixtures, not actual ISO construction.

Focused suites: release checker 15/15, research checker 8/8. They include legacy
schema refusal, alternate QEMU storage/firmware contradictions, missing media,
strict result types, missing/contradictory details, critical result shapes,
nonfinite/inconsistent samples, paired disk continuity, source dates/paths/whitespace
and fenced/commented/empty report sections.
Synthetic report fixtures are unit-test data, never product acceptance evidence.

## Skipped, not passed

- Camera desktop runtime test: VOID desktop runtime unavailable in this WSL test process.
- PDF desktop runtime test: same restriction.
- FFmpeg output-preset conversions: local /usr/bin/ffmpeg unavailable.
- Qt asynchronous conversion/cancel: required Qt/FFmpeg environment unavailable.

## Additional checks

`python -B tools/void_research_check.py`: ten sources, six reports; passed.
`python -B tools/check_docs.py`: 99 existing documentation files and 26 specs; passed.
That older checker does not cover every new root/research document; the research
checker covers registered topic structure and links. AST parsing of four changed
Python files and `git diff --check` passed. CI integration was edited but not run
on a remote CI service.

## Raw local evidence

- `build/research-unit-tests-20270101.log` (UTF-8 full suite output).
- `build/research-validation-20270101.json` (command/environment/exit/timing).

These are ignored local outputs, not signed attestations or published release files.
The earlier run completed 102 tests with six skips; target metadata reduced skips,
and review-driven regressions increased the final run to 111. Only the final
numbers are the current summary.

## Not exercised

New ISO boot, GNOME/GDM login, GUI installer flow, real disk installation/encryption,
physical Wi-Fi/Bluetooth/GPU/audio, persistence, actual update/restore, Tor Browser,
Telegram, long-duration stress and performance baselines. Historical RC5 evidence
is preserved separately and is not counted as current verification.
