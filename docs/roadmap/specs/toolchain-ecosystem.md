# Toolchain, language and SDK evolution

Status: designed / research; implementation is limited to the current state below.

## Current state
LLVM bare-metal x86/ARM builds and independent GCC x86 validation work; no native compiler/runtime.

## Required research
ELF ABI/TLS/debug info, Clang/GCC targets, Rust no_std, C++ runtime subset, linker reproducibility, source provenance and eventual self-hosting requirements. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Keep compiler/ISA targets explicit and C17 pinned. Introduce C23/C++/Rust only with feature/runtime matrices; defer custom compiler/language.

## Exact files and components affected
Makefile; linker.ld; arch/aarch64/linker.ld; scripts/cross_compiler.sh; new toolchain/manifest.json; new sdk/; docs/toolchain/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Record package/digest manifests; replace unchecked source downloads; SDK headers/CRT; deterministic path maps; compiler/linker tests; debug symbol validation; port languages incrementally.

## Dependencies
native-runtime for hosted code; testing-infrastructure.

## Security implications
Toolchains are trusted supply-chain inputs; no unsigned arbitrary install scripts; separate test/debug from production hardening.

## Testing requirements
Compile/link/run ABI probes on both targets, DWARF validation, two clean output comparisons and SDK sample programs.

## Acceptance criteria
Documented clean host can reproduce kernel/SDK artifacts and a native application with recorded tool versions and no ABI ambiguity.

## Potential failure scenarios
MinGW fallback emits PE, wrong compiler default, missing runtime helper, nondeterministic build path or archive.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
