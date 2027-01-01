# VOID OS / VOIDKERNEL

An operating-system project by **V0IDNETWORK**, developed with AI assistance.
VOID OS Desktop and the independent VOIDKERNEL research kernel are separate,
preserved tracks in this repository.

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

Desktop work prioritizes laptops, PCs and workstations. Android and Linux Mobile
remain future platforms with separate device integration; no phone is certified.
This development tree is not a production-ready workstation or final release.

## Current scope

| Track | Implemented and previously checked | Limits and pending acceptance |
|---|---|---|
| VOIDKERNEL x86_64 | BIOS/UEFI QEMU software framebuffer desktop, VOID logo, PS/2 input, movable windows, shell, RAMFS, device inventory and bounded x64 Ring 3 PE execution | volatile files; limited original Win32 samples; no Linux ABI, native networking or broad Windows compatibility |
| VOIDKERNEL ARM64 | QEMU virt serial boot, DTB, memory/RAMFS checks, exception return and timer interrupts | flat-address port; no desktop/user-isolation parity or phone support |
| VOIDKERNEL RISC-V 64 | QEMU virt/OpenSBI serial boot and port subsystem markers | no graphical or Linux userspace compatibility claim |
| VOID OS Desktop | separate Arch-derived Linux target root with LTS kernel, GNOME/Wayland, Firefox, Software Center, developer/network packages, VPM and Qt/QML source | Development prerelease track. Each image requires its own fresh installation/recovery evidence; see the tagged release and attached manifests. Stable promotion and physical hardware certification remain pending. |
| Shared Core | headless API/settings/event contracts, read-adapter dispatch, ten palettes, IANA timezone validation and regression tests | identity/sync, complete package/update APIs and mobile adapters remain future work |

Recorded native checks cover build/boot, BIOS and UEFI GUI scenarios, host
sanitizers, static analysis and three 10,000-input parser fuzz runs. GUI evidence
includes real framebuffer images, QMP keyboard/mouse input and five original PE
samples. The publication workflow reruns the required checks on the final source.
The GCC failure reported for commit `47ee5dc` is addressed by validating indirect
desktop window indices, with a sanitizer regression for invalid indices. Compiler
warnings remain errors. Use the final CI result and artifact manifest as evidence.

