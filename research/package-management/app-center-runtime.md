# App Center runtime and transaction boundary

Date investigated: 2027-01-01. Source: Qt for Python QProcess reference,
official-documentation, unversioned documentation snapshot. Architecture: x86_64.

## Scope

Read merged-channel, startup-error and asynchronous-output documentation. This is
a process-integration review, not an audit of Qt or every package-manager path.

## Findings

QProcess has asynchronous output and completion/error signals. Startup failure
differs from nonzero completion. Merged output can display real diagnostics, but
delivery can split prompts. Actual package testing exposed a split removal prompt
and drove a regression.

## Implementation

The GUI reads metadata asynchronously and remains unprivileged. A fixed installed
helper calls VPM/VPK with isolated Python mode and polkit authentication. Native
supervision admits explicit final approval, permits cancellation throughout
preparation, consumes answered prompts and journals uncertain post-approval failure.
It does not infer interruptions from log punctuation or fragment timing.
No resident service was added.

## Compatibility

This application retains the existing PySide6 stack. Dark native controls do not
prove GNOME, accessibility or Persian acceptance. Advanced questions remain a
terminal workflow. Catalog data comes from real cached native databases.

## Security

Never force successful exits, silently answer questions or infer safety from
metadata. Environment sanitization prevents loader/Python contamination of child
processes. VPM locking, policy, ownership and interrupted-outcome rules remain
authoritative; native packages do not acquire a sandbox merely through this UI.

## Licensing

Only original integration code was written. Documentation was not incorporated
into the application. Qt/PySide and native packages still need release licensing
and corresponding-source review.

## Recommendations

Retain real-process tests alongside parser fixtures. Validate polkit and actual
GUI transactions in the final GNOME image after resource/profile blockers clear.
Offscreen rendering and overlay smoke tests do not replace that acceptance.

## Unresolved questions

Full upgrade/restoration, AppStream discovery, other backends, localization,
graphical source editing and installed-session acceptance remain unestablished.

## References

- https://doc.qt.io/qtforpython-6/PySide6/QtCore/QProcess.html
- `../../userland/void_apps/center.py`
- `../../userland/void_apps/center_backend.py`
- `../../tests/test_app_center.py`
- `../../reports/VOID_OS_APP_CENTER_REPORT.md`
