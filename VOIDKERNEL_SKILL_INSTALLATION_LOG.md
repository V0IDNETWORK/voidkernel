# Skill and engineering environment installation log

Date: 2026-12-29. User authorized selective skills and real toolchain setup.

1. Read invoked local skills and supported Codex installer/helper code,
   including archive path/link checks. `insta-audit` identified as irrelevant.
2. Checked skills.sh and GitHub primary repositories; saved metadata and
   recursive trees. Pinned candidate downloads went to `build/skill-review/`.
   Full candidate manifest includes SHA-256 per file. No candidate script was run.
3. Reviewed complete SKILL.md files and supporting trees for fifteen named
   candidates. Two additional Intel leads could not be fully retrieved and
   remain unreviewed. Rejected/deferred incompatible, duplicate, incomplete
   or misleading candidates as recorded in the catalog.
4. Ran the supported installer:

   ```powershell
   python C:/Users/ilian/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo trailofbits/skills --ref c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5 --method download --path plugins/dwarf-expert/skills/dwarf-expert plugins/variant-analysis/skills/variant-analysis
   ```

5. Installer reported both destinations successfully. Fresh Codex 0.180.0
   app-server discovery returned both enabled for the VOIDKERNEL working
   directory. Saved discovery and installed-file hashes.
6. Verified practical use: structural DWARF checks on actual x86_64 and ARM64
   ELFs and a manual repository-wide variant search of boot tag iteration
   and inverted negative status returns. No optional Workflow, Semgrep or
   CodeQL tool execution is claimed.
7. Installed signed Ubuntu repository packages through apt inside existing
   WSL Ubuntu, including LLVM/Clang/LLD/compiler-rt, ARM/RISC-V binutils,
   ARM QEMU, GDB multiarch, LLDB, strace, cppcheck, shellcheck, DT compiler,
   pytest and EFI GRUB. apt also upgraded existing QEMU dependencies.
   Existing GCC/NASM/binutils/OVMF/GRUB/xorriso were retained.

Initial `sudo -n` required authentication; the documented WSL root-user
interface was available and used for authorized package management. No
security-policy/PMU sysctl was lowered, Windows driver installed, physical
device flashed or host boot configuration modified.

Network failures: several source pages returned 403; Intel raw dependency
downloads twice failed TLS handshakes, so no Intel skills were installed.
Web attempts did not provide reviewable Intel instruction content, so neither
entry instructions nor dependency review are claimed complete. Multi-agent
service calls returned HTTP 403, so audits continued in one agent.

Rollback: installed skills can be disabled through Codex skill configuration
or removed individually after verifying the paths above. apt package
changes are recorded in `/var/log/apt/history.log` inside WSL; review that
transaction before any removal, especially shared QEMU dependencies.
