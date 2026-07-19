# VoidKernel — Development Roadmap

> A long-term roadmap toward a complete, self-hosting x86_64 operating system.
> Developed collaboratively between V0IDNETWORK and Artificial Intelligence.

---

## Stage 1 — Boot ✅ *Current*

**Goal:** Kernel boots, runs in 64-bit long mode, provides basic I/O.

- [x] Multiboot2 bootloader header
- [x] 32-bit → 64-bit long mode transition
- [x] Initial page tables (identity map, 2MB pages)
- [x] 64-bit GDT (kernel/user code+data, TSS)
- [x] IDT with all 256 vectors
- [x] ISR stubs for all CPU exceptions and IRQs
- [x] PIC remapping (IRQ0-15 → INT 32-47)
- [x] VGA text mode driver (80×25, 16 colors)
- [x] Serial driver (COM1, 115200 baud)
- [x] Kernel logging subsystem
- [x] Kernel panic handler with register dump
- [x] PIT timer (100 Hz)
- [x] PS/2 keyboard driver (Set 1 scancodes)

---

## Stage 2 — Memory

**Goal:** Robust physical and virtual memory management.

- [ ] Multiboot2 memory map parsing (complete)
- [ ] Physical Memory Manager (PMM) — bitmap allocator
- [ ] Slab allocator (`kmalloc` / `kfree`)
- [ ] Virtual Memory Manager (VMM) — 4-level paging
- [ ] Kernel heap (`kmalloc`)
- [ ] Memory-mapped I/O (MMIO) mapping helpers
- [ ] Guard pages / stack overflow detection
- [ ] Memory statistics (`/proc/meminfo` style)

---

## Stage 3 — Interrupts

**Goal:** Complete interrupt infrastructure with APIC support.

- [ ] Full exception handlers with meaningful panic messages
- [ ] Page fault handler (demand paging groundwork)
- [ ] ACPI table parsing (MADT, RSDP, RSDT)
- [ ] APIC (Advanced Programmable Interrupt Controller)
- [ ] IOAPIC driver
- [ ] HPET (High Precision Event Timer)
- [ ] Replace PIT with HPET/APIC timer
- [ ] Spurious interrupt handling
- [ ] NMI handler

---

## Stage 4 — Drivers

**Goal:** Essential hardware driver infrastructure.

- [ ] Driver framework (register/unregister, probe)
- [ ] PCI bus enumeration
- [ ] PCI device database
- [ ] ATA/IDE disk driver (PIO mode)
- [ ] AHCI/SATA driver
- [ ] PS/2 mouse driver
- [ ] Framebuffer driver (VESA/GOP via Multiboot2)
- [ ] PC speaker driver
- [ ] RTC (Real Time Clock) driver
- [ ] UART interrupt-driven mode (vs polling)

---

## Stage 5 — Scheduler

**Goal:** Multi-process preemptive scheduling.

- [ ] Complete round-robin scheduler
- [ ] Multi-level feedback queue (MLFQ)
- [ ] Priority inheritance (for mutex handling)
- [ ] Kernel threads (`kthread_create`)
- [ ] Sleep/wake mechanism
- [ ] `fork()` implementation
- [ ] Zombie reaping (`wait()`)
- [ ] CPU affinity (preparation for SMP)
- [ ] Scheduler statistics (`/proc/sched`)

---

## Stage 6 — Virtual Memory

**Goal:** Full virtual memory with demand paging and copy-on-write.

- [ ] Higher-half kernel mapping (0xFFFFFFFF80000000)
- [ ] Demand paging (page fault → allocate frame)
- [ ] Copy-on-Write (COW) after `fork()`
- [ ] Anonymous memory (`mmap(MAP_ANONYMOUS)`)
- [ ] Memory-mapped files (`mmap(MAP_FILE)`)
- [ ] `brk()` / `sbrk()` for heap
- [ ] Stack growth on demand
- [ ] Swapping framework (not full swap yet)
- [ ] ASLR (Address Space Layout Randomization)
- [ ] NX (No-Execute) enforcement

---

## Stage 7 — Userspace

**Goal:** First userspace programs running in ring 3.

- [ ] ELF64 loader (parse + map segments)
- [ ] `execve()` system call
- [ ] Initial userspace environment setup (argc, argv, envp, aux vectors)
- [ ] Ring 3 entry via IRETQ
- [ ] SYSCALL/SYSRET fast path (MSR-based)
- [ ] Complete syscall table (POSIX subset)
- [ ] `init` process (PID 1)
- [ ] Signal framework (POSIX signals)
- [ ] `libc` stub for userspace programs
- [ ] First shell (minimal `/bin/sh`)

