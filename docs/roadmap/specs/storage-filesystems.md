# Storage, partitions and filesystems

Status: designed / research; implementation is limited to the current state below.

## Current state
VFS function tables/path walker exist; no backing filesystem or block device is mounted. No persistent data path.

## Required research
VirtIO block, AHCI/NVMe, GPT CRC/bounds, FAT32/ext2 metadata, cache consistency, journaling/copy-on-write and encryption library integration. Primary source index: [research](../../research/SOURCES.md).

## Architectural decisions
RAM disk/tmpfs first, then read-only real block filesystem, then transactional writes. User-facing FS policy stays separable from kernel block mechanisms.

## Exact files and components affected
fs/vfs.c; include/fs/vfs.h; new drivers/block/; new fs/tmpfs/; new fs/gpt.c; new fs/fat32/; new fs/ext2/; new services/storage/. Paths marked new are proposed, not existing implementations.

## Implementation tasks
Fix path overflow/null/lifetime rules; RAM FS; block request ownership; GPT validation; read-only FAT32/ext2; cache accounting; permissions; writes and recovery; encryption only after safe I/O.

## Dependencies
memory-protection, hardware-drivers, security-capabilities and ipc-services.

## Security implications
Validate all disk arithmetic and metadata; per-open rights; untrusted media cannot map kernel memory; no custom cryptographic primitives.

## Testing requirements
Malformed disk corpus/fuzzing; mount/unmount references; file round trips; fsck interoperability; flush/power-loss fault injection.

## Acceptance criteria
Verified read-only images mount and read exactly; writable mode only after corruption/recovery tests and honest durability semantics.

## Potential failure scenarios
Truncated GPT, cyclic directories, unplug mid-write, full disk, failed flush, cache ownership leak.

## Rollback strategy
Land changes in small independently tested steps after recording the baseline.
Keep a build-selectable previous implementation until this feature's tests pass;
never enable a weaker security path as a runtime fallback. Revert the feature
activation and its source changes if regression gates fail, preserve diagnostics,
and restore any persistent image only from a verified pre-test snapshot. Tests
use disposable guest data; no physical firmware or user disk is modified.
