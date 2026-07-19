#!/usr/bin/env bash
# =============================================================================
# scripts/cross_compiler.sh
#
# Build script for the x86_64-elf cross-compiler toolchain.
#
# This script downloads, configures, and builds:
#   - binutils 2.41  (linker, assembler, objdump, etc.)
#   - GCC 13.2.0     (C/C++ compiler for x86_64-elf target)
#
# The toolchain is installed to $HOME/opt/cross by default.
# After running this script, add $HOME/opt/cross/bin to your PATH.
#
# Estimated time: 20-40 minutes depending on CPU count.
# Estimated disk: ~2 GiB for source + build artifacts.
#
# Prerequisites (Ubuntu/Debian):
#   sudo apt install build-essential bison flex libgmp-dev libmpc-dev \
#                    libmpfr-dev texinfo libisl-dev wget
#
# Author: V0IDNETWORK <ilianothingg@gmail.com>
# License: MIT
# =============================================================================

set -euo pipefail

# =============================================================================
# Configuration
# =============================================================================

TARGET="x86_64-elf"
BINUTILS_VER="2.41"
GCC_VER="13.2.0"

PREFIX="${HOME}/opt/cross"
SOURCES="${HOME}/src/cross"
BUILD="${SOURCES}/build"
JOBS=$(nproc 2>/dev/null || echo 4)

BINUTILS_URL="https://ftp.gnu.org/gnu/binutils/binutils-${BINUTILS_VER}.tar.xz"
GCC_URL="https://ftp.gnu.org/gnu/gcc/gcc-${GCC_VER}/gcc-${GCC_VER}.tar.xz"

# =============================================================================
# Color output
# =============================================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${CYAN}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

# =============================================================================
# Pre-flight checks
# =============================================================================

info "VoidKernel Cross-Compiler Builder"
info "Target:    $TARGET"
info "Binutils:  $BINUTILS_VER"
info "GCC:       $GCC_VER"
info "Install:   $PREFIX"
info "Jobs:      $JOBS"
echo ""

# Check for required host tools
for tool in gcc g++ make wget tar bison flex; do
    command -v "$tool" >/dev/null 2>&1 || \
        error "Required tool not found: $tool. Install with: sudo apt install build-essential bison flex"
done

# Check for GCC build prerequisites
for lib in gmp mpc mpfr; do
    if ! pkg-config --exists "$lib" 2>/dev/null; then
        warn "$lib not found via pkg-config. Build may fail."
        warn "Install: sudo apt install libgmp-dev libmpc-dev libmpfr-dev"
    fi
done

# =============================================================================
# Setup directories
# =============================================================================

mkdir -p "$SOURCES" "$BUILD" "$PREFIX"

export PATH="$PREFIX/bin:$PATH"

# =============================================================================
# Download sources
# =============================================================================

download() {
    local url="$1"
    local file="${url##*/}"
    local dest="$SOURCES/$file"

    if [ -f "$dest" ]; then
        info "Already downloaded: $file"
        return 0
    fi

    info "Downloading: $url"
    wget -q --show-progress -O "$dest" "$url" || error "Download failed: $url"
    ok "Downloaded: $file"
}

info "Downloading sources..."
download "$BINUTILS_URL"
download "$GCC_URL"

# =============================================================================
# Build Binutils
# =============================================================================

BINUTILS_SRC="$SOURCES/binutils-${BINUTILS_VER}"
BINUTILS_BUILD="$BUILD/build-binutils"

if [ ! -d "$BINUTILS_SRC" ]; then
    info "Extracting binutils..."
    tar -xf "$SOURCES/binutils-${BINUTILS_VER}.tar.xz" -C "$SOURCES"
fi

if [ ! -f "$PREFIX/bin/${TARGET}-ld" ]; then
    info "Building binutils ${BINUTILS_VER} for ${TARGET}..."
    rm -rf "$BINUTILS_BUILD"
    mkdir -p "$BINUTILS_BUILD"

    cd "$BINUTILS_BUILD"
    "$BINUTILS_SRC/configure"  \
        --target="$TARGET"     \
        --prefix="$PREFIX"     \
        --with-sysroot         \
        --disable-nls          \
        --disable-werror       \
        --enable-lto           \
        2>&1 | tail -3

    make -j"$JOBS" 2>&1 | tail -5
    make install   2>&1 | tail -3

    ok "Binutils ${BINUTILS_VER} installed to ${PREFIX}"
else
    ok "Binutils already installed"
fi

# =============================================================================
# Build GCC (C only — kernel doesn't need C++)
# =============================================================================

GCC_SRC="$SOURCES/gcc-${GCC_VER}"
GCC_BUILD="$BUILD/build-gcc"

if [ ! -d "$GCC_SRC" ]; then
    info "Extracting GCC..."
    tar -xf "$SOURCES/gcc-${GCC_VER}.tar.xz" -C "$SOURCES"
fi

if [ ! -f "$PREFIX/bin/${TARGET}-gcc" ]; then
    info "Building GCC ${GCC_VER} for ${TARGET} (this takes a while)..."
    rm -rf "$GCC_BUILD"
    mkdir -p "$GCC_BUILD"

    cd "$GCC_BUILD"
    "$GCC_SRC/configure"            \
        --target="$TARGET"          \
        --prefix="$PREFIX"          \
        --disable-nls               \
        --enable-languages=c        \
        --without-headers           \
        --disable-multilib          \
        --disable-shared            \
        --disable-threads           \
        --disable-libssp            \
        --disable-libgomp           \
        --disable-libquadmath       \
        --disable-libatomic         \
        --disable-werror            \
        2>&1 | tail -3

    make -j"$JOBS" all-gcc         2>&1 | tail -5
    make -j"$JOBS" all-target-libgcc 2>&1 | tail -5
    make install-gcc               2>&1 | tail -3
    make install-target-libgcc     2>&1 | tail -3

    ok "GCC ${GCC_VER} installed to ${PREFIX}"
else
    ok "GCC already installed"
fi

# =============================================================================
# Verify installation
# =============================================================================

info "Verifying cross-compiler..."

if command -v "${TARGET}-gcc" >/dev/null 2>&1; then
    VERSION=$("${TARGET}-gcc" --version | head -1)
    ok "Cross-compiler ready: $VERSION"
else
    error "Cross-compiler not found in PATH. Add $PREFIX/bin to your PATH."
fi

# =============================================================================
# Final instructions
# =============================================================================

echo ""
echo "=============================================="
echo "Cross-compiler built successfully!"
echo "=============================================="
echo ""
echo "Add to your shell profile (~/.bashrc or ~/.zshrc):"
echo ""
echo "  export PATH=\"$PREFIX/bin:\$PATH\""
echo ""
echo "Then reload your shell and build VoidKernel:"
echo ""
echo "  source ~/.bashrc"
echo "  cd /path/to/voidkernel"
echo "  make iso && make run"
echo ""
