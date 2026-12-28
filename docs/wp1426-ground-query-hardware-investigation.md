# WP1426: investigate the New Game floor query

The user reports the same physical-console freeze on WP1425 v2.56. All 22
supplied files are preserved under `reports/hardware/wp1426-new-game-freeze-20260926`.
The receipt and analysis are `reports/input/wp1426-hardware-freeze-review-v1.json`.
The one-byte `turnoff` file is retained as evidence only.

The 118 sequential startup records have no reported lost or dropped writes.
The first interior scene, container scripts, pointer updates, render/physics
movement, player-moved notification, and rotation all return successfully.
Record 118 begins `adjust_trace_down` and has no exit. The enclosing CharGen
script remains active. This places the uncompleted operation in
`PhysicsSystem::traceDown`, which includes actor lookup, legacy diagnostic
switch checks, body sweep, and a validation ray. The logs do not identify
which of those operations faults or whether the CPU is blocked elsewhere.

The interior scope completes in 10.697862 sampled seconds. Its final record
is 120.566839 seconds after menu dispatch, with 23,109,632 kernel bytes
available and 1,757,440 bytes free in the libc arena. The `Startup` script
also takes about 77.8 seconds before CharGen; it does return. These timings
include synchronous diagnostic I/O and are not gameplay FPS measurements.
First-frame GPU records do not establish GPU health at the later stall.

WP1426 preserves the existing world-placement trace and adds ten ground-query
phases in three physics source files:

- Actor lookup, old probe-switch initialization, and the movement-solver call.
- Actor collision offset, ground search, grounded-state update, and floor ray.
- Sweep-helper setup and the call into Bullet's convex sweep.

They use the existing bounded startup writer and the same
`/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt` file, labeled
`script=ground_query`. No collision query, range, filtering, contact handling,
startup script, intro, or gameplay operation is removed. The source transform
checks that every original operation and control-flow line survives unchanged.
Tracing stops with the initial startup session. This is a diagnostic update;
the hardware freeze is not yet fixed.

Host ASan/UBSan checks pass for the actual retained writer and macros,
including nesting, explicit finish, unwind reporting, error preservation,
and inactivity. The three control physics objects reproduce exactly. The
candidate rebuilds those three objects and retains the other 51 selected
objects, bringing the explicitly selected set to 54. Source edits are applied
transactionally and originals are restored. The parked root is not built.

The complete WP1425 control ELF also reproduces exactly. The native candidate
passes the 585-import and inline-savres checks. Text increases by 21,424 bytes,
data by 304 bytes, and BSS is unchanged. The native identity SHA is
`f67aedc7d1e59bdf02417386dab640f6330fb840219a060a199ab3b79d645b55`.
The isolated EBOOT SHA is
`fd4fd8b3c8b70dcffc9fe49e193e9004df3cf6938740d6117315c5356d499771`.

The bounded emulator procedure uses one ordinary Cross press at 90 seconds,
the original owned intro, one native capture at 360 seconds, and observation
completion at 420 seconds. No name or movement is entered. Guest logs and
capture data are reviewed only after the emulator and helper are closed.

The closed emulator run completed in 425.882 seconds and passed all 62 scoped
checks. All ten new ground-query spans return successfully, alongside the
retained placement spans and all five startup passes. The trace has 338
sequential records, with no lost or dropped writes. The original intro's
sampled interval is 60.803834 seconds. The verified native 1280x720 capture
was inspected and shows Jiub, the ship interior, and the blank Name dialog.
All 399 runtime payloads and six owned content files were preserved, and
the controller/configuration changes were restored.

The inherited generic session-finished gate remains false because the host
ends this bounded observation. The scoped New Game result is separately
true and the enclosing command exits 0. This validates the trace and startup
path in the emulator; it does not establish full character creation, later
interior transitions, physical-console success, FPS, or stereo output.

For hardware, install the v2.57 OMWP00010 update over the existing installation,
keep 720p mono/gamepad selected, and try New Game. If it freezes, restart and
collect these files before launching again:

- `/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt`
- `/dev_hdd0/tmp/openmw-wp1159.log`

The priority remains New Game, interior transitions, framerate and texture
pop-in, then stereoscopic output. Physical acceptance remains required.

## Hardware artifact

`artifacts/updates/wp1426-v2.57-ground-query/openmw-ps3-wp1426-v2.57-ground-query-update.gnpdrm.pkg`
contains the exact tested executable, is 52,624,224 bytes, and has SHA-256
`3c35a3e79f2ae70633d7cee5fc310318996f5067e6bb8863165a1d3df93fe62e`.
The title remains OMWP00010 and the package version is 02.57. Of 399 payloads,
396 are identical to WP1425. EBOOT/SFO change and the passive release marker
is replaced. It retains the existing owned intro and menu-first settings;
it contains no saves, masters, archives, startup shortcuts, or private capture
keys. The raw-payload/header audit, session closure, and final evidence seal
are recorded as `wp1426-hardware-package.json`, `wp1426-package-closure-v1.json`,
and `wp1426-completion-v1.json` under `reports/input`.
