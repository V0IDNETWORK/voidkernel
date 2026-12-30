# Future mobile flashing and recovery prerequisites

No mobile flashing is performed during the current Desktop-first phase.

Before future mutations:

1. Match physical model, regional variant, codename and board to the build target.
2. Preserve authorized personal backups and verified stock firmware; record hashes
   and official provenance. Do not publish private partitions or identifiers.
3. Verify the vendor's current account/unlock procedure, wipe behavior, anti-rollback
   constraints and recovery mode for that exact variant.
4. Confirm stock restoration tools and firmware. Random archives are not a recovery plan.
5. Build separate images; inspect partition sizes and AVB metadata, then verify hashes.
6. Obtain separate explicit authorization for unlocking, wiping or flashing.
7. Keep SELinux, encryption, Verified Boot, OTA and rollback requirements intact.

If any prerequisite is unknown, stop device mutations and continue read-only
research or Desktop work. Successful boot is only the first physical hardware test.
