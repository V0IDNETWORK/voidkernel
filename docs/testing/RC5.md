# VOID OS Desktop RC5 · 31 December 2026 (Tehran)

**The local image passed 33 of 33 QEMU installation and recovery checks.**
Public release remains pending. Earlier images share the 20261230 filename
and size. Use the SHA-256 digest to identify the tested image.

| Local artifact | SHA-256 |
|---|---|
| ISO, 1,912,883,200 bytes | `c93de51b2142bcb46ab70e36ac55608f5ac9d2238227bc4ee322ca03b2dcec1c` |
| Project source ZIP | `6a007792592534d6b43aed0facd8b8e64dc89097069303b1b361a87d33a15868` |
| Pacman inventory | `b100a198404dcccb0984ba28b9bc7abaa969ac24acc55f5ce6189f36075ee83a` |
| CycloneDX 1.6 SBOM | `f86ff587fddb7cb700f95262a30daa718196902d0d867b26526f53cdf290deb0` |

The offline checks passed for export integrity, fresh acceptance and project
source provenance, including the private filename check. The ISO's source
inventory matched the clean checkout at `e0f30618aa5f21662114b2ca1401ac408b3642fe`
and all 401 ZIP entries. The build reused a configured Linux target root.
Reproducibility from a clean environment remains unverified.

## Installation and recovery

QEMU q35/KVM ran with two vCPUs, 2304 MiB of RAM, a VirtIO GPU, user NAT and
a fresh 20 GiB QCOW2 disk. The harness relaunched QEMU with the same disk after
each reboot. All four phases ran from the start. The QA seed supplied the checks.

| Phase | Live ISO | Result | Coverage |
|---|---|---:|---|
| BIOS live | Attached | 2/2 | Wayland, Btrfs installation and GRUB |
| BIOS installed | Detached | 17/17 | New user, desktop login, applications, packages and root snapshot |
| UEFI live | Attached | 1/1 | Offline root restore |
| UEFI restored | Detached | 13/13 | Restored content, desktop, verified HTTPS in Firefox and tools |

The VM exercised the installer engine. Separate host tests covered the interactive
wizard. The RC5 source suite passed 45 tests. The package checks covered policy,
file integrity, installation and execution of `tree` 2.3.2-1, update and removal.
The update created a read-only snapshot and left Linux and Pacman versions
unchanged. Adding and removing `security.integrity` preserved prior packages.
See the [recorded timings and sampling limits](../../PERFORMANCE.md).

## Package inventory and SBOM

The [generator](../../tools/void_sbom.py) verified the ISO against the export
checksum and inventory. Its local `sbom.cdx.json` passed the CycloneDX 1.6 JSON
schema. All 768 Pacman records matched the source inventory, including exact
versions, 701 `x86_64` and 67 `any` architecture fields and 1,176 declared license
strings. Coverage is limited to Pacman descriptors in the live SquashFS.
Manually staged files and boot media are excluded.

The package set matched [RC4](RC4.md). All packages had license fields and 69
were flagged for specific review. These declarations alone cannot establish
redistribution rights. The project ZIP excludes corresponding source for
third-party packages.

## Outstanding checks

- At acceptance the image was unsigned. Release review still needs a deployed
  signing and metadata trust chain, third-party license and source review, and
  artwork clearance.
- Physical hardware, Secure Boot, encrypted installation, sustained load, full
  profile coverage, failed upgrades and kernel rollback remain unverified.
  Graphical partitioning is planned.
- The Glass capture clipped the lower edge. Some multilingual text in Firefox
  had missing glyphs. Full GUI and font coverage remain unverified.
