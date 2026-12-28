# WP1374: physical PS3 freeze evidence

The user supplied two separate WP1372/v2.43 bundles on 2026-09-20. Both are
preserved byte-for-byte with SHA-256 manifests. The second upload reused the
Downloads filenames; never treat those mutable paths as the first bundle.
Console executable identity has not independently been verified.

## Sequential 3D

User report: black at launch, frozen console. Eleven files are preserved in
`reports/hardware/wp1374-sequential-v243-0001`.

`display_profile=3`, `stereo_mode=2`: all 29 initialization checkpoints finish,
including stereo routing. The first `gcmSetFlip` returns zero and the command
buffer flush returns. The final wait record is:

```
kind=flip phase=stalled expected=0 observed=1 polls=9984
sampled_elapsed_us=2052856 buffer=1 frame_begins=3 frames_presented=0
```

There is no resumed record. This is a sampled duration, not the total freeze
duration. In the pinned v2.43 source, `present()` submits buffer 0 then toggles
the CPU render index to 1. `presentFrame()` calls `waitForFlip()` before
compositing the right eye. Thus this stall precedes the second eye and the
first completed logical stereo frame. A zero submit result does not establish
that preceding GPU drawing or the flip completed.

Exact source:
`artifacts/diagnostics/wp1372-rsx-wait-source-v1/candidate/platform/ps3/rsx/RsxRenderDevice.cpp`,
SHA-256 `606e77946792fcf620242082ef5e3c658eeed0ed5ce6c541b6155cf543fb4ea8`.
Relevant methods are `presentFrame`, `present`, and `waitForFlip`.

The submit, flush, queue-wait, CPU-poll ordering follows the
[PSL1GHT display-management guide](https://github.com/ps3dev/PSL1GHT/blob/master/ppu/include/rsx/rsx.h).
Changing that order is not justified by these records alone. GPU progress
through eye clearing, UI drawing, composition and the flip needs observation.
The next diagnostic must retain actual fence completion and resource lifetime.

Handoff and startup logs contain three appended sequences; the entire files
must not be interpreted as one launch. Initialization and wait traces reset
their sequences and identify the received sequential run.

## New Game

User report: selecting New Game makes the menu click sound, the title screen
stays visible, the system freezes and sound continues. Twelve files are
preserved in `reports/hardware/wp1374-new-game-v243-0001`.

This is a mono run (`display_profile=0`, `stereo_mode=0`); all 27 initialization
checkpoints complete. The 11 wait records contain no stalled/resumed event.
This establishes neither successful New Game dispatch nor absence of an
engine wait: those steps are not instrumented by this startup trace.

The ordinary source path removes the main-menu GUI mode, calls StateManager
newGame, clears Lua state for State_NoGame, and constructs character creation
before the existing `Starting a new game` log. The intro movie and name OSK
come later; their involvement is not supported by this evidence. The ordinary
engine log at `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log` has been
requested. No second retest is needed merely to repeat these startup logs.

## Shared observations and limits

Both bundles have the same video confirmation: dimensions are 1280x720 and
accepted, while the state reports old resolution 0x01 against requested 0x02.
That shared advisory mismatch alone does not distinguish either freeze.
Both finish handoff sequence 32 (`BeginReturn`) with value 1. Neither proves
gameplay or New Game success.

No frame-packed failure log is in this pair. The earlier frame-packed hardware
report remains unresolved; do not generalize the sequential boundary to it.
No fix or new package is accepted from this assessment. WP1372 v2.43 remains
the delivered diagnostic package. WP1373 menu optimization/runtime preparation
is retained but deferred while the physical freezes take priority.

Reproduce input verification and the scoped assessment with
`python3 tools/assess_hardware_freezes_wp1374.py`.
