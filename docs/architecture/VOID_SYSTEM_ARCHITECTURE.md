# VOID system architecture

Status: accepted architecture, 2026-12-30. Owner: V0IDNETWORK.

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

Current priorities are laptops, desktop PCs and workstations, hardware diversity,
stability, security, measured performance, recovery and real applications. VOID
GLASS, VPM, drivers and desktop services remain active work. Mobile images and
flashing are outside this phase.

## Product tracks

- VOID OS Desktop: Arch-derived Linux, Linux LTS default, Plasma/KWin and Wayland,
  with VOID Qt/QML tools. Resolve signed packages and record exact build versions.
- VOIDKERNEL: preserved independent kernel research, native framebuffer desktop,
  RAMFS and limited x64 PE runtime. It is not a Linux ABI implementation.
- Future Android: AOSP, Android HAL/Binder, SELinux, Verified Boot and vendor support.
- Future Linux Mobile: independently evaluated Linux/postmarketOS device support
  and a native mobile shell such as Plasma Mobile.
- Future Server/Embedded: reuse service contracts where requirements fit.

No single image, kernel, device tree or driver set works on every platform. The
Linux desktop is a separate bootable product track, not Linux running on the
research kernel. Containers cannot supply a missing kernel ABI.

## Boundaries

| Layer | Responsibility | Dependency rule |
|---|---|---|
| VOID Core | configuration, theme data, errors/events and read-service dispatch | no Qt/KDE/display/platform imports |
| Platform adapters | actual hardware, network, time, package and power integration | explicit version, capabilities and errors |
| Desktop services | Linux/systemd, pacman/libalpm, NetworkManager, journal, portals | Linux-specific implementation |
| VOID UI | responsive QML, themes, windows and input | Core results; display behavior remains outside Core |
| Device integration | kernel, firmware, HAL, boot and recovery | separate per platform and physical device |

Current shared code is a small Python package. Version 1 dispatch is in process;
the Qt desktop bridges it to a Linux adapter. VPM transactions still have a
separate Linux CLI. Envelopes do not mean every subsystem already has a service
API. See [Core status](VOID_CORE.md) and [API versioning](API_VERSIONING.md).

Keep abstractions small and driven by current desktop features. Identity, sync,
notifications, power controls and update boundaries remain independent of KDE,
Wayland, screen dimensions and desktop-only input. Rust may be evaluated for
future services without requiring a speculative rewrite of working desktop code.

## Trust and validation

Arch packages retain upstream provenance and required package signatures. Curated
VOID Testing, Stable and Security need independent keys, reviewed metadata and
promotion evidence before being advertised as deployed channels. The development
root using upstream packages does not establish those channels.
Ubuntu/Kali retain separate roots, package databases, APT configuration and keyrings.
Never mix DEB/Kali/Arch repositories in one root. Community sources stay disabled
until reviewed; Flatpak is a separate trust domain.

Core dispatch is not a privileged command runner. Mutations need narrow authorized
helpers. Reports remain local by default and must not collect credentials/private
files; defensive redaction does not justify arbitrary collection.

Headless Core tests, fake-adapter tests and real guest acceptance are separate.
See the [desktop implementation plan](../roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).
QEMU proves only emulated hardware. Physical Wi-Fi, Bluetooth, GPU, battery,
suspend, Secure Boot and proprietary drivers require device tests. No mobile
capability is certified; retain the [mobile roadmap](../roadmap/VOID_MOBILE_ROADMAP.md).
