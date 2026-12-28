# WP1428: explicit main-thread stack

The supplied WP1427 physical-console trace contains 200 Bullet records. Every
record matches the completed WP1427 emulator trace after excluding timestamps
and the stack-extent value. Its final record begins `penetration_depth`; there
is no return or entry into the next EPA scope. The hardware has a 65,536-byte
main stack with 49,216 bytes available at sweep entry. RPCS3 has a 1,048,576-byte
main stack with 1,032,144 bytes available at the same boundary.

The New Game trace stops at `startup_scripts_begin`, before `video_play_begin`.
The interior load and player placement run before the intro movie. This failure
is not evidence of a movie-decoder freeze. The 23 files are preserved verbatim
under `reports/hardware/wp1428-new-game-freeze-20260926`; their hashes and the
200-record prefix comparison are in the hardware review receipt.

WP1427 has an empty `PT_PROC_PARAM` program header and no `.sys_proc_param`
section. WP1428 adds `platform/ps3/runtime/ProcessParameters.c`, using PSL1GHT's
`SYS_PROCESS_PARAM(1000, 0x100000)`. The argument is a byte count, as used in the
SDK's graphics samples. The 32-byte process record specifies a 1 MiB main stack,
normal priority, and the SDK's ordinary remaining process parameters. The main
stack consumes 960 KiB more address space than the observed physical default;
worker-thread stack sizes are unchanged.

The rolling link retains all 60 selected game/library objects and reconstructs
the same five archives. The complete WP1427 control link reproduces exactly.
Only a new object containing process metadata is added; no game translation
unit is rebuilt and no collision or loading operation is bypassed. Adding a
global symbol changes linker-generated branch-stub ordering, so the final
`.text` bytes differ from WP1427 even though input code objects, section sizes
and addresses are retained. The audit records this distinction explicitly.

Native attempt v1 stopped on an overly broad archive-member assertion: archives
contain repeated member basenames, so replacement must match both name and
original hash. Attempt v2 reproduced the control and linked the candidate, then
stopped on an incorrect requirement that branch-stub bytes remain identical
across separate links. Both failed receipts are retained. Attempt v3 uses the
correct ordered-member check and records the actual executable-section hashes.
Isolation attempt v1 stopped on an incorrect expected byte-difference count:
`0x00100000` and `0x00010000` differ in one byte. The v2 isolation receipt checks
that exact byte and all process fields. Earlier receipts are retained as history.

The negative control is generated from the exact finalized candidate ELF by
changing only its main-stack field to 65,536. Exactly one byte differs, and all
five sections marked executable remain identical. Both executables use the
same fresh WP1428 profile and content in separate, closed observations. This
isolates the stack-size change from other process metadata or link layout.

The closed 64 KiB control (`wp1428-main-stack-control-0001`, session 34788,
exit 1) reproduces all 200 physical trace events through the same unfinished
penetration scope. Entry available stack differs by 112 bytes between launch
environments, but both allocated stacks are exactly 65,536 bytes. RPCS3 reports
an unmapped write to `0xcfffef10`, below the main stack beginning at `0xd0001000`.
Its reported code address, `0x0241e770`, resolves to the penetration function.
The retained instrumented function reserves 39,152 bytes. This establishes a
small-stack failure in the emulator and strongly explains the physical trace;
it is not yet physical acceptance of the fix.

The original derived review asserted an exact *available* stack count from the
older run. Review v2 instead verifies the total 1 MiB allocation and more than
900,000 bytes available at sweep entry. The frozen runners and original input
seal remain unchanged. Two fully closed sessions are required before comparison
or delivery; guest evidence is not read during a live emulator session.

The closed 1 MiB candidate (`wp1428-main-stack-mono-0001`, session 62400,
exit 0) passes all 64 scoped checks. The main stack is explicitly 1,048,576 bytes
with 1,032,144 bytes available at query entry. All 410 Bullet records complete;
the 332-record surrounding startup trace completes, the full intro plays for
59.764874 sampled seconds, and the native 1280x720 capture visibly shows Jiub,
the ship, blank Name entry and gamepad OK prompt. No name, movement, save or later
character-creation input is supplied. The generic host-ended session gate stays
false; it is distinct from the successful New Game acceptance checks.

Both runs preserve all 399 stage payloads and six owned master/archive files,
restore controller and emulator configuration, stop all owned processes, and
release the shared lease. The comparison confirms one changed byte in the ELF
stack-size field and identical executable sections. Candidate EBOOT SHA-256 is
`572c28590e832f96660c782e7a1bce8e10229dbf8fc843b68d288026eb7bb36f`.

The rolling native identity is
`artifacts/diagnostics/wp1428-main-stack-nativepack-v3/candidate-identity.json`,
SHA-256 `65e6d55660b86916b8ffd09e0fcabcec5d03d5c35382c0a064f4725b27bcea83`.
Future links must retain the new `extra_link_objects` process-parameter object
already present in `link_command`, in addition to the 60 selected units and five
reconstructed archives. The root remains parked at WP1350; rebuilding it directly
would not reproduce this rolling candidate.

All runtime path isolation remains data-only. The existing startup and Bullet
traces are retained, with the latter renamed to
`/dev_hdd0/tmp/openmw_ps3_w1428_bullet_sweep.txt`. No gameplay behavior, movie,
content order, render setting, or collision filter is changed.

Physical PS3 acceptance remains required. Priority remains New Game, interior
transitions, framerate/texture pop-in, then stereo. Reaching the name dialog does
not establish full character creation, interior transitions, or stereo support.

The private update is
`artifacts/updates/wp1428-v2.59-main-stack/openmw-ps3-wp1428-v2.59-main-stack-update.gnpdrm.pkg`,
52,649,360 bytes, SHA-256
`b0533c375335049fa6cc0c1067f4f389e3753b6a750c43e06a0176a4a962f090`.
It updates OMWP00010 to 02.59, retaining 396 payloads from WP1427; only EBOOT,
PARAM.SFO and the passive release marker differ. Use the hardware test directions
in `docs/wp1428-main-stack-hardware-update.md`. The first physical check should
use 720p 2D and the gamepad through the ordinary main menu.
