# Research index and implementation mapping

Investigation: 2027-01-01. Versions: twelve unversioned documentation snapshots and
the systemd 263 manual; no assumption about the installed systemd version.

| Topic | Report | Application | Acceptance remaining |
|---|---|---|---|
| Archiso / Kali | `live-iso/boot-and-installation.md` | Preserve boot contracts; distinguish image semantics | Independent final-artifact boots |
| Installer | `installers/framework-selection.md` | Evaluate Calamares; retain engine meanwhile | Partition/encryption/recovery tests |
| GNOME | `gnome/desktop-integration.md` | Test defaults rather than transfer Plasma evidence | Real GDM/GNOME login and accessibility |
| Packages | `package-management/trust-and-isolation.md` | Pacman host authority; separate backends | Trust/permissions/lifecycle tests |
| Base decision | `DISTRIBUTION_BASE_DECISION.md` | Conditional Arch retention | Alternative builds, promotion infrastructure, hardware tests |
| Native Center | `package-management/app-center-runtime.md` | Real VPM/VPK and process supervision | Final GNOME/polkit acceptance and full upgrade/restore |
| Release | `release-engineering/evidence-and-reproducibility.md` | Reject legacy recovery-incomplete reports | Clean builds, signatures, hardware review |
| Evidence | `source-quality-policy.md` | Offline provenance validator and tests | Independent conclusion review |
| Boot measurement | `performance/measurement-method.md` | Define a measured baseline using systemd 263 manual | Actual installed-version and hardware measurements |

Kernel APIs, signed boot, firmware, Mesa, NetworkManager APIs, Tor bridges,
browser policies, benchmark methodology, localization, mobile device trees,
license obligations and most distribution architectures remain backlog.
Do not infer their implementation from the thirteen reviewed sources.

Search with `rg -n "subject" research`. Stable source IDs support future ADRs.

Internal review findings and bounded independent reruns within this agent session:
`research-reports/internal-review.md`. This is not external certification.
