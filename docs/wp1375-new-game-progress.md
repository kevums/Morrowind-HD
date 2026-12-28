# WP1375 New Game progress checkpoints

The physical New Game failure remains unresolved: the click is audible, the
title stays visible and the console reportedly freezes while audio continues.
The supplied v2.43 startup traces do not cover New Game dispatch. The requested
engine log has not arrived. WP1375 v2.45 combines the new checkpoints with the
retained WP1374 GPU diagnostic; neither hardware freeze is confirmed fixed.

WP1375 adds diagnostic checkpoints to the ordinary New Game path. It does not
skip character creation, Lua, the startup scripts, cell selection or the intro
video, and does not change renderer waits. See `wp1375-hardware-check.md` for
the install-over diagnostic package and separate hardware tests.

## Exact source controls

`artifacts/diagnostics/wp1375-new-game-controls-v1/control-result.json`
reproduces all four native objects byte for byte. Its SHA-256 is
`fee063544cf9ec15d934edc5459903bba26e3e3beba2ecb212c3030d89034afa`.
The original engine archive and retained v2.44 replacement objects determine
which object each source must reproduce; the current checkout alone is not
used as the shipped-source authority.

| Unit | Shipped object SHA-256 |
| --- | --- |
| mainmenu.cpp | 140f81def28e7aaaa08ff387370bfb33d1a62df18c0c3b87f1255cb33280fff5 |
| statemanagerimp.cpp | d2533a2f74e6bc515d2e1fb0b7d42cc7bb85ff417348eef1c5d3074e1bc17690 |
| windowmanagerimp.cpp | 0ce38e90ea2fb7511117c8b69665efb8d51fcf3237382967091aae61d0f90a66 |
| worldimp.cpp | 0ccad63ce30658b302d7d647493c2c20957cedf86e176b09d5fa743541f21ba0 |

The first preparation attempt stopped before compilation because it had not
restored the retained `infoorder.hpp`. Adding the original production source
manifest resolved that check. All four controls then passed, with all original
sources, objects, archives and Ninja records unchanged after restoration.

## Diagnostic scope

The candidate is under `artifacts/diagnostics/wp1375-new-game-source-v2`.
All original source lines are preserved; stripping the added include and
checkpoint statements reproduces the controls exactly. Reviewed statement
placement preserves the original single-statement conditions and all five
startup-script iterations.

Checkpoints bracket the menu sound and menu removal, cleanup, character-creation
setup, global-script registration, player and camera setup, Lua notifications,
initial cell selection, the intro video, and return to the menu dispatcher.
The initial `cleanup()` on a fresh title screen only calls Lua cleanup. A
checkpoint around the entire cleanup also covers the original broader cleanup
when starting over from an existing game. No new exception recovery is added.

The helper writes
`/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt` and mirrors records to stdout.
Each record contains a sequence, stage and sampled system time. The shared
counter allows at most 96 records per process across all four translation
units; calls occur on the engine's main thread, outside normal frame loops.
The first successful file open truncates a previous trace. Later writes append,
and each file handle is closed. The helper preserves `errno` and tolerates open
or close failure. File I/O can alter timing; closing stdio does not guarantee
survival through power loss. If no open succeeds, an old file can remain and
must not be mistaken for evidence from a new run.

The first candidate's native compilation succeeded, but review found that a
failed initial open followed by recovery could append to an older trace. That
unshipped candidate is superseded by source/host/native-object **v2**. The new
recovery test verifies truncation after the initial failure.

The host check compiles the actual helper into two translation units with
ASan/UBSan. Normal output, an unavailable file, first-open recovery, simulated
close failure, the common record limit, timestamps, `errno`, and the non-PS3
no-op path pass. These tests do not execute the full engine methods or a GPU.

The corrected candidate's four PS3 compilations pass. The independent audit
`reports/renderer/wp1375-new-game-objects-audit-v2.json` rehashes 1,573 files,
verifies all four PPC64 big-endian objects and their compiler dependency
closures, and confirms the other 37 selected units are unchanged. The selected
inventory grows from 39 to 41 because mainmenu/statemanager were previously
unmodified members of the retained engine archive. All original sources and
build inputs were restored. The subsequent native link and runtime are recorded
below; the original compile artifacts are retained unchanged.

Compiler result:
`artifacts/diagnostics/wp1375-new-game-native-objects-v2/compiler-result.json`,
SHA-256 `4ce90395605b4c285265e797d074165ab837b4343edcd06815958126867f5066`.
Host result:
`artifacts/diagnostics/wp1375-new-game-host-v2/result.json`,
SHA-256 `e4c4685bf76d5e1ddabb8e5e97c61ed29253ea7da72386ee98223cb6b940ed24`.
Source manifest:
`artifacts/diagnostics/wp1375-new-game-source-v2/source-manifest.json`,
SHA-256 `06b8628aafd32b41e0e2f91c088f16c77443a49a07525be033cd394c4b847df1`.

