# Feature parity matrix: initial evidence boundary

Date: 2027-01-01. No complete parity claim against Windows, Kali, Arch, Debian,
Ubuntu, Fedora, openSUSE, Tails or Qubes. Package presence is not acceptance.

| Capability | VOID status | Evidence / remaining work |
|---|---|---|
| Source regression checks | Implemented and executed | VOID_OS_TEST_REPORT.md |
| Release report safeguards | Implemented and unit-tested | Schema 2, recovery binding, strict results and media arguments |
| Persistent research records | Implemented and checked | Ten sources, six topic reports; not a complete ecosystem survey |
| Linux desktop / window management | Partially implemented | Historical Plasma; new GNOME not boot-verified here |
| Application/package lifecycle | Implemented but incomplete | Local regressions; broad software-center acceptance outstanding |
| Hardware / drivers | Requires hardware | No fresh physical VOID testing |
| Security / privacy | Implemented but incomplete | Configurations and adapters are not full enforcement proof |
| Networking | Implemented but incomplete | Prior VM evidence; no new Wi-Fi/Bluetooth/VPN test |
| Installer / Live Boot | Implemented but incomplete | No new final-image installation or boot |
| Backup / recovery / updates | Implemented but incomplete | Host safety tests, historical recovery; fresh final-image checks pending |
| Desktop accessibility / multimedia | Partially implemented | Full GUI, Persian/RTL and runtime checks pending |
| Virtualization / containers / enterprise | Optional or incomplete | No new end-to-end environment acceptance |
| Development / gaming | Optional or incomplete | Native/optional packages do not establish complete workflows |
| Mobile readiness | Requires architectural and hardware work | Shared contracts, not phone boot support |
| Performance / diagnostics | Requires measurement | No new runtime baseline |
| Automation / administration | Partially implemented | Existing native mechanisms; full GUI/privilege acceptance pending |

Distribution-specific source review and explicit pending systems are recorded in
`research/linux-distributions/comparison.md`. Each future comparison needs actual
user workflows, dependencies, maintenance, security, resource data and a test method.
Do not automatically copy another distribution's repositories or security guarantees.
