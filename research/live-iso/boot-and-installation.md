# Boot and installation research

Date investigated: 2027-01-01. Version: unversioned documentation snapshot.
Sources: ArchWiki Archiso and Kali image selection. Type: distribution-documentation.
Architecture: x86_64 desktop; no mobile validation.

## Scope

Image roles, profile layout and current VOID boot chain. No upstream code audit.

## Findings

Archiso documents profiles, package lists, filesystem additions, bootloader
configuration and QEMU testing. Kali distinguishes runnable Live media from an
Installer carrying local packages and a NetInstaller using downloads. Labels
represent different workflows, not simply different boot menu titles.

## Implementation

`distro/build_iso.py` uses the configured Arch root, kernel/initramfs and SquashFS
with GRUB. Existing uncommitted work adds live/installer exports over one payload.
Changing a first menu entry does not establish a local offline package repository.

## Compatibility

Preserve initramfs, `archisobasedir` and volume-label contracts. An Archiso profile
migration requires side-by-side overlay, installation and recovery acceptance.
BIOS and UEFI need separate evidence for each final artifact.

## Security

Live mode must not write internal disks without consent. Persistence, forensic
mode and encryption require storage-policy tests. Working GRUB does not establish
a signed Secure Boot chain. A boot menu entry is not capability verification.

## Licensing

No Arch/Kali artwork or code was copied. Selected bootloader packages, firmware
and applications still need exact-version redistribution/source review.

## Recommendations

Retain unique edition hashes; test final artifacts in disposable VMs before
considering profile migration. Do not rebuild on a nearly full host volume.

## Unresolved questions

No new ISO was built or booted here. Offline repository completeness, encrypted
persistence, Secure Boot and physical USB behavior remain unverified.

## References

- https://wiki.archlinux.org/title/Archiso
- https://www.kali.org/docs/introduction/what-image-to-download/
