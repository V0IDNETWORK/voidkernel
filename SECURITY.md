# Security Policy

## Supported Versions

VoidKernel is in early development (Stage 1). Only the latest commit on `main` is supported.

| Version | Supported |
|---------|-----------|
| main (latest) | ✅ |
| Any tagged release | ✅ |
| Older commits | ❌ |

---

## Reporting a Vulnerability

**Please do NOT open a public GitHub issue for security vulnerabilities.**

Report security vulnerabilities via private email:

**Email:** ilianothingg@gmail.com  
**Subject:** `[SECURITY] VoidKernel: <brief description>`

Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

You will receive an acknowledgment within **72 hours**.

---

## Security Design Principles

VoidKernel is designed with security as a first-class concern:

### Privilege Separation
- Ring 0 (kernel) and Ring 3 (user) are strictly separated
- Syscall interface validates all user-supplied pointers and arguments
- The TSS RSP0 ensures kernel stack isolation per-process

### Memory Safety
- NX (No-Execute) bit enabled via EFER.NXE
- Kernel stack guard pages planned (Stage 2)
- PMM validates all allocation requests
- VMM enforces page-level access control

### Interrupt Safety
- ISR stubs save and restore all registers atomically
- Critical exceptions (DF, NMI, MCE) use dedicated IST stacks
- PIC properly remapped to avoid exception vector conflicts

### Future Security Features (Roadmap)
- KASLR (Kernel Address Space Layout Randomization) — Stage 6
- SMEP (Supervisor Mode Execution Prevention) — Stage 6
- SMAP (Supervisor Mode Access Prevention) — Stage 6
- Stack canaries in kernel functions — Stage 10
- Capabilities-based access control — Stage 10
- Seccomp-style syscall filtering — Stage 10
- Audit subsystem — Stage 10

---

## Scope

The following are in scope for security reports:

- Kernel privilege escalation from ring 3 to ring 0
- Memory safety bugs (buffer overflow, use-after-free, double-free)
- Integer overflows in memory allocation
- Improper validation of user-supplied data in syscall handlers
- Information disclosure (kernel addresses leaked to userspace)
- Denial of service via kernel panic from userspace input

---

## Out of Scope

- Issues in the QEMU emulator itself
- Issues in GRUB2 bootloader
- Issues that require physical access to the machine
- Theoretical/future-stage vulnerabilities in unimplemented features

---

## Disclosure Policy

1. You report the issue privately
2. We acknowledge within 72 hours
3. We investigate and develop a fix
4. We coordinate a disclosure timeline with you
5. Fix is committed and credited to the reporter (if desired)
6. Public disclosure after fix is merged

We follow responsible disclosure and appreciate researchers who do the same.
