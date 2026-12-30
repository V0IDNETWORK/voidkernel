# Current memory map

x86 ELF loads at 1 MiB; linker symbols define actual bounds. First 1 GiB is identity mapped with supervisor RWX 2 MiB leaves, including null/MMIO holes. PMM allocates only usable/unreserved RAM below that limit. Two bitmaps total 64 KiB. Low 1 MiB, kernel, modules and boot data are reserved.

ARM64 Image is at 0x40080000 and virt PL011 at 0x09000000 with MMU off. These are QEMU constants, not a phone map.

[Protection specification](roadmap/specs/memory-protection.md).
