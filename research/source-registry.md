# Source registry

Initial investigation: 2027-01-01. The initial ten URLs returned HTTP 200 through a
Python HTTPS client; relevant documentation text was read. The GNOME admin URL
redirects to its current help.gnome.org location. Nine are unversioned document
snapshots; the systemd-analyze page identifies its manual as systemd 263. These
are not source-code audits. Exact installed versions were not established.

Archiso covers build profiles; Kali distinguishes image roles; Calamares describes
a configurable installer framework. GNOME covers system dconf defaults and styling.
Flatpak covers permissions/portals; Arch covers package signing policy; Distrobox
covers environment integration; Reproducible Builds documents SOURCE_DATE_EPOCH.
The systemd manual exposes boot timing and dependency diagnostic commands.
Exact official URLs, source types, dates and report paths are in `sources.json`.

## Retrieval limitations

The Qubes introduction URL returned an HTML redirect, not substantive architecture
documentation. It is not counted as reviewed. Follow canonical documentation in
a subsequent cycle. No equivalent security guarantees are claimed for VOID OS.
The browser search interface yielded no usable payload; direct HTTPS retrieval
was used. Not every security claim received independent corroboration. No remote
package or installation script was executed during that initial research.

## Implementation continuation

Arch overview, Debian release policy and Qt QProcess were read through direct
HTTPS and added to the registry: thirteen reviewed sources in total. New original
summaries are `DISTRIBUTION_BASE_DECISION.md` and
`package-management/app-center-runtime.md`. Ubuntu release-cycle overview retrieval
was limited; follow-up and Fedora lifecycle TLS requests timed out. They do not
receive completed-comparison credit. Local retrieval hashes are in
`build/app-center-upstream-retrieval-20270101.json` relative to the project root.

Separate from document retrieval, signed tree package changes and native hooks
were deliberately executed in a disposable target overlay. No commands from
documentation pages were automatically executed and no host repository was added.
