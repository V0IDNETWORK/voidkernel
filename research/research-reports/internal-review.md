# Internal adversarial review and regression verification

## Application Center and capacity continuation

A fresh-context internal reviewer examined Center/backend, capacity and focused
tests without editing files or running actual package mutations. Initial findings
included unsupported-prompt stranding, cancellation-poisoned ownership, virtual
storage accepted as physical evidence, missing edition probes, mounted-subtree
undercount, a nonserializable mock and reusable old prompts. All received fixes
and focused regressions.

An intermediate P1 reproduction showed punctuation heuristics could interrupt
approved progress; a P2 slow-prefix case showed debounce could not prove prompt
completeness. That approach was removed entirely. Preparation has explicit cancel,
only known complete questions enable approval, and log punctuation/timing never
decides interruption. Post-approval advanced questions remain unsupported.

The final reviewer reproductions passed: approved progress completed, a slow known
question accepted approval, and unknown/silent preparation accepted cancellation.
No remaining material issue was identified in that bounded follow-up. The reviewer
did not independently run the full suite (final count 137), actual signed package smoke,
historical boot or upstream research. Those are implementing-agent executions.
No external review or complete system security certification is claimed.

## Prior research/checker review

Date: 2027-01-01. Reviewer: separate fresh-context internal agent. No external
certification, final-image validation or physical hardware review was performed.
The reviewer did not edit implementation files or pre-existing desktop work.

## Scope

Release checker, its tests, research validator, registry and linked reports.
The reviewer independently executed focused suites and concrete negative cases.
The broad WSL run is separately recorded by the implementing agent, not independently
reproduced by this reviewer. Upstream retrieval was not independently repeated.

## Findings and dispositions

| Finding | Severity in internal review | Disposition and regression |
|---|---|---|
| Alternative QEMU media syntax accepted in installed boots | High | Fixed: strict supported-harness options/storage/device policy |
| UEFI label accepted with contradictory firmware arguments | Medium | Fixed: required OVMF pflash and unsupported-override refusal |
| PASS labels accepted without meaningful critical details | Medium | Fixed for missing/contradictory records and selected critical schemas |
| Padded moving-version metadata accepted | Low | Fixed: canonical whitespace required |
| Fenced/empty headings counted as report sections | Low | Fixed: nonempty sections outside fences/comments |
| Paired phases could reference unrelated target disks | Medium | Fixed: install/boot and restore/boot continuity; separate restore disk allowed |
| Summary statistics could contradict raw samples | Medium | Fixed: recompute and compare means/medians |
| Unterminated comments could supply required headings | Low | Fixed: remainder treated as commented content |

## Final bounded recheck

Reviewer repeated the three residual reproductions after fixes: all rejected.
Independently executed release 15/15 and research 8/8 tests, both exit code zero,
including the positive separate-restore-target regression. Original alternate-media,
firmware, contradictory-detail, padded-version and fenced/empty-section cases had
already been independently rechecked after their fixes.

## Limitations

This validates the enumerated internal consistency checks only. It does not
authenticate JSON reports, establish complete semantics for every guest assertion,
clear software licensing, certify security or authorize a Stable release.
The publication decision remains blocked in `VOID_OS_RELEASE_REPORT.md` at project root.
