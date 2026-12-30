# VOID Mobile: official future roadmap

Decision accepted 2026-12-30. Owner: V0IDNETWORK. Current priority: Desktop First.
Strategy: one ecosystem, separate platform implementations.

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

## Current priority

Stabilize laptops, desktop PCs and workstations: VOID GLASS, VPM, drivers, services,
security, measured performance, recovery and real applications. The
[desktop implementation plan](VOID_DESKTOP_IMPLEMENTATION_PLAN.md) governs current
work. Mobile image builds, unlocking and flashing are outside this phase. Prepare
reusable boundaries only where they serve current desktop value; do not divert
resources into speculative mobile services.

## Shared Core and separate platforms

Shared boundaries cover settings, theme metadata, diagnostics, logging, security,
accounts/identity, synchronization, notifications, application APIs, package
catalog/update APIs and hardware abstraction. [Core status](../architecture/VOID_CORE.md)
distinguishes implemented modules from future services.

Keep KDE, floating windows, desktop dimensions and input assumptions outside Core.
Use versioned APIs, testable adapters and explicit capability errors. Adapters own
power, network, hardware, storage and identity integration. Shared contracts do not
mean shared vendor drivers, a universal image or zero future Core modifications.

Android first: AOSP, exact matching device trees/vendor components, Android
HAL/Binder, SELinux, Verified Boot and Android power/telephony. Never substitute
Plasma Mobile directly for Android system UI. Evaluate compatible LineageOS trees
only after verifying exact hardware identity and source provenance.

Linux Mobile second: independently evaluate Linux/postmarketOS device support,
a native mobile shell such as Plasma Mobile, Wayland, PipeWire, NetworkManager,
ModemManager and BlueZ. Android success does not establish Linux Mobile support.
Qt/QML or Flutter for shared UI assets needs performance/accessibility evaluation;
each platform retains its native shell and integration.

Rust may be evaluated for future Core services, C/C++ for platform integration and
Rust/Go for backend services. These choices do not require rewriting the current
working desktop implementation before there is a demonstrated need.

## Reference devices

| Device | Priority | Present state | Identity gate |
|---|---|---|---|
| Xiaomi Redmi Note 9 | primary Android reference | not built; no physical tests | exact non-Pro/non-9S model, region, board, SoC and codename |
| Xiaomi POCO M3 | secondary Android reference | not built; no physical tests | exclude M3 Pro 5G; verify exact regional model and board |

Retain [separate matrices](../mobile/DEVICE_COMPATIBILITY.md),
[Redmi Note 9](../mobile/REDMI_NOTE_9.md) and [POCO M3](../mobile/POCO_M3.md)
configurations, build targets and evidence. Physical regional identities,
bootloader states, stock kernels and matching device trees remain unverified.
These are development targets, not supported products.

## Phases and acceptance gates

1. Desktop stabilization: complete current boot, application and recovery gates;
   validate Core modularity and contracts.
2. Mobile foundation: approve APIs, security/power boundaries, exact device/source
   inventory, stock backups and verified recovery. Keep Desktop isolated.
3. Primary Android prototype: build a separate Redmi Note 9 image and verify boot,
   display, touch and networking on its authorized physical device.
4. Secondary Android prototype: independently build/test POCO M3 with its own
   vendor components, configuration and recovery path.
5. Hardware integration: test modem, calls/SMS/data/VoLTE, cameras, audio, sensors,
   GPS, NFC where present, biometrics, USB OTG, Wi-Fi/Bluetooth, battery, charging,
   thermals, encryption, SELinux, Verified Boot, OTA and rollback on each phone.
6. Applications and comparison: prove actual mobile app execution, touch-first
   navigation, gestures, accessible controls and battery-aware animation; compare
   stability, consumption and performance with measured evidence.
7. Linux Mobile: independently assess and bring up compatible devices. Do not infer
   Linux kernel/HAL support from Android boot results.
8. Ecosystem: validate authenticated, opt-in integration with Desktop and future
   Server for accounts/settings/apps without coupling release cycles.

VPM must never mix Arch/Ubuntu/Kali into Android's system root. Linux tools require
an explicitly isolated compatible runtime, not merely an application icon.

## Recovery and reporting

Follow [recovery prerequisites](../mobile/FLASHING_AND_RECOVERY.md). Preserve verified
stock firmware and authorized backups. No destructive unlock, wipe, partition write
or flash without separate explicit authorization and a verified restoration path.
Never flash unverified images.

OTA/rollback, encryption, SELinux, Verified Boot and power management are release
requirements; appearance must not weaken security or battery life. Only real phone
tests establish hardware support. Keep QEMU/emulator evidence separate and exclude
IMEI, serials, accounts and personal partitions from public reports. Unknown
prerequisites keep that device gate pending.
