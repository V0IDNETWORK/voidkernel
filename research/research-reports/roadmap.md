# Research-to-implementation roadmap

Date: 2027-01-01. Initial ten-source cycle only.

Continuation: Center source, native lifecycle and capacity checks now have
implementation and bounded runtime evidence. See `../../reports/VOID_OS_APP_CENTER_REPORT.md`
and `../../reports/VOID_OS_ISO_BUILD_REPORT.md`. The original roadmap below is
historical context. Next critical dependencies are safe storage, actual GNOME/
privacy profile resolution, staging and final boot/install/restore tests.

## P0: Integrity and publication

Land checker regressions, reject obsolete evidence and validate registry in CI.
Resolve low host disk space without deleting evidence or starting a large rebuild.
Review staging prerequisites: `void_apps/center.py` was absent during inspection
although the launcher map requires it. Identify exact package/source inputs.
Acceptance requires clean inventories, tests, signed final artifacts and no blockers.

## P1: Boot, GNOME and installer

Verify actual GDM login, schemas and installed-account authentication. Exercise
BIOS/UEFI install, restore and first boot. Evaluate exact Calamares modules and
licenses before adoption. Test manual partitioning/encryption rather than inferring
support from available libraries.

## P1: Hardware and trust

Study kernel, fwupd/LVFS, Mesa, NetworkManager, BlueZ and portals. Record device IDs,
drivers and operations actually tested. Establish package snapshots, backend
provenance, permissions and supply-chain review.

## P2: Privacy, networking and access

Investigate official Tor verification, bridge lifecycle and transports. Preserve
Firefox and separate Tor Browser settings. Verify Telegram, DNS, IPv6 and VPN.
No automatic external scans or system-wide proxy routing.

## P2: Performance, accessibility and mobile

Repeat measurements on identical hardware. Test Persian/English, RTL, glyphs,
reduced motion and keyboard accessibility. Study device-specific ARM boot instead
of treating architecture builds as phone compatibility.

## P3: Maintenance and expansion

Complete distribution studies subsystem by subsystem. Keep development, gaming,
virtualization, multimedia and local AI optional. Assign research owners, advisory
cadence, licensing review and staged update approval before public release.

## Unresolved resources

Exact GNOME version, missing staged app, external build storage, signed boot chain,
offline Tor Browser payload, interruption recovery, physical machines, independent
reviewers and legal/maintainer capacity. These are not solved by this knowledge base.
