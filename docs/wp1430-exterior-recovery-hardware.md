# WP1430 v2.61 exterior transition recovery

Package: [WP1430 v2.61 hardware update](../../artifacts/updates/wp1430-v2.61-exterior-recovery/openmw-ps3-wp1430-v2.61-exterior-recovery-update.gnpdrm.pkg).
Title/version: `OMWP00010 / 02.61`. Size: 52,651,104 bytes.
SHA-256: `3b74d620f6469f3b9047b5131468889da0b3d528ac3ab662dcb9f54986e7d36f`.
All 399 package payloads and the finalized header were independently verified.

This update targets the reported failure where entering a building and leaving
again restores people and terrain but leaves nearby buildings and trees absent.
It installs over the existing OMWP00010 installation. Hardware confirmation is
pending; this is a recovery candidate, not a confirmed diagnosis of every missing
object.

After an explicit exterior entry, nearby reference loading is re-armed without
requiring further movement, a race-dialog close, or the saved-game hook. If memory
admission blocks, the next ordinary scene update can reclaim native resource
caches, drain deferred unrefs, clear unused resource caches and trim the allocator
once, then retry the same memory check. Previously this update-side reclamation
depended on an exterior reference being retired, which may not happen in a newly
rebuilt exterior. Existing cleanup during the transition remains in place.

The candidate retains the 8 MiB near and 12 MiB far admission floors, object
radii, activation batch sizes, fog settings and nine-cell terrain grid. A failed
memory query or insufficient memory after reclamation still blocks admission.
It neither adds allocator-free bytes to kernel-free memory nor performs repeated
cache flushes while blocked. The WP1429 EPA heap allocation and absent explicit
process-parameter record are retained. No stereo or FPS improvement is claimed.

One source unit, `scene.cpp`, changes; the other 59 selected native objects and
five reconstructed dependency archives retain their recorded identities. The
original scene object and complete WP1429 ELF are reproduced before linking the
candidate. Host ASan/UBSan tests cover nine admission/recovery scenarios, including
10,000 blocked updates, failed queries, unchanged reserves and exception handling.
A second harness executes the actual trace function and checks repeated-state
suppression, errno preservation and the 64-record-per-entry/512-record-per-process
limits. The owner requested manual PS3 testing; this candidate has not been run
in RPCS3 or on hardware.

Use the existing save in 720p 2D/gamepad mode. Enter a building, then leave it and
check whether the surrounding scenery returns. Repeat with another building if
the first transition works. No new character is needed.

After testing, before another launch, copy:

- `/dev_hdd0/tmp/openmw_ps3_w1430_exterior_transition.txt`
- `/dev_hdd0/tmp/openmw-wp1159.log`

The new trace separates `exterior_ready`, `suspended`, `reclaim_begin`,
`reclaim_end`, `blocked`, `batch` and `stationary_complete`. It records both
kernel-free and allocator-free bytes separately. In batch/blocked summaries,
`floor` records the near reserve; in reclamation records it is the actual
candidate reserve (near or far). Repeated unchanged blocks do not write every
frame. A short stall during the single reclamation attempt is possible. If the
same scenery failure persists, the new records will identify whether admission
is still blocked or residency has completed without visible scenery.

The private update retains the owner's intro movie and existing content/config
payloads. It includes no save, ESM/BSA data, automation keys, direct-world shortcut
or experimental stack-header executable. No saved-game files are included or
overwritten by the package payload.
