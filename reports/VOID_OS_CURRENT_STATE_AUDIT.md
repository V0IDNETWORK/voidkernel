# Current engineering state

Inspected 2027-01-01 at HEAD `736c64f6808a285d498a2290b376c8db4e5d9f3d` with
pre-existing dirty/untracked work preserved. No reset, branch, commit, deletion of
historical work, tag or publication occurred. The project has two distinct tracks:
the bare-metal research kernel and the Arch-derived Linux desktop.

| Layer | Current evidence | Acceptance boundary |
|---|---|---|
| Linux baseline | Preserved Dec 30 ISO reached Plasma/SDDM in BIOS QEMU | Not current GNOME acceptance |
| Application Center | New source, target Qt runtime, real signed package operations | Final GNOME/polkit workflow untested |
| Build | New measured backing-capacity guard rejects before staging | New ISO unavailable |
| GNOME/profile | Sources preserved; gnome-shell, Telegram and Tor launcher absent from target metadata | Package/profile completion required |
| Installer/recovery | Existing engines and regression suites preserved | No new disposable-disk install/restore |
| Publication | NO-GO | Source freeze, final artifacts, signatures and tests outstanding |

Read the reconciled root `VOID_OS_CURRENT_STATE_AUDIT.md`, the Center report and
ISO build report for exact measurements, paths and provenance. The earlier missing
file is resolved in source; it is not honest to call the whole distribution done.
