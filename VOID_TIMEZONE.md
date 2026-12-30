# VOID time and timezone infrastructure

## Implemented source and installed data

The Linux target contains IANA tzdata; the package inventory recorded 2026f-1 on
2026-12-30. Python zoneinfo uses the installed database rather than fixed UTC
 offsets. Core preferences validate actual zone identifiers and reject unknown
zones or unavailable data. The database must be packaged on future platforms too.

VOID Time provides a searchable list of available identifiers and a clock in the
selected zone, with 12-hour/24-hour display. The preference currently affects VOID
Glass Control, not the system-wide Plasma timezone. Target configuration selects
Asia/Tehran for the system localtime using the named database entry.

Settings are schema 1, privately stored and atomically written. Invalid/corrupt or
unsupported settings are preserved and reported; they are not silently overwritten
with defaults. This mechanism is not an implemented migration from another schema.

## Verification

The headless Core suite:

- Resolves every identifier returned by the installed zoneinfo database at a
  defined UTC instant; the suite requires a complete dataset with more than 400 IDs.
- Verifies different winter/summer offsets for Europe/Paris and no 2026 seasonal
  offset change for Asia/Tehran.
- Rejects traversal/unknown identifiers and preserves invalid settings files.

These checks passed locally; they are not exhaustive historical/DST-transition or
mobile time tests. Historical/future rules come from the maintained database.
Gap/fold boundaries, conversions across selected historical dates, clock changes
and guest synchronization require expanded acceptance.

Read actual state inside the running guest:

    timedatectl status
    chronyc tracking
    chronyc sources

chronyd is enabled by target configuration. Its presence or enabled unit does not
prove NTP synchronization; retain actual reachability/offset evidence. Update time
rules through signed full-system updates, for example sudo vpm upgrade --source
arch, rather than storing permanent offsets or intentionally performing partial
Arch upgrades.

## Planned features

Multiple world clocks, country/city selection, automatic timezone discovery,
calendar integration, manual system clock changes and a complete time conversion
UI remain planned. They must use permissions and current tzdata, and must not
replace verified system time with fabricated values.

See [Core](docs/architecture/VOID_CORE.md), [API rules](docs/architecture/API_VERSIONING.md),
[desktop gates](docs/roadmap/VOID_DESKTOP_IMPLEMENTATION_PLAN.md) and
[QA report](VOID_QA_REPORT.md).
