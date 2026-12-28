# WP-540 complete-shell pre-game automation evidence

WP-540 adds a diagnostic-only pre-game input sequence to the complete OpenMW
game shell. It resets the saved menu profile, wraps focus to the default Start
action on frame 30, and confirms on frame 60. The compile definition is attached
only to `Ps3PreGameRuntime.cpp`, and the normal build cache is restored with the
option disabled.

The important result is a localized failure, not a shell success. Both pinned
RPCS3 versions recorded all six startup stages, saved the exact 16-byte
DualShock 3 profile, published the gameplay binding, and began renderer
handoff. The legacy WP-470 file marker was also written. Schema 4 then reported
`native_rsx_device=0`, `native_rsx_sink=0`, `frame_lifecycle=0`, and
`surface=0x0`. The WP-540 runner therefore exits 1 and explicitly records the
legacy marker as a false positive for complete-shell readiness.

## Exact diagnostic artifact

The v0.77 diagnostic debug ELF is 979,018,128 bytes with SHA-256
`0703a5fd08063e2108faee30297ca1b4c79f313c29a5415690e59885e7bcb664`;
an immediate no-op rebuild matched. It adds only 64 loadable text bytes over
v0.76. The exact EBOOT is 18,335,616 bytes with SHA-256
`ed28371ef216a5dfe25d257378ad48239fdd41b9cfc5cca4eecf4c58a144117d`.
The finalized two-file diagnostic update is 18,337,264 bytes with SHA-256
`d29b5b4725288ee851c40b24da44cc6a66b71063c78ccf339f6d4af60fcab107`.

## Controlled result

RPCS3 0.0.30 completed the six-stage trace by 16.983316 seconds and RPCS3
0.0.42 by 17.495041 seconds under static PPU interpretation. Both runs emitted:

`OPENMW_PS3_PREGAME handoff profile=0 saved=1 reference=1 native=0 bytes=16`

The pre-game display had already initialized RSX, causing a
`sys_rsx_memory_allocate` request for `0xf900000` bytes. Renderer handoff calls
`rsxInit` again and issues the same allocation. The second allocation fails
with `0x80010004 CELL_ENOMEM` on both emulator versions; the guest then exits
with status 70. This is consistent with the source: `Ps3CpuDisplay::shutdown`
frees its frame buffers and host memory but has no operation that releases the
process RSX context created by `rsxInit`.

## Boundary and next step

WP-540 proves application entry, deterministic pre-game completion, exact
profile persistence, binding publication, and the start of renderer handoff.
It does not prove a native RSX device, command sink, frame lifecycle, complete
game shell, gameplay, or physical-console behavior. The next renderer change
must establish one process-lifetime RSX context and explicitly share or
transfer it from the pre-game display to the game renderer. A new success
marker must be written only after the complete schema-4 readiness predicate is
true.
