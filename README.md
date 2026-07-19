<div align="center">

```
 ██╗   ██╗ ██████╗ ██╗██████╗ ██╗  ██╗███████╗██████╗ ███╗   ██╗███████╗██╗
 ██║   ██║██╔═══██╗██║██╔══██╗██║ ██╔╝██╔════╝██╔══██╗████╗  ██║██╔════╝██║
 ██║   ██║██║   ██║██║██║  ██║█████╔╝ █████╗  ██████╔╝██╔██╗ ██║█████╗  ██║
 ╚██╗ ██╔╝██║   ██║██║██║  ██║██╔═██╗ ██╔══╝  ██╔══██╗██║╚██╗██║██╔══╝  ██║
  ╚████╔╝ ╚██████╔╝██║██████╔╝██║  ██╗███████╗██║  ██║██║ ╚████║███████╗███████╗
   ╚═══╝   ╚═════╝ ╚═╝╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝╚══════╝
```

**A modern educational x86_64 operating system kernel — built from absolute zero.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Architecture](https://img.shields.io/badge/arch-x86__64-blue.svg)]()
[![Language](https://img.shields.io/badge/lang-C23%20%2B%20ASM-orange.svg)]()
[![Status](https://img.shields.io/badge/status-active%20development-brightgreen.svg)]()
[![AI Collaboration](https://img.shields.io/badge/AI-Collaborative%20Development-purple.svg)]()
[![GitHub](https://img.shields.io/badge/GitHub-V0IDNETWORK-black?logo=github)](https://github.com/V0IDNETWORK)
[![Website](https://img.shields.io/badge/Web-voidnetwork.ir-blue)](https://voidnetwork.ir)

</div>

---

## 🤖 AI Collaboration Notice

> **This project is developed collaboratively with Artificial Intelligence.**
>
> AI is an active engineering collaborator across all phases — architecture design, implementation, code review, documentation, testing, and ongoing development. Every future commit will continue to involve AI-assisted engineering. This repository is committed to full transparency about AI-assisted software development as a modern engineering practice.
>
> *We believe AI-human collaboration represents the future of systems programming.*

---

## 📖 Overview

**VoidKernel** is an original, from-scratch x86_64 operating system kernel written in **C23** and **x86_64 Assembly**. It is not derived from any existing hobby kernel. It is designed as a long-term educational and research project targeting a complete, self-hosting operating system.

The kernel is developed by **V0IDNETWORK** — an open research effort dedicated to understanding modern Internet infrastructure at the protocol level — as an exploration into the lowest layers of computing: the operating system itself.

---

## 🎯 Design Philosophy

- **Clarity over cleverness** — Code should teach. Every function, every structure, every decision must be understandable.
- **Modularity** — Every subsystem is isolated. Nothing is monolithic.
- **Correctness first** — No premature optimization. Get it right, then get it fast.
- **No magic** — No unexplained numbers, no copy-paste from other kernels. Every line is intentional.
- **Production discipline** — Even educational code must follow engineering standards.

---

## 🏗️ Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        USERSPACE                            │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│   │ Process  │  │ Process  │  │ Process  │  │  Shell   │  │
│   └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  │
│        │             │             │              │         │
│        └─────────────┴─────────────┴──────────────┘         │
│                           │ syscall interface                │
└───────────────────────────┼─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                      KERNEL SPACE                           │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                  SYSCALL LAYER (sys/)                │   │
│  └────────────────────────┬────────────────────────────┘   │
│                           │                                 │
│  ┌──────────┐  ┌──────────┴──────┐  ┌────────────────────┐ │
│  │SCHEDULER │  │   PROCESS MGR   │  │   VFS / FS LAYER   │ │
│  │ (sched/) │  │    (proc/)      │  │      (fs/)         │ │
│  └──────────┘  └─────────────────┘  └────────────────────┘ │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              MEMORY MANAGEMENT (mm/)                 │   │
│  │   ┌──────────────────┐  ┌──────────────────────┐    │   │
│  │   │  Physical Memory │  │   Virtual Memory /   │    │   │
│  │   │  Manager (PMM)   │  │   Paging (VMM)       │    │   │
│  │   └──────────────────┘  └──────────────────────┘    │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                  DRIVER LAYER (drivers/)             │   │
│  │  ┌────────┐ ┌────────┐ ┌──────────┐ ┌───────────┐  │   │
│  │  │  VGA   │ │ Serial │ │ Keyboard │ │   Timer   │  │   │
│  │  └────────┘ └────────┘ └──────────┘ └───────────┘  │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              ARCH LAYER (arch/x86_64/)               │   │
│  │  ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐           │   │
│  │  │  GDT  │ │  IDT  │ │  ISR  │ │ Paging│           │   │
│  │  └───────┘ └───────┘ └───────┘ └───────┘           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                   BOOT (arch/x86_64/boot/)           │   │
│  │     GRUB2 / Multiboot2 → 32-bit → 64-bit Long Mode  │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                        HARDWARE                             │
│   CPU   │   RAM   │   Disk   │   I/O   │   PIC/APIC        │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Repository Structure

```
voidkernel/
├── arch/                    # Architecture-specific code
│   └── x86_64/
│       ├── boot/            # Bootloader (Multiboot2 + long mode transition)
│       │   ├── boot.asm     # Entry point, 32→64 bit switch
│       │   └── multiboot2.asm
│       ├── cpu/             # CPU subsystems
│       │   ├── gdt.c / gdt.asm
│       │   ├── idt.c / idt.asm
│       │   └── isr.c / isr.asm
│       ├── mm/              # Arch-level paging
│       │   └── paging.c
│       └── include/         # Arch-specific headers
├── kernel/                  # Core kernel
│   ├── main.c               # kernel_main() entry
│   ├── init.c               # Subsystem initialization
│   └── panic.c              # Kernel panic handler
├── mm/                      # Memory management
│   ├── pmm.c                # Physical memory manager (bitmap)
│   └── vmm.c                # Virtual memory manager
├── drivers/                 # Hardware drivers
│   ├── vga/vga.c            # VGA text mode
│   ├── serial/serial.c      # Serial port (COM1)
│   ├── keyboard/keyboard.c  # PS/2 keyboard
│   ├── timer/timer.c        # PIT timer
│   └── framebuffer/         # Future framebuffer
├── lib/                     # Kernel standard library
│   ├── string.c             # memcpy, memset, strlen...
│   ├── stdio.c              # kprintf, putchar...
│   └── mem.c                # Memory utilities
├── include/                 # All headers
│   ├── kernel/              # Core kernel headers
│   ├── mm/                  # Memory headers
│   ├── drivers/             # Driver headers
│   └── lib/                 # Library headers
├── fs/                      # Filesystem
│   └── vfs.c                # Virtual filesystem abstraction
├── proc/                    # Process management
│   └── process.c            # Process abstraction
├── sched/                   # Scheduler
│   └── scheduler.c          # Round-robin scheduler skeleton
├── sys/                     # Syscall layer
│   └── syscall.c            # Syscall dispatch table
├── scripts/                 # Build utilities
│   ├── check_deps.sh        # Dependency checker
│   └── cross_compiler.sh    # Cross-compiler setup guide
├── docs/                    # Documentation
│   ├── memory_map.md
│   ├── boot_process.md
│   └── coding_style.md
├── tests/                   # Test framework (future)
├── tools/                   # Developer tools
├── .github/                 # GitHub CI/templates
├── linker.ld                # Kernel linker script
├── Makefile                 # Build system
├── README.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
├── CHANGELOG.md
└── LICENSE
```

---

## ⚙️ Build Instructions

### Prerequisites

Install required packages (Ubuntu/Debian):

```bash
sudo apt update
sudo apt install -y \
    build-essential \
    nasm \
    grub-pc-bin \
    grub-common \
    xorriso \
    qemu-system-x86 \
    gdb \
    mtools

# Install cross-compiler (see scripts/cross_compiler.sh)
bash scripts/cross_compiler.sh
```

### Build & Run

```bash
# Build the kernel ELF
make

# Build a bootable ISO
make iso

# Run in QEMU
make run

# Run with GDB debugging
make debug

# Clean build artifacts
make clean

# Full clean (including ISO)
make distclean
```

### QEMU Controls

| Key | Action |
|-----|--------|
| `Ctrl+A X` | Exit QEMU |
| `Ctrl+A C` | QEMU monitor |

---

## ✅ Current Features

| Feature | Status |
|---------|--------|
| Multiboot2 boot | ✅ |
| 64-bit Long Mode | ✅ |
| GDT (64-bit) | ✅ |
| IDT + ISR | ✅ |
| PIC remapping | ✅ |
| Physical Memory Manager | ✅ |
| Virtual Memory / Paging | ✅ |
| VGA Text Driver | ✅ |
| Serial Driver (COM1) | ✅ |
| Kernel logging subsystem | ✅ |
| Panic handler | ✅ |
| PIT Timer | ✅ |
| PS/2 Keyboard | ✅ |
| VFS skeleton | 🔧 |
| Process abstraction | 🔧 |
| Scheduler skeleton | 🔧 |
| Syscall layer | 🔧 |
| ELF loader | 📋 |
| Userspace | 📋 |
| SMP / multicore | 📋 |
| Networking | 📋 |

> ✅ Done · 🔧 In Progress · 📋 Planned

---

## 🗺️ Roadmap

See [ROADMAP.md](ROADMAP.md) for the full 14-stage roadmap toward a complete OS.

**Stages:** Boot → Memory → Interrupts → Drivers → Scheduler → Virtual Memory → Userspace → Filesystem → Networking → Security → Containers → GUI → Package Manager → Complete OS

---

## 🔧 Development Roadmap (Near Term)

- [ ] Complete VFS layer
- [ ] Implement `fork()` / `exec()`
- [ ] ELF64 loader
- [ ] First userspace program
- [ ] initramfs support
- [ ] ACPI table parsing
- [ ] APIC support
- [ ] SMP (multicore)

---

## 📐 Coding Standards

- **C Standard:** C23 (`-std=c2x`)
- **Naming:** `snake_case` for functions/variables, `UPPER_CASE` for constants
- **Comments:** Every function must have a doc comment
- **No magic numbers:** Use named constants always
- **Headers:** Include guards on every `.h` file
- **Error handling:** Functions return status codes, never silently fail
- **Formatting:** 4-space indentation, 100-char line limit

See [docs/coding_style.md](docs/coding_style.md) for full standards.

---

## 🤝 Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

- Fork the repository
- Create a feature branch
- Write clean, documented code
- Submit a pull request

---

## 👤 Author

**V0IDNETWORK** — An ongoing open research effort to document how the modern Internet's circumvention and surveillance technologies actually work at the protocol level, in support of a more open and resilient Internet.

| Platform | Link |
|----------|------|
| 🌐 Website | [voidnetwork.ir](https://voidnetwork.ir) |
| 💻 GitHub | [github.com/V0IDNETWORK](https://github.com/V0IDNETWORK) |
| 💼 LinkedIn | [linkedin.com/in/ilianothing](https://linkedin.com/in/ilianothing) |
| 📦 PyPI | [pypi.org/user/ilianothing](https://pypi.org/user/ilianothing/) |
| 🔐 TryHackMe | [tryhackme.com/p/ilianothingg](https://tryhackme.com/p/ilianothingg) |
| ✍️ Medium | [medium.com/@ilianothingg](https://medium.com/@ilianothingg) |
| ▶️ YouTube | [youtube.com/@locailife](https://youtube.com/@locailife) |
| 📸 Instagram | [instagram.com/ilianothing](https://instagram.com/ilianothing) |
| 💬 Telegram | [t.me/voidxMaster](https://t.me/voidxMaster) |
| 📧 Email | ilianothingg@gmail.com |

---

## ❓ FAQ

**Q: Why build an OS from scratch?**
A: To understand computing at its deepest level. There is no substitute for writing your own kernel.

**Q: Is this a real OS or just educational?**
A: Both. The code is real and working. The goal is a complete, self-hosting OS over time.

**Q: Why C23 and not Rust?**
A: C remains the native language of systems programming. C23 brings modern safety features while maintaining full control and portability.

**Q: Can I use this as a base for my own OS?**
A: Yes, under the MIT license. Attribution appreciated.

**Q: Will AI continue to be used?**
A: Yes. AI collaboration is a permanent and transparent part of this project's development methodology.

---

## 📜 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

---

<div align="center">

*Built with 🖤 by V0IDNETWORK × AI*

*"Understanding systems from the ground up — one instruction at a time."*

</div>
