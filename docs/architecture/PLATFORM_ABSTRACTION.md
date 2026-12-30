# Platform abstraction

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

UI calls Core through explicit contracts; Core receives an injected adapter and
never imports a concrete platform. Adapters expose platform ID, integer API major
version and capabilities. Current version 1 dispatch is in process and read-only;
it is not a daemon, Binder bridge or full system-management API.

| Domain | Desktop implementation/integration target | Future Android | Future Linux Mobile |
|---|---|---|---|
| Packages | separate VPM CLI, pacman/libalpm, isolated container APT | Android installer/catalog; isolated Linux tools | mobile distribution packages |
| Hardware | Linux sysfs inventory and bound-driver discovery | vendor HAL/Binder | device kernel/sysfs |
| Power | battery inventory now; UPower/control adapter later | Android power/thermal services | mobile power integration |
| Network | interface/route/DNS reads now; explicit configuration API later | Connectivity/Telephony APIs | NetworkManager/ModemManager |
| Audio | PipeWire/WirePlumber integration | Android audio HAL | PipeWire |
| Security | Linux LSM/namespaces/least privilege | SELinux, sandbox, Verified Boot | Linux security/device boot |
| Display | Qt desktop, KWin/Wayland | Android compositor/native launcher | evaluated mobile compositor/shell |

Entries describe implementation choices or targets, not certified device support.
Distinguish unavailable, permission denied, unsupported and not verified. A bound
driver is not proof a device works; missing hardware is not a zero-valued sensor.
Preserve command failures in adapter results.

Window management never becomes a Core dependency. Touch, keyboard and pointer
are UI capabilities; layouts adapt to space and input. Future battery-aware work
policy can accept battery/thermal state, priority and deadlines while retaining
the platform power manager. No mobile scheduler/HAL is being built in this phase.

Adapters own privileges and data conversion. Desktop package databases, service
managers and drivers do not become Android services. Keep separate phone images,
source configurations and recovery paths.

Validation includes denied imports, fake adapters, incompatible versions, missing
capabilities and permission failures, followed by actual guest integration. QEMU
cannot validate phone modems/cameras, battery drain or proprietary GPU behavior.
See [API rules](API_VERSIONING.md), [Core status](VOID_CORE.md) and the
[desktop implementation plan](../roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).
