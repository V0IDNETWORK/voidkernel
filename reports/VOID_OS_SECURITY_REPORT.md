# Bounded security review and inventory

2027-01-01. Reviewed the Center's user-controlled identifiers -> fixed helper ->
VPM/VPK -> native argv boundary. No shell command construction, permissive polkit
rule or always-root GUI was added. Backend identifiers and target/admin conditions
are validated, signatures remain enforced, and native changes keep lock/journal
semantics. Package scripts still run with native privileges, not a sandbox.

Fresh-context internal review found real cancellation, output-fragment, process
supervision and capacity gaps. Fixes received regressions and actual signed
package smoke tests. This is internal review, not external certification. Exact
findings/dispositions are in `../research/research-reports/internal-review.md`.

A fresh staging-root CycloneDX 1.6 inventory was generated with existing parsers:
768 Pacman components (701 x86_64, 67 architecture-independent), all with declared
license fields. No missing field is not license clearance. It excludes manually
staged files, boot media and the unstaged new Center; it is not bound to a new ISO.

- `build/app-center-staging-sbom-20270101.cdx.json`
- `build/app-center-staging-inventory-20270101.json`
- SBOM SHA-256: `01597ad8ec0b3934395b7b717f16839559acf9a14c9473fca02cbd9d7e7972f5`.

No complete vulnerability-feed/dependency scan, boot-chain audit, production key
audit, license/source clearance or physical security validation was completed.
Development repository database-signature exceptions remain explicitly distinct
from mandatory package signatures. No production release signature was issued.
