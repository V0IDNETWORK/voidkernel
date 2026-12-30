# Build and run VOID locally

Use Ubuntu under WSL from this repository. Keep the native research kernel and
Linux desktop artifacts separate. Neither launcher attaches a Windows host disk.

## Native kernel

    python3 tools/build_local.py --output build/desktop-validation --validate
    python3 tools/run_local.py --build-root build/desktop-validation --detach

Validation builds x86_64, ARM64 and RISC-V, checks real QEMU boot, runs x64 GUI input
scenarios, GCC/Clang ASan/UBSan, static checks and seeded parser fuzzing. Image paths
and SHA-256 are recorded in that build root's manifest.json. Tests may require
Pillow, LLVM/LLD, NASM, QEMU, GRUB, OVMF, xorriso, GCC, cppcheck and shellcheck.
The Windows Build-VOIDKERNEL.cmd / Run-VOIDKERNEL.cmd entry points use build/local
by default; explicitly choose the newer build root when appropriate.

## Linux desktop target

These commands require root inside WSL for the dedicated build root only:

    sudo python3 distro/bootstrap.py
    sudo python3 distro/install_root.py
    sudo python3 distro/configure_root.py
    sudo python3 distro/build_iso.py

Target root: /var/tmp/void-os/root.x86_64. A separate root filesystem is required
because Unix ownership, links, permissions and device interfaces must be preserved.
Bootstrap verifies the downloaded Arch image signature using its independent
keyring; package operations retain upstream signature checking. Do not replace
signed sources or import WSL packages into the target root.

    python3 tools/run_linux.py --detach
    python3 tools/run_linux.py --firmware uefi --detach

KVM is the default Linux VM accelerator; use --accel tcg when unavailable.
The explicit --qa-direct mode starts the same kernel/initrd against the ISO root
with guest diagnostics enabled. It does not test GRUB and is labelled separately.

The live account is void with password void-live; root is locked. This known live
password and autologin are for the development image, not production deployment.
No disk installer or host partition operation is performed by these scripts.
Linux ISO boot/Firefox/installation acceptance is recorded separately from package
installation and native kernel tests. See [desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).
