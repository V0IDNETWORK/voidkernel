# VOIDKERNEL: explicit bare-metal targets; invoke from Linux or WSL.
.DEFAULT_GOAL := all
ARCH ?= x86_64
TOOLCHAIN ?= llvm
BUILD_DIR ?= build/$(ARCH)
ARM64_BUILD_DIR ?= build/aarch64
RISCV64_BUILD_DIR ?= build/riscv64
PYTHON ?= python3
NASM ?= nasm
CSTD ?= -std=gnu17
OPT ?= -O2 -g
COMMON_FLAGS := $(CSTD) $(OPT) -ffreestanding -fno-builtin -fno-stack-protector \
    -fno-pie -fno-pic -fno-common -fno-asynchronous-unwind-tables \
    -Wall -Wextra -Werror -Wstrict-prototypes -Wmissing-prototypes -Iinclude

ifeq ($(TOOLCHAIN),llvm)
CC := clang
LD := ld.lld
TARGET_FLAGS := --target=$(ARCH)-none-elf
else ifeq ($(TOOLCHAIN),gcc)
CC := gcc
LD := ld
ifneq ($(findstring linux,$(shell $(CC) -dumpmachine 2>/dev/null)),linux)
$(error GCC validation path requires an ELF Linux compiler; use TOOLCHAIN=llvm)
endif
else ifeq ($(TOOLCHAIN),cross)
CC := $(ARCH)-elf-gcc
LD := $(ARCH)-elf-ld
else
$(error Unknown TOOLCHAIN=$(TOOLCHAIN))
endif

KERNEL := $(BUILD_DIR)/voidkernel.elf
ISO := $(BUILD_DIR)/voidkernel.iso
ifeq ($(ARCH),x86_64)
ARCH_FLAGS := -m64 -march=x86-64 -mcmodel=small -mno-red-zone -mno-mmx -mno-sse -mno-sse2
LINK_SCRIPT := linker.ld
C_SRCS := kernel/main.c kernel/init.c kernel/log.c kernel/panic.c kernel/boot_info.c \
    arch/x86_64/cpu/gdt.c arch/x86_64/cpu/idt.c arch/x86_64/cpu/isr.c \
    mm/pmm.c mm/vmm.c mm/heap.c fs/ramfs.c kernel/pe.c proc/user.c drivers/serial/serial.c drivers/vga/vga.c \
    drivers/timer/timer.c drivers/keyboard/keyboard.c drivers/mouse/mouse.c drivers/pci/pci.c drivers/device.c \
    drivers/display/display.c drivers/display/canvas.c kernel/desktop.c lib/string.c lib/stdio.c
ASM_SRCS := arch/x86_64/boot/boot.asm arch/x86_64/cpu/gdt.asm arch/x86_64/cpu/isr.asm arch/x86_64/cpu/user.asm
ASM_OBJS := $(addprefix $(BUILD_DIR)/,$(addsuffix .o,$(ASM_SRCS)))
LDEMULATION := elf_x86_64
else ifeq ($(ARCH),aarch64)
ifneq ($(TOOLCHAIN),llvm)
$(error ARM64 currently requires TOOLCHAIN=llvm)
endif
ARCH_FLAGS := -march=armv8-a -mgeneral-regs-only -mstrict-align
LINK_SCRIPT := arch/aarch64/linker.ld
C_SRCS := arch/aarch64/main.c arch/common/virt.c kernel/fdt.c mm/heap.c fs/ramfs.c lib/string.c
ASM_OBJS := $(BUILD_DIR)/arch/aarch64/boot/entry.S.o $(BUILD_DIR)/arch/aarch64/vectors.S.o
LDEMULATION := aarch64elf
all: $(BUILD_DIR)/voidkernel.bin
$(BUILD_DIR)/voidkernel.bin: $(KERNEL)
	llvm-objcopy -O binary $< $@
else ifeq ($(ARCH),riscv64)
ifneq ($(TOOLCHAIN),llvm)
$(error RISC-V currently requires TOOLCHAIN=llvm)
endif
ARCH_FLAGS := -march=rv64imac_zicsr_zifencei -mabi=lp64 -mcmodel=medany -mno-relax
LINK_SCRIPT := arch/riscv64/linker.ld
C_SRCS := arch/riscv64/main.c arch/common/virt.c kernel/fdt.c mm/heap.c fs/ramfs.c lib/string.c
ASM_OBJS := $(BUILD_DIR)/arch/riscv64/boot/entry.S.o $(BUILD_DIR)/arch/riscv64/vectors.S.o
LDEMULATION := elf64lriscv
all: $(BUILD_DIR)/voidkernel.bin
$(BUILD_DIR)/voidkernel.bin: $(KERNEL)
	llvm-objcopy -O binary $< $@
