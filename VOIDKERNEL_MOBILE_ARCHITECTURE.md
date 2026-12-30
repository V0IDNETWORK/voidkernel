# Mobile architecture

Status: designed. ARM64 QEMU serial bring-up exists; no smartphone hardware
or touch UI is implemented. Mobile is a required product direction sharing
the same core/ABI, not an x86 desktop port with a small-screen skin.

The platform layer models SoC buses, MMIO ranges, IRQ domains, clocks,
regulators, reset lines, DMA domains, reserved memory and power dependencies.
Device Tree and ACPI are discovery adapters producing a common device graph;
board quirks remain in a board package. GIC, PSCI and generic timer belong
to the ARM platform foundation. No common driver may assume PCI or I/O ports.

Mobile services include a power manager, thermal governor, compositor/input
router, application lifecycle manager, notification broker, radio/modem
broker, location/sensor service, keystore and update/recovery service.
Foreground interactions receive latency budgets; background jobs use bounded
scheduled windows, revocable wake locks and resource quotas. Thermal safety
overrides user performance settings. Frequency policy requests operating
points through a platform interface; it cannot assume one CPU clock domain.

Touch enters through a device-independent timestamped contact stream with
IDs, coordinates, pressure/tool type and cancellation. The input service
handles calibration, gestures, focus and trusted lock-screen routing. The
compositor handles rotation, density, safe areas, split screen and external
displays. Virtual keyboard and accessibility services are separate clients
with tightly scoped input access. Persian/RTL shaping and bidirectional text
are requirements of the toolkit and text stack, not VGA console features.

Modem, Wi-Fi/Bluetooth, camera, microphone and location are independent
permission boundaries. Sensor subscriptions have rate limits and background
policies; apps do not map device MMIO or modem firmware. Audio/video buffers
are shareable handles with lifetime and synchronization fences.

Recovery must work independently of the main UI and support authenticated
updates, power-loss-safe activation and documented rollback. Device encryption
requires a validated storage path, entropy, key lifecycle and recovery policy.
No field above is claimed implemented by ARM64 instruction-set support.

See [ARM64 support](VOIDKERNEL_ARM64_SUPPORT.md), [mobile security](VOIDKERNEL_MOBILE_SECURITY.md),
and [power/mobile specification](docs/roadmap/specs/power-mobile.md).
