# Distribution base decision: preserve Arch while validating GNOME

Date investigated: 2027-01-01. Versions: unversioned documentation snapshot;
Debian release page observed 13.8, dated 2026-11-21. Sources: Arch overview and
Debian release policy, distribution-documentation. Target: x86_64.

## Scope

A bounded decision for this repository, not proof that Arch is globally superior
or that the requested comparison is finished. Local evidence includes bootstrap,
target metadata, installer/recovery code and real disposable package transactions.
No alternative base was installed or benchmarked. Ubuntu's release-cycle overview
was retrieved; detailed comparison remains incomplete after a follow-up timeout.
Fedora lifecycle retrieval failed with a TLS handshake timeout, not reviewed credit.

## Findings

Arch describes a rolling distribution, Pacman and a small base assembled for the
user's needs. Debian identifies stable as its recommended production distribution
and distinguishes testing and unstable. These imply different maintenance and
promotion models, not interchangeable archives.

| Candidate | Repository fit and decision |
|---|---|
| Arch | Actual bootstrap, 768 installed packages, LTS kernel, Pacman, installer and recovery work exist. Retain this cycle; rolling inputs require full upgrades and tested release gates. |
| Debian Stable | Serious fixed-release candidate. Migration replaces package/boot assumptions and invalidates previous acceptance. No comparative build/hardware prototype: defer. |
| Ubuntu LTS | Candidate for separate evaluation. Existing container adapter is not a host implementation. Lifecycle, image-build and installer cost comparison remains incomplete. |
| Fedora | Selected lifecycle source was unavailable. No RPM host migration or confinement-framework switch is justified by present evidence. |

## Implementation

Keep Linux LTS, systemd, GRUB/mkinitcpio/archiso contracts, Pacman authority,
GNOME/GDM as the in-progress primary desktop and existing installer/recovery.
VPM/VPK are VOID frontends and policy/journal layers, not an independent native
package format. The research kernel remains separate. The Center calls those
same engines instead of introducing another dependency solver.

## Compatibility

No foreign host repository is added. Container adapters retain independent
databases and do not imply VM-strength confinement. GNOME is absent from the
inspected staging root; Plasma boot evidence cannot certify it. Desktop x86_64
only; mobile and ARM product support remain unproven.

## Security

Preserve signatures and least-privilege GUI boundaries. Freeze exact inputs before
release; rolling mirrors do not provide an immutable VOID snapshot or a supported
Stable maintenance promise. Advisory review and signed repository governance
remain release blockers.

## Licensing

No upstream source was imported for research. A signed local package transaction
is not redistribution clearance. Exact package licenses, corresponding-source
obligations, firmware and artwork require review before shipping.

## Recommendations

Do not discard working Linux/installer work for an untested migration. Obtain safe
storage, resolve the GNOME profile from trusted packages, build distinct candidates,
then test boot/install/recovery. Revisit the base when measured maintenance,
security promotion or hardware evidence warrants it.

## Unresolved questions

Alternative-base builds, measured resource use, hardware comparison, repository
snapshot hosting and long-term maintenance staffing remain unresolved. This
conditional decision is not a completed feature-parity matrix.

## References

- https://archlinux.org/about/
- https://www.debian.org/releases/
- https://ubuntu.com/about/release-cycle (limited retrieval; comparison pending)
- https://docs.fedoraproject.org/en-US/releases/lifecycle/ (TLS timeout)
- Local: `../distro/bootstrap.py`, `../userland/vpm.py`, `../userland/vpk.py`,
  `../reports/VOID_OS_APP_CENTER_REPORT.md`, `architecture/ADR-001-preserve-tracks.md`.
