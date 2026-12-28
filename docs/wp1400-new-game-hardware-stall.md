# WP1400 hardware New Game: Loading Area hang

## Supplied guest logs now assessed

All 19 requested/related guest files have arrived, including the engine log
named `openmw-wp1159.log`. Both the recent trace request and older engine-log
request are fulfilled; do not ask for them again. Exact copies and hashes are
under `reports/hardware/wp1400-new-game-loading-stall-0001/logs` and
`received-files.json`. `assessment.json` records the checked findings. The
original photo-only observation below remains historical evidence.

The renderer records profile 0/stereo 0 (720p mono), completes all 27
initialization checkpoints, and completes its first flip. Both GPU labels
reach the last queued value, 1340. The RSX wait trace contains 11 records and no
`stalled` or `resumed` entry. The 64-record trace budget was not exhausted. This
is different from the earlier sequential boot trace, which stopped waiting for
its first flip. It does not rule out a later GPU/driver failure, a call that
does not return, or lost writes during the console freeze.

New Game records exactly the first 25 checkpoints in order. Menu removal,
cleanup, character-creation setup, player setup and the initial Lua notification
complete. Its final record is `startup_scripts_begin`, sampled at 74,693,395
microseconds. Neither `startup_scripts_end` nor `initial_cell_end` is present;
there is also no recorded entry to the intro-video section. This bracket runs
the ordinary global startup scripts and includes their synchronous cell loads.
It is not evidence that a script itself is defective.

The engine log records New Game click at 01:02:23.564, then ends with
`[01:03:18.898 I] Loading cell Imperial Prison Ship`, 55.334 seconds later.
Morrowind, Tribunal and Bloodmoon content files loaded earlier. No explicit
fatal, ENOMEM or allocation-failure message is present. Existing unsupported
GLSL and ICU formatting warnings precede successful menu interaction; this
batch does not establish them as the cause. Startup and handoff logs contain
two appended batches, so they must not be treated as a unique process timeline.

The retained scene source increments progress during both object-rendering
and physics insertion. The native scene compile command does not enable
`OPENMW_PS3_HEAVY_CELL_TELEMETRY`, whose per-object helper is otherwise a no-op.
Even that helper writes to stdout rather than a separate durable hardware file.
The current records cannot distinguish the object/pass that stopped, later
water/UI/player attachment, or a loading-screen draw. A focused next diagnostic
should bracket those scene-loading phases and sampled memory availability in
a bounded, separately closed trace. Keep normal New Game behavior and render
distance unchanged; do not infer a fix by skipping character creation, turning
off Lua, or assuming an out-of-memory/first-flip cause.

The assessor is `tools/assess_hardware_new_game_wp1400.py`. It checks the exact
source hashes, frozen guest files, 25-stage prefix, first-flip completion and
existing trace limits. Its `evidence_consistency_verified` is not a runtime
pass. No native build, new package or emulator/UI action accompanied this
assessment. The root cause is not yet proven.

## Initial photo-only report

The user tested the requested WP1400 v2.48 update and reported that New Game
now starts loading. The supplied photo shows a loading background, the label
"Loading Area", and an almost full progress bar. Follow-up reports say it was
still waiting after ten minutes and the console was frozen. Treat this as a
reported hardware hang, not an expected loading delay or a successful New Game.
Version attribution comes from the immediately preceding package delivery;
the photo itself does not identify the executable or selected video mode.

The new evidence establishes progress beyond the previously reported unchanged
title menu. It does not locate the blocking instruction or prove that the
whole cell has loaded. No fresh WP1400 guest log was supplied with the photo.
The files currently in Downloads are older w1372 logs and must not be used as
this attempt's evidence. Observation identity and photo SHA-256 are recorded in
`reports/hardware/wp1400-new-game-loading-stall-0001/observation.json`.

Read-only review used the WP1400 native identity's retained source copies:

- `wp1388-scene-clear-source-v1/candidate/apps/openmw/mwworld/scene.cpp`,
  SHA-256 `99852e110a2a2b906404a9f03d701a74a77d523030ba6f617a992da33fc90dc2`.
- `wp1375-new-game-source-v2/candidate/apps/openmw/mwworld/worldimp.cpp`,
  SHA-256 `74719571b0e31ae9c1fc243982131750bbf316fab97f3b60bbebc2262b0481ae`.

Both are under `artifacts/diagnostics/`; ROOT remains parked at WP1350.
`InsertVisitor::insert` advances the loading listener after each object
(scene.cpp:661). `Scene::insertCell` has separate rendering and physics passes
(2427 and 2429). `loadCell` then registers the cell with rendering and UI,
configures water/ambient state, and notifies the preloader. The interior
transition subsequently changes the player cell, configures fog/sky, and updates
the UI. A nearly full bar is therefore not proof that this work completed.
The photo cannot distinguish these stages or a blocked loading-screen frame.

World startup brackets its five global-script iterations with
`startup_scripts_begin`/`startup_scripts_end`, then records `initial_cell_end`
before the intro-video section. Existing instrumentation can first establish
whether that bracket returned and whether an RSX wait reported a stall.
Historical RPCS3 success is not a timing or hardware acceptance reference for
this ten-minute console hang.

The user has been asked to preserve this attempt's
`/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt` and
`/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt` after restarting the console,
before relaunching OpenMW. Await those files; do not repeat the older pending
engine-log question. Recent writes may be absent following the freeze. No new
native change, package, emulator launch, or Computer Use action was made in
response to this photo. New Game and stereo remain unresolved.
