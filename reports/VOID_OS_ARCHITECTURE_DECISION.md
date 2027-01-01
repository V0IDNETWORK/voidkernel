# Architecture decision

2027-01-01: retain the current Arch-derived x86_64 Linux architecture conditionally.
Do not discard the research kernel or rebuild the desktop on its non-Linux ABI.
Do not migrate host package ecosystems without a comparative build/test case.

Pacman remains native package/database authority. VPM/VPK provide policy, locking,
journaling and collection ownership; the Center reuses them. GNOME/GDM remains
the requested primary desktop under development. Upstream systemd, NetworkManager,
GRUB, mkinitcpio/archiso and existing installer/recovery boundaries are preserved.
No additional persistent service or foreign repository was introduced.

The GUI is unprivileged; authentication reaches a fixed installed helper, not a
GUI-defined root command. Final package approval remains explicit. Metadata is
not a security rating, and integrated containers are not VM-strength compartments.

Decision and limited alternatives evidence:
`../research/DISTRIBUTION_BASE_DECISION.md`. Existing ADR:
`../research/architecture/ADR-001-preserve-tracks.md`. Alternative-base builds,
hardware comparison, release promotion and long-term maintenance remain open.
