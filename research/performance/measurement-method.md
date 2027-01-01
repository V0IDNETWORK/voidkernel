# Boot measurement method: upstream investigation

Date investigated: 2027-01-01. Version examined: systemd 263 manual.
Source: systemd-analyze. Type: official-documentation. Architecture-independent;
VOID integration target x86_64. This is the manual version, not a measured installed version.

## Scope

Manual synopsis and command interface; no performance benchmark or kernel profile.

## Findings

The manual exposes time, blame, critical-chain, plot and other diagnostic commands.
These provide useful inputs for boot investigation, not a standalone definition
of an interactive desktop's readiness.

## Implementation

No system unit or default was changed. The VOID baseline report explicitly leaves
runtime values unmeasured. Proposal: retain raw systemd outputs alongside an
independent authenticated-session readiness observation and exact image hash.

## Compatibility

Check the actual installed systemd version before relying on newer flags. WSL
boot timings are not VOID boot timings. BIOS and UEFI measurements are separate.

## Security

Inspect exported diagnostics for hostnames, service arguments or sensitive paths
before sharing. Do not disable security services merely to lower timings.

## Licensing

No manual text or implementation code copied. Benchmark tools and exported images
still require their own selected-version licensing review.

## Recommendations

Use repeat runs on identical hardware and power settings, retain raw data and
report variation. Separate dependency-analysis observations from user-visible
startup measurements. Recommendations are an engineering proposal, not test results.

## Unresolved questions

Installed systemd version, GNOME readiness criteria, physical test hardware and
measurement variance remain to be established.

## References

- https://www.freedesktop.org/software/systemd/man/latest/systemd-analyze.html
