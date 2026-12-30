# ARM64 support

ARM64 is a first-class architecture in the target design. Implementation
currently reaches a deliberately small QEMU virt milestone.

`arch/aarch64/boot/entry.S` emits a raw Image header for the documented QEMU
kernel boot interface, masks interrupts, zeros BSS, sets a 16-byte-aligned
stack and calls C with x0 preserved. `arch/aarch64/linker.ld` places the image
at 0x40080000. `main.c` reports CurrentEL, writes the virt PL011 at 0x09000000,
checks a bounded DTB header address and prints markers. `lib/string.c` and
common types are cross-compiled for ARM64. No Linux kernel is involved.

Run `make ARCH=aarch64 all`, then `make test-arm64`. The `.elf` retains debug
symbols; `.bin` is the actual raw boot artifact. ELF `-kernel` and raw Image
loading have different DTB contracts; the test uses the raw image.

Next mandatory gates are a complete bounded FDT reader, reserved-memory and
CPU discovery, EL2-to-EL1 normalization, exception vectors with register
dumps, GICv3, generic timer, 4 KiB page tables with MAIR/device attributes,
barriers/TLB maintenance and common PMM/VM tests. PSCI CPU_ON, CPU_OFF and
SYSTEM_SUSPEND must be negotiated from firmware before multicore or power
claims. Later add UEFI and ACPI as distinct boot/discovery configurations.

Do not reuse Cortex-M/FreeRTOS/NVIC recipes as ARM64 application-processor
code. AAPCS64, exception levels, TTBR translations, GIC and cache maintenance
have separate contracts. The initial UART address is explicitly QEMU-only;
discover real devices through DTB and validated board descriptions.

Physical board/tablet/phone acceptance requires complete boot firmware,
display, input, storage and power tests for the exact model.
