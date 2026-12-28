# WP1411 ordinary New Game loader observation

The delivered WP1410 executable reaches the Imperial Prison Ship and the
ordinary name prompt in a fresh RPCS3 mono run. The new diagnostic separates
a long pre-interior startup interval from the subsequent scene load. It does
not reproduce or resolve the reported physical-console freeze.

No native code, game configuration or delivered package changed. The exact
WP1408 EBOOT from WP1410 is
`06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee`.
The runner copies the 398-file hardware payload into a writable diagnostic
stage, shares the owner's GOTY content and adds only a private native-capture
key. It does not use a save, startup script, direct cell teleport or internal
character-creation automation.

## Closed runtime result

Session **50724**, runner **26116**, exited 0 after a **605.335-second** bounded
observation. The host-timed controller selected New Game once at 90 seconds,
requested native capture at 540 seconds and ended the observation at 600
seconds. No name entry or movement was requested. Guest evidence was inspected
only after emulator closure; the controller helper and owned runner stopped,
the exclusive shared lease was available, and its lock was retained.

All **62 scoped checks pass**, including all 40 ordered New Game checkpoints,
successful first-interior body completion and scope exit, ordinary menu
dispatch return, first GPU flip completion, and restoration of payloads, all
six owner master/archive files, profiles, configuration and capture markers.
No fatal/ENOMEM or sampled RSX stalled/resumed event was recorded. The inherited
generic session gate remains false because the bounded observation stops from
the host before normal session completion.

The native 1280x720 capture passes byte-count, FNV and lossless PNG checks.
Visual inspection shows Jiub, the guard, ship geometry and the empty **Name**
dialog with the gamepad OK hint. This proves neither name submission nor full
character creation or ship exit. Evidence is under
`reports/runtime/wp1411-new-game-loader-mono-0001`.

## Where this run spent startup time

Both retained diagnostic writers sample `sysGetSystemTime`. Their correlated
timestamps split the 266.461472-second startup-script bracket as follows:

| Portion | Sampled seconds |
| --- | ---: |
| Before the first `Scene::changeToInteriorCell` scope | 260.007146 |
| First interior scope, including loading-screen destruction | 6.443450 |
| After that scope until startup-script completion | 0.010876 |

Complete New Game dispatch takes 267.951987 sampled seconds. Within the
interior, `loadCell` takes 5.974990 seconds, including a 4.339257-second rendering
pass and a 1.585708-second physics pass. These nested measurements overlap;
they are emulator wall intervals including diagnostic I/O, not additive CPU
profiles or hardware timings.

There are 1,575 cell records with no lost writes or record-limit marker. The
per-object detail cap is reached: 256 objects per pass have complete triplets.
Their totals describe only that detailed subset, while the enclosing phase
markers cover the complete passes. The minimum sampled kernel availability
inside the interior scope is 23,830,528 bytes. A libc free-arena sample reaches
80 bytes; that is not total free PS3 memory or proof of allocation failure.
These samples do not cover the preceding 260-second interval.

The next performance investigation should measure individual initial global
scripts and distinguish compilation, execution and reference lookup before
the first scene transition. The retained `World::startNewGame` executes five
normal global-script iterations. Owned base/expansion startup scripts initialize
many remote quest references; their behavior must remain intact. This is a
profiling hypothesis, not evidence that one particular script is defective.

The original **WP1400 hardware log already reached `Loading cell Imperial
Prison Ship`**. Therefore this newly located emulator delay does not establish
the cause or location of that physical freeze. WP1410 retains the W1402
first-interior trace needed to distinguish the hardware object/pass, UI/water,
player attachment and loading-screen boundaries on its next test.

## Separate movie-content gap

The unchanged hardware configuration still maps `Movies_New_Game` to
`new_game.webm`; this run reports that resource missing. The owner's INI maps
New Game to `mw_intro.bik`, and the real 25,969,988-byte movie exists under
`Morrowind/Video`, outside the staged `Morrowind/Data Files` directory. The
company/Morrowind logo configuration also retains example-suite key names.
The INI's `mw_load.bik` is absent from the supplied installation and must not
be invented or silently treated as present.

`reports/input/wp1411-owner-movie-review-v1.json` records exact INI, config and
movie hashes. Restoring the intro requires both a correct fallback and owner
movie VFS staging, followed by native playback/skip testing. The prior bounded
FFmpeg Bink contract is not proof of engine playback. No media or configuration
was changed in this observation, and this separate content issue does not
explain the physical freeze that occurred before video playback.

WP1410 v2.51 remains the delivered hardware test package. No production
promotion, physical FPS/stereo acceptance or full-port completion is claimed.
