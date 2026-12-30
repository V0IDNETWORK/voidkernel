# Development roadmap

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

1. **Now: VOID Desktop.** Stabilize laptops, PCs and workstations, Linux image boot,
   VOID GLASS, VPM, drivers, services, applications, security and recovery. Preserve
   the separate research kernel and rerun its multi-architecture regression.
2. **Alongside current work: Core boundaries.** Keep configuration, diagnostics,
   themes and service APIs independent of desktop UI. Add only abstractions that
   serve current desktop use; retain version/capability and headless tests.
3. **Future: Android prototype.** After an explicit entry review, verify exact
   Redmi Note 9 identity/recovery and build a separate AOSP-based test image;
   independently repeat for POCO M3. Neither device is currently supported.
4. **Future: hardware integration and comparison.** Verify modem, calls, sensors,
   cameras, battery, security, OTA and recovery on physical devices.
5. **Later: Linux Mobile and ecosystem.** Evaluate compatible native Linux devices
   independently, then authenticated opt-in integration with Desktop/Server.

Current acceptance evidence and pending gates are in the
[desktop implementation plan](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).
The [official mobile roadmap](docs/roadmap/VOID_MOBILE_ROADMAP.md) retains separate
reference devices, platform boundaries and recovery requirements. No mobile image
builds, unlocking or flashing belong to the current Desktop-first phase.

Earlier calendar dates did not establish completion. The research
[development roadmap](VOIDKERNEL_DEVELOPMENT_ROADMAP.md) and
[implementation specifications](docs/roadmap/specs/README.md) remain background
requirements, not a claim of delivered features or priority over Desktop.
