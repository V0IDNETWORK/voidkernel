# Installed and verified Agent Skills

| Skill | Installed location | Upstream revision | Evidence |
|---|---|---|---|
| dwarf-expert | `C:/Users/ilian/.codex/skills/dwarf-expert/SKILL.md` | Trail of Bits `c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5` | Codex `skills/list` returns enabled; llvm-dwarfdump verifies x86 and ARM images |
| variant-analysis | `C:/Users/ilian/.codex/skills/variant-analysis/SKILL.md` | Same pinned revision | Codex `skills/list` returns enabled; manual repeated-defect review documented |

The supported Codex `skill-installer` helper performed the installation into
the user skill directory. No existing skill was overwritten and no unrelated
global configuration was changed. Both are available to future turns; the
active turn also read their exact installed-equivalent pinned instructions.

`python tools/verify_codex_skills.py` starts the installed Codex app server
without a model turn, initializes it and issues `skills/list` with this
project's absolute working directory and `forceReload: true`. It asserts both
names are enabled and writes `build/test-results/codex-skill-discovery.json`.
This verifies actual Codex discovery, not merely file presence.

Installed skill file hashes are retained in `docs/toolchain/installed-skills.json`.
Tool availability and runtime tests remain separate from discovery. No MCP
integration, Ghidra, IDA, firmware flasher or native VOIDKERNEL application was
installed by installing these skills.
