# Multiple processor architectures

The common kernel describes resources and policies; architecture adapters
implement CPU/translation/interrupt/ABI rules. A working x86 translation
cannot be copied into ARM64 or RISC-V. Status is per architecture and platform.

| Area | x86_64 PC | ARM64 first-class target | RISC-V 64 bootstrap | ARM32 / x86 32 future |
|---|---|---|---|---|
| Boot | GRUB Multiboot2, protected to long mode | QEMU raw Image + DTB now; UEFI/board adapters later | QEMU virt/OpenSBI S-mode ELF and DTB header now; UEFI later | Board firmware or Multiboot; separate loader and ABI |
| Privilege | Ring 0/3; TSS for entry stacks | EL1/EL0; EL2 handoff must be explicit | S/U mode with SBI firmware | ARM modes or x86 rings; do not assume 64-bit addresses |
| Interrupts | IDT, legacy PIC/PIT now; APIC/x2APIC later | GICv3 and exception vectors pending | PLIC/AIA plus hart-local sources pending | Platform controller and exception frame differ |
| VM | 4-level tables; 2 MiB bootstrap leaves | TTBR/TCR/MAIR; start with 4 KiB granule | Sv39/Sv48 decision and PMP/SBI boundary | ARM short/LPAE or x86 PAE/non-PAE design |
| Context | SysV AMD64; no red zone; FP not scheduled | AAPCS64, 16-byte SP; SIMD/FP state planned | RISC-V psABI, callee and trap state | Separate stack/argument/FP conventions |
| Atomics | Ordering-aware C atomics, locked operations | Acquire/release and barriers; LL/SC vs LSE feature detection | A extension and memory-order requirements | Width/availability must be checked |
| Timers | PIT verified; APIC/HPET later | Generic timer and per-CPU IRQs pending | SBI timer / Sstc study | Board-specific clocks and counters |
| Multicore | BSP only, AP startup pending | PSCI CPU_ON and affinity topology pending | Hart start and SBI HSM pending | Justify support costs before implementation |
| Limitation | No isolation/full RAM management yet | Serial prototype; no phone or full kernel parity | Single-hart serial/DTB-header/idle only; no MMU/IRQs/scheduler | No maintained port yet |

Keep physical addresses 64-bit independently of pointer width. Use
architecture-specific `virt_addr_t`, page sizes, context and PTE translation
behind future abstract VM APIs; current common VMM/process headers still need
that extraction. Device MMIO uses explicit ordering/access width contracts.
Architecture enablement requires independent compile, boot, fault, timer,
memory and ABI tests before adding a support claim.

References: ARM's AAPCS64, QEMU virt, Linux ARM64 image boot contract used as a
loader interface, and RISC-V privileged specification, indexed in
[research sources](docs/research/SOURCES.md). Reusing a documented boot
interface does not import the Linux kernel.
