# VOID package management

The desktop uses the [VPM backend](VOID_PACKAGE_MANAGER.md) for package operations.
vpk adds owned selections and inspection to Pacman/libalpm. The headless CLI
works independently of Qt. Native repositories are currently upstream.

~~~sh
vpk doctor
vpk repo list
vpk profile list
vpk profile info daily
vpk profile install developer --plan
vpk collection info security.integrity
sudo vpk collection install security.integrity
vpk verify tree
sudo vpk collection remove security.integrity --plan
sudo vpk collection remove security.integrity
sudo vpk update
sudo void-recovery list
~~~

Daily, security, developer and minimal are definitions on the same root. Minimal
does not shrink an existing installation. Removal preserves packages present
before selection, shared selections, and protected base/desktop groups. Pacman
checks dependencies without cascade. Package Studio provides Preview and opens
Konsole for authenticated add/remove operations. Manual package changes outside
the selection journal may require reconciliation.

Native mutations require a nonblocking lock and a trusted, mandatory package
signature policy resolved through pacman-conf, including repository overrides.
This does not enforce signed database metadata. Both native full-update aliases
on an installed system require a read-only pre-update snapshot. An interrupted
transaction blocks unsafe retries; inspect history, private journals and package
state before recovery. File verification uses Pacman -Qkk. It is not a fresh
remote signature check. See [offline root restore](INSTALL.md).

RC4 tested a real package and integrity collection cycle, a Daily definition and
a full update with snapshot; see [results](docs/testing/RC4.md). Other collections,
GUI mutations and rootless compatibility backends require separate acceptance.
Compatibility roots keep independent databases, repositories and keyrings.
Curated mirrors, signed metadata, a new archive format, per-package rollback,
advisories, delta/offline bundles and publishing remain planned.
