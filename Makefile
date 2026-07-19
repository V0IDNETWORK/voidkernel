# =============================================================================
# VoidKernel — Master Makefile
#
# Targets:
#   all       — Build the kernel ELF
#   iso       — Build a bootable ISO image
#   run       — Run in QEMU (requires iso)
#   debug     — Run in QEMU with GDB server on :1234
#   clean     — Remove build artifacts
#   distclean — Remove all generated files including ISO
#   check     — Verify build dependencies
#
# Author: V0IDNETWORK <ilianothingg@gmail.com>
# License: MIT
# =============================================================================

# =============================================================================
# Project Identity
# =============================================================================

PROJECT     := voidkernel
VERSION     := 0.1.0
ARCH        := x86_64

# =============================================================================
# Cross-Compiler Toolchain
#
# You need an x86_64-elf cross-compiler.
# See scripts/cross_compiler.sh for setup instructions.
# =============================================================================

CROSS       := x86_64-elf
CC          := $(CROSS)-gcc
LD          := $(CROSS)-ld
AS          := nasm
OBJCOPY     := $(CROSS)-objcopy
OBJDUMP     := $(CROSS)-objdump
READELF     := $(CROSS)-readelf

# Fallback: if cross-compiler not found, try native GCC with -m64
ifeq ($(shell which $(CC) 2>/dev/null),)
    $(warning Cross-compiler $(CC) not found. Trying native gcc...)
    CC      := gcc
    LD      := ld
    OBJCOPY := objcopy
    OBJDUMP := objdump
    READELF := readelf
endif

# =============================================================================
# Directories
# =============================================================================

BUILD_DIR   := build
ISO_DIR     := $(BUILD_DIR)/iso
GRUB_DIR    := $(ISO_DIR)/boot/grub

# =============================================================================
# Output Files
# =============================================================================

KERNEL_ELF  := $(BUILD_DIR)/$(PROJECT).elf
KERNEL_ISO  := $(BUILD_DIR)/$(PROJECT).iso
MAP_FILE    := $(BUILD_DIR)/$(PROJECT).map

# =============================================================================
# Compiler Flags
# =============================================================================

# Architecture flags — 64-bit freestanding, no standard library
ARCH_FLAGS  := -m64                     \
               -march=x86-64            \
               -mcmodel=kernel          \
               -mno-red-zone            \
               -mno-mmx                 \
               -mno-sse                 \
               -mno-sse2

# Warning flags — strict, treat most warnings as errors in production
WARN_FLAGS  := -Wall                    \
               -Wextra                  \
               -Wshadow                 \
               -Wpointer-arith         \
               -Wcast-align            \
               -Wwrite-strings         \
               -Wmissing-prototypes     \
               -Wstrict-prototypes

# Freestanding kernel — no libc, no startup files
FREESTANDING := -ffreestanding          \
                -fno-stack-protector    \
                -fno-builtin            \
                -nostdlib               \
                -nostdinc               \
                -fno-common             \
                -fno-pie                \
                -fno-pic

# C standard and optimization
CSTD        := -std=gnu2x
OPT         := -O2 -g

# Include paths
INCLUDES    := -I$(CURDIR)/include

# Combined CFLAGS
CFLAGS      := $(ARCH_FLAGS) $(WARN_FLAGS) $(FREESTANDING) $(CSTD) $(OPT) $(INCLUDES)

# NASM flags — 64-bit ELF output
ASFLAGS     := -f elf64 -g -F dwarf

# =============================================================================
# Linker Flags
# =============================================================================

LDFLAGS     := -T linker.ld             \
               -nostdlib                \
               --no-undefined           \
               -z max-page-size=0x1000  \
               -Map=$(MAP_FILE)

# =============================================================================
# Source Files
# =============================================================================

# Assembly sources
ASM_SRCS    :=  arch/x86_64/boot/boot.asm      \
                arch/x86_64/cpu/gdt.asm         \
                arch/x86_64/cpu/isr.asm

# C sources — all .c files in the project
C_SRCS      :=  arch/x86_64/cpu/gdt.c          \
                arch/x86_64/cpu/idt.c           \
                arch/x86_64/cpu/isr.c           \
                arch/x86_64/cpu/smp.c           \
                arch/x86_64/mm/paging.c         \
                mm/pmm.c                         \
                mm/vmm.c                         \
                drivers/serial/serial.c          \
                drivers/vga/vga.c               \
                drivers/timer/timer.c           \
                drivers/keyboard/keyboard.c     \
                drivers/framebuffer/framebuffer.c \
                lib/string.c                    \
                lib/stdio.c                     \
                lib/mem.c                       \
                kernel/log.c                    \
                kernel/panic.c                  \
                kernel/init.c                   \
                kernel/main.c                   \
                kernel/elf.c                    \
                fs/vfs.c                        \
                proc/process.c                  \
                sched/scheduler.c               \
                sys/syscall.c                   \
                net/net.c

# =============================================================================
# Object Files
# =============================================================================

ASM_OBJS    := $(patsubst %.asm, $(BUILD_DIR)/%.o, $(ASM_SRCS))
C_OBJS      := $(patsubst %.c,   $(BUILD_DIR)/%.o, $(C_SRCS))
ALL_OBJS    := $(ASM_OBJS) $(C_OBJS)

# =============================================================================
# QEMU Configuration
# =============================================================================

