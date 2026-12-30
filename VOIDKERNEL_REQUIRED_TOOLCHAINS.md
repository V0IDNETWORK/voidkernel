# Required toolchains and actual environment

Host: Windows + existing Ubuntu 26.04 LTS WSL2, kernel
`6.18.33.2-microsoft-standard-WSL2`. Package list: [host-packages.tsv](docs/toolchain/host-packages.tsv).
No native Windows MinGW fallback is permitted for kernel ELF builds.

| Category | Actual tools | Validated use / limit |
|---|---|---|
| Agent Skills | dwarf-expert, variant-analysis; existing local skills | Codex 0.180.0 discovery verified |
| Cross toolchain | Clang/LLD/LLVM 21.1.8, explicit `x86_64-none-elf` and `aarch64-none-elf` | Both architectures compile/link; no target libc required |
| Independent compiler | Linux GCC 15.2, GNU binutils 2.46 | Freestanding x86 ELF validation, not a native SDK port |
| Assemblers/linkers | NASM 3.01; Clang integrated AArch64 assembler; LLD/GNU ld | Separate C/assembly object paths; no missing symbols |
| Cross binary tools | ARM64 and RISC-V binutils 2.46; LLVM objdump/readelf | Can inspect targets; RISC-V had no kernel port in the December 29 snapshot; see the December 30 local review |
| Debuggers | GDB/GDB-multiarch 17.1, LLDB 21.1.8 | Symbol inspection/architecture tooling; QEMU GDB port loopback only |
| Emulators | QEMU system x86_64, ARM64 and RISC-V 64 10.2.1 | TCG BIOS/UEFI/virt/OpenSBI; no KVM or physical-hardware validation |
| Firmware/image tools | OVMF 2025.11, GRUB 2.14, xorriso 1.5.6, mtools | Headless OVMF pflash vars copied per run; no Secure Boot setup |
| Test/analysis packages | Python 3.14, pytest 9.0.2, compiler-rt, cppcheck 2.19, shellcheck 0.11 | Host sanitizers, libFuzzer, static checks; pytest available for future suites |
| Profiling/tracing | llvm-cov/profdata, GNU gprof, strace | Host coverage/trace tooling; no kernel scheduler/PMU benchmark yet |
| Device descriptions | dtc 1.7.2 | Installed for ARM DTB investigation; full FDT reader still pending |
| External applications | Ghidra/IDA/Binary Ninja not installed | Not needed for present source/ELF checks; separate future dependency review |
| MCP integrations | No new integrations installed | Existing unrelated MCP tools do not provide kernel debugging |

Reproduce inside Ubuntu/WSL:

```sh
sudo apt-get install clang lld llvm libclang-rt-dev gcc make nasm \
  grub-pc-bin grub-efi-amd64-bin grub-common xorriso mtools ovmf \
  qemu-system-x86 qemu-system-arm qemu-system-riscv gdb gdb-multiarch lldb strace \
  cppcheck shellcheck device-tree-compiler python3-pytest \
  binutils-aarch64-linux-gnu binutils-riscv64-linux-gnu
make check
make -j2 all prototypes
make test
make TOOLCHAIN=gcc BUILD_DIR=build/gcc -j2 all prototypes
```

Package versions vary by distribution; the TSV records this actual install.
Use `libclang-rt-21-dev` if the installed compiler version requires that
specific runtime package. This session used distro repositories rather than
running the legacy GCC 13.2/binutils 2.41 downloader with unverified archives.

`scripts/cross_compiler.sh` remains a legacy source-build utility and is not
the supported default. It needs authenticated pinned source checks before
use. Clang's target-aware toolchain already supplies an actual cross compiler;
no custom compiler or new systems language was created.

Linux perf hardware-counter collection was not configured: a WSL kernel/PMU
must expose the appropriate facilities. No root/PMU policy reduction or
invented performance result substitutes for that limitation. GPU drivers,
flash/debug probes, phone vendor tools and native runtime ports are later
device-specific installations.
