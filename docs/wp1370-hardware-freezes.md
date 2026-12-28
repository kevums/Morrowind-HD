# WP1370 hardware failure report and next priority

The user reports that the latest PKG freezes on both New Game and 3D. They
specified 720p frame-packed: the display switches into 3D after restarting the
game, then the application locks up. Latest delivered package is WP1369 v2.42,
SHA-256 `8704160bc28462aedcc73ef97b8c7ee2349f1126b9bd51d5cb954f0e94c799fe`.
Exact New Game freeze phase and hardware logs have been requested, not received.
Do not infer the New Game freeze occurs at name entry or that both failures
share a cause. No hardware fix is verified or delivered by WP1370.

These failures take priority over further character-creation route automation,
distant rendering and additional features. Preserve the working mono loaded-game
configuration. RPCS3's ordinary ship navigation is useful emulator evidence,
but does not override the hardware failure report.

## Existing persistent evidence in v2.42

Boot isolation renames these paths in the actual shipped binary:

- `/dev_hdd0/tmp/openmw_ps3_w1369_rsx_init_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1369_video_transition_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1369_video_confirmation_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1369_frame_lifecycle.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1369_handoff_trace.txt`

The first three are the most useful initial 3D evidence. Preserve files from
the failed boot before another game launch overwrites them. The engine log and
name-keyboard/last-visible-screen report distinguish the New Game failure.
Do not modify saves or delete the installation to obtain these files.

## Source inspection, not a diagnosis

The actual RsxRenderDevice source is the pinned candidate in
`artifacts/diagnostics/wp1367-preview-native-source-v4/candidate/platform/ps3/rsx/RsxRenderDevice.cpp`,
SHA-256 `bfe980272d9bcf2cbccf2d057da4db2d47cb7c70fd6089efccd66ae22230484d`,
as recorded by WP1368 nativepack-v2 and inherited by v2.42. ROOT is older.

`configureVideo` records configuration and buffer registration checkpoints.
Initialization continues through shaders, geometry, render targets, upload
arena, native world and stereo routing. `waitForFlip` and `waitForIdle` poll
without a timeout; the latter is also used before video configuration. This
can hide where a GPU stall occurred, but finding an unbounded wait does not
establish the cause. Never bypass an unsignaled GPU fence and then reuse/free
the associated resources as a supposed recovery fix.

The TV entering 3D does not prove initialization completed or that any game
frame was presented. First correlate the last persistent stage with the freeze;
then reproduce that boundary with the same isolated image and 720p FP profile.
If existing markers are insufficient, add narrowly scoped durable stall
diagnostics without changing mono rendering or pretending a timeout is success.

## CLOSED WP1370 emulator observation

Same v2.42 EBOOT, 1805.239 seconds. 398 package payloads and six owner files pass
the post-run audit. Input, configuration, title junction and capture-file
restoration pass; owned helper stopped; shared runner released the lease.
Zero fatal/ENOMEM log lines. The ordinary name is five bytes (`11111`), not the
one-byte name assumed by the inherited runner. Preserve its failed check.

Twenty-five external controller commands and 31 accepted host window images
show the lower corridor, stairs, upper landing and upper ship room near the
exit ladder. The host timer stopped the run before native capture was requested.
The capture-request and capture-collected checks remain false. No ship exit,
race selection, full chargen, hardware frame rate or hardware 3D is accepted.
Raw runner results remain unchanged. No further RPCS3/build process is active.