---

## Stage 8 — Filesystem

**Goal:** Mountable filesystems with POSIX semantics.

- [ ] Complete VFS layer (dentry cache, inode cache)
- [ ] `tmpfs` — in-memory filesystem
- [ ] `devfs` — device filesystem (`/dev/null`, `/dev/zero`, `/dev/tty`)
- [ ] `procfs` — process info (`/proc/[pid]/maps`, `/proc/meminfo`)
- [ ] initramfs support (extract to tmpfs on boot)
- [ ] `ext2` filesystem (read-only first, then read-write)
- [ ] FAT32 filesystem (for EFI partition compatibility)
- [ ] Directory operations (opendir, readdir, closedir)
- [ ] File permissions (Unix mode bits, uid/gid)
- [ ] Hard links and symbolic links

---

## Stage 9 — Networking

**Goal:** TCP/IP networking stack.

- [ ] Network driver framework (NIC abstraction)
- [ ] RTL8139 / Virtio-net driver (QEMU)
- [ ] Ethernet (Layer 2)
- [ ] ARP (Address Resolution Protocol)
- [ ] IPv4 stack
- [ ] ICMP (ping)
- [ ] UDP
- [ ] TCP (connection management, reliability)
- [ ] BSD socket API (`socket`, `bind`, `connect`, `send`, `recv`)
- [ ] DNS resolver (stub)
- [ ] DHCP client
- [ ] Network statistics (`/proc/net/`)

---

## Stage 10 — Security

**Goal:** Kernel hardening and security features.

- [ ] Capabilities system (Linux-style)
- [ ] Mandatory Access Control (MAC) framework
- [ ] Seccomp-style syscall filtering
- [ ] Memory protection: SMEP, SMAP enforcement
- [ ] Stack canaries in kernel
- [ ] Kernel ASLR (KASLR)
- [ ] Audit subsystem
- [ ] Secure boot verification chain
- [ ] Cryptographic primitives (SHA-256, AES)
- [ ] `/dev/random` and `/dev/urandom`

---

## Stage 11 — Containers

**Goal:** Process isolation and resource control.

- [ ] Namespace framework (PID, mount, network, UTS, IPC, user)
- [ ] PID namespaces
- [ ] Mount namespaces
- [ ] Network namespaces
- [ ] cgroups v1 (CPU, memory, I/O limits)
- [ ] `chroot` / `pivot_root`
- [ ] Minimal container runtime
- [ ] OCI image extraction

---

## Stage 12 — GUI

**Goal:** Graphical user interface.

- [ ] Framebuffer driver (1024x768 minimum)
- [ ] Display server (minimal, Wayland-inspired protocol)
- [ ] Font rendering (bitmap fonts, then TrueType)
- [ ] Window manager
- [ ] Basic widget toolkit
- [ ] Terminal emulator
- [ ] Image viewer
- [ ] VoidDesktop (simple DE)

---

## Stage 13 — Package Manager

**Goal:** Software distribution.

- [ ] Package format (tar.zst + manifest)
- [ ] Package database
- [ ] Dependency resolution
- [ ] `voidpkg install / remove / update`
- [ ] Repository format and signing
- [ ] Self-hosting: build tools installable via voidpkg
- [ ] Port tree (build-from-source option)

---

## Stage 14 — Complete Operating System

**Goal:** Self-hosting, production-capable OS.

- [ ] VoidKernel can compile itself
- [ ] Full POSIX compliance (SUSv4)
- [ ] C compiler port (Clang or GCC)
- [ ] Python interpreter port
- [ ] Text editor (vim-compatible)
- [ ] Web server (minimal httpd)
- [ ] Installer (disk partitioning, grub setup)
- [ ] Live ISO
- [ ] Documentation wiki
- [ ] Community contribution infrastructure

---

## Timeline (Approximate)

| Stage | Target |
|-------|--------|
| 1 Boot | ✅ Complete |
| 2 Memory | Q3 2025 |
| 3 Interrupts | Q3 2025 |
| 4 Drivers | Q4 2025 |
| 5 Scheduler | Q4 2025 |
| 6 Virtual Memory | Q1 2026 |
| 7 Userspace | Q2 2026 |
| 8 Filesystem | Q3 2026 |
| 9 Networking | Q4 2026 |
| 10 Security | Q1 2027 |
| 11 Containers | Q2 2027 |
| 12 GUI | Q4 2027 |
| 13 Package Manager | Q1 2028 |
| 14 Complete OS | Q4 2028 |

---

*This roadmap evolves. AI collaboration is permanent.*
*— V0IDNETWORK*
