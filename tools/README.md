# VoidKernel Developer Tools

## Current Tools

The `tools/` directory contains developer utilities for VoidKernel development.

### Planned Tools

| Tool | Description | Stage |
|------|-------------|-------|
| `elf_inspect.py` | Parse and display VoidKernel ELF sections | 2 |
| `mem_map.py` | Visualize physical memory layout from PMM dump | 2 |
| `log_parser.py` | Parse and colorize serial log output | 2 |
| `syscall_trace.py` | Parse QEMU tracing for syscall analysis | 7 |
| `iso_builder.sh` | Automated release ISO builder | 8 |
| `kdbg` | GDB helper script with kernel-aware commands | 3 |

---

## Using QEMU for Development

### Basic Run

```bash
make run
# Ctrl+A X to exit
```

### Serial Output Capture

```bash
# Capture serial to file
qemu-system-x86_64 -cdrom build/voidkernel.iso -m 128M \
    -serial file:/tmp/voidkernel.log -display none -no-reboot
cat /tmp/voidkernel.log
```

### GDB Debugging

```bash
# Terminal 1: Start QEMU with GDB server (frozen)
make debug

# Terminal 2: Connect GDB
gdb build/voidkernel.elf \
    -ex "target remote :1234" \
    -ex "set disassembly-flavor intel"

# Useful GDB commands for kernel debugging:
# (gdb) break kernel_main
# (gdb) break pmm_init
# (gdb) info registers
# (gdb) x/10i $rip          # Disassemble 10 instructions at PC
# (gdb) x/10gx $rsp         # Show 10 qwords on stack
# (gdb) p *proc_current()   # Print current process PCB
# (gdb) info threads
# (gdb) continue
# (gdb) step / next / finish
```

### QEMU Monitor

```bash
# While QEMU is running, press Ctrl+A C for the monitor:
(qemu) info mem        # Show page table mappings
(qemu) info registers  # Show CPU registers
(qemu) x/20 0x100000  # Examine memory at kernel load address
(qemu) quit
```

### QEMU with More Memory

```bash
qemu-system-x86_64 -cdrom build/voidkernel.iso -m 512M \
    -serial stdio -no-reboot
```

---

## Useful One-Liners

```bash
# Show kernel ELF sections
x86_64-elf-objdump -h build/voidkernel.elf

# Show all symbols sorted by address
x86_64-elf-nm -n build/voidkernel.elf | grep -v " U "

# Show kernel size breakdown
x86_64-elf-size build/voidkernel.elf

# Disassemble .text section
x86_64-elf-objdump -M intel -d build/voidkernel.elf | less

# Show entry point address
x86_64-elf-readelf -h build/voidkernel.elf | grep Entry

# Show segment permissions
x86_64-elf-readelf -S build/voidkernel.elf
```
