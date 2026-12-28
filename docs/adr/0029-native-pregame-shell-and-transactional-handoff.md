# ADR 0029: Native pre-game shell and transactional handoff

- Status: accepted
- Date: 2026-08-14
- Work package: WP-350

## Context

WP-340 defined the gamepad-first profile controller, readiness gates, and
16-byte selection record, but deliberately stopped before a PS3 screen,
controller adapter, savedata operation, or live Move preview. The title needs
those facilities before the same profile choice can be handed to OpenMW.

The pre-game screen also has to recover safely on first boot, corrupt storage,
missing devices, and failed writes. A failed write must not strand the user in
a locked page or publish a gameplay configuration that the next launch cannot
restore.

## Decision

Add a native fixed-pane title shell around `PreGamePage`. Its original 5x7
pixel renderer writes directly into two current-video-mode RSX local-memory
display buffers. It has no font asset, MyGUI dependency, or game data. The same
renderer is deterministic on the host at 1280x720 and 1920x1080 and rejects
surfaces smaller than 640x360.

Poll every connected ordinary pad for D-pad, Cross, and Circle. Exclude the
Sony Navigation Controller VID/PID from DS3 readiness so a Nav cannot
accidentally satisfy the gamepad contract. Zero/unknown emulator vendor IDs
remain usable as ordinary pads.

For Move profiles, start the existing `MoveTrackingPipeline` with the tentative
canonical configuration. Restart it when profile or hand mapping changes,
retry unavailable hardware every two seconds, merge ordinary-pad connection
state into the tracking frame, and clear stale readiness after a tracking
failure. The page never substitutes another profile.

Store exactly one standard savedata file named `INPUTCFG` in uppercase
directory `OPENMWPS3-INPUT`. Both load and save use the synchronous PS3
AutoLoad2/AutoSave2 callback protocol, a five-megabyte memory container, one
file-list entry, and an exact 16-byte transfer. A missing, wrong-sized, or
codec-invalid record restores the DS3 editing default.

Treat confirm, persistence, and gameplay publication as one transaction. The
portable menu first creates an unpublished immutable configuration. The native
adapter writes its matching record. Only a successful exact-size write
publishes the handoff. On failure, `abortUnpublishedCommit` returns to editing
with the selection intact and shows `SETTING NOT SAVED`, so Cross can retry.

The shell writes a bounded text result under `/dev_hdd0/tmp` and remains on its
locked handoff page because an OpenMW boot/runtime consumer is not linked yet.
A compile-time automation mode exists only for reproducible RPCS3 evidence; it
is disabled in the hardware package.

## Consequences

The normal v0.55 rolling package is an interactive PS3 title shell. Pinned
RPCS3 executed the automated equivalent twice: the first execution created the
record, while the retained final execution loaded and saved exactly 16 bytes,
presented 181 frames, published the DS3 handoff, and exited with guest status
zero. Host Release and ASan/UBSan suites pass 14/14, and the native shell links
with PS3 GCC 13.2.0 under warnings-as-errors.

RPCS3 automation does not validate a physical DS3/Nav/Move, Eye calibration,
camera depth behavior, HDMI output, or usability. The result intentionally
reports `openmw_runtime_bound=0`: WP-350 proves the frontend transaction and
native adapters, not OpenMW startup.

## Revisit trigger

Replace the probe boundary with the real OpenMW boot handoff while preserving
the exact published `InputConfiguration`. Revisit the direct pixel renderer
only if a later MyGUI title frontend can meet the same recovery behavior and
memory/latency bounds.
