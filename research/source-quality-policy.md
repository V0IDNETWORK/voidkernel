# Source quality and trust policy

Policy date: 2027-01-01.

Prefer upstream documentation/repositories, formal specifications, maintainer
advisories, then distribution engineering documentation. Community discussion
can identify questions but cannot resolve security-sensitive claims alone.
HTTPS retrieval establishes neither independent trust nor software suitability.

Reviewed records require name, HTTPS URL, investigation date, source type,
version or explicitly unversioned snapshot, architecture scope and linked report.
Reports contain scope, findings, implementation, compatibility, security,
licensing, recommendations, unresolved questions and references.
A retrieval date is not a release date; Last-Modified is not a source revision.
Never invent software versions absent from the examined page.

Pending/inaccessible sources belong in the backlog, not the reviewed registry.
The checker validates shape and linkage, not whether somebody read a source.
Capture page digests and immutable upstream revisions in subsequent cycles;
this initial registry does not pin page contents.

Research -> local problem -> current implementation -> alternatives -> compatibility,
security, performance, licensing and maintenance assessment -> ADR -> small patch ->
regressions -> disposable VM -> physical hardware where relevant -> support claims.

Research never authorizes repository mergers, drivers, privileged operations,
unknown samples on the host or cryptanalytic workflows. License fields and links
are not redistribution clearance: review the exact release and dependencies.

Recheck critical boot/installer/update/signature sources before an RC and security
advisories before publication. Revisit extension APIs on GNOME upgrades. Assign
maintainers and review cadence before Stable. Do not automatically change the OS
just because an upstream release or documentation page changes.
