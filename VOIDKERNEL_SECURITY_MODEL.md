# Security model

Designed policy; present limitations are in [security audit](VOIDKERNEL_SECURITY_AUDIT.md).

## Principals and objects

Every process has an identity, package origin, resource account and handle
table. A native handle designates an object and a subset of rights: read,
write, execute, map, signal, wait, transfer, configure or administer. Rights
are checked at the operation, cannot be expanded by transfer, and are tied
to generation and lifetime. A pathname or PID alone never conveys authority.
Bootstrap grants only enumerated service capabilities.

Memory isolation requires separate page tables, supervisor mappings shared
only where needed, W^X, NX data, read-only text, unmapped null and guards.
Validate user ranges with subtraction-based overflow checks, then copy with
fault recovery; a numerical range check alone is not safe user access.
Protect shared memory and DMA with pinned ownership, device mappings and
IOMMU domains where the platform supports them. Without DMA isolation,
user-space driver security claims must state that limitation.

## Policy/service boundaries

Identity/authentication, package management, network policy, filesystems and
graphics policy execute as separate restricted services when the process
substrate exists. Each operation has requester identity, validated bounded
arguments, object rights, result and resource charging. Audit logs avoid
secrets and include policy changes, executable origin, privileged grants and
driver lifecycle failures. Log access itself is permission-controlled.

Cryptography uses established reviewed implementations, known-answer and
interoperability tests, entropy qualification, secret zeroization and a
dedicated keystore boundary. Do not invent ciphers, signatures or a new
cryptanalytic research program. Secure Boot requires a specified trust root,
signed artifacts, key revocation and recovery policy; GRUB/OVMF boot alone
provides none of these guarantees.

## Release gates

Untrusted applications require v0.2 protected execution and v0.3 handle/IPC
checks. Optional modules require relocation validation, signed provenance,
rights scoping, reference drainage and DMA quiescence. Updates require
authenticated metadata, anti-rollback policy compatible with recovery,
atomic activation and power-loss tests. Stack canaries need runtime guard
initialization and a failure path; ASLR needs credible entropy and a tested
relocator. Neither should be toggled on merely for a checklist.

AI, security tools, games, media parsers and compatibility runtimes receive
no ambient administrator authority. Sensitive operations require explicit
user authorization through an independent policy broker. Disabling an
optional profile must remove its services and retained capabilities.
