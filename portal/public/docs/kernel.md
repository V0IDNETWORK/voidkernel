# Build VOID

The earlier [build guide](BUILD_GUIDE.md) is preserved. Keep independent research
kernel and Linux desktop outputs separate.

## Independent kernel

Run under Linux or Ubuntu/WSL with the [toolchains](VOIDKERNEL_REQUIRED_TOOLCHAINS.md):

~~~sh
python3 -B tools/build_local.py --output build/release-validation --validate
~~~

This validates research build/boot paths for x86_64, ARM64 and RISC-V. It does not
establish desktop parity, disk installation or physical hardware certification.

## Linux desktop

The root at `/var/tmp/void-os/root.x86_64` is separate from the WSL host. Bootstrap
requires an authenticated archive/keyring provisioned in `/var/tmp/void-os/cache`.
Retain signature verification and dependency licenses.

~~~sh
sudo python3 -B distro/bootstrap.py
sudo python3 -B distro/install_root.py
sudo python3 -B distro/configure_root.py
sudo python3 -B distro/build_iso.py --work-dir /var/tmp/void-os/image-candidate --output-dir build/linux/candidate
~~~

The builder stages current userland, records source hashes, creates a fresh
Squashfs and BIOS/UEFI GRUB ISO, then atomically exports completed artifacts.
Use fresh work/output directories to retain prior candidates. Unix metadata and
staging stay on Linux storage. Manifest and SHA256SUMS.txt identify exact bytes;
checksums are not release signatures.
For a space-constrained builder, pass `--compact` with a new work directory.
Only the new temporary staging tree is cleaned up. Use the exported ISO for QA:

~~~sh
python3 -B tools/linux_acceptance.py --iso build/linux/candidate/void-os-linux-x86_64-20261230.iso --mode install --output build/linux/acceptance-candidate
~~~

The harness needs KVM, QEMU, xorriso and OVMF. It creates its own blank 20 GiB qcow2,
boots through GRUB, installs, requests reboot, removes the live ISO, signs in,
tests snapshots, boots live UEFI for recovery and boots the restored disk. It never
attaches a host disk. Attempts and retained virtual disks remain for investigation;
use a new output directory each run. [Tests](TESTING.md), [installation](INSTALL.md).
