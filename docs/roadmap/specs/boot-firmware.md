# Boot, UEFI and firmware lifecycle

Status: designed / research; implementation is limited to the current state below.

## Current state
PC Multiboot2 boots under BIOS and OVMF; ARM64 raw Image boots under QEMU. Kernel relocation, boot configuration, native UEFI loader and recovery are absent.

## Required research
Multiboot2 EFI lifecycle; UEFI memory-map key/ExitBootServices; ELF relocations and immutable boot configuration; ARM64 firmware contracts. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Keep protocol adapters and versioned normalized boot descriptors. Retain BIOS regression while making UEFI the PC product path. Never use firmware services after exit unless an explicit runtime mapping exists.

## Exact files and components affected
arch/x86_64/boot/boot.asm; kernel/boot_info.c; include/boot/info.h; new boot/uefi/; scripts/grub.cfg; tests/boot_test.py. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Add bounded command-line/config tags and diagnostics; reserve all loaded objects; design authenticated configuration; prototype separate UEFI entry; implement relocation only with verified mapping ownership.

## Dependencies
Foundation tests and memory-protection.

## Security implications
Treat firmware pointers as bounded input; record trust roots and executable provenance; test malicious map/config inputs.

## Testing requirements
Host tag/config corpus; BIOS/OVMF boot; stale EFI map retry; loader failure and recovery selection.

## Acceptance criteria
Boot contract and failure diagnostics pass on BIOS/UEFI; no firmware use-after-exit; no unreserved loaded object.

## Potential failure scenarios
Memory map changes during ExitBootServices, relocated pointer mismatch, missing recovery configuration.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
