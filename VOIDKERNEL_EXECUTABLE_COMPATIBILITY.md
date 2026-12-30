# Executable and ecosystem compatibility

Current native application execution: none. `kernel/elf.c` is an unsafe
prototype excluded from the boot link. No ELF, PE or script execution claim
follows from its header definitions.

| Ecosystem | Format alone supplies | Additional requirements / current status |
|---|---|---|
| Native ELF static / PIE | Segments, machine, entry, relocations | Native ABI, protected VM, loader/CRT, libc; designed |
| Shared ELF libraries | Dynamic metadata | Symbol/version/TLS/relocation rules, dependency trust; research |
| Linux binaries | ELF container | Linux syscalls/errno/signals/threading/futexes/proc/devices and loader/libc ABI; research |
| PE32 / PE32+ Windows | Sections/imports/machine | Windows APIs, services, registry, loader, threading, graphics; research |
| Android APK | Package/DEX/native libraries | ART, Binder, framework services, bionic/JNI, permissions and display/audio; research |
| WebAssembly/WASI | Validatable module | Runtime, explicit imports/capabilities and versioned WASI; research |
| Java / .NET | Managed bytecode/metadata | JVM/CLR ports, GC, JIT policy, threads, native interop; research |
| Python / JS / scripts | Source/shebang | Interpreters and standard/native modules; research |
| Other CPU ISA | Machine code for another CPU | CPU emulation/translation plus the original OS ABI; research |

Wine addresses Windows APIs; it does not make arbitrary Windows drivers
native. Proton combines additional game compatibility components and expects
a Linux environment. FEX and Box64 translate x86 code on ARM64 Linux and
depend on host services; they are not drop-in cross-platform loaders. Full
system QEMU can host another OS after a native port, but that is virtualization/
emulation with separate memory/latency budgets. Containers share a kernel ABI
and do not translate foreign syscalls or CPU instructions.

Recognition policy checks magic, bounds, architecture, endianness, ABI,
dependencies and package provenance. Unknown/mismatched inputs produce an
actionable diagnostic, never a fall-through privileged execution attempt.
Success is a tested application/workload matrix, not a list of file suffixes.

See [execution framework](VOIDKERNEL_APPLICATION_RUNTIME.md) and primary
[Wine/Proton/FEX/Box64/WASI sources](docs/research/SOURCES.md).
