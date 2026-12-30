# VOIDKERNEL project mandate

Consolidated from the user's full fourteen-phase engineering request,
2026-12-29. This preserves requirements as project policy; it is not a claim
that the long-term system is already built. Original repeated prompt prose
has been condensed without changing the architecture priorities.

1. Investigate every source/doc/config/build/test first; separate real code,
   mocks, prototypes and concepts. Build/test the baseline and audit security,
   undefined behavior, concurrency, ownership and deadlocks. Publish current,
   source, architecture, security and debt reports.
2. Research monolithic/modular, microkernel, hybrid, exokernel, nanokernel,
   multikernel and unikernel alternatives using evidence across performance,
   isolation, reliability, maintainability, hardware, scale and complexity.
3. Specify and incrementally engineer boot/UEFI/BIOS, physical/virtual memory,
   heap/protection/reclaim/COW/NUMA, CPUs/threads/processes/scheduling/locks,
   interrupts/APIC/GIC/timers/PCI/ACPI/DMA, block storage/VFS/FAT/ext2,
   Ethernet/IP/ARP/ICMP/UDP/TCP/DNS/DHCP/TLS/routing/firewall, capabilities/
   identity/keys/audit/secure boot/sandboxing, core services and tested drivers.
4. Build native CRT/libc/syscalls/process execution, init, shell/utilities,
   environment/configuration/users/permissions/IPC/services/packages. Evaluate
   a justified POSIX subset without assuming Linux binary compatibility.
5. Establish cross compilers/assemblers/linkers/ELF/debug tools and reproducible
   SDK before considering a custom language/compiler. Evaluate C/C++/Rust/
   assembly/LLVM/GCC and hosted-language runtime dependencies.
6. Treat x86_64 and ARM64 as independent primary architectures with a common
   HAL. Research RISC-V64, ARM32 and x86-32 separately; each needs its own
   boot, privilege, IRQ, memory, context, atomics, timer and ABI contract.
7. Build reproducible QEMU/UEFI/GDB/serial/monitor infrastructure with unit,
   integration, stress, memory, fault, fuzz, static-analysis/sanitizer and CI
   evidence. Physical hardware must not be required for ordinary development.
8. Keep framebuffer/display server/compositor/window manager/input/GPU/fonts/
   toolkit/desktop/terminal/launcher/accessibility/themes modular. Correctness
   and protection precede visual features.
9. Optional local AI/inference, diagnostics, natural language commands, log
   analysis, resource monitoring and developer assistance operate through
   strict rights and explicit authorization for sensitive actions. Never
   grant unrestricted kernel privileges to a model or assistant.
10. Document APIs, ownership, errors, source boundaries, coding/test/release
    standards, dependency review and the eight distinct status gates.
11. Work incrementally: research, inspect, specify, implement the minimum
    correct feature, test/build/QEMU/regress, document limits and integrate.
    Preserve verified behavior; never count mock behavior as real hardware.
12. Maintain the requested docs hierarchy, master reports, versioned and
    per-feature specifications with files/tasks/dependencies/security/tests/
    acceptance/failures/rollback. Perform actual engineering, not documents only.
13. One cross-device platform must cover desktop/laptop/workstation/mini PC/
    tablet/smartphone and suitable embedded devices. Mobile is mandatory in
    HAL, drivers, power/thermal/battery, touch/gestures/keyboard, lifecycle/
    notifications/background work, permissions/sandbox, cameras/sensors/
    GNSS/radios/modem, USB-C/OTG, encryption/recovery/OTA and applications.
    Use a model-specific hardware database and separate x86/ARM VM, board,
    tablet and phone tests. ARM64 support alone is not phone compatibility.
14. Target 2 GiB low-end devices and scale to workstations; aim for a measured
    256–512 MiB minimal idle system where practical. Benchmark RAM/boot/app
    startup/syscall/context/IPC/storage/network/scheduler/graphics/energy
    independently. Make Core/Desktop/Developer/Security/Creator/Gaming/Mobile
    removable profiles of one platform. Research native/ELF/PE/Linux/Windows/
    Android/Wasm/JVM/.NET/scripts and CPU translation honestly, plus developer,
    everyday, creative, gaming, accessibility and Persian/RTL workflows.

The user also requested reviewed Agent Skills and real toolchains: verify
provenance, complete selected SKILL.md/dependencies/scripts, compatibility,
maintenance, overlap and unsafe instructions; install only suitable candidates
with supported mechanisms; keep skills/packages/toolchains/apps/MCP distinct;
verify actual Codex discovery. Cryptographic work in this session is limited
to defensive integration/implementation/correctness/security-proof work.

Implementation priority: preserve and repair the current kernel; reliable
x86 QEMU+UEFI; shared architecture-neutral contracts; ARM64 parity; shared
services and mobile driver/power interfaces; touch environment; named
physical hardware; incremental expansion. No universal compatibility or
production readiness is implied by the product vision.
