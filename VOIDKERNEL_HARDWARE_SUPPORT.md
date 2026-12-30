# Hardware support and evidence

Only exact configurations with retained test evidence are listed as tested.
No physical hardware has been verified in this session. A machine type or
instruction set is not a product compatibility claim.

| Platform | CPU / firmware | Verified surface | Excluded claims |
|---|---|---|---|
| QEMU PC x86_64, TCG, 128 MiB and 2 GiB | Default virtual x86_64, SeaBIOS | Boot, frame writes, breakpoint return, PIT, COM1, injected PS/2 key | No disk, PCI, GPU, SMP, complete RAM management |
| Same PC under OVMF split pflash | OVMF_CODE_4M + private copy of VARS | Same serial/headless foundation | No Secure Boot, UEFI runtime services or graphical GOP console |
| QEMU ARM virt, cortex-a53, 128 MiB | Raw Image, DTB, EL1 observation | UART, entry/BSS/stack and DTB header | No MMU, GIC, timer, SMP or phone peripherals |

The JSON [compatibility database](docs/drivers/hardware-compatibility.json)
holds model, SoC, CPU, firmware, boot restrictions, display/touch/GPU/radios,
audio/cameras/sensors/power and evidence. Unknown fields remain unknown.

Device selection follows documentation access, recoverable boot, firmware
redistribution constraints, available schematics, serial access, display and
power controller documentation, and IOMMU support. Start with an accessible
ARM64 development board, then one tablet and one phone. PINE64 PinePhone Pro
is a research candidate because its vendor documents the platform; it has
not been selected, purchased or booted here. Vendor documentation identifies
RK3399S and 4 GiB RAM; this is not a 2 GiB acceptance-test device.

VirtualBox/KVM and real laptop sleep/thermal behavior need separate
validation. The current tests explicitly use software TCG; no KVM
performance or battery result is inferred.
