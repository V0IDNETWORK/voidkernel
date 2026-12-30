# Optional security research workstation

Status: designed. This is an optional package profile over the same native
platform, not a privileged kernel mode. It supports authorized defensive
analysis, debugging, fuzzing, network/protocol diagnostics, binary inspection,
forensics and isolated malware analysis. Cryptographic work is limited to
secure implementation/integration and functional/security-proof work, not
breaking or assessing weaknesses in cryptographic protections.

Start with source inspection, ELF/DWARF tools, GDB/LLDB, LLVM sanitizers,
libFuzzer/AFL++ and packet capture interfaces with narrowly granted rights.
Later evaluate Ghidra, radare2, Wireshark and forensic tooling through their
actual dependencies and native runtime requirements. Installing a skill for
a tool does not install the tool, and host tools do not establish native ports.

Labs use disposable virtual machines or equivalently enforced isolation,
explicit network attachment, no host credentials, quotas, snapshots and
resettable storage. Malware samples are inert by default. Packet capture,
raw sockets, debugger attachment, device access and VM management are
separate capabilities, granted per task. Security tools have no ambient
administrator authority.

Acceptance: tools cannot inspect another user's memory or secrets without a
grant; a lab cannot access production/host networks by default; teardown
revokes handles and frees resources; audit trails identify privileged capture
and debug actions. VM snapshots require backing-store correctness and
versioned device state before recovery claims.
