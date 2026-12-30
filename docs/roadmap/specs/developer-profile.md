# Developer SDK and native tooling profile

Status: designed / research; implementation is limited to the current state below.

## Current state
Host engineering tools work; native terminal/toolchains/languages/IDE support do not exist.

## Required research
libc/POSIX and language runtime dependencies; debugger protocols; package/build tools; SSH/network security; container/VM prerequisites. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
Developer profile is optional packages over shared core and rights. Cross SDK precedes native self-hosting.

## Exact files and components affected
new sdk/; new user/terminal/; new user/shell/; new ports/clang/; new ports/git/; new ports/python/; new profiles/developer/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Native shell/utilities/environment; SDK examples; Git/build/debug tools; remote workflow; C/C++ then Rust/Python/Go/Java/JS/.NET/Dart/Kotlin when runtime suites pass.

## Dependencies
native-runtime, storage, networking, packages and graphics for IDEs.

## Security implications
Build scripts execute as user in constrained workspaces; credentials scoped; no compiler service ambient kernel privilege.

## Testing requirements
Compile/run/debug native sample, Git round trip with isolated fixture, repeated builds, tool failure, SDK version mismatch and resource accounting.

## Acceptance criteria
Documented SDK builds a working native package; native tooling claims require their real test suites and reproducible installation.

## Potential failure scenarios
Missing TLS/TLS-storage runtime support, incompatible libc semantics, debugger sees another user, build cache leaks secrets.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
