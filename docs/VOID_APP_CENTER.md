# VOID Software Center

Status: source implementation with native package smoke tests; not final-image
acceptance. Updated 2027-01-01.

## Launch and browse

On a staged VOID target, launch `void-center` as a regular desktop user. The
launcher already belongs to the distribution staging map. Do not run the entire
GUI as root. Running source on a non-VOID host permits neither target package
changes nor substitution of the installed privileged helper.

Refresh reads Pacman's existing native databases. Search filters names and source
identifiers. Installed shows the local package database. Details uses native
metadata: version, packager, license, dependencies and sizes when available.
Local-only packages have unknown source, not an invented official origin.
Collections are VPK definitions, not a claim that every member is installed.

## Install, remove and cancel

Select a package or collection, choose Install or Remove, and review the first
confirmation. An existing polkit desktop agent must authorize the installed
helper. No new background daemon or permissive polkit rule is installed.

Pacman resolves dependencies and displays the actual final package list and
sizes. Approve explicitly or cancel at that confirmation. Progress is live text
and an indeterminate activity indicator, not an invented percentage. Individual
removal uses `pacman -R`, not a cascade. Collections use VPK ownership to retain
pre-existing/shared packages.

Only supported final install/removal questions accept GUI approval. Cancel
preparation remains available before the first approval, including at unsupported
questions; then use VPK in a terminal. Logs are not guessed to be prompts based
on punctuation or timing, and normal progress never triggers cancellation.
Metadata/cache writes can precede a package
commit. After approval, an unexpected question, timeout or communication failure
is an uncertain outcome: inspect the journals and native database before
reconciliation. No automatic retry occurs. Closing is blocked while active;
do not kill the GUI or power off during package writes. Cancel is not undo.
Advanced questions after approval are not supported by this interface; there is
no automatic answer or log-driven force-cancel. A backend timeout is recorded as
uncertain. Complete such transactions in a terminal after inspecting/reconciling
state, not by blindly deleting the journal.

## Updates and trust

Check updates reads cached metadata only. Full system upgrade delegates to VPM's
`pacman -Syu`, never an individual partial upgrade. Installed systems must satisfy
existing recovery-snapshot requirements. This cycle did not execute or restore
a full upgrade. Refresh the catalog after completed changes.

Repository trust displays effective signature policy and mirrors, not proof that
every artifact has been verified. Package signatures remain mandatory. Existing
development core/extra feeds can allow optional database signatures; production
signed-repository acceptance remains open. Repository editing stays in the
administrator CLI workflow; the GUI adds no remotes or unsafe trust overrides.

Native packages are not sandboxed and can run privileged installation hooks.
Metadata and successful installation are not a security audit. The GUI does not
merge foreign libraries, execute untrusted recipes, or invent reviews/screenshots.

## Current limits

This is a native Pacman/VPK center, not a complete multi-format app store.
AppStream discovery, rich categories, graphical repository editing, foreign
backend discovery, persistent GUI history, localization and installed GNOME/polkit
end-to-end acceptance remain work. No rollback button is advertised. Existing
VPM history/doctor commands provide diagnostics; do not delete pending records or
locks merely to make another operation start.

Evidence: `../reports/VOID_OS_APP_CENTER_REPORT.md`.
