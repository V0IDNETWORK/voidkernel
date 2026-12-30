# VOID developer toolchain

## Actual target installation

The selected developer profile in distro/profiles.json installs base-devel, GCC,
Clang/LLVM/LLD, GDB/LLDB, CMake, Ninja, Make, NASM, Git/Git LFS, Vim, Neovim, Tmux,
Ripgrep, jq, Python/pip/pytest/requests into the dedicated Linux target root.
The 2026-12-30 package receipt records GCC 16.2.1, Clang 23.1.7 and Python 3.14.10;
use build/linux/evidence/installed-packages.txt for complete package revisions.
These are recorded package versions, not a permanent latest-version promise.

The optional runtimes profile lists Rust, Go, Node.js/npm, OpenJDK and .NET SDK.
It is not selected by the default build. Kotlin, extra frontend/backend frameworks,
databases, container orchestration, SDK/version managers, language servers and a
complete professional editor configuration remain additional installation/tests.
A listed profile is not Installed and Working.

## Build profiles and guest verification

The build-side installer modifies only the dedicated target root. For a future
image intentionally including all current profiles:

    sudo python3 distro/install_root.py --profiles desktop developer networking containers runtimes

This performs a target package upgrade and changes the next image; rebuild and
record new evidence. Follow [BUILD_GUIDE.md](BUILD_GUIDE.md). It is not a command
for populating the WSL host or proving runtime functionality.

Inside the running VOID guest, record versions and compile/run actual programs:

    gcc --version
    clang --version
    python3 --version
    git --version
    vim --version
    nvim --version

Save a C or C++ source file before compiling it; compilation success alone does
not prove execution. distro/guest_qa.sh contains actual GCC/Clang/C++ compile-and-run
checks and a Python calculation, plus Git/editor/network version checks. Their
presence is test code, not a passed guest result. Rust/Go/Node/Java/.NET examples
require their optional packages and separate real execution evidence.

Use per-project Python virtual environments rather than globally replacing the
system interpreter. Userland cross-compilation requires target sysroots/libraries;
LLVM support for bare-metal kernel targets does not supply Linux runtime parity.
The research kernel's C17/assembly builds and sanitizers remain separate from this
desktop developer profile. See [supported architectures](SUPPORTED_ARCHITECTURES.md).

## Requested catalogs and original tools

Backend, frontend, Python, C/C++, Git/collaboration, databases, DevOps and
virtualization remain planned optional catalogs beyond the installed foundation.
Do not install every framework globally into one shared language environment.
VOID DevHub, API Studio, Project Forge, integrated Git GUI, SSH profiles and SDK
version management are planned applications, not completed panels or mock tools.
See [VPM](VOID_PACKAGE_MANAGER.md), [desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md)
and [QA report](VOID_QA_REPORT.md).
