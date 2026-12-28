# WP1372 bounded renderer stall observations

Physical New Game and saved 720p frame-packed startup freezes remain unresolved.
WP1371 established that the exact v2.42 image can reach a frame-packed title menu
in RPCS3. The console's checkpoint files and last New Game screen remain pending.
This follow-up prepares diagnostic code; it does not change fence completion,
video-mode policy, rendering quality or the accepted loaded-game configuration.

## Source scope

`prepare_rsx_wait_diagnostics_wp1372.py` changes only RsxRenderDevice.cpp from
the exact v2.42 native lineage (WP1368 nativepack-v2). The control source is the
pinned WP1367 source-v4, not the older working-tree renderer. Candidate source
is `artifacts/diagnostics/wp1372-rsx-wait-source-v1`.

The added `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt` starts afresh at
renderer initialization and permits at most 64 records. Each record is closed
after writing and mirrored to stdout. This is a filesystem checkpoint, not a
guarantee that a sudden power loss will preserve the drive's write cache.

- Video configuration records before/after the idle fence and before/after
  `videoConfigure` returns.
- Only the first presentation records pacing, flip submission, command flush
  and queuing of the GPU wait-for-flip command.
- Idle and flip polling record one `stalled` event after two seconds measured
  from the first sampled poll. Clock sampling occurs every 256 unsuccessful
  polls; short waits make no clock call or file write.
- A `resumed` record is written only after the original completion condition
  becomes true. A stall never returns success, resets the flip, frees storage
  or skips a fence. The original polling delays and GPU command order remain.

Context records the expected/observed status or label, display profile, stereo
mode, configured resolution, buffer, initialization state and frame counters.
`sampled_elapsed_us` is explicitly not the exact duration since wait entry.
Only two records are attempted per prolonged wait, and exhausted trace capacity
also disables its clock sampling. File/clock failures do not change completion.

This observes the renderer's own waits. It does not instrument every SDK
`rsxFinish`, allocation, cell-loading operation or engine thread, and it does
not diagnose the cause of a GPU stall. Hardware freeze evidence is still needed.

## Host verification

`wp1372-rsx-wait-host-v1` compiles the actual candidate wait and present method
bodies with deterministic GPU/clock substitutes and the actual trace writer.
Only the trace path is substituted for a private host test file. ASan/UBSan and
strict warnings pass; 268 files are pinned by the result.

Both mono and frame-packed contexts exercise short waits, slow completion,
an unsignaled fence interrupted externally by the test, clock failure and
rollback, a failed file open, trace exhaustion, successful first/repeated
presentation, pacing/flip failure and interruption during command flush.
An unsignaled fence remains pending after the stall observation; there is no
synthetic timeout success. Repeated frames create no presentation trace writes.
These are host behavior checks, not GPU rendering or hardware acceptance.

## Native build

The native compiler reconstructs only this translation unit's dependency
closure, including the retained preview headers. Its unchanged control must
reproduce the accepted object byte for byte. Only this source dependency may
change; all source files are restored in a finally block. The link retains the
other 38 selected units and verifies ordered archive members. Separate audit
checks the retained identity, actual dependencies, link command, imports and
restoration before this candidate can be staged for execution.

Native objects-v1 and nativepack-v1 pass, with one byte-identical control,
one rebuilt unit, 38 retained units, 585 imports, zero savres branches and
restored originals. The independent audit passes with 4,538 rehashed files.
Native identity: `bdfccf0ddf726ab1e4a68f0e76ebca738258bd284a284a705657a173e007f807`.
Raw ELF: `18208bf3e2e9e6290a1e96fc1bd7a7818047d8cbe0d30068728a29e18565f1e0`.
Linked ELF: `b67fbfab861dc1757ac0ea6bc4b75506a86cd9b1abf0ae2ff790052ee686bf00`.
Unisolated SELF: `97860509dbfcec4b7f37b1db88bbbc355357c885462edf3ff392254ce5af9530`.

The isolated nativepack and 398-file owner-content-free stage were also built.
All 152 fixed-length boot/probe replacements reconstruct exactly, and all five
executable sections remain unchanged by isolation. The fresh profile is
OPENMWPS3-W1372. Configuration and payloads are inherited from v2.42 except the
SELF, version/title SFO and passive identifying file. The staging version is
02.43. Do not boot the unisolated nativepack on an installed title.

## CLOSED runtime and diagnostic package

The exact isolated image passed two CLOSED static-PPU RPCS3 menu observations:
frame-packed runtime-0001, 183.744 seconds; mono runtime-0001, 123.863 seconds.
Each passes all 39 scoped checks, the 398+6 payload/owner audit and restoration
of configuration, input, temporary selection, title junction and capture files.
Both helpers/emulators stopped and both shared leases released. Zero fatal or
ENOMEM lines. Generic inherited session gates remain false; no gameplay or
New Game was started. The runner/helper/base-runner copies match the executed
sources in both runs. No native build ran during observation.

Both native PPMs pass byte-length/pixel-FNV verification and lossless conversion;
both PNGs were opened and inspected. Mono shows the title menu; frame-packed
shows two identical title menus separated by 30 black rows. Each eye's RGB
pixels exactly match the mono menu and WP1371's exact-v2.42 menu capture.
This is fixed menu acceptance only, not world stereo, interaction or hardware.

The physical trace file contains 11 records in FP and seven in mono. Both have
the six expected first-presentation checkpoints, with successful flip return.
FP also records the complete four-stage video configuration sequence. Mono
retains the already configured mode and does not call videoConfigure. Neither
run crosses the long-wait logging threshold. Host fault injection, not these
emulator runs, verifies the stalled/resumed paths.

The signed diagnostic update and independent package audit pass: version 02.43,
title OMWP00010, 398 files, 63 directories, no owner content or save fixtures.
Package size: 26,614,368 bytes. SHA-256:
`78cef54adca23bf5d49f4b0af5d7a64df456ee20a6da2d00fe8a64bdda0638a9`.
Isolated EBOOT: `fca136ac5752bc4a60968c4f6409218bfc5de8d131eec474410dfc150dfddbf3`.
Payload manifest: `b6ac084730d3bd170ae17f4265ca3016992572e64274370c3393140f3ad35949`.
See `docs/wp1372-hardware-check.md` and `reports/input/wp1372-hardware-package.json`.

WP1372 v2.43 is a diagnostic update over v2.42. It does not fix or accept the
reported hardware freezes. Hardware log collection remains the next input;
the production source baseline and full port goal are unchanged. No process,
helper, native build or shared reservation remains active.

## Reading a future hardware trace

| Last evidence | Boundary to investigate |
| --- | --- |
| `video/idle_begin` and `idle/stalled` | GPU completion before changing output |
| `video/configure_begin`, without return | Video configuration call has not recorded a return |
| `present/flip_begin`, without return | First flip submission has not recorded a return |
| `present/flush_begin`, without completion | First command flush has not recorded completion |
| `present/wait_flip_command_queued`, then `flip/stalled` | CPU is waiting for the flip status to clear |
| RSX initialization complete, without first presentation | Correlate engine startup/loading logs before rendering |

Missing/truncated files, failed writes and the 64-record cap limit inference.
A completed first submission is not proof that the TV displayed a frame.
Preserve the original hardware report as a failure until the corrected path is
actually tested on PS3.
