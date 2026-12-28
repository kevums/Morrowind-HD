# WP1432 candidate: reusable heap blocks during exterior streaming

WP1431 was rejected in RPCS3 before packaging. An actual office entry and exit
left seven residents and 164 pending objects with 7,446,528 kernel-free bytes
and 9,836,912 free bytes inside the allocator. No heap admission succeeded.
The source rejects either a failed contiguous 2 MiB probe or a probe that grows
the heap; that run did not distinguish these two outcomes. Both fixture audits
passed, but those audits do not establish gameplay acceptance.

WP1432 is another one-unit candidate over the retained WP1430 baseline. It
reserves actual 64 KiB allocations from existing heap capacity. A partially
completed reservation is fully released on failure. The guard starts at 2 MiB
and grows to cover any deficit below the normal 8 MiB reserve, up to 4 MiB.
Admission requires at least 4 MiB kernel-free and at least 8 MiB combined
kernel-free plus actually held blocks. Each successful probe must leave kernel
free memory unchanged or higher and must not grow the malloc arena or mapped
heap. Guard construction leaves at least 1 MiB of other reported free heap.

At most four objects activate per pressure batch. Far objects retain their
existing kernel-only gate. The guard is local to the update, releases through
RAII on all exits, and repeats during movement and future door transitions.
This is a change in memory-reserve accounting; a collection of 64 KiB blocks
does not guarantee that an arbitrarily large individual object allocation fits.
The first 16 rejected fallback attempts record a reason for diagnosis.

Host sanitizer checks exercise 100 batches, reuse of fragmented small blocks,
partial allocation failure, arena/mapped growth, query failure, changing kernel
availability, the 4 MiB hard floor, far-object rejection and exception cleanup.
RPCS3 repeated-transition and continuing-streaming acceptance remains pending.
The owner subsequently requested the WP1432 update immediately for hardware
testing, superseding the pending emulator door-test requirement. Packaging is
therefore proceeding with native and host validation only. WP1431 was not
packaged. WP1432 must not be described as runtime or hardware accepted.

The derived source-manifest field `contiguous_heap_reserve=2097152` is a stale
WP1431 label: in this candidate it means the minimum aggregate guard. The actual
WP1432 header and tests define 64 KiB segments and a 2–4 MiB guard. This note
preserves the already-hashed compilation inputs without silently rewriting them.

Delivery: WP1432 v2.62, title ID OMWP00010, updates the existing installation.
Package: `artifacts/updates/wp1432-v2.62-exterior-heap/openmw-ps3-wp1432-v2.62-exterior-heap-update.gnpdrm.pkg`
(52,651,568 bytes). SHA-256:
`1e09b6dd0f9744fc08922b4de75cba1343281690dcc186cf7d61ab1aa4d8069f`.
Executable SHA-256:
`8e95f94ae9f7cdfbca456c6d354bed550258ef6761490782a254e99d02bca928`.
The package retains 396 payloads from WP1430, changes EBOOT and SFO, and replaces
the passive version marker. It includes no save fixture or renderer-capture key.
The owner should test repeated unlocked-building exits and continued movement
in 720p 2D, then provide `openmw_ps3_w1432_exterior_transition.txt`,
`openmw_ps3_w1402_cell_load_trace.txt`, and the matching `openmw-wp1159.log`.
