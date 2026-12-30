# Testing and release acceptance

Build success or an installed package is not a runtime PASS. Earlier
[research verification](docs/testing/VERIFICATION.md) is historical; use exact
candidate manifests for current validation.

~~~sh
python3 -B tests/test_installer.py
python3 -B tests/test_voidcore.py
python3 -B tests/test_vpm.py
python3 -B tests/test_vpk.py
python3 -B tests/test_sbom.py
python3 -B tests/test_release_sign.py
python3 -B tests/test_release_check.py
python3 -B tools/build_local.py --output build/release-validation --validate
~~~

Installer tests cover confirmation binding, invalid identity/passwords, mounted
mapped descendants, swap, read-only/undersized/optical devices, boot parameters,
snapshot path validation and real atomic directory exchange. Host tests supplement
VM installation and do not replace it.

The [QEMU harness](tools/linux_acceptance.py) uses task-owned fresh virtual disks,
real login and guest commands. Evidence includes phase/check results, serial/QEMU
logs, framebuffer screenshots, SHA256 and VM settings. Generated per-run passwords
travel over non-echoing input and are omitted from evidence. Screenshots require
visual review; compositor processes alone do not prove application usability.

Release gates: ISO BIOS/UEFI boot; Live and Wayland desktop/input; network and
verified HTTPS; package operations/signatures; empty-disk installation; bootloader;
reboot without live media; new-account login; compiler/runtime; snapshot integrity;
offline restore; and restored-disk reboot. Failed, interrupted or unexecuted gates
block an accepted release. Use NOT RUN with a reason for unexecuted checks.

Separate gates cover hardware, Secure Boot, encrypted installs, upgrade failure,
privilege isolation, curated repositories, package lifecycle, broad applications
and mobile. Scan source/artifacts for secrets and licensing before publication.
Commit matching source, record hashes and publish verified candidates with their
actual limitations. A development checkpoint does not complete the full mission.

## Linux media preflight

On the same clean checkout used for the build, run:

~~~sh
python3 -B tools/void_release_check.py --iso build/linux/candidate/void-os-linux-x86_64-20261230.iso --report build/linux/acceptance-candidate/report.json
~~~

This compares exported files, the embedded source inventory, Git and a fresh
four-phase run. A resumed run is diagnostic only. Inspect the screenshots and
review signatures, source obligations and hardware evidence separately.
Historical [RC4](docs/testing/RC4.md) and [RC5](docs/testing/RC5.md) reports
use schema 1. Schema 2 additionally measures the on-demand control center and
runs one real upgrade in a disconnected network namespace in the disposable
guest. It checks the journal, unchanged package list, read-only snapshot and
blocked retry. Recovery must restore that exact snapshot; the next disk boot
must recover the probe file and pass the Pacman database consistency check.
This exercises a network failure before package installation, not power loss
mid-write or rollback across kernel versions. See the [local bundle guide](site/README.md).