QEMU        := qemu-system-x86_64
QEMU_FLAGS  := -m 128M                  \
               -cdrom $(KERNEL_ISO)     \
               -serial stdio            \
               -no-reboot               \
               -no-shutdown

QEMU_DEBUG  := $(QEMU_FLAGS)            \
               -s                       \
               -S

GDB         := gdb

# =============================================================================
# Build Targets
# =============================================================================

.PHONY: all iso run debug clean distclean check help

## Default target — build kernel ELF
all: $(KERNEL_ELF)

## Link the kernel ELF from all object files
$(KERNEL_ELF): $(ALL_OBJS) linker.ld | $(BUILD_DIR)
	@echo "  LD      $@"
	@$(LD) $(LDFLAGS) -o $@ $(ALL_OBJS)
	@echo "  SIZE    $@"
	@$(CROSS)-size $@ 2>/dev/null || size $@

## Compile C sources
$(BUILD_DIR)/%.o: %.c | $(BUILD_DIR)
	@mkdir -p $(dir $@)
	@echo "  CC      $<"
	@$(CC) $(CFLAGS) -c -o $@ $<

## Assemble ASM sources
$(BUILD_DIR)/%.o: %.asm | $(BUILD_DIR)
	@mkdir -p $(dir $@)
	@echo "  AS      $<"
	@$(AS) $(ASFLAGS) -o $@ $<

## Create build directory
$(BUILD_DIR):
	@mkdir -p $(BUILD_DIR)

## Build bootable ISO using GRUB2
iso: $(KERNEL_ELF)
	@echo "  MKDIR   $(GRUB_DIR)"
	@mkdir -p $(GRUB_DIR)
	@echo "  COPY    kernel to ISO tree"
	@cp $(KERNEL_ELF) $(ISO_DIR)/boot/$(PROJECT).elf
	@echo "  GEN     grub.cfg"
	@echo 'set timeout=2'                              > $(GRUB_DIR)/grub.cfg
	@echo 'set default=0'                             >> $(GRUB_DIR)/grub.cfg
	@echo ''                                          >> $(GRUB_DIR)/grub.cfg
	@echo 'menuentry "VoidKernel $(VERSION)" {'       >> $(GRUB_DIR)/grub.cfg
	@echo '    insmod all_video'                      >> $(GRUB_DIR)/grub.cfg
	@echo '    multiboot2 /boot/$(PROJECT).elf'       >> $(GRUB_DIR)/grub.cfg
	@echo '    boot'                                  >> $(GRUB_DIR)/grub.cfg
	@echo '}'                                         >> $(GRUB_DIR)/grub.cfg
	@echo "  ISO     $(KERNEL_ISO)"
	@grub-mkrescue -o $(KERNEL_ISO) $(ISO_DIR) 2>/dev/null \
	    || grub2-mkrescue -o $(KERNEL_ISO) $(ISO_DIR) 2>/dev/null \
	    || (echo "ERROR: grub-mkrescue not found. Install grub-pc-bin." && exit 1)
	@echo "  ISO     done: $(KERNEL_ISO)"

## Run in QEMU
run: iso
	@echo "  QEMU    $(KERNEL_ISO)"
	@echo "  CTRL+A X to exit QEMU"
	@$(QEMU) $(QEMU_FLAGS)

## Run with GDB debugging
debug: iso
	@echo "  QEMU    GDB server on localhost:1234 (frozen)"
	@echo "  Connect with: gdb $(KERNEL_ELF) -ex 'target remote :1234'"
	@$(QEMU) $(QEMU_DEBUG) &
	@$(GDB) $(KERNEL_ELF)                  \
	    -ex "target remote localhost:1234"  \
	    -ex "set disassembly-flavor intel"  \
	    -ex "layout src"

## Display kernel symbols
symbols: $(KERNEL_ELF)
	@$(READELF) -s $< | grep -v "LOCAL\|SECTION\|FILE\|UND" | sort -k 2

## Disassemble kernel
disasm: $(KERNEL_ELF)
	@$(OBJDUMP) -M intel -d $< | less

## Check that all required build tools are available
check:
	@bash scripts/check_deps.sh

## Remove object files and kernel binary
clean:
	@echo "  CLEAN"
	@rm -rf $(BUILD_DIR)

## Remove everything including ISO
distclean: clean
	@echo "  DISTCLEAN"

## Print help
help:
	@echo "VoidKernel $(VERSION) — Build System"
	@echo ""
	@echo "Targets:"
	@echo "  all       Build the kernel ELF"
	@echo "  iso       Build a bootable ISO (requires grub-mkrescue)"
	@echo "  run       Run in QEMU"
	@echo "  debug     Run in QEMU with GDB attached"
	@echo "  symbols   List kernel symbols"
	@echo "  disasm    Disassemble kernel"
	@echo "  check     Verify build dependencies"
	@echo "  clean     Remove build artifacts"
	@echo "  distclean Remove all generated files"
	@echo ""
	@echo "Cross-compiler: $(CC)"
	@echo "NASM:           $(AS)"
	@echo "Linker:         $(LD)"

# =============================================================================
# Dependency Tracking
# Generate .d files so header changes trigger recompilation
# =============================================================================

-include $(C_OBJS:.o=.d)

$(BUILD_DIR)/%.d: %.c | $(BUILD_DIR)
	@mkdir -p $(dir $@)
	@$(CC) $(CFLAGS) -MM -MT $(BUILD_DIR)/$*.o -MF $@ $< 2>/dev/null || true
