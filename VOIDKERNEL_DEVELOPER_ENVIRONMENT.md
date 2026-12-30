# Developer environment

Status: host engineering tools installed; native VOIDKERNEL developer
environment is research/design. WSL tools are not self-hosted OS features.

The initial SDK consists of cross-compiler target configuration, linker
scripts, syscall/IPC headers, CRT startup, minimal libc, packaging manifest,
QEMU profiles, GDB symbols and reproducible test tools. Before a custom
compiler, define executable ABI, TLS, exceptions/unwinding, atomics, stack
alignment, debug info and runtime allocation.

Port order: native shell/terminal and core utilities; libc/POSIX subset;
make/Ninja/CMake and Git; Clang/LLVM or GCC, assembler/linker/GDB/LLDB; SSH and
remote development; Python and basic language tooling; then Rust, Go, JVM,
JavaScript/TypeScript, .NET, Dart/Flutter and Kotlin as their runtime needs
are satisfied. Support for a language means compiling/running/debugging real
programs with test suites, not recognizing its filename.

Git integration, IDE protocols, API clients, database tools, protocol
diagnostics, profiling and package/build caches live in optional Developer
packages. They use ordinary user permissions. Containers require namespaces,
resource limits, compatible host ABI and filesystem semantics; a tar extractor
is not a container runtime. Virtualization requires its own CPU/IOMMU/security
architecture and cannot be assumed from QEMU running on the host.

The supplied Retrofit skill is for Kotlin/Android HTTP clients. No Kotlin or
Android application exists in this repository, so no Retrofit dependency was
added to the kernel or native network design. The frontend skill is retained
for the future experience/toolkit phase; this increment creates no GUI.

Current host commands and versions: [toolchain inventory](VOIDKERNEL_REQUIRED_TOOLCHAINS.md).
