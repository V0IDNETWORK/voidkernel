#!/usr/bin/env bash
# =============================================================================
# scripts/check_deps.sh
#
# Verify that all required tools for building VoidKernel are installed.
# Exits with code 0 if all dependencies are satisfied, 1 otherwise.
#
# Author: V0IDNETWORK <ilianothingg@gmail.com>
# License: MIT
# =============================================================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'  # No Color

PASS=0
FAIL=0

check_tool() {
    local name="$1"
    local cmd="$2"
    local install_hint="${3:-}"

    printf "  %-30s" "$name"

    if command -v "$cmd" >/dev/null 2>&1; then
        local version
        version="$("$cmd" --version 2>&1 | head -1 | cut -c1-50)"
        echo -e "${GREEN}[OK]${NC} $version"
        PASS=$((PASS + 1))
    else
        echo -e "${RED}[MISSING]${NC}"
        if [ -n "$install_hint" ]; then
            echo -e "    ${YELLOW}Install: $install_hint${NC}"
        fi
        FAIL=$((FAIL + 1))
    fi
}

check_cross() {
    local prefix="$1"
    local cmd="${prefix}-gcc"
    printf "  %-30s" "$cmd (cross-compiler)"

    if command -v "$cmd" >/dev/null 2>&1; then
        local version
        version="$("$cmd" --version 2>&1 | head -1 | cut -c1-50)"
        echo -e "${GREEN}[OK]${NC} $version"
        PASS=$((PASS + 1))
    else
        echo -e "${RED}[MISSING]${NC}"
        echo -e "    ${YELLOW}Run: bash scripts/cross_compiler.sh${NC}"
        FAIL=$((FAIL + 1))
    fi
}

echo -e "${CYAN}VoidKernel — Dependency Check${NC}"
echo "======================================"
echo ""

echo "=== Cross-Compiler Toolchain ==="
check_cross "x86_64-elf"

echo ""
echo "=== Assembler ==="
check_tool "NASM" "nasm" "sudo apt install nasm"

echo ""
echo "=== Build Tools ==="
check_tool "GNU Make" "make" "sudo apt install make"
check_tool "Bash" "bash" "sudo apt install bash"
check_tool "grub-mkrescue" "grub-mkrescue" "sudo apt install grub-pc-bin grub-common"
check_tool "xorriso" "xorriso" "sudo apt install xorriso"

echo ""
echo "=== Emulator & Debugging ==="
check_tool "QEMU (x86_64)" "qemu-system-x86_64" "sudo apt install qemu-system-x86"
check_tool "GDB" "gdb" "sudo apt install gdb"

echo ""
echo "=== Optional Tools ==="
check_tool "mtools" "mtools" "sudo apt install mtools" || true
check_tool "Python3" "python3" "sudo apt install python3" || true
check_tool "doxygen" "doxygen" "sudo apt install doxygen" || true

echo ""
echo "======================================"

if [ "$FAIL" -eq 0 ]; then
    echo -e "${GREEN}All required dependencies satisfied! ($PASS/$PASS)${NC}"
    echo ""
    echo "Build the kernel:   make"
    echo "Build ISO:          make iso"
    echo "Run in QEMU:        make run"
    exit 0
else
    echo -e "${RED}Missing $FAIL required dependencies ($PASS passed).${NC}"
    echo ""
    echo "Install missing tools, then run: bash scripts/check_deps.sh"
    exit 1
fi
