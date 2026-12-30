# Security audit

Date: 2026-12-29. This is a source audit plus bounded tests, not a penetration
test, certification or mathematical proof. No network driver, user program
or adversarial binary was executed. Original source locations and severity
are indexed in [source audit](VOIDKERNEL_SOURCE_AUDIT.md).

## Trust boundaries and reachable surfaces

| Input or component | Current trust and effect | Required control |
|---|---|---|
| Host compiler, bootloader, firmware | Fully trusted in development; can replace kernel or boot data | Record versions/digests; signed release provenance later |
| Multiboot2 bytes | Structurally untrusted after pointer accessibility check | Bounded adapter, size/stride/wrap checks, capacity rejection |
| Physical memory descriptions | Firmware assertions; not independently authenticated | Reserved ranges win, inward available rounding, exclude all boot objects |
| IRQ/PS2 bytes | External device influence on kernel | Short handlers, bounded ring, protected consumer, deferred work |
| User syscall pointers | No safe boundary; prototype dereferences arbitrary pointers | Gate remains DPL0 and dispatcher unlinked until copy APIs tested |
| ELF and framebuffer metadata | Dormant unsafe parsers | No exposed loader; independent validation before activation |
| DMA devices | No DMA API or IOMMU setup | No bus mastering; future pinned buffers and IOMMU domains |
| Runtime, driver, AI service | Not implemented | Separate principals, explicit capabilities, budgets and audit |
| Agent skill text | Third-party instructions, not authority | Pinned review, hashes, no script execution; project/system rules prevail |

## Mitigations delivered

Boot parser rejects truncated and zero-sized tags, invalid memory-entry
strides, range wrap, unterminated modules, duplicate maps and active EFI boot
services. Boot reserves all low 1 MiB, kernel, modules and boot-information
storage. PMM separates firmware eligibility from allocated ownership, refuses
unaligned/reserved frees, caps frames to mapped memory and protects updates
from local IRQs. This is single-CPU protection, not an SMP lock.

Exception handlers are registered before IRQ enable. TSS has dedicated
NMI/DF/MCE stacks. ISR-to-C calls are aligned. DPL0 prevents a future user task
from calling the unsafe prototype interrupt gate. Serial transmission has a
bounded wait; formatter empty-output disclosure is fixed. CI checks specific
boot markers and fails on timeout or panic.

## Remaining blockers

The bootstrap map still includes page zero and gives supervisor RWX access to
the first 1 GiB, including MMIO holes. EFER.NXE being enabled does not make
those mappings non-executable. Hardware write protection, SMEP/SMAP, stack
guards, KASLR, entropy, secure boot, safe user-copy, sandboxing, capabilities
and authenticated updates are not delivered. Original ELF/syscall/scheduler
prototypes remain unsafe if reactivated. No user separation, syscall security
or driver fault containment is claimed.

Do not expose untrusted binaries until the v0.2 protection and process gates
pass. Do not use this prototype to store secrets. Cryptographic engineering
is restricted to integration of established implementations, secure key
handling, functional/interoperability testing and security proofs; discovering
weaknesses in cryptographic protections is outside this project work.
