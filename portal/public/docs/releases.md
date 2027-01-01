# Stable release certification decision: NO-GO

Updated January 1, 2027 for the maintainer-authorized development publication.
The earlier capacity-blocked checkpoint is superseded by the existing GNOME
candidate and its later VM evidence. Stable approval remains blocked.

## Development publication

The selected candidate is `void-os-linux-x86_64-20270101.iso`, built on
January 1 at 07:59 UTC, 2,290,845,696 bytes. Its SHA-256 is
`106fd9af34246537647eca1d1d9056082307f328c0fe1c29e2dae10fa6ca74c8`.
It is distributed in two exact-byte parts under tag
`desktop-gnome-dev-2027.01.01` because it exceeds GitHub's per-asset limit.
See the [release notes](../docs/releases/2027-01-01-gnome-development.md).

The original embedded inventory records a working tree based on `736c64f`.
Some implementation and publication changes came later. The release tag records
the published source checkpoint; it does not imply this existing image was built
from a clean checkout of that tag. The original manifest and comparison are
preserved as release evidence.

## Verification and remaining gates

The selected ISO matches its original manifest and exported SHA-256. The fresh
QEMU run passed live GNOME/application probes and whole-disk virtual installation,
then failed waiting for the installed graphical login screen. A diagnostic
resumed run reached GNOME, applications and verified Firefox HTTPS; package and
collection lifecycle operations failed on mirror timeouts. No fresh complete
install/installed/restore/recovered sequence passed.

Current-source Python verification ran 145 tests across 18 suites: 135 passed,
10 skipped for unavailable host dependencies, zero failures/errors. Research and
portal checks passed. These host checks do not complete OS runtime acceptance.

Stable blockers remain: matching clean build provenance, fresh installation and
recovery acceptance, full package/update lifecycle, physical hardware, Secure
Boot, encrypted/manual/offline installation, persistence, accessibility,
sustained stability, complete advisory and licensing/source review, production
signatures and independent review. No Stable approval or external certification
is issued by this development publication.
