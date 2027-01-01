# Security audit: bounded initial pass

Date: 2027-01-01. Not a complete vulnerability assessment.

| Finding | Impact | Remediation / status |
|---|---|---|
| Legacy acceptance reports bypass newer recovery requirements | Incomplete evidence could pass local checks | Require schema 2; regression added |
| Boolean/float exit-code coercion | Non-integer evidence interpreted as success | Exact integer type required; regression added |
| Ambiguous QEMU command / wrong media path | Report media inconsistent with invocation | Validate argument list and exact recorded ISO operand |
| Alternative storage/firmware overrides | Claimed installed/UEFI boot inconsistent with command | Restrict to current supported harness options, drives, devices and OVMF |
| Paired phases use different target disks | Installation/restore unrelated to subsequent boot | Require target continuity within install and restore pairs |
| Missing/contradictory details and numeric summaries | PASS labels could conceal invalid evidence | Require detail records, critical schemas and recomputed summary consistency |
| Missing staged app | Build cannot legitimately deliver advertised app set | Keep staging refusal; implementation pending |
| Incomplete hardware/signing/licensing review | Public readiness unproven | Publication blocked; no Stable claim |

Local report validation is not cryptographic attestation. A forged report with
self-consistent contents is not made trustworthy by schema checks. Final acceptance
requires independently reproduced tests and signed, immutable artifact metadata.

Existing signing tool was inspected and its disposable-key regressions executed.
No production credentials, signing keys or external accounts were requested.
No packages, drivers or repositories were installed. No internal disk was attached
to a destructive test. No system-wide Tor routing was enabled.

Remaining review: privileged installer and recovery complete flow, authorization,
Live disk writes, update trust, AppArmor enforcement, actual firewall rules,
Tor verification, package vulnerabilities, sources/licenses, device firmware,
secrets scanning and independent full-source review. Unknown is not secure.
