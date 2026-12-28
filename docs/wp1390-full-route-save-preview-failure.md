# WP1390 full New Game route and Load preview failure

The WP1388 candidate completes ordinary controller New Game, full character
creation, the tutorial and one save in RPCS3. Opening Load then terminates the
engine with a UI texture staging allocation failure. No save reload begins.
The complete route remains FAILED. Hardware New Game and stereo freezes remain
unresolved; latest hardware update is still WP1385 v2.47.

## Observed route

This run starts with an empty save directory. Normal controller input selects
New Game, enters name `1` through the PS3 keyboard, chooses Dark Elf, Acrobat and
The Apprentice, accepts the review, takes release papers, equips/draws a dagger,
takes the courtyard ring, and speaks to Sellus. Directions, the Caius package and
87 gold are awarded. The player exits into Seyda Neen and opens the journal,
which visibly contains the Caius delivery assignment.

Office geometry is temporarily absent during the first exterior/race transition
and appears after race selection. Office walls, pillars, door and lantern are
visible at the final exit and remain visible through saving. This does not prove
complete exterior residency. The minimap still lacks terrain, and several later
tutorial prompts still use mouse wording. No FPS measurement is claimed.

One ordinary Save dialog accepts `Day 2 - 17 Last Seed 2 p.m.`. The resulting
104,630-byte file passes bounded record parsing: one player, CharGenState=-1,
Seyda Neen, level 1, four journal records, one quest record, and Morrowind,
Tribunal and Bloodmoon dependencies. Structural parsing does not establish a
successful reload. Save SHA-256:
`53be9edf8451e1765dcc0d39a6695bfb0d070cda53247b94e9327abcc32ec10f`.
The private runtime retains this save; it is not packaged or committed.

## Failure evidence

Closed `TTY.log` records the following sequence:

| Line | Observation |
| --- | --- |
| 1607 | Save dispatched |
| 1609 | Screenshot allowed: 8,495,104 kernel-free bytes, 8,388,608-byte reserve |
| 1610 | Legacy `glReadPixels` rejected: native readback required |
| 1612 | Save write completed |
| 1629 | Load menu clicked |
| 1635 | Load dialog reports ready |
| 1636 | Texture staging OOM, width 1280, height 658 |
| 1644 | Fatal MyGUI exception, submit status 7, backend reason 0 |

Status 7 denotes StagingAllocationFailed. No `Reading save file`, load dispatch
or populated WP1388 scene cleanup occurs. The screenshot after Cross still shows
the pause menu; the next owned-process capture finds RPCS3 stopped. The runner
did not time out or stop a successful observation. Guest teardown logs “Quitting
peacefully” before the fatal report; that message and emulator exit code 0 do not
make this a successful run. The enclosing test exits 1.

The saved JPEG is 14,069 bytes, entirely black, and **1280x658**. Its dimensions
match the failed texture. The save code requests 518x266, while ScreenshotManager
first reads a viewport crop and then calls Image::scaleImage. SaveGameDialog
decodes the stored JPEG into a texture without bounding its dimensions. The
native UI bridge stages ARGB pixels. This identifies the screenshot path as the
leading source of the failed texture; the OOM marker has no texture identity, so
that attribution remains an inference rather than a directly logged handle.

At 1280x658, RGB pixels require 2,526,720 bytes and ARGB staging requires
3,368,960 bytes, before backend storage and decoder overhead. These are computed
sizes: the existing `%zu` diagnostic prints literal `zu`, so allocator capacity
and the exact requested allocation are unavailable. The screenshot admission
had only 106,496 bytes above its kernel reserve. Later kernel-free memory is
5,087,232 bytes. These readings do not establish free libc heap or its largest
contiguous allocation. Do not treat all memory as one pool or lower reserves to
hide this failure.

## Verification and retained limits

The immutable original gate is FAILED, 47/58 checks passing. The single-player
selection/handoff contract itself passes; its combined session check fails due
to process termination. `no_save_or_load_exception` passes a narrow text search
for save/load errors and does not exclude the fatal UI exception. No original
result was rewritten. The helper dispatched all 150 bounded commands once and
neutralized inputs after each, then closed with capture=0/finish=0. Its empty
error file is not evidence that the intended final capture/finish occurred.

The separate closed review verifies 20 frozen inputs, reconstructs three tools,
checks 150 command receipts and 161 owned-window images, and rehashes 1,487 files.
All 398 payloads, six owner files, profile/config/diagnostic restoration checks
pass. Forty New Game checkpoints match the durable trace. No native readback was
requested before the crash; host images are not native framebuffer proof.

RPCS3 PID13904, runner PID36128 and session4724 are closed. The shared lease was
released, an independent lease probe passed, and the other project was notified.
No live guest log/memory reads, native source edits, compilation or hardware
promotion occurred. ROOT remains WP1350, never built directly. Unrelated WP1182
edits and old scratch are preserved.

The reused payload identity still describes WP1389's save fixture; WP1390's
runner explicitly asserts an empty initial save directory and imports none.
The sole save and initial New Game menu confirm the new route. Evidence resides
in `reports/runtime/wp1390-full-route-0001` and the machine-readable review is
`reports/input/wp1390-full-route-review-v1.json`.

## Next work

Repair the PS3 save-thumbnail path with bounded native capture/CPU scaling and
defined failure handling; do not encode an image after a rejected readback.
Ensure older oversized previews cannot kill the Load dialog, including low-memory
and failed-decode cases. Fix the affected diagnostic integer formatting when
instrumenting this path. A missing optional preview must not prevent loading.

Use the retained save to reproduce Load-dialog admission, then validate ordinary
new save and reload with nearby scenery and journal independently observed.
The prior WP1389 comparison used a save without a thumbnail and therefore did
not exercise this failure. WP1388 populated scene cleanup remains validated only
by that matched comparison, not by this interrupted route. Keep nearby scenery,
existing fog and reserves the priority; add no distant workload. The pending
hardware engine-log request should not be repeated.
