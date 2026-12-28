# WP1402 first-interior loader diagnostic

The WP1400 hardware attempt reached `Loading cell Imperial Prison Ship`, then
the user reported a frozen console after ten minutes. Its 25th and last New
Game checkpoint was `startup_scripts_begin`; the first mono GPU flip completed.
WP1402 adds diagnostic checkpoints inside the retained scene loader. It does
not claim to fix the hang.

The exact WP1400 native identity is
`d585e8ccdeae4de43c0843655adc7a361f752197ccd1f3e1605cc153f06d173d`.
The retained scene comes from WP1388's applied source, SHA-256
`99852e110a2a2b906404a9f03d701a74a77d523030ba6f617a992da33fc90dc2`.
The working source remains parked at WP1350; it is not built directly.

The new `/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt` records the first
interior transition in each process. A scope guard ends tracing after that
transition, including during exception unwinding. It also covers the loading
screen's scope destruction because the diagnostic scope is constructed first.
`interior_body_complete` means the body returned through its normal tail;
`interior_scope_exit` means the diagnostic scope ended, including unwinding.
Neither alone establishes successful New Game or character creation.

Records bracket interior lookup, loading-screen setup, navigator locking,
progress-range updates, cell loading, object collection, rendering, physics,
cell registration with the renderer and UI, water/ambient setup, preloader
notification, player-cell changes and final UI updates. Each object's `begin`,
`object_return` and `progress_return` distinguishes object insertion from a
subsequent loading-screen update. Object IDs are sanitized and limited to 64
characters. Memory snapshots include kernel availability and libc arena,
allocated and free bytes; they are observations, not allocation guarantees.

The trace permits 256 detailed objects per pass, then records an
`object_detail_limit` marker. It preserves room for later phase markers. A hard
limit of 2,048 records ends with `record_limit`; each line is less than 512 bytes.
Every write opens and closes its file with unbuffered stdio, preserves `errno`,
and tolerates I/O failure. The first successful open truncates any older trace,
even after earlier open failures. `lost` counts earlier failed record writes.
Closing a file does not guarantee its newest bytes survive a console freeze.
Diagnostic I/O and memory sampling can affect loading time.

There is no normal-gameplay logging after the first interior transition.
Gameplay operations, render distance, Lua, character creation, camera settings
and the renderer's flip/wait behavior are retained. The helper is compiled only
through the PS3 scene integration; desktop preprocessed tokens are unchanged.
All original scene source lines remain in order, with diagnostic calls inserted.

Host checks compile the actual writer with ASan/UBSan and cover inactive calls,
normal/nested scopes, unwinding, first-open recovery, `errno`, bounded IDs,
record limits and per-pass object limits. They do not execute a full scene or
prove hardware timing. Native tools derive from WP1400's controlled restoration,
compilation, archive reconstruction, linking, audit and boot isolation workflow.
Only `scene.cpp` is rebuilt; the other 44 selected units and corrected WP1396
PNG archive are retained. Existing w1375 New Game, w1374 GPU progress and w1372
RSX-wait trace filenames remain available.

Install the v2.49 OMWP00010 update over the current installation, without
uninstalling. Its fresh `OPENMWPS3-W1402` profile starts in gamepad/720p mono.
Select **New Game first** to make the first-interior trace cover the starting
ship. If it freezes, restart the console and copy the following files before
launching OpenMW again:

- `/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`

If New Game completes, preserve the same files after exiting. The update
contains no owner game data or save fixtures. Physical New Game and stereo
support remain unresolved pending the hardware result. No emulator or Computer
Use interaction is required for this diagnostic delivery.

Native compilation/link and independent audit passed (5,334 checked files,
585 imports, 39 restored original inputs). Isolation reconstructed 152 string
edits with all five executable sections unchanged. The three added dependencies
are the helper and the SDK's `sys/systime.h` and `lv2/systime.h`; none were removed.
Native identity SHA-256:
`74f7f0aefd4ef57dcefc50ea658c4a776aca1763ba526b999b3790dd192b3936`.
Isolated EBOOT SHA-256:
`f2e6d01ea011c224bda4a6a61df288ca74cf05e62049b00d2a7806e5edc1f09a`.

Package:
`artifacts/updates/wp1402-v2.49-cell-load-trace/openmw-ps3-wp1402-v2.49-cell-load-trace-update.gnpdrm.pkg`.
Size: 26,634,320 bytes. SHA-256:
`20338ab6368426b25607ea70145418cf28cae6eca4427fb391caef4e9a29aa70`.
Native session 96215/runner 23168 and packaging session 56291/runner 17300
exited successfully. No emulator was launched. The shared lock remains in place.
The independent package audit verifies all 398 raw payloads, the finalized
header/checksum, and the unchanged base payload. It is recorded in
`reports/input/wp1402-hardware-package.json`. Audit session 49950 exited 0;
both owned runners stopped and the shared lease was independently probed free.
