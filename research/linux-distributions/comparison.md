# Distribution comparison: evidence scope and backlog

Date: 2027-01-01. Not a completed feature-parity assessment. No distribution was
installed or benchmarked for this comparison.

| System(s) | Actual investigation | Candidate application | Status |
|---|---|---|---|
| Arch | Archiso and signing docs | Host database/boot contracts | Docs reviewed; runtime parity unproven |
| Kali | Official image selection | Distinct media workflows | Docs reviewed; toolkit not audited |
| Debian | Release policy reviewed; stable/testing/unstable distinction | Fixed-release migration candidate | No comparative build/hardware tests |
| Ubuntu | Release overview retrieved; detailed follow-up timed out | LTS migration candidate | Quantitative comparison pending |
| Fedora, RHEL, Rocky, AlmaLinux | Fedora lifecycle TLS request timed out; other systems not investigated | Update/confinement comparison | Pending, no reviewed-source credit for timeout |
| openSUSE, SLE | Not investigated | Snapshot/restore lifecycle | Pending |
| BlackArch, Parrot | Not investigated | Curated isolated tools | Pending; no repository merger |
| Mint, Pop!_OS, elementary, Zorin, MX | Not investigated | Desktop usability | Pending |
| Manjaro, EndeavourOS, Garuda | Not investigated | Derivative maintenance | Pending |
| Alpine, Gentoo, NixOS, Void Linux | Not investigated | Optional/declarative environments | Pending |
| Tails | Not investigated | Privacy threat model | Pending |
| Qubes | HTML redirect only | Isolation architecture | Pending; no equivalent guarantee |
| Raspberry Pi OS | Not investigated | ARM boot/firmware | Pending |
| Windows 11 | Not investigated | Usability comparison, not assets/code | Pending |

Each future review must cover release model, kernel, packages, repositories,
builds, security, updates, installer, Live runtime, desktop, hardware/firmware,
performance, recovery, documentation and maintenance. Separate documentation
review from actual tests. Do not fill gaps from assumptions.

References for reviewed rows: `../sources.json` and linked topic reports.
