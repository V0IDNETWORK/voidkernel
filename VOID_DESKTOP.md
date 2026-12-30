# VOID Desktop

Owner: V0IDNETWORK. Development checkpoint: 2026-12-30.

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

VOID OS Desktop uses Linux LTS, an Arch-derived target root and Plasma/KWin on
Wayland. VOIDKERNEL remains an independent research kernel with its own software
framebuffer desktop. These are separate boot/runtime tracks.

## What exists

- The dedicated Linux root contains actual Plasma, KWin, Firefox, Konsole, Dolphin,
  Kate, system settings and selected developer/network/container packages.
- Original VOID Glass Control source provides System Pulse, NetScope inspection,
  Driver Center inspection, Package Studio, theme/profile selection, timezone
  preferences and local log/report access using real Linux data.
- Core contracts/settings/events are separate from Qt and Linux adapters. The
  read-service API exposes metadata and selected diagnostic operations.
- The research-kernel desktop has real PS/2 input, movable windows, RAMFS tools,
  diagnostic views and limited x64 PE launch support.

The Linux package root and offscreen QML render are not proof of a running guest
desktop. ISO boot, interactive Linux input, Firefox HTTPS, compositor behavior and
hardware acceptance must be recorded in the current QA run. A complete custom
shell, all requested applications, installer, snapshot/recovery and production
update channels are not finished.

## Build and launch

Follow [BUILD_GUIDE.md](BUILD_GUIDE.md) for prerequisites and separate artifacts.
After the Linux ISO has been built:

    python3 tools/run_linux.py --detach
    python3 tools/run_linux.py --firmware uefi --detach

Use --accel tcg if KVM is unavailable. The development live account is void with
password void-live; root is locked. Autologin and this known password are live-image
settings, not a production security configuration. No host disk is attached by
the launcher, and no installer is implemented by these commands.

The target root is /var/tmp/void-os/root.x86_64. Installation receipts and exact
versions are under build/linux/evidence. Do not count packages installed only on
WSL as VOID applications.

## Priorities

Complete actual Linux guest boot, applications and failure handling before adding
more advertised features. Keep laptops/PCs, stability, performance, driver evidence
and recovery first. Mobile remains future work with separate device gates.
See [desktop implementation plan](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md),
[architecture](docs/architecture/VOID_SYSTEM_ARCHITECTURE.md),
[GUI implementation](GUI_DESIGN.md), [compatibility](VOID_COMPATIBILITY.md) and
[QA report](VOID_QA_REPORT.md).
