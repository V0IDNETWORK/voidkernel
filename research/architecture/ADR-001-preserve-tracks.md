# ADR 001: Preserve desktop and research-kernel boundaries

Date: 2027-01-01. Status: accepted for this cycle.

## Context

README, Makefile, distro sources, acceptance harness and RC5 report show separate
bare-metal research and Arch-derived desktop tracks. The research kernel does
not provide the Linux ABI needed by GNOME. Existing uncommitted work is preserved.

## Options

1. Rewrite desktop on the research kernel: current ABI/hardware scope cannot meet it.
2. Replace Linux base now: loses installation/recovery evidence without comparative tests.
3. Preserve tracks, retain Arch host authority and validate GNOME incrementally.

## Decision

Option 3. Upstream system services remain authoritative. Shared headless contracts
stay below desktop adapters. Privilege boundaries expose narrow operations, not
arbitrary GUI-provided commands. Foreign packages stay in separate environments.
GNOME remains the requested primary target, not a claim about prior Plasma tests.

## Consequences

No base migration or kernel rewrite. No resident research service. Reject obsolete
release evidence. Package snapshots and minimum-hardware measurements remain open.

## Revisit triggers

Measured maintenance, reproducibility or hardware problems; a proven installer
migration advantage; or a defined mobile device with validated boot/firmware/modem.

## Evidence

Local: `README.md`, `Makefile`, `distro/configure_root.py`,
`tools/linux_acceptance.py`, `docs/testing/RC5.md`.
Upstream: topic reports in `../research-index.md`.