The January 1, 2027 GNOME publication uses tag
[`desktop-gnome-dev-2027.01.01`](https://github.com/V0IDNETWORK/voidkernel/releases/tag/desktop-gnome-dev-2027.01.01).
The release workflow promotes its Draft to a public development prerelease only
after the fixed source passes GitHub CI, a clean image rebuild matches the source
inventory, fresh installation/recovery acceptance passes, and the ISO parts and
checksums verify. A release page and files available without authentication
establish public availability. Its two download parts join into the ISO; read the
[download and verification instructions](docs/releases/2027-01-01-gnome-development.md).
`SHA256SUMS.txt`, `manifest.json` and the attached acceptance evidence describe the
actual released bytes. The original GNOME candidate and its failed/mismatched
source evidence are historical and cannot verify a rebuilt image. Earlier Plasma
RC5 passed its historical 33-check virtual installation/recovery run on December 31.
See the [RC5 results and package SBOM](docs/testing/RC5.md),
[earlier RC4 results](docs/testing/RC4.md), [installation guide](INSTALL.md),
[build instructions](BUILD.md), [package manager](PACKAGE_MANAGER.md),
[performance measurements](PERFORMANCE.md), [driver limits](DRIVER_SUPPORT.md)
and [offline website](site/README.md).

## Build and verify the research kernel

Use Linux or Ubuntu under WSL and the
[required toolchains](VOIDKERNEL_REQUIRED_TOOLCHAINS.md). LLVM bare-metal targets
are default, GNU C17 is explicit and MinGW is not a kernel cross compiler. Building
embedded original PE samples also requires Clang, LLD and NASM. GUI host tests need
Python Pillow.

~~~sh
make check
make -j2 all prototypes
make ARCH=aarch64 all
make ARCH=riscv64 all
make test
make static-analysis
make fuzz
python3 -B tests/test_voidcore.py
~~~

Windows local build and run:

~~~powershell
.\Build-VOIDKERNEL.cmd -Validate
.\Run-VOIDKERNEL.cmd
~~~

The launcher uses Ubuntu/WSL and opens the x86_64 QEMU window. ARM64/RISC-V use
serial consoles. See [commands and limits](docs/testing/LOCAL_BUILD.md).
For the current source, full validation is also available through:

~~~sh
python3 tools/build_local.py --validate
make TOOLCHAIN=gcc BUILD_DIR=build/gcc -j2 all prototypes
~~~

Default Make artifacts are below build/x86_64, build/aarch64 and build/riscv64;
the local helper writes build/local. Use the exact ISO associated with a test's
manifest. make run, run-uefi and architecture-specific run targets start QEMU;
make debug pauses the PC guest with GDB on 127.0.0.1:1234. make clean affects only
the selected architecture build directory.

The PC PMM remains capped below 1 GiB. User PE mappings have separate address
spaces and W^X checks, but supervisor identity mappings and legacy prototypes
still need hardening. The original scheduler/ELF/VFS/network prototypes are not
proof of a complete process model or production kernel.

## Linux desktop and architecture

The Linux root/image scripts are under distro; the shared Core, Linux adapters,
VPM and Qt/QML desktop code are under userland. Tools must be installed/tested in
the target root and running guest, not merely in WSL. Ubuntu/Kali compatibility
roots, keyrings and package databases stay separate from native Arch packages.
Curated VOID Testing/Stable/Security channels are planned, not deployed services.

Start with the [system architecture](docs/architecture/VOID_SYSTEM_ARCHITECTURE.md),
[Core status](docs/architecture/VOID_CORE.md),
[platform boundary](docs/architecture/PLATFORM_ABSTRACTION.md),
[versioned API](docs/architecture/API_VERSIONING.md),
[desktop acceptance plan](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md) and
[future mobile roadmap](docs/roadmap/VOID_MOBILE_ROADMAP.md).

Research-kernel background and earlier audit records remain available:
[current state](VOIDKERNEL_CURRENT_STATE.md), [source audit](VOIDKERNEL_SOURCE_AUDIT.md),
[master architecture](VOIDKERNEL_MASTER_ARCHITECTURE.md),
[security audit](VOIDKERNEL_SECURITY_AUDIT.md),
[verification](docs/testing/VERIFICATION.md) and
[development specifications](VOIDKERNEL_DEVELOPMENT_ROADMAP.md).
Some older documents describe earlier checkpoints; the dated plan above records
current track boundaries and outstanding gates. The [documentation index](docs/README.md)
also covers hardware, performance, profiles, compatibility and implementation specs.

Previous calendar milestones and historical checked lists do not establish
verification. Preserve upstream history and existing work; publish expanded
artifacts only with current manifests, test results and explicit limitations.

## Engineering research and release gates

Current execution: the native [Software Center](docs/VOID_APP_CENTER.md) now uses
real VPM/VPK transactions with disposable installation/removal smoke evidence.
The [current Stable release decision](reports/VOID_OS_RELEASE_CERTIFICATION.md) is
NO-GO. The GNOME image and diagnostic VM evidence now exist; fresh full
installation/recovery acceptance is a separate gate for every rebuilt image.
The certification report records the earlier Stable checkpoint; current
development publication evidence accompanies the release. Development publication
does not satisfy the Stable gates.

The [portal](portal/README.md) preserves the interactive 3D core, source repository
and tools showcase, complete English/Persian interface, and local brand artwork.
Its browser desktop is an interface preview; downloadable operating-system images
are delivered through the verified GitHub release assets.

The [research knowledge base](research/README.md) records reviewed upstream sources,
bounded findings, decisions and unfinished investigations. Validate its structure
with `python3 -B tools/void_research_check.py`. This does not install software or
approve upstream claims. See the [current audit](VOID_OS_CURRENT_STATE_AUDIT.md),
[test report](VOID_OS_TEST_REPORT.md) and [release decision](VOID_OS_RELEASE_REPORT.md).
The current gate requires schema 2 acceptance evidence; legacy reports cannot
bypass failed-update recovery checks. Passing offline checks alone never authorizes
a Stable release.

Project source: [MIT license](LICENSE). Upstream kernels, distribution packages
and dependencies retain their own licenses.
[Contributing](CONTRIBUTING.md) · [Security reports](SECURITY.md) ·
[V0IDNETWORK](https://github.com/V0IDNETWORK)
