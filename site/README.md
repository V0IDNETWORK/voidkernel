# VOID OS offline portfolio

For a **private** preview on Linux or WSL, use Python 3.11+, Git, xorriso and
squashfs-tools. Work from the clean commit embedded in the ISO. Keep the export
files together and use a fresh, successful four-phase schema 2 report with its
installed/control-center.png screenshot. Set ISO, REPORT and NATIVE to the
image, report and reviewed native screenshot paths. Choose a new output folder.

~~~sh
python3 -B tools/package_site.py --iso "$ISO" --report "$REPORT" --native "$NATIVE" --output build/portfolio
~~~

The packager verifies the embedded source hashes and commit, builds a deterministic
source ZIP, and writes sanitized QA results with the commit to checks.json.
SHA256SUMS.txt covers those files, the ISO, INSTALL.md, inventory.json and
sbom.cdx.json. Package data covers Pacman records in the live SquashFS only.
The preview is unsigned. Review licensing and corresponding source separately.

For an authorized release, set PUBLIC_KEY to a public certificate outside the
downloads directory and FINGERPRINT to its independently confirmed full primary
fingerprint. The signing command uses the configured GnuPG agent and GNUPGHOME
and creates SHA256SUMS.txt.asc. Recipients run only the verify command with
their own trusted fingerprint. Verification uses gpg and gpgv in a temporary home.

~~~sh
python3 -B tools/void_release_sign.py sign --bundle build/portfolio/downloads --public-key "$PUBLIC_KEY" --fingerprint "$FINGERPRINT"
python3 -B tools/void_release_sign.py verify --bundle build/portfolio/downloads --public-key "$PUBLIC_KEY" --fingerprint "$FINGERPRINT"
~~~

Legacy schema 1 previews require both the original source ZIP and the extracted
source manifest. This path does not establish a matching clean commit.

~~~sh
python3 -B tools/package_site.py --iso build/linux/install-rc4/void-os-linux-x86_64-20261230.iso --report build/linux/acceptance-install-05/report.json --archive build/linux/rc4-source.zip --inventory build/linux/rc4-staged.json --native build/native-20261230-z3ufl3lw/results/x86_64-uefi-128M.png --output build/portfolio-rc4
~~~

Open the generated index.html directly or serve that directory alone on loopback.
Never serve the repository, VM logs or the full build tree. No hosting, remote
release, signing or permission to redistribute follows from a local preview.
