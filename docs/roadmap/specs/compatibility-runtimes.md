# Execution provider and compatibility layers

Status: designed / research; implementation is limited to the current state below.

## Current state
No native app runtime or foreign compatibility. ELF prototypes do not establish execution.

## Required research
Linux ABI/POSIX subset; Wine/Proton Unix services; PE imports/relocations; ART/Binder/bionic; Wasm/WASI; JVM/CLR; FEX/Box64 host dependencies. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Unprivileged runtime broker selects explicit providers by format+ISA+ABI+dependencies. CPU translation and OS API compatibility are distinct.

## Exact files and components affected
new services/runtime/; new include/runtime/provider.h; new runtimes/native/; new runtimes/wasm/; new runtimes/posix/; new sdk/runtime-manifest.json. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Bounded recognition; provider capability/version contract; dependency resolution; native provider first; Wasm/interpreter port; evaluate foreign API/CPU providers only with conformance workload.

## Dependencies
native-runtime, packages, IPC, security, threading/VM/graphics as required.

## Security implications
No provider self-grants; JIT W^X transitions; unknown binaries never run privileged; charge helpers/shared buffers to originating app.

## Testing requirements
Wrong format/ISA/ABI, missing library, denied grant, provider crash, JIT limits, differential app behavior and measured overhead.

## Acceptance criteria
Supported workload matrix actually executes under sandbox; unsupported files receive accurate diagnostics; no claim from format recognition alone.

## Potential failure scenarios
Wrong ABI silently selected, dependency substitution, provider escapes quota, emulation present but host API missing.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
