# Installer and recovery status

2027-01-01. Existing installer/recovery engines, console entry, Qt work and safety
tests were preserved. The source test suite exercises plan/confirmation, protected
target and recovery-path contracts. Disposable test fixtures are not actual disk
partitioning, encryption, installation, bootloader or restoration acceptance.

This cycle attached no disk to the historical boot VM and performed no installation
on a physical disk. No fresh manual, encrypted, offline, dual-boot, first-boot,
failed-update or recovery restore scenario passed. No Calamares replacement or
nonfunctional mock installer was substituted for the existing work.

After safe build storage and GNOME prerequisites are ready, use the preserved
`tools/linux_acceptance.py` disposable-disk harness on each final candidate, then
complete missing graphical/manual/encryption/hardware cases separately. Do not
promote a source test to installed-system acceptance. Publication stays blocked.
