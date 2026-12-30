# VOID Core

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

Core owns reusable contracts and policy. KDE/Wayland, Binder, device paths,
systemd, screen sizes and pointer-only behavior belong in adapters or UI. Current
Core is Python using the standard library and theme data. Persistence requires a
filesystem; timezone validation requires packaged IANA tzdata on each platform.

## Source status and future boundaries

| Component | Current source behavior | Remaining work |
|---|---|---|
| Configuration | schema 1 validation, real timezone identifiers, atomic writes | future schema migrations/backups; Android settings adapter |
| Theme metadata | ten palettes and motion/refresh profiles | complete shell/icon/terminal propagation; mobile shells |
| Diagnostics/errors | validated envelopes/errors and local redacted events | system-wide adoption, translations and full recovery/report workflows |
| Read dispatch | injected adapter version/capability checks | more tested service families; no remote endpoint |
| Packages | separate Linux VPM CLI and package domains | common package API, mature rollback, Android catalog |
| Network/hardware | Linux adapter reads actual interfaces/routes/devices/metrics | configuration APIs and mobile adapters |
| Power | available Linux battery inventory | portable controls, thermals, priorities/deadlines and battery-aware policy |
| Notifications | architecture boundary | action/expiration contract and delivery adapters |
| Identity/security | architecture boundary | caller authorization, accounts and platform keystores |
| Updates/rollback | architecture boundary | verified recovery, snapshots and Android A/B OTA |
| App integration | bounded list of Linux application launches in UI | common intents, MIME/document grants and Android intents |
| Synchronization | architecture boundary | authenticated, opt-in cross-device services |

Source implementation is not runtime/hardware certification. See the
[desktop acceptance gates](../roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).

## Persistence, errors and privacy

Only a missing settings file silently selects defaults. Invalid JSON, unsupported
schemas and unknown/unavailable timezone identifiers raise clear validation errors
without changing the original file. Schema 1 does not implement migration from
another schema. A future migration must retain a backup, validate old/new fixtures,
write atomically and prove recovery. The UI must expose configuration failures.

[Envelopes](API_VERSIONING.md) reject malformed inputs before adapter calls.
Unavailable capabilities never become invented sensor values. Privileged actions
need narrow authorized helpers, never arbitrary command execution from QML. A UI
timeout is not proof of transaction success or rollback.

Events remain local. Redaction covers recognized credential keys, authorization
and cookie headers, and common secret forms. It is a fallback, not a guarantee
that arbitrary text is safe. Never collect private documents, keys, passwords or
environment dumps for diagnostics.

## Independence

The headless suite imports every Core module with UI and platform imports denied;
AST checks enforce dependency direction. Fake adapters test versions, capabilities
and failures without hardware, root or a display. Real adapter/GUI acceptance is
separate. Shared reuse across Desktop, Android, Linux Mobile and future Server or
Embedded editions is a goal requiring review, not a promise of zero modifications.
Do not build speculative mobile features that have no current desktop value.