## Native image and isolation

The link reconstructs all three retained archives byte for byte before replacing
the four selected engine members. Ordered member inventories are verified; the
other two archives and 37 selected objects remain unchanged. The image contains
exactly one shared record counter and one shared trace-open state. Link/SELF
checks pass with 585 imports and no savres helpers. All original source and build
inputs are restored. The independent audit rehashes 4,641 files:
`reports/renderer/wp1375-new-game-native-audit-v1.json`.

Native identity SHA-256:
`f873420f05096ac9e20ad9779c95ff6ef4cd823e1c4376974d0570c8dbdac1a1`.
Isolation makes 152 fixed-length string replacements outside the five unchanged
executable sections, preserves the inherited allowed feature sentinels and uses
the fresh profile `OPENMWPS3-W1375`. Both earlier diagnostic filenames are
deliberately retained. Independent isolation recheck:
`reports/input/wp1375-isolation-recheck-v1.json`.

Isolated EBOOT SHA-256:
`0ca1319b7b950d6fc7b2bcadb2b684dfb910858847e8f76bc96df922048d7eb3`.
The 398-file stage keeps v2.44 payload/configuration except EBOOT, version/title
SFO and passive diagnostic sentinel. Payload manifest:
`86e1e14c0597239a1e7e3f6e333dd06cc02713993deac3f464c4f64bf8bd4479`.
The frozen pre-run stage result inherits a stale `controlled_game_objects=39`;
the native audit establishes **41 (four rebuilt, 37 retained)**. Its
`runtime_tested=false` describes the stage before the observation. Preserve that
original result; the final package audit records the correction and later test.

## CLOSED ordinary New Game observation

`reports/runtime/wp1375-new-game-rpcs3-0001` is CLOSED after 604.431 seconds.
The exact isolated image used the static PPU interpreter, mono/gamepad selection
and the existing owner's GOTY content. Five timed controller actions selected
New Game, entered one character through the ordinary OSK, confirmed the name and
dismissed the tutorial. No internal character-creation automation or movement
was requested. Guest evidence was read only after the process stopped. The
shared lease was released; main config, input/profile/diagnostic/capture files
were restored and all 398 packaged files plus six owner archives/masters pass
the post-run audit. All **50 scoped checks pass**; the generic shell session gate
remains false and has not been relabeled as a success.

All 40 New Game checkpoints appear in expected order, sequence 1 through 40,
and the closed trace matches stdout exactly. Dispatch completes in a sampled
254.467 seconds, of which 253.125 seconds lie between `startup_scripts_begin`
and `startup_scripts_end`. That bracket includes the original five global-script
iterations and their resulting world loading; it is not a script-only CPU
profile or a physical-console timing. There are no fatal/ENOMEM lines or sampled
RSX stalled/resumed observations. The first GPU flip completes.

The native 1280x720 framebuffer's FNV matches its capture marker, the lossless
PNG conversion passes and visual inspection shows Jiub, the guard, the ship
interior and centered crosshair. PNG SHA-256:
`c0fc70c3e6421905e33ed7c21af48eee8cf51b962fc9ab35c307762fa2070f42`.
Reviews: `reports/input/wp1375-new-game-review-v1.json` and
`reports/input/wp1375-new-game-visual-v1.json`.

The fixture still lacks `video/new_game.webm`; intro playback is unvalidated.
The run reaches ordinary name creation stage 1, not complete character creation
or ship exit. Stereo has not been rerun on this image; its renderer is retained
from WP1374, whose three CLOSED menu observations remain historical evidence.
This is neither hardware compatibility/FPS acceptance nor a freeze fix.

## Existing emulator ordering

The following are logged clock intervals from already CLOSED v2.42 runs, not
physical-console timings or CPU profiles:

| Event after New Game click | WP1369 route run | WP1370 interactive run |
| --- | ---: | ---: |
| Starting a new game | 0.167 s | 0.342 s |
| Loading cell Imperial Prison Ship | 261.046 s | 81.098 s |
| Missing new_game.webm reported | 264.352 s | 283.469 s |

Both runs subsequently reached ordinary name entry. These pauses justify
observing world startup as well as the early menu path; they do not explain
the hardware freeze. The intro-video operation comes after initial cell
selection, so an unchanged title screen does not identify a movie failure.
The missing video is a separate unresolved content observation.

TTY identities:
`wp1369-new-game-ship-route-rpcs3-0001/TTY.log`:
`ba00214311a842bad09770ef9ded82334a8173a042e3976b2269551fef1a84bc`;
`wp1370-interactive-new-game-rpcs3-0001/TTY.log`:
`e85152cf49eb3995994eb8e9b16ae88d5a4f4198c9f69040ad0b8c750f08735b`.

The existing scoped reviews retain their original failed checks and limits.
No new RPCS3 run or hardware acceptance is inferred from these historical logs.
