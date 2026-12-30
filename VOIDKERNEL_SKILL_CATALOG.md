# Agent skill research and selection

Research date: 2026-12-29. Installed Codex: `codex-cli 0.180.0`.
Skills are instructions. System packages supply binaries/libraries;
toolchains combine compilers/linkers/assemblers; external applications such
as Ghidra are separate programs; MCP integrations are service/tool connectors.
No skill installs or verifies a hardware driver by itself.

## Source authenticity and maintenance

GitHub repository metadata, recursive trees and pinned source files were
retrieved over HTTPS. Organization ownership establishes source provenance,
not an independent security guarantee. Counts/activity below are observed
snapshots, not quality scores. The skills.sh directory was checked but no
unreviewed `npx` package or remote bootstrap script was executed.

| Repository | Observed stars / last push UTC | Pinned revision / review scope |
|---|---|---|
| [Trail of Bits](https://github.com/trailofbits/skills) | 9,212 / 2026-12-23 | `c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5`; eight candidate trees, 40 files / 182,196 bytes retrieved |
| [Jeffallan](https://github.com/Jeffallan/claude-skills) | 12,834 / 2026-12-23 | `2a775921812cc1621a104c29adc2a72d0d243b9d`; three candidate trees |
| [Community collection](https://github.com/sickn33/agentic-awesome-skills) | 55,813 / 2026-12-29 | `2795be24e42a8e5beae6d2cdc240c0c49ed8ab15`; four complete candidate trees; renamed repo observed |
| [OpenAI](https://github.com/openai/skills) | 30,877 / 2026-10-28 | Supported installer used; existing local security/system skills inspected for duplicates |
| [Intel](https://github.com/intel/skills) | 44 / 2026-12-24 | `47ab94dc2cd32ed0bfbe6f313689d096e0cdde66`; repository/tree metadata only; instruction and dependency retrieval incomplete after TLS failures |
| [AMD](https://github.com/amd/skills) | 546 / 2026-12-29 | `07048dfef0f0945bd5935cfca55bb062a5227f0e`; directory inventory only |
| [NVIDIA](https://github.com/NVIDIA/skills) | 4,656 / 2026-12-28 | `6082b69f5fc93f713e7a5a59f6a54708e34bb82d`; directory inventory only |

The vendor catalogs mostly concern GPU compute/inference kernels, which are
not operating-system kernels. Inventory hits are leads, not fully audited
skills. Complete SKILL.md and subtree review covered the fifteen Trail of
Bits, Jeffallan and community candidates below. The two Intel leads remain
unreviewed; their discovery is not an instruction or security review.
No authoritative specialized OS/UEFI/RISC-V driver skill passed complete
dependency and instruction review in this operation. Use primary hardware
specifications rather than filling that gap with unrelated skills.

## Candidate dispositions

| Candidate / source | Relevance and tool dependencies | Compatibility / quality decision |
|---|---|---|
| `dwarf-expert`, Trail of Bits | ELF DWARF, compiler/debugger integrity; llvm-dwarfdump/readelf, optional pyelftools | Installed pinned; Codex discovers enabled; actually validated both ELF debug sections |
| `variant-analysis`, Trail of Bits | Find repeated size/error/ownership defects; rg, optional Semgrep/CodeQL | Installed pinned; narrow manual flow supported; optional plugin workflow unavailable; templates are illustrative, not validated kernel rules |
| `audit-context-building`, Trail of Bits | Function contracts and audit context | Deferred: hard dependency on Workflow and plugin agents outside copied skill tree; local spawning also rejected by service |
| `c-review`, Trail of Bits | C/C++ review | Rejected for this task: explicitly excludes kernels/bare metal and requires unavailable Workflow/uv/plugin scripts |
| `address-sanitizer`, Trail of Bits | Useful host code memory checks; compiler runtimes | Deferred: examples confuse virtual address reservation with RSS and overgeneralize platform support; official LLVM docs used; actual ASan installed and run |
| `libfuzzer`, Trail of Bits | Host parser fuzzing; Clang/compiler-rt | Deferred: unsafe unaligned integer examples and inappropriate RSS-limit guidance; actual libFuzzer used from official LLVM documentation |
| `harness-writing`, Trail of Bits | Deterministic input harnesses | Deferred: raw casts can be unaligned/alias-unsafe; several examples need review; no bundled scripts executed |
| `coverage-analysis`, Trail of Bits | LLVM coverage/profdata | Deferred: JSON/lcov example and instrumentation guidance contain inconsistencies; tool docs govern actual setup |
| `embedded-systems`, Jeffallan | Resource/power/MCU methodology | Deferred: Cortex-M/NVIC/FreeRTOS examples differ from ARM64/GIC; IRQ restore and hardware-specific power snippets need target review |
| `cpp-pro`, Jeffallan | Future hosted C++ tools | Deferred: assumes hosted smart pointers/exceptions/standard library; duplicates existing polyglot/C++ guidance; kernel is C |
| `debugging-wizard`, Jeffallan | General reproduction and diagnosis | Deferred as overlapping installed `systematic-debugging`; no new capability justifies another auto-trigger |
| `binary-analysis-patterns`, community | x86/ARM disassembly and ABI recognition | Deferred: broad aggregator provenance and non-assemblable illustrative snippets; binutils/LLVM/GDB provide actual analysis |
| `firmware-analyst`, community | Firmware inventory/emulation | Rejected for install: explicitly missing support scripts; rootful emulation examples and broad device probing workflow unnecessary for source kernel work |
| `ghidra-reverse`, community | Ghidra static/headless analysis | Deferred: tool-index/bootstrap/sibling skills and ExportDecomp.py not established; Ghidra/MCP not installed |
| `assembly-instructions`, community | Furniture instructions | Rejected after full read: name collision, unrelated to CPU assembly |
| `linux-perf`, Intel | Potential host Linux performance/PMU guidance | Unreviewed lead: complete instructions/dependency tree could not be retrieved; not installed. Actual host PMU availability remains unverified |
| `performance-patterns`, Intel | Potential x86 performance guidance | Unreviewed lead: complete instructions/dependency tree could not be retrieved; not installed. Kernel SIMD/FP state management remains unimplemented |

The attempted `reverse-engineer` community path was absent in the pinned
tree; no content or compatibility judgment is invented for it. No bundled
runtime scripts exist in the two installed skill directories. Their assets,
references, optional CodeQL/Semgrep templates and interface metadata were
inspected; templates require project-specific validation and do not expand
authorization. Other language query templates are not kernel analysis tools.

## Existing skills and conflicts

`modern-c-cpp-standards` provided the useful rule to pin compiler language
mode and detect keyword changes. Its future compiler/version claims are
not assumed true without actual compiler checks. `retrofit-kotlin` applies
to Android client HTTP libraries, not a kernel network stack. `frontend-design`
is for later user experience design. `find-skills` guided discovery.
`insta-audit` is Instagram analytics through Treg and is unrelated; no account,
Treg install or social-data request was made.

No malicious exfiltration, hidden executable installer or credential-reading
instruction was identified in the installed pair. This is a bounded review,
not proof against all future upstream changes. The pin is retained; updates
require a new review. Installed upstream licenses remain separate from
VOIDKERNEL's MIT source license.
