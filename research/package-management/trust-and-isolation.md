# Package provenance and environment boundaries

Date investigated: 2027-01-01. Version: unversioned documentation snapshot.
Sources: ArchWiki signing, Flatpak permissions, Distrobox documentation.
Types: distribution-documentation and official-documentation. Architecture: x86_64.

## Scope

Host trust, application permissions and cross-distribution environments.
No package source or container image was installed.

## Findings

Arch documents `SigLevel`, trusted keys and separate package/database requirements.
Flatpak documents sandbox restrictions, added permissions and portals. Distrobox
documents integrated environments and security implications. Host integration
and isolation of adversarial workloads are different engineering objectives.

## Implementation

Retain Pacman authority on the Arch-derived host. VPM/VPK should expose provenance
and transaction outcomes without translating foreign libraries into host packages.
Future native/Flatpak/environment adapters must preserve backend semantics.

## Compatibility

Do not merge Kali, Debian or RPM repositories into the host. Foreign environments
retain their package databases. Integrated containers are not disposable VMs or
Qubes compartments. Directory sharing and toolchains require explicit policies.

## Security

Signatures are integrity/provenance checks, not vulnerability-free claims. Never
repair trust errors with `TrustAll`. Show actual filesystem/network/bus permissions
rather than suggesting equal confinement for every Flatpak. Do not run unknown
malware in host-integrated development environments.

## Licensing

Documentation does not clear applications or images for redistribution. Record
exact versions, dependencies and source obligations separately. No password
cracking or cryptanalytic workflows are introduced.

## Recommendations

Show backend identity, transaction preview and source records. Require opt-in for
new remotes and host sharing. Prefer rootless workflows and VMs when stronger
separation is needed.

## Unresolved questions

Remote trust bootstrap, image digests, permission UI, foreign package discovery
and backend-specific rollback are not established by this review.

## References

- https://wiki.archlinux.org/title/Pacman/Package_signing
- https://docs.flatpak.org/en/latest/sandbox-permissions.html
- https://distrobox.it/
