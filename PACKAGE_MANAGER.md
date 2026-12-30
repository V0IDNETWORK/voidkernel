# VOID package management

The desktop uses the [VPM backend](VOID_PACKAGE_MANAGER.md) for package operations.
vpk adds owned selections and inspection to Pacman/libalpm. The headless CLI
works independently of Qt. Native repositories are currently upstream.

~~~sh
vpk doctor
vpk repo list
vpk profile list
vpk profile info daily
vpk profile status daily
vpk profile install developer --plan
vpk collection info security.integrity
vpk collection status security.integrity
sudo vpk collection install security.integrity
sudo vpk collection status security.integrity
vpk verify tree
sudo vpk collection remove security.integrity --plan
sudo vpk collection remove security.integrity
sudo vpk update
sudo void-recovery list
~~~

Daily, security, developer and minimal share the same root. Selecting minimal
does not shrink an existing installation. `info` and `install --plan` show the
catalog definition. On a VOID target, `status` compares it with `pacman -Qq` and
reports `desired`, `installed` and `missing` packages. Ownership stays private for
regular users. With sudo, `status` also lists selections that share the requested
collections and packages acquired by vpk, or reports `requires_reconciliation`
for an inconsistent journal.

Installation requests only missing packages. Reinstalling a selection preserves
the original ownership of packages present before selection. Removal uses
`pacman -R` for acquired packages with no remaining references. Pacman checks
dependencies without cascading. Protected base and desktop collections remain
in place. If tracked membership, recorded removal rules or ownership records
disagree with the catalog, selection changes stop. Inspect the private journal
at `/var/lib/void-vpk/collections.json` and the installed inventory before
reconciling manual changes. Package Studio provides Preview and opens Konsole
for authenticated add/remove operations.

Native changes require a nonblocking lock and the [repository signature
policy](VOID_REPOSITORIES.md). `vpk verify` runs `pacman -Qkk` against local
package metadata. It does not fetch fresh signatures.

Both `sudo vpk update` and `sudo vpk upgrade` require a verified read-only
snapshot before a full update on installed systems. If `/etc/void-install.json`
is missing, only live media booted with `archisobasedir=void` may proceed
without a snapshot. A snapshot failure stops the update before Pacman runs.

An interrupted transaction or a failed update after snapshot creation blocks
further native changes. Run `sudo vpk doctor` to list unresolved native records
in `native_recovery_required` and `sudo vpk history` to inspect the transaction
and snapshot name. Check package processes, locks and database health before
manual reconciliation or [offline root restore](INSTALL.md). Recovery is manual.

RC4 tested a real package and integrity collection cycle, a Daily definition and
a full update with snapshot; see [results](docs/testing/RC4.md). Other collections,
GUI mutations and rootless compatibility backends require separate acceptance.
Compatibility roots keep independent databases, repositories and keyrings.
Curated mirrors, signed metadata, a new archive format, per-package rollback,
advisories, delta/offline bundles and publishing remain planned.
