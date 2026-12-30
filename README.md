# VOIDKERNEL

An independently engineered operating-system project by **V0IDNETWORK**,
developed with AI assistance. The destination is one secure, efficient
platform for desktop, laptop, tablet and smartphone experiences.

The current deliverable is a tested bootstrap foundation, not a complete OS.
x86_64 boots in QEMU through BIOS and UEFI/GRUB; an independent ARM64 QEMU
virt image reaches serial boot, and RISC-V 64 boots through OpenSBI on QEMU virt.
There is no verified physical device, user
application runtime, persistent filesystem, network stack or graphical system.

## Build and verify

Use Linux or Ubuntu under WSL. Install packages listed in
[required toolchains](VOIDKERNEL_REQUIRED_TOOLCHAINS.md). LLVM bare-metal
cross targets are the default; GNU C17 is explicit. MinGW is not a kernel
cross compiler.

```sh
make check
make -j2 all prototypes
make ARCH=aarch64 all
make ARCH=riscv64 all
make test
make static-analysis
make fuzz
```

`make run` opens the PC guest; `make run-uefi` uses separate OVMF pflash
code/variables; `make ARCH=aarch64 run` starts the ARM64 raw image. Use
`make debug` for a paused PC with GDB bound to 127.0.0.1:1234.

```sh
make TOOLCHAIN=gcc BUILD_DIR=build/gcc -j2 all prototypes
make ARCH=aarch64 all
python3 tests/boot_test.py --memory 2G
python3 tests/boot_test.py --firmware uefi --memory 2G
```

Artifacts: `build/x86_64/voidkernel.elf`, `.iso`, `.map`;
`build/aarch64/voidkernel.elf` and `.bin`; RISC-V under `build/riscv64/`; logs/JSON in
`build/test-results/`. `make clean` removes only the current architecture
build directory, preserving local audit/research records.

## Windows local build and run

```powershell
.\Build-VOIDKERNEL.cmd -Validate
.\Run-VOIDKERNEL.cmd
```

Ubuntu/WSL builds all three implemented architectures on your computer.
The default run opens the x86_64 QEMU window; ARM64/RISC-V use serial consoles.
[Commands and architecture limits](docs/testing/LOCAL_BUILD.md).

## Verified scope

- PC serial boot, GDT/IDT foundation, breakpoint return, PIT progress,
  QMP-injected PS/2 echo, bounded boot-data parsing and frame allocation.
- Host parser/allocator/string/format regressions under GCC and Clang
  ASan/UBSan, seeded parser fuzzing, and explicit BIOS/UEFI/ARM boot assertions.
- ARM64 image entry, BSS/stack, EL report, PL011 and DTB header check.
- RISC-V 64 single-hart S-mode entry via OpenSBI, BSS/stack, NS16550, DTB header and idle.

The PC PMM is temporarily capped below 1 GiB; booting a 2 GiB VM does not mean
all memory is usable. PC identity mappings are still supervisor RWX, including
null. User/syscall/ELF/scheduler/VFS/network/framebuffer prototypes compile
separately and are excluded from the trusted boot link pending their gates.

## Engineering documents

Start with [current state](VOIDKERNEL_CURRENT_STATE.md),
[source audit](VOIDKERNEL_SOURCE_AUDIT.md),
[architecture](VOIDKERNEL_MASTER_ARCHITECTURE.md),
[security audit](VOIDKERNEL_SECURITY_AUDIT.md),
[verification](docs/testing/VERIFICATION.md) and
[development roadmap](VOIDKERNEL_DEVELOPMENT_ROADMAP.md).
The [documentation index](docs/README.md) covers mobile, hardware, performance,
application compatibility, profiles, skills and all implementation specs.

The original 2025–2026 roadmap dates and checked feature lists did not establish
verification. They are superseded by the explicit evidence/status records.
The workspace was originally supplied without Git metadata. Existing upstream
history is preserved when publishing this local build. Local original-source
recovery material is under `build/audit/`; new results are recorded in
[the local review](docs/testing/LOCAL_BUILD_2026-12-30.md).

MIT-licensed source: [LICENSE](LICENSE).
Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).
Security reports: [SECURITY.md](SECURITY.md).
Project author: [V0IDNETWORK](https://github.com/V0IDNETWORK).
