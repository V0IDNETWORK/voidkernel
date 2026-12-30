# Smartphone compatibility strategy

No smartphone is currently supported or hardware verified. ARM64 serial boot
in a virtual machine is not a smartphone compatibility result.

Before selecting a device, record exact model/revision, SoC, memory, boot ROM
chain, unlock/relock behavior, recovery route, image format, Device Tree and
overlays, firmware licenses, signed-image restrictions and documentation.
Research unlock operations from vendor documentation before any device work;
do not perform a flash/unlock/factory reset as part of source validation.

Then identify all display/touch/GPU/storage/radio/audio/camera/sensor/power
controllers and their dependencies on regulators, clocks, resets, IOMMU and
vendor firmware. A Linux driver is engineering evidence, not automatically
usable code or a compatible license. Android HAL/Binder interfaces do not
replace hardware drivers and may depend on a vendor Linux ABI. Modems often
run their own firmware and must remain behind a narrow broker.

PINE64's PinePhone Pro documentation is a candidate research source; no
universal Android phone or iPhone promise is made. Compare a development board
first, then a recoverable phone with available documentation, known UART
access, supported storage and a credible open display/touch path. Do not
select a device solely because the bootloader can be unlocked.

Evidence gates: serial boot; RAM/MMU/interrupt correctness; storage and
read-only root; display/touch; battery/thermal shutdown; suspend/resume; radio
isolation; secure update/recovery. Each peripheral is independently marked
unsupported, research, prototype, tested in VM or hardware verified. Test
cellular operation only through lawful vendor interfaces and an authorized
test environment.

Database: [hardware compatibility](docs/drivers/hardware-compatibility.json).
Sources: AOSP bootloader/HAL documentation and vendor platform documentation
in [research sources](docs/research/SOURCES.md).
