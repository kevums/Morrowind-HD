# WP1425: hardware New Game placement trace

The user's September 22 hardware batch confirms that the WP1423 v2.55 delivery
(native profile W1422) still freezes on ordinary New Game. The emulator's
successful character-creation progress does not establish hardware success.

The current priorities, confirmed September 26, are:

1. Get ordinary New Game loading and character creation working on PS3.
2. Get interior transitions working reliably on PS3.
3. Improve framerate and reduce texture pop-in while retaining nearby objects.
4. Restore and validate physical stereoscopic output.

The broader Move, content, Lua, multiplayer, and display requirements remain
open. Fog and shorter distances remain acceptable performance tools, but do
not replace correct nearby object rendering. No physical FPS claim is made.

## Physical evidence

All 21 supplied files are preserved in
`reports/hardware/wp1425-new-game-freeze-20260922`, with source hashes and the
analysis in `reports/input/wp1425-hardware-freeze-review-v1.json`.

- New Game's last checkpoint is sequence 25, `startup_scripts_begin`.
- The startup-script trace enters `CharGen` execution in pass two and never
  records its exit.
- The cell trace completes the rendering and physics passes, player-cell
  change, fog/sky, window-cell update, `interior_body_complete`, and
  `interior_scope_exit`. Its 1,575 records are sequential, with no reported
  lost writes.
- The first interior scope takes 10.824899 sampled seconds. Its final record
  occurs 41.303029 seconds after the New Game menu dispatch began.
- Kernel availability at that boundary is 23,568,384 bytes; libc free space
  is 1,755,648 bytes. These figures do not exclude later allocation failures,
  fragmentation, or corruption.
- The first GPU flip completed. That early probe does not measure GPU health
  at the later freeze.

The owner's `CharGen` source positions the player in Imperial Prison Ship,
then changes the weather, sets CharGenState, and stops itself. Cell-scope
completion occurs inside that placement operation. The physical evidence
therefore narrows the investigation, but does not identify the faulting call.

## Candidate scope

WP1425 adds nested spans to the existing bounded startup trace writer. They
cover the world-level interior call and subsequent container-script work,
player movement, console/global pointer updates, renderer and physics position
updates, player-moved notification, rotation, placement condition checks,
ground tracing, final movement, and the character-generation weather call.

The log remains `/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt`; the new
records use `script=player_placement` and descriptive `phase` values. The
existing 2,048-record limit, startup-only session, synchronous writes, parent
span IDs, error preservation, and unwinding distinction are retained. There
is no new unbounded per-frame logging.

All original operations and control-flow lines remain. No player placement,
collision, startup script, expansion, intro, or Lua operation is skipped.
This is a diagnostic update, not a confirmed hardware fix.

Only the retained `worldimp.cpp` object is rebuilt; 51 selected objects remain
unchanged. The root source stays parked at WP1350 and is not built directly.
The retained world object and complete parent ELF both reproduce exactly.
The source transaction restores its originals. The linked candidate keeps
585 imports and unchanged BSS; text increases by 9,024 bytes and data by 168.
Host ASan/UBSan checks cover nested spans, explicit finish, unwinding, inactive
and non-player paths, and errno preservation. Desktop macros discard their
arguments, and the source transform checks all original function lines.

Native EBOOT SHA-256:
`c27b50742cc75952ebcb608728117b27406f4b84fd6607c20be6f0e9522a2a75`.

## Runtime and hardware procedure

The bounded emulator observation uses the original owned intro and all three
masters/archives. It starts from the menu, presses Cross once for 180 ms,
requests one native frame at 360 seconds, and ends at 420 seconds. No name,
movement, console, imported save, or character-creation shortcut is requested.
Guest evidence is read only after process closure; payloads, owner files,
settings, controller configuration, and temporary profiles are checked and
restored. The runtime result and package audit are recorded separately.

The closed WP1425 observation completed in 425.709 seconds. All 60 scoped
checks passed: 40 ordered New Game checkpoints, all five startup passes,
312 sequential startup records, and 21 successful player-placement spans
covering all 17 phase names. The original intro's sampled interval was
57.915215 seconds. The native 1280x720 capture passed its byte count and
FNV check; its lossless PNG was inspected and shows Jiub, the ship interior,
and the blank Name dialog. All 399 payloads and six owner files were preserved.

The inherited generic runner reports `passed=false` because this observation
does not request its session-finished/peaceful-shutdown contract. The specific
New Game observation reports `passed=true`; the enclosing command exited 0,
and closure verified process exit and lease release before evidence review.
This is bounded startup acceptance, not full character creation or hardware
acceptance. Ground placement completes in the emulator, so it does not
reproduce or identify the physical-console freeze.

For hardware, install the v2.56 OMWP00010 update over the existing installation
without uninstalling. Keep 720p mono and gamepad selected. Choose New Game
first. If it freezes, copy these files after restarting the console and before
launching OpenMW again:

- `/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt`
- `/dev_hdd0/tmp/openmw-wp1159.log`

If it reaches the name dialog, continue through the ship and census office
and report where it stops, if anywhere. New Game is not accepted as fixed
until the physical route succeeds.

WP1424's earlier controller route was interrupted after character review and
the paper-pickup tutorial. Its runner later closed with exit 0 and preserved
all 399 payloads and six owner files, but the requested save/reload route was
not completed. That evidence is not counted as full-route acceptance.

## Update artifact

The hardware update is
`artifacts/updates/wp1425-v2.56-player-placement/openmw-ps3-wp1425-v2.56-player-placement-update.gnpdrm.pkg`
(52,615,264 bytes), SHA-256
`25328587fdb45de4e788528c2d2e14e9c748f5e7ae73e6bb7f6646a3444c9cd0`.

It retains 396 delivery files exactly from WP1423. EBOOT and PARAM.SFO change,
and the passive release label is replaced. The 399-file update has no saves,
masters, archives, automatic startup shortcuts, or private capture keys. The
existing owned intro and menu-first configuration remain. Package verification
is recorded in `reports/input/wp1425-hardware-package.json`; closure and the
final evidence seal are `wp1425-package-closure-v1.json` and
`wp1425-completion-v1.json` in the same directory.
