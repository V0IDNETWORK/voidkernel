# ISO build and capacity execution report

Date: 2027-01-01. Source HEAD: `736c64f6808a285d498a2290b376c8db4e5d9f3d` plus
working changes. No new ISO was built in this cycle.

## Verified environment and budget

Windows C: is the only writable physical volume found. D: is a read-only mounted
historical image. WSL's large logical free space is not independent physical
storage. No external build volume was available and no cleanup was performed.

Latest recorded planner sample, bytes:

| Item | Bytes |
|---|---:|
| Current logical root files | 6,613,959,380 |
| Kernel plus live initramfs | 58,230,422 |
| Conservative SquashFS reservation | 7,275,355,318 |
| One ISO reservation | 7,467,803,468 |
| Work reservation including 20 GiB disposable VM budget | 36,276,225,688 |
| Two exported editions plus boot payloads | 15,052,067,780 |
| Shared backing-volume reservation including safety | 53,475,777,116 |
| Physical free space observed | 2,774,679,552 |

These are measured inputs and conservative reservations, not exact final ISO
sizes. Compression, filesystem allocation, new GNOME packages and optional large
profiles can change requirements. Rerun after target changes. At least 60 GiB
verified free headroom is a practical next workspace target, not a final guarantee.

## Implemented guard

`distro/build_space.py` measures the current root and boot payloads, groups actual
work/export destinations by device, reserves both editions separately and refuses
mounted source subtrees that would otherwise escape size accounting. Under WSL,
the explicitly selected backing path must be Windows-mounted, not another view
of virtual Linux free space. The operator must still verify VHDX placement.

`distro/build_iso.py` invokes this check before staging or creating work/output
directories. A real invocation with `--edition both --backing-path /mnt/c` exited
2 with `capacity preflight failed before target staging`. Neither candidate
directory was created. Without the VM budget it still required 32,000,940,636
bytes on the shared backing volume, far beyond available capacity.

Evidence: `build/app-center-capacity-20270101.json` and
`build/app-center-build-preflight-20270101.json`. No failed check was bypassed.

## Dependency-aware next execution

1. Provide authorized build storage; verify host backing capacity, Linux staging
   filesystem and output mountpoints. Preserve existing caches and historical ISO.
2. Resolve the GNOME/Telegram/Tor profile from trusted sources. Current staging
   prerequisites correctly reject the incomplete root; installing a launcher is
   not equivalent to installing Tor Browser itself.
3. Rerun capacity planning after profile resolution. Stage applications and test
   supported defaults without removing the working Plasma fallback blindly.
4. Build uniquely named current candidates. A unified Live+Installer may be the
   primary image; keep distinct edition logic only where it serves tested needs.
5. Run final-artifact BIOS/UEFI, desktop, disposable installation/first-boot,
   package, failed-update/restore and recovery tests. Current evidence cannot
   approve those steps.
6. Freeze exact source/package inputs, review licenses/advisories, generate final
   inventory/SBOM and valid release signatures, then independent release review.

No release tag, upload, overwrite of the previous ISO, host boot change or physical
disk operation was performed. The remaining storage request is external, not a
reason to claim a build completed.

## Artifact continuity guard

Existing edition output directories are now refused before staging. Completed
exports publish through a no-clobber hard link from the fsynced temporary copy,
rather than replacing a previous file. The fresh-output requirement avoids a
same-directory rebuild silently overwriting the only historical ISO. A regression
and an actual bounded write on the Windows-mounted output filesystem verified
that an existing destination remains unchanged. This is export safety, not an
ISO build or power-loss certification. Filesystems without hard-link support fail
closed; select a suitable authorized output filesystem rather than weakening it.
