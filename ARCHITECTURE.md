# Architecture entry point

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

There are two independent execution tracks:

- VOIDKERNEL is the research kernel. x86_64 has a software framebuffer desktop,
  RAMFS and limited Ring 3 x64 PE isolation. ARM64/RISC-V have separately tested
  QEMU serial/DTB/memory/interrupt foundations; they do not have desktop parity.
- VOID OS Desktop uses Linux LTS and an Arch-derived userland for actual Linux
  applications, with Plasma/KWin/Wayland and VOID Qt/QML tools. Target packages are
  installed; final ISO, guest application and hardware acceptance remain pending.

The Linux desktop does not run on the research kernel. Containers isolate Linux
userlands rather than emulate a missing kernel ABI. Keep Ubuntu/Kali package
roots, keyrings and databases separate from the native Arch root. Curated VOID
release channels require a separate signing/promotion infrastructure.

Shared Core policy/contracts remain independent of Qt, KDE, Wayland, desktop
screen dimensions and concrete hardware. Platform adapters provide versioned
capabilities and errors; desktop window management belongs in the UI. Current
version 1 dispatch is a small in-process read service, not every planned subsystem.

The accepted architecture is in
[VOID system architecture](docs/architecture/VOID_SYSTEM_ARCHITECTURE.md),
[VOID Core](docs/architecture/VOID_CORE.md),
[platform abstraction](docs/architecture/PLATFORM_ABSTRACTION.md) and
[API versioning](docs/architecture/API_VERSIONING.md).
See the [desktop implementation plan](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md)
for evidence and release gates, and the
[mobile roadmap](docs/roadmap/VOID_MOBILE_ROADMAP.md) for future device work.

Earlier research decisions and audits are preserved in
[master architecture](VOIDKERNEL_MASTER_ARCHITECTURE.md),
[kernel design](VOIDKERNEL_KERNEL_DESIGN.md) and
[architecture audit](VOIDKERNEL_ARCHITECTURE_AUDIT.md).
Their earlier no-GUI/no-user-isolation checkpoint does not describe all current
source. Current source changes still require a complete fresh regression before
an expanded release.
