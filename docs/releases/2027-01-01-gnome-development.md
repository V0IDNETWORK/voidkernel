# VOID OS Desktop GNOME - January 1, 2027 development build

Development prerelease for x86_64 PCs and virtual machines, under tag
`desktop-gnome-dev-2027.01.01`. The publication workflow requires a clean rebuilt
image, successful GitHub CI and fresh installation/recovery acceptance before
promoting the Draft to a public release. The release assets and attached evidence
are authoritative for the final image, source inventory and test outcomes.
Stable certification remains NO-GO. Use a disposable VM for evaluation.

## Get and verify the ISO

Download both `void-os-linux-x86_64-20270101.iso.part01` and
`void-os-linux-x86_64-20270101.iso.part02` from this GitHub release, together with
`SHA256SUMS.txt` and `manifest.json`. Read the ISO size and SHA-256 from those
files; an earlier candidate's hash does not identify a rebuilt image. Each part
fits GitHub's per-asset size limit. The two parts contain consecutive ISO bytes
without recompression. Join them before opening the image in a VM or writing
installation media.

Windows Command Prompt, from the download folder:

```bat
copy /b void-os-linux-x86_64-20270101.iso.part01+void-os-linux-x86_64-20270101.iso.part02 void-os-linux-x86_64-20270101.iso
certutil -hashfile void-os-linux-x86_64-20270101.iso.part01 SHA256
certutil -hashfile void-os-linux-x86_64-20270101.iso.part02 SHA256
certutil -hashfile void-os-linux-x86_64-20270101.iso SHA256
```

Compare each printed hash with the corresponding filename in `SHA256SUMS.txt`,
and compare the joined ISO's size and hash with `manifest.json`.

Linux, from the download folder:

```sh
cat void-os-linux-x86_64-20270101.iso.part01 void-os-linux-x86_64-20270101.iso.part02 > void-os-linux-x86_64-20270101.iso
sha256sum -c SHA256SUMS.txt
```

Every checksum entry must report `OK`. A missing or mismatched part cannot be
substituted with a file from an earlier candidate.

The development live account is `void`, with password `void-live`. The installer
can erase the selected target disk; evaluate installation on an empty virtual disk.
Physical hardware and Secure Boot are unverified.

## Contents and release checks

The Arch-derived Linux desktop includes GNOME/Wayland, Firefox, the VOID Software
Center, VOID installer and recovery tools, VPM/VPK, developer tools and native
VOID applications. This image is separate from the independent VOIDKERNEL
research kernel and its ARM64/RISC-V bootstrap builds.

The source corrects the GCC desktop window-index bounds failure found in commit
`47ee5dc`; the compiler warning policy is retained and a sanitizer regression
exercises invalid indices. The portal includes the interactive 3D core, a 3D
repository/tools showcase and English/Persian content. Its desktop concept runs
inside the browser and does not boot the operating system.

Publication requires all of the following evidence for the final candidate:

- Successful GitHub Actions validation of the exact source commit.
- A clean build and matching embedded source inventory for the source checkpoint
  identified by the release tag. The inventory and checker establish this
  correspondence; a tag alone does not.
- A fresh live/install/installed/restore/recovered VM sequence, including package
  and collection lifecycle and failed-update recovery checks.
- Matching ISO, split-part and reassembled ISO SHA-256 values, verified uploaded
  assets, and downloads accessible without GitHub authentication.

Read the attached reports for the actual command results, firmware, VM settings,
source identity, image hash and limitations. Historical tests do not replace
these gates, and these notes do not claim that a gate has passed before its
evidence exists.

## Historical candidate

The original January 1 GNOME candidate had SHA-256
`106fd9af34246537647eca1d1d9056082307f328c0fe1c29e2dae10fa6ca74c8`.
It was built from a working tree based on `736c64f` and did not match the later
publication source. Its fresh VM run failed while waiting for an installed
graphical login screen; a diagnostic resumed run encountered mirror timeouts in
package lifecycle checks. Its failed gate, original manifest and diagnostic
reports remain historical evidence. They do not establish success for that image
or identify the final rebuilt release assets.

## Known limits

- A public development prerelease does not establish Stable or production-ready
  status. The repository's historical Stable certification remains NO-GO.
- Physical hardware, Secure Boot, encrypted/manual installation, sustained
  stability and a complete security/advisory review remain outstanding.
- No production signature or external certification is supplied. SHA-256 verifies
  file integrity and does not authenticate a release signing identity.
- Included package declarations are an inventory, not a complete license or
  vulnerability clearance.

VOID project code uses the repository license; upstream software retains its own
licenses and source obligations. Build manifests, package inventory and evidence
accompany the release so evaluation remains tied to the exact downloaded bytes.
