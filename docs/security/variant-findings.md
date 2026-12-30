# Repeated-defect analysis

Date: 2026-12-29. Applied the pinned Trail of Bits `variant-analysis` manual
workflow to known defects. No Workflow/CodeQL/Semgrep execution is claimed.

| Search | Exact/root cause and scope | Matches / disposition |
|---|---|---|
| Original `offset += ALIGN_UP(tag->size` | Tag-controlled iteration without minimum size or remaining-span checks | Original PMM and framebuffer; PMM replaced by bounded adapter, inactive framebuffer still unsafe |
| `offset.*ALIGN_UP` across all C source | Generalized iteration spelling | Current legacy framebuffer loop remains; no other current C iterator match |
| `return -STATUS` | Already negative status constants negated into success | 10 return statements in `sys/syscall.c`; all remain dormant prototype debt |
| `frame->rax.*-STATUS` | Same error-sign cause through register return | One additional invalid-syscall result in `sys/syscall.c` |

Root cause one: untrusted binary metadata reaches an iteration/arithmetic
operation without size/progress bounds. Root cause two: a negative-status API
is treated as though its constants were positive errno values. The entire
source tree was searched, excluding generated build/third-party review data.

The two metadata consumers are confirmed by reading enclosing functions and
callers. PMM was boot reachable; framebuffer has no active caller. The latter
is a high-impact activation blocker with lower present exposure. All eleven
status-sign sites are real semantic defects but no user syscall dispatcher is
linked into the validated image. No remote/user exploitability is claimed.

Regression controls: parser unit/fuzz tests exercise malformed sizes/strides;
the trusted build excludes the raw framebuffer/parser and syscall dispatcher.
Before activating a syscall or framebuffer path, replace their parser/return
contracts and require error-path tests. A simple `rg -n -- '-STATUS_' sys/`
is a CI-ready activation check; enabling that whole directory must not retain
these hits. Generic bundled CodeQL templates are not proven kernel rules and
were not used as evidence.
