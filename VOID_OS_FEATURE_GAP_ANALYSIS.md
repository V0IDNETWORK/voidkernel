# Feature gap analysis

Date: 2027-01-01. Classifications concern this inspected checkout, not market parity.

| Priority | Capability | Current status | Next acceptance |
|---|---|---|---|
| P0 | Current release evidence | Checker improved and unit-tested | Actual final-image acceptance and independent review |
| P0 | Complete build input set | Center source restored and exercised; GNOME/profile prerequisites remain absent in target | Complete root profile and actual staging |
| P0 | Build capacity | Blocked by host storage headroom | Safe authorized build/output storage |
| P1 | GNOME primary session | Partially implemented, not boot-verified here | GDM login, shell, controls, fresh-user defaults |
| P1 | Installer / Live editions | Existing engine and partial new GUI/exports | Per-image BIOS/UEFI, installed first boot, cancellation |
| P1 | Encryption / manual partitions | Not verified | Disposable disk layout and restore tests |
| P1 | Physical hardware | Blocked by unavailable test devices | Device-specific operations and published evidence |
| P1 | Package lifecycle | Actual signed native install/remove and cancellation/retry passed in disposable overlay; broader UI incomplete | Final GNOME/polkit and full upgrade/restore |
| P1 | Recovery | Historical RC5 evidence; fresh cycle unverified | Final-image interrupted-update/restore run |
| P2 | Telegram / Tor Browser | Package declarations are not launch proof | Auth-neutral launch/notifications and separate browser state |
| P2 | Coherent themes / accessibility | Palettes tested; full-system integration incomplete | Login/desktop/apps, contrast, RTL, reduced motion |
| P2 | Security/Hardware/Network Centers | Existing source/adapters, full requested workflow incomplete | Real data, privileges, errors and application lifecycle |
| P2 | 2 GB performance | Not established | Controlled hardware baseline and repeat runs |
| P3 | Mobile | Architecture direction only | Device-specific boot, firmware, display, modem and power |

Research scope and distribution comparison: `research/linux-distributions/comparison.md`.
Security tools are curated optional workflows, not a reason to merge repositories
or implement password cracking/cryptanalytic capabilities.
