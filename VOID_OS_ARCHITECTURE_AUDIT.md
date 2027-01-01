# Architecture audit

Date: 2027-01-01. Sources inspected: README, Makefile, distro/bootstrap.py,
install_root.py, configure_root.py, stage_installer.py, build_iso.py, launchers,
installer entry points, acceptance harness, release/signing tools and nearby tests.

## Current boundaries

Bare-metal kernel -> its own research ABI and applications.
Arch root -> Linux LTS -> systemd -> display manager/session -> desktop apps.
Shared headless contracts -> platform adapters -> narrow system operations.
Host research/release tooling -> reports, checksums, source inventories and signatures.

Strengths: separate tracks; explicit C standard; established native package engine;
installer confirmation and disk guards; task-owned VM tests; recovery-chain evidence;
strict signing tool with independently pinned verifier identity.

Risks: reused mutable build roots; broad desktop scripts; incomplete primary-session
migration; missing staged app; obsolete report acceptance; no current measured
minimum-hardware evidence. Do not introduce network microservices to solve these.

Decision: preserve tracks and native host package authority. See
`research/architecture/ADR-001-preserve-tracks.md`. Major base replacement is not
justified by comparative runtime evidence yet. The custom research kernel is not
a substitute for Linux/GNOME compatibility.

Next boundaries to formalize: package backend capabilities, installer plan/executor,
read-only hardware probes versus driver changes, explicit privilege authorization,
and immutable build inputs. Each migration needs regression and VM acceptance.
