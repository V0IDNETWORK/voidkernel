# Graphical installer framework investigation

Date investigated: 2027-01-01. Version: unversioned documentation snapshot.
Source: Calamares overview. Type: official-documentation. Architecture: x86_64.

## Scope

Mature framework reuse versus the current VOID installation path. The overview,
not every module implementation or a selected release, was examined.

## Findings

Calamares is distribution-agnostic and customizable, with manual and automatic
partitioning and distribution-specific modules. It is not already a completed
VOID installer merely because its framework is available.

## Implementation

Trace `userland/void_installer.py` and the in-progress graphical adapter through
disk identity, confirmation, filesystems, root population, accounts and bootloader
steps. Retain the tested engine while evaluating a framework adapter. No Calamares
package was installed in this research cycle.

## Compatibility

Account for Arch packages, systemd, target filesystem layout, initramfs, recovery
and GNOME migration. GUI availability does not prove encryption compatibility.

## Security

Separate GUI input from narrow privileged operations. Show physical disk model,
capacity, existing partitions and planned erasures before explicit consent.
Use disposable virtual disks for cancellation and partial-failure tests.

## Licensing

Overview review is not clearance for framework releases, modules, dependencies
or artwork. Inspect selected release license files before importing code.

## Recommendations

Compare maintenance and recovery behavior before replacing the current GUI.
Avoid two competing destructive engines without a measurable need.

## Unresolved questions

Exact release, module sequence, encryption, accessibility, unattended policy and
interrupted-install behavior for VOID remain unevaluated.

## References

- https://calamares.io/about/
