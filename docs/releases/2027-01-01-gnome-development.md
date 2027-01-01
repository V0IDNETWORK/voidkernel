# VOID OS Desktop GNOME - January 1, 2027 development build

Development prerelease for x86_64 PCs and virtual machines. This publishes the
existing January 1 GNOME candidate requested by the maintainer. Stable acceptance
remains NO-GO. Use a disposable VM for evaluation.

## Get the ISO

The original image is `void-os-linux-x86_64-20270101.iso` (2,290,845,696 bytes).
GitHub's 2 GiB per-asset limit requires two download parts. Download both
`.iso.part01` and `.iso.part02` into one folder, together with `SHA256SUMS.txt`.
The parts contain the original image bytes without recompression or alteration.
Join them before opening the image in a VM or writing it to installation media.

Windows Command Prompt, from the download folder:

```bat
copy /b void-os-linux-x86_64-20270101.iso.part01+void-os-linux-x86_64-20270101.iso.part02 void-os-linux-x86_64-20270101.iso
certutil -hashfile void-os-linux-x86_64-20270101.iso SHA256
```

Linux, from the download folder:

```sh
cat void-os-linux-x86_64-20270101.iso.part01 void-os-linux-x86_64-20270101.iso.part02 > void-os-linux-x86_64-20270101.iso
sha256sum -c SHA256SUMS.txt
```

The joined ISO must have SHA-256:

```text
106fd9af34246537647eca1d1d9056082307f328c0fe1c29e2dae10fa6ca74c8
```

The development live account is `void`, with password `void-live`. The installer
can erase the selected target disk; evaluate installation on an empty virtual disk.
Physical hardware and Secure Boot are unverified.

## Contents and observed behavior

The Arch-derived Linux desktop includes GNOME/Wayland, Firefox, the VOID Software
Center, VOID installer and recovery tools, VPM/VPK, developer tools and native
VOID applications. This image is separate from the independent VOIDKERNEL
research kernel and its ARM64/RISC-V bootstrap builds.

The fresh VM run passed live desktop/application probes and whole-disk virtual
installation. It then failed while waiting for a rendered installed login screen.
A later diagnostic resumed run reached the installed GNOME desktop and passed
application, Firefox HTTPS, runtime/compiler, firewall, snapshot and failed-update
recovery-point checks. Its package and collection lifecycle checks failed on
upstream mirror timeouts. A resumed run does not replace fresh acceptance.

## Known limits

- No successful fresh install/installed/restore/recovered sequence exists for
  these ISO bytes. Offline restore and the recovered boot remain unverified.
- The accepted-release checker fails acceptance and source provenance. This
  prerelease does not carry a Stable or production-ready claim.
- The ISO was built from a working tree based on commit `736c64f`, before the
  publication commit. Its original embedded source inventory is preserved in the
  evidence bundle. The release tag identifies the published source checkpoint;
  it is not a claim that the ISO was rebuilt from that commit.
- Physical hardware, Secure Boot, encrypted/manual installation, sustained
  stability and a complete security/advisory review remain outstanding.
- No production signature or external certification is supplied. SHA-256 verifies
  file integrity and does not authenticate a release signing identity.

The original build manifest, evidence bundle and package inventory accompany the
download. The evidence records the failed and diagnostic tests as such.
VOID project code uses the repository license; upstream software keeps its own
licenses and source obligations. Included package declarations are an inventory,
not a complete license or vulnerability clearance.
