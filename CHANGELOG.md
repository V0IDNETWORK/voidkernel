# Changelog

All notable changes to VoidKernel are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).  
VoidKernel uses [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

### Verified foundation repair — 2026-12-29
- Repaired freestanding types, C/assembly object collisions, GDTR linkage,
  dependency generation and explicit LLVM cross targets; pinned GNU C17.
- Added bounded Multiboot2 normalization and frame eligibility/ownership
  allocation below the mapped 1 GiB window; PMM metadata reduced to 64 KiB.
- Allocated exception IST stacks, aligned ISR C calls, preserved timer
  ownership, gated unsafe execution prototypes, and added huge-page guards.
- Added separate ARM64 QEMU virt raw-image serial bring-up.
- Added real host sanitizer/parser fuzzing, BIOS/OVMF/ARM boot and PS/2 echo
  tests, static checks, fail-closed CI and architecture/mobile/performance specs.
- Installed two reviewed pinned Agent Skills and verified Codex discovery;
  installed actual host cross/debug/emulation/analysis toolchains.

Historical feature claims below are preserved as supplied history, not
verification. Current scope is defined by VOIDKERNEL_CURRENT_STATE.md.

### Planned
- Slab allocator (`kmalloc` / `kfree`)
- Demand paging via page fault handler
- Higher-half kernel mapping
- ACPI table parsing
- APIC/IOAPIC driver
- `fork()` and `exec()` syscalls
- ELF64 loader
- `ext2` read-only driver
- initramfs support

---

## [0.1.0] — 2025 — Stage 1: Foundation

### Added

**Architecture (arch/x86_64)**
- Multiboot2 compliant bootloader header and entry point
- 32-bit → 64-bit long mode transition in assembly
- Initial 3-level page tables (identity map, 2MB huge pages, first 1 GiB)
- 64-bit GDT with null, kernel code, kernel data, user code, user data, and TSS descriptors
- IDT with 256 entries covering all CPU exceptions and hardware IRQs
- ISR stubs for all 256 vectors using NASM macros
- 8259A PIC remapping (IRQ 0-15 → INT 32-47)
- GDT flush assembly helper (far-return trick to reload CS)
- TSS initialization with RSP0 support

**Memory Management (mm)**
- Physical Memory Manager (PMM) — bitmap-based, supports up to 512 GiB
- Multiboot2 memory map parser
- Frame allocation (`pmm_alloc_frame`, `pmm_alloc_frames`)
- Frame deallocation with double-free detection
- Physical memory statistics
- Virtual Memory Manager (VMM) — 4-level x86_64 page tables
- `vmm_map_page`, `vmm_unmap_page`, `vmm_map_range`
- `vmm_query` — page table walk
- NX (No-Execute) bit enabled via EFER MSR
- Per-process address spaces

**Drivers (drivers)**
- Serial driver: UART 16550, COM1, 115200 baud 8N1, loopback self-test
- VGA text driver: 80×25, 16 colors, hardware cursor, scrolling
- PIT timer: 100 Hz tick rate, millisecond counter, sleep function
- PS/2 keyboard: Set 1 scancodes, modifier tracking, ASCII translation, ring buffer

**Kernel Library (lib)**
- `memset`, `memcpy`, `memmove`, `memcmp`
- `strlen`, `strnlen`, `strcpy`, `strncpy`, `strcat`, `strncat`
- `strcmp`, `strncmp`, `strchr`, `strrchr`, `strstr`
- `uint64_to_str`, `int64_to_str` (number formatting)
- `kprintf` with format specifiers: `%c %s %d %u %ld %lu %x %X %lx %p %%`
- `ksnprintf`, `kvprintf`, `kvsnprintf`

**Kernel Core (kernel)**
- Structured logging subsystem with 6 severity levels and color output
- Kernel panic handler with full register dump
- `ASSERT`, `PANIC`, `PANIC_FRAME` macros
- `kernel_init()` — ordered 14-step subsystem initialization
- `kernel_main()` — boot entry point and early shell

**Filesystem (fs)**
- VFS abstraction layer
- Mount point management (up to 16 mounts)
- Path resolution with component-by-component walking
- `vfs_open`, `vfs_close`, `vfs_read`, `vfs_write`, `vfs_seek`
- `vfs_stat`, `vfs_readdir`
- `vfs_ops_t` vtable for filesystem driver registration

**Process Management (proc)**
- Process Control Block (PCB) with full state machine
- Process table (256 slots)
- Kernel thread creation (`proc_create_kernel`)
- User process creation (`proc_create_user`)
- File descriptor table per process (64 FDs)
- Idle process (PID 0) initialization

**Scheduler (sched)**
- Round-robin scheduler with preemption
- Run queue (doubly-linked list)
- Timer-driven context switching (`sched_tick`)
- `sched_yield`, `sched_sleep_ms`, `sched_wake`
- Context switch with callee-saved register preservation
- Scheduler statistics

**Syscall Layer (sys)**
- INT 0x80 dispatch via IDT trap gate (DPL=3, callable from ring 3)
- 256-entry syscall dispatch table
- Implemented: `read`, `write`, `open`, `close`, `exit`, `getpid`, `yield`, `gettime`, `puts`
- Unimplemented syscalls return `-STATUS_NOT_IMPL`

**Build System**
- Cross-compiler Makefile (x86_64-elf-gcc)
- NASM assembly compilation
- Dependency tracking via `.d` files
- ISO generation via `grub-mkrescue`
- QEMU run and GDB debug targets
- Dependency checker script
- Cross-compiler setup guide

**Documentation**
- README.md with ASCII architecture diagram, badges, FAQ
- ARCHITECTURE.md with boot flow, memory map, subsystem graph
- ROADMAP.md with 14-stage plan
- CONTRIBUTING.md with code standards
- SECURITY.md with vulnerability reporting
- CODE_OF_CONDUCT.md
- docs/memory_map.md
- docs/boot_process.md
- docs/coding_style.md
- MIT License with rationale

### Design Decisions

- **C23** chosen for modern type safety while maintaining full systems control
- **Bitmap PMM** for simplicity; slab allocator planned for Stage 2
- **Monolithic kernel** for educational clarity; microkernel aspects may be explored later
- **INT 0x80** syscall interface for initial implementation; SYSCALL/SYSRET in Stage 7
- **Round-robin scheduler** as baseline; MLFQ planned for Stage 5
- **AI collaboration** as permanent, transparent engineering practice

---

## [0.0.1] — Initial commit

- Repository structure created
- Basic 32-bit boot proof-of-concept (superseded by 0.1.0)
