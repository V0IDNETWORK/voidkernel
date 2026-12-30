# VOID repository and package domains

## Present development configuration

VOID OS Desktop currently builds an Arch-derived x86_64 root from signed upstream
bootstrap/packages. distro/bootstrap.py verifies the bootstrap signature before
extracting it. Package receipts retain versions and upstream provenance. This is
a development source configuration, not a deployed curated VOID repository.

| Domain | Status | Trust boundary |
|---|---|---|
| Upstream Arch | used by target package build | Arch bootstrap/package keyrings and pacman policy |
| Ubuntu compatibility | rootless backend implemented; guest validation pending | separate OCI root, APT sources and Ubuntu archive keys |
| Kali compatibility | rootless backend implemented; guest validation pending | separate OCI root, APT sources and Kali archive keys |
| Flatpak | package installed; remotes/app acceptance pending | separate application/runtime trust domain |
| VOID Testing/Stable/Security | planned | project-controlled signing and promotion infrastructure needed |
| VOID Native/Developer/Hardware | planned catalogs/channels | provenance, licensing, signatures and tests required |
| VOID Community | not enabled as an unrestricted source | review and explicit trust policy required |

Never add Kali/Ubuntu APT repositories to the native Arch root, combine their
package databases, or reuse one distribution's signing keyring as another's.
An isolated environment shares the host Linux kernel; it is not a separate kernel
security boundary comparable to a VM and is not an Android system package backend.

## Inspect actual configuration

Inside the running VOID guest:

    vpm list-sources
    vpk doctor
    vpk repo list
    vpm mirror --source arch
    pacman-conf --repo-list
    pacman-conf SigLevel
    vpm env list

`vpk repo list` shows the effective signature policy for each native repository.
`vpk doctor` summarizes the database signature requirement per repository or
reports a rejected policy. VPM checks the same policy before native changes.
It uses `pacman-conf` to resolve included files and repository overrides, and
rejects missing, duplicate or invalid repository names.

All repositories must require trusted package signatures and accept database
signatures only from trusted keys. The development policy permits optional
database signatures only for repositories named `core` and `extra`. All other
repositories require signed databases. When `/etc/void/require-signed-databases`
is present, even as a broken symlink, VPM requires `DatabaseRequired` everywhere.
The marker rejects weaker configurations. It does not change Pacman settings
or supply missing upstream signatures.

Profiles and collections select packages from the current native repositories.
`vpk profile status daily` checks installed membership against the local Pacman
database. See [package management](PACKAGE_MANAGER.md) for selection ownership
and recovery after a failed update.

For an already created compatibility environment, vpm mirror --source ubuntu or
--source kali displays its source files. It does not rank mirrors or attest their
freshness. Do not add an insecure signature bypass to make a failing source work.

## Promotion and mirror gates

Before curated channels can be released, define project-owned offline/online key
roles, package provenance and license review, signed repository metadata, security
update ownership and measurable Testing-to-Stable acceptance. Preserve prior
working package/kernel sets and prove recovery before claiming rollback.

A future mirror manager must use official source metadata, HTTPS availability,
freshness/synchronization and signature validation in addition to latency/speed.
Selection, failover and configuration rollback need adversarial/interruption tests;
current configuration display does not satisfy these gates.
OCI digests provide content identity after retrieval, not proof that an image was
signed by its publisher. Record both image and package trust separately.

Requested Security, Developer, Forensics, Networking and Community catalogs remain
planned catalogs until their actual signed packages, compatible runtimes and guest
smoke tests exist. See [VPM](VOID_PACKAGE_MANAGER.md),
[security workstation](VOID_CYBERSECURITY_WORKSTATION.md),
[driver support](VOID_DRIVER_SUPPORT.md) and the
[system architecture](docs/architecture/VOID_SYSTEM_ARCHITECTURE.md).
