# VOID API versioning

> VOID OS is Desktop-first today, but Mobile-ready by architecture from day one.

## Version 1: implemented boundary

Current API is an in-process Python envelope and a small read-service dispatcher.
It does not publish a network endpoint or Android Binder service. VPM transactions
and Linux-specific commands retain separate entry points while shared APIs grow.

Requests contain api_version (actual integer major), request_id, operation and an
optional parameters object. Version 1 rejects boolean/floating-point versions,
blank/control-character identifiers and non-object parameters. Request identifiers
and operations have an 80-character limit. Additional optional envelope fields
remain compatible. Unknown major versions fail before adapter calls.

Success results contain api_version, request_id, ok=true and data. Failures contain
api_version, request_id, ok=false and error, with id, code, severity, component,
description and recovery_status. Severity is INFO, WARNING, ERROR, CRITICAL or
FATAL. Results cannot contain both data and an error. Capability metadata belongs
in the adapter-description response rather than every generic envelope.

| Registered operation | Capability | Behavior |
|---|---|---|
| system.capabilities | adapter metadata | platform ID, API major and available capabilities |
| system.snapshot | metrics | read current system measurements |
| network.inspect | interfaces | read interface/route/DNS diagnostics |
| hardware.inspect | hardware | read current device inventory |

Current read operations accept no parameters. Unknown operations, unavailable
capabilities and adapter failures return error envelopes. Malformed envelopes are
rejected with ValueError before dispatch. There is no generic method invocation
or arbitrary command execution. Configuration, packages, identity, notifications,
update/rollback and synchronization need their own tested APIs before activation.

Use UTC ISO 8601 for trustworthy wall-clock events and monotonic durations for
measurements. Make package architecture/source and device identity explicit when
their API families arrive. Never serialize credentials, private files or arbitrary
environment values.

## Compatibility and migration

- Incompatible schema or semantic changes increment the major version.
- Optional additive fields preserve old readers; never repurpose an existing field.
- Validate parameters, capabilities and caller authorization before side effects.
- Settings have a separate schema version. Current schema 1 rejects other versions
  and preserves the original file; migrations are not implemented.
- Future migrations require a backup, validated old/new fixtures, atomic write and
  tested recovery. Do not silently reset an unknown configuration.
- Long transactions need IDs and observable states. UI timeouts do not prove
  cancellation, rollback or completion.
- Document deprecations and compatibility tests before removing behavior.

Tests cover invalid/unknown versions, missing fields, capability rejection,
headless imports, fake-adapter failures and invalid settings preservation. These
unit tests do not certify Linux guest integration or any mobile device. See
[Core](VOID_CORE.md) and the
[desktop implementation plan](../roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md).
