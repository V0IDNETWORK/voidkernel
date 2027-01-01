# Historical image boot baseline

Executed 2027-01-01. Scope: preserved 2026-12-30 image only. This is not acceptance
of the current dirty source, new Center, GNOME or installer.

- Image: `build/linux/void-os-linux-x86_64-20261230.iso`.
- Size: 1,912,870,912 bytes.
- SHA-256: `d36d91ada675a9231512820e254e005790589f828484684e152c78445b110524`.
- QEMU: q35, KVM, host CPU, two vCPUs, 2,048 MiB RAM, virtio VGA, user-mode NAT,
  USB tablet. BIOS boot; read-only CD and snapshot mode, no target disk attached.

Serial output reached NetworkManager, SDDM and graphical.target. The captured
screen visibly shows the prior Plasma/VOID GLASS desktop and system panel. This
establishes that the preserved image reached its historical graphical environment,
not that networking, all applications or installation were verified in this run.
The host stopped QEMU after capture; guest shutdown was not a passed test.

Evidence: `build/historical-boot-20270101/report.json`, `serial.log`, `qemu.log` and
`screen.png` in that same directory. The report records the actual QEMU argv.
This was a brief boot observation, not a rigorous boot-time or idle-RAM benchmark.

No fresh UEFI boot, installed-disk boot, encrypted/manual install, recovery restore,
physical device test or sustained stability test was executed. Historical RC5
evidence remains separate. No hardware certification or new release artifact is
inferred from this baseline.