else
$(error ARCH=$(ARCH) has no implementation. Supported: x86_64 aarch64 riscv64)
endif

CFLAGS := $(TARGET_FLAGS) $(COMMON_FLAGS) $(ARCH_FLAGS)
C_OBJS := $(addprefix $(BUILD_DIR)/,$(addsuffix .o,$(C_SRCS)))
OBJS := $(ASM_OBJS) $(C_OBJS)
ifeq ($(ARCH),x86_64)
OBJS += $(BUILD_DIR)/apps/embedded.o
WINAPP_DIR := $(BUILD_DIR)/winapps
$(WINAPP_DIR)/.stamp: $(wildcard apps/win32/*) tools/build_winapps.py
	$(PYTHON) tools/build_winapps.py --output $(WINAPP_DIR)
$(BUILD_DIR)/apps/embedded.o: $(WINAPP_DIR)/.stamp
	@mkdir -p $(dir $@)
	$(NASM) -f elf64 -o $@ $(WINAPP_DIR)/embedded.asm
endif
PROTOTYPES := kernel/elf.c proc/process.c sched/scheduler.c sys/syscall.c fs/vfs.c \
    net/net.c lib/mem.c drivers/framebuffer/framebuffer.c \
    arch/x86_64/cpu/smp.c arch/x86_64/mm/paging.c

.PHONY: all iso run run-uefi debug check test test-host test-boot test-uefi test-arm64 test-riscv64 \
    prototypes clean help static-analysis fuzz FORCE test-harness
FORCE:
$(BUILD_DIR)/.build-config: FORCE
	@mkdir -p $(BUILD_DIR)
	@$(PYTHON) tools/build_config.py $@ "$(CC)" "$(LD)" "$(CFLAGS)" "$(NASM)"
$(OBJS): $(BUILD_DIR)/.build-config
ifeq ($(ARCH),x86_64)
$(addprefix $(BUILD_DIR)/,$(addsuffix .o,$(PROTOTYPES))): $(BUILD_DIR)/.build-config
endif
all: $(KERNEL)
$(KERNEL): $(OBJS) $(LINK_SCRIPT)
	$(LD) -m $(LDEMULATION) -T $(LINK_SCRIPT) --no-undefined -z max-page-size=0x1000 \
	    -Map=$(BUILD_DIR)/voidkernel.map -o $@ $(OBJS)

$(BUILD_DIR)/%.c.o: %.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -MMD -MP -c $< -o $@
$(BUILD_DIR)/%.asm.o: %.asm
	@mkdir -p $(dir $@)
	$(NASM) -f elf64 -g -F dwarf -o $@ $<
$(BUILD_DIR)/%.S.o: %.S
	@mkdir -p $(dir $@)
	$(CC) $(TARGET_FLAGS) $(ARCH_FLAGS) -g -c $< -o $@

ifeq ($(ARCH),x86_64)
iso: $(ISO)
$(ISO): $(KERNEL) scripts/grub.cfg
	grub-file --is-x86-multiboot2 $(KERNEL)
	@mkdir -p $(BUILD_DIR)/iso/boot/grub
	cp $(KERNEL) $(BUILD_DIR)/iso/boot/voidkernel.elf
	cp scripts/grub.cfg $(BUILD_DIR)/iso/boot/grub/grub.cfg
	grub-mkrescue -o $@ $(BUILD_DIR)/iso
run: iso
	qemu-system-x86_64 -accel tcg -m 128M -cdrom $(ISO) -serial stdio -no-reboot
run-uefi: iso
	@mkdir -p $(BUILD_DIR)/firmware
	cp /usr/share/OVMF/OVMF_VARS_4M.fd $(BUILD_DIR)/firmware/OVMF_VARS.fd
	qemu-system-x86_64 -accel tcg -m 128M \
	    -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
	    -drive if=pflash,format=raw,file=$(BUILD_DIR)/firmware/OVMF_VARS.fd \
	    -cdrom $(ISO) -serial stdio -no-reboot
debug: iso
	qemu-system-x86_64 -accel tcg -m 128M -cdrom $(ISO) -serial stdio \
	    -S -gdb tcp:127.0.0.1:1234 -no-reboot
prototypes: $(addprefix $(BUILD_DIR)/,$(addsuffix .o,$(PROTOTYPES)))
else
iso run-uefi prototypes debug:
	@echo 'This target is x86_64-only'; exit 1
ifeq ($(ARCH),aarch64)
run: all
	qemu-system-aarch64 -M virt -cpu cortex-a53 -accel tcg -m 128M -smp 1 \
	    -kernel $(BUILD_DIR)/voidkernel.bin -nographic -monitor none -nic none
else
run: all
	qemu-system-riscv64 -M virt -cpu rv64 -accel tcg -m 128M -smp 1 \
	    -bios default -kernel $(KERNEL) -nographic -monitor none -nic none
endif
endif

check:
	bash scripts/check_deps.sh
test-host:
	$(PYTHON) tests/run_host_tests.py
test-boot: iso
	$(PYTHON) tests/boot_test.py --iso $(ISO)
test-uefi: iso
	$(PYTHON) tests/boot_test.py --iso $(ISO) --firmware uefi
test-arm64:
	$(MAKE) ARCH=aarch64 TOOLCHAIN=llvm BUILD_DIR=$(ARM64_BUILD_DIR) all
	$(PYTHON) tests/boot_test.py --arch aarch64 --kernel $(ARM64_BUILD_DIR)/voidkernel.bin
test-riscv64:
	$(MAKE) ARCH=riscv64 TOOLCHAIN=llvm BUILD_DIR=$(RISCV64_BUILD_DIR) all
	$(PYTHON) tests/boot_test.py --arch riscv64 --kernel $(RISCV64_BUILD_DIR)/voidkernel.elf
test-harness:
	$(PYTHON) tests/negative_boot_test.py
test: test-host test-boot test-uefi test-arm64 test-riscv64 test-harness
static-analysis:
	cppcheck --error-exitcode=1 --enable=warning,performance,portability \
	    --inline-suppr --suppress=missingIncludeSystem -Iinclude kernel/boot_info.c mm/pmm.c
fuzz:
	@mkdir -p build/fuzz
	clang -std=gnu17 -g -O1 -fsanitize=fuzzer,address,undefined -fno-builtin \
	    -DVOIDKERNEL_HOST_TEST -Iinclude tests/fuzz_boot_info.c kernel/boot_info.c \
	    lib/string.c -o build/fuzz/boot_info
	$(PYTHON) tools/seed_fuzz.py
	build/fuzz/boot_info -seed=1 -runs=10000 -max_len=4096 -timeout=2 -rss_limit_mb=512 build/fuzz/corpus
	$(PYTHON) tools/build_winapps.py --output build/fuzz/winapps
	$(PYTHON) tools/seed_format_fuzz.py
	clang -std=gnu17 -g -O1 -fsanitize=fuzzer,address,undefined -fno-builtin \
	    -DVOIDKERNEL_HOST_TEST -Iinclude tests/fuzz_pe.c kernel/pe.c lib/string.c -o build/fuzz/pe
	build/fuzz/pe -seed=1 -runs=10000 -max_len=65536 -timeout=2 -rss_limit_mb=512 build/fuzz/pe-corpus
	clang -std=gnu17 -g -O1 -fsanitize=fuzzer,address,undefined -fno-builtin \
	    -DVOIDKERNEL_HOST_TEST -Iinclude tests/fuzz_fdt.c kernel/fdt.c lib/string.c -o build/fuzz/fdt
	build/fuzz/fdt -seed=1 -runs=10000 -max_len=65536 -timeout=2 -rss_limit_mb=512 build/fuzz/fdt-corpus
clean:
	$(PYTHON) tools/clean_build.py $(BUILD_DIR)
help:
	@echo 'make [ARCH=x86_64|aarch64|riscv64] [TOOLCHAIN=llvm|gcc|cross] all|iso|run|test|check'
-include $(C_OBJS:.o=.d)
-include $(addprefix $(BUILD_DIR)/,$(addsuffix .d,$(PROTOTYPES)))
