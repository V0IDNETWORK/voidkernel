# VOID OS offline portfolio

The source page runs without a framework or external assets. Without media it
shows only the source link. To create a self-contained **private** preview, use
a fresh successful four-phase run, matching source ZIP (voidkernel/ prefix),
the embedded source-manifest.json extracted from the tested image, and reviewed
screenshots. The generator creates a fresh folder under build and copies the ISO.

~~~sh
python3 -B tools/package_site.py --iso build/linux/install-rc4/void-os-linux-x86_64-20261230.iso --report build/linux/acceptance-install-05/report.json --archive build/linux/rc4-source.zip --inventory build/linux/rc4-staged.json --native build/native-20261230-z3ufl3lw/results/x86_64-uefi-128M.png --output build/portfolio-rc4
~~~

Open the generated index.html directly or serve that directory alone on loopback.
Never serve the repository, VM logs or the full build tree. No hosting, remote
release, signing or permission to redistribute follows from a local preview.
