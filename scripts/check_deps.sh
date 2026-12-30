#!/usr/bin/env bash
# Tool presence is not functionality: make test performs executable validation.
set -euo pipefail
missing=0
for tool in clang ld.lld llvm-objcopy gcc make nasm grub-mkrescue grub-file xorriso mcopy qemu-system-x86_64 qemu-system-aarch64 qemu-system-riscv64 python3; do
    if command -v "$tool" >/dev/null 2>&1; then
        printf 'Required: %-26s %s\n' "$tool" "$(command -v "$tool")"
    else
        printf 'Missing required tool: %s\n' "$tool"
        missing=1
    fi
done
for firmware in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_VARS_4M.fd; do
    if [[ ! -r "$firmware" ]]; then
        printf 'Missing UEFI test firmware: %s\n' "$firmware"
        missing=1
    fi
done
for tool in gdb gdb-multiarch llvm-dwarfdump llvm-cov llvm-profdata cppcheck shellcheck; do
    if command -v "$tool" >/dev/null 2>&1; then
        printf 'Analysis: %s available\n' "$tool"
    else
        printf 'Optional analysis tool unavailable: %s\n' "$tool"
    fi
done
exit "$missing"
