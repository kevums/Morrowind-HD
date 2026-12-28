# WP-645 display-profile presentation cadence

WP-645 turns the WP-635 frame-rate labels into a production scheduling policy.
The 720p profile supplies a 60 Hz target; 1080p and frame-packed 720p supply a
30 Hz target. `RsxRenderDevice` plans a slot before every `gcmSetFlip`, sleeps
only until a 1 ms pre-vblank queue point, and retains missed-slot and error
counters rather than claiming that a slow frame met its deadline.

Deadlines are calculated from one epoch and the absolute slot number, so the
fractional microseconds in 30 and 60 Hz periods never accumulate as drift. A
late frame consumes the current slot and advances to the following slot. It is
not followed by a burst of catch-up flips. Clock rollback or arithmetic range
loss resets the epoch and is visible in diagnostics.

The dedicated GCC 13 Cell cadence probe uses the production device at
1920x1080/30. RPCS3 0.0.42 completed four rendered and read-back frames with:

- target: 30 presentations per second
- cadence plans: 4
- wait requests: 2
- planned sleep: 26,648 microseconds
- overrun events / missed slots: 0 / 0
- clock resets / rejected requests: 0 / 0
- elapsed: 131,530 microseconds (minimum accepted: 90,000)

The older all-in-one RSX probe also reached cadence configuration before its
known RPCS3 host `VirtualProtect` failure in the unrelated legacy-GL subprobe.
The focused probe avoids that bridge and ended normally with guest exit code 0.

This is source, host-policy, Cell-compile, and emulator integration evidence.
It is not a physical throughput result. No WP-645 game package is created.
WP-625 v1.17 remains byte-identical and is still the next hardware checkpoint;
its 32-step handoff trace must localize the current XMB return before cadence or
stereo performance can be measured on the console.
