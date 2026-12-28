# WP1412: First-New-Game startup script profile

WP1412 adds a bounded diagnostic to determine which initial global scripts
account for the pre-interior delay observed in WP1411. It does not disable,
reorder, precompile, or skip scripts, quests, expansion initialization, or AI.
The latest delivered hardware package remains WP1410 v2.51.

## Source and native validation

The parent is the exact retained WP1408 native identity, used by WP1410 and
WP1411. ROOT remains parked at WP1350 and was not compiled as the candidate.
The retained `worldimp.cpp` control reproduced its linked object exactly.
The newly selected `scriptmanagerimp.cpp` control also reproduced its original,
unique member of `libopenmw-lib.a` exactly before any instrumentation.

The two changed objects add startup session/pass scopes and per-script run,
compile, target, and execution scopes. The original five global-script passes
and every original operation remain. Desktop preprocessed tokens match.
`GlobalScripts::run` and its unordered iteration are unchanged. `target` measures
`InterpreterContext::getTarget` only; reference resolution within bytecode is
still part of `execute`.

The trace runs only during the first ordinary New Game startup bracket. It
uses fixed-size state, bounded sanitized script identifiers, at most 2,048
detail records plus one reserved terminal record, and synchronous writes that
preserve errno. Each span records a parent and separates successful completion,
an ordinary false return, and scope exit without a completion marker. A failed
initial file open is retried; the first successful open replaces a stale log.
The trace path is `/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt`.

Host ASan/UBSan tests passed for normal/nested scopes, all five passes, explicit
target completion without double exit, failed scripts, exception unwinding,
identifier bounds, inactive behavior, write recovery, errno, and record limits.
An independent parser reconstructed the emitted parent stack and rejected
lost-record and missing-terminal inputs.

The candidate rebuilds two objects and retains 44 previously selected objects,
for 46 selected archive replacements. Three complete baseline archives were
reproduced exactly before patching. All 39 protected build inputs were restored.
Independent native audit rechecked 7,183 files, retained the renderer/save/PNG/
controller fixes and existing cell-load diagnostics, verified one shared trace
object, and accepted 585 imports with no inline save/restore branches.

The first link's symbol assertion incorrectly also matched the initialization
guard of the function-local trace object. The check now compares the exact
demangled object name. A fresh link of the unchanged objects reproduced the
same raw ELF. The rejected receipt/tool remain; 280,265,908 bytes of identical
failed-link scratch were reclaimed. This was a validation-tool correction,
not an engine crash or a change to the diagnostic code.

Raw ELF SHA-256:
`5166401ba2143ba08c9f20cb4db7f8e948ac04f4ea9f812c74dc930f5362f8ae`.
Linked ELF SHA-256:
`a5372cab9d6fae30449de5245e235795360d9d5bcb21c792647bd9317ba6943b`.
Isolated EBOOT SHA-256:
`0c85f25ecfd48ca470ec33f2604b107a26a3bc63fbefce66fe873716534f30bf`.
The profile is `OPENMWPS3-W1412`; 152 fixed-length isolation replacements leave
all five executable sections unchanged. No hardware package was created.

## Observation scope

The diagnostic fixture retains all 398 WP1410 payloads except EBOOT; unchanged
files are hard-linked. A separate runtime stage uses ordinary menu-first New
Game, the owner's GOTY data, neutral gamepad input, one Cross press at 90 seconds,
a native framebuffer capture at 540 seconds, and a host stop at 600 seconds.
No name submission, movement, save loading, direct teleport, AI toggle, or
automatic character creation is requested. The normal shared emulator lease
and cleanup/restoration contracts apply. Guest evidence is inspected only
after the emulator and owned helpers close.

## Observed result

Session 28476 (lease/runner PID 14720, emulator PID 41744) closed with exit 0
after 605.248 seconds. All owned processes/helpers stopped, the exclusive lease
was available, and the lock file remained. All 398 payloads, six owner archives/
masters, input/display settings, temporary profile, title junction, capture
files and diagnostic markers passed their preservation/restoration checks.

All 62 scoped runtime checks passed. The inherited generic session gate remains
false because this observation ends with a bounded host stop, not normal game
session completion. All 40 New Game checkpoints completed in order, the first
interior reached both body-complete and scope-exit markers, and the GPU completed
its first flip. No fatal/ENOMEM or sampled RSX stall was found.

The native 1280x720 frame was independently checked against its FNV marker,
byte count, and lossless PNG conversion, then visually inspected after closure:
the prison ship cabin, Jiub, empty Name dialog, and gamepad OK hint are visible.
No name was submitted. Full character creation and ship exit are not claimed.

The startup trace has 270 consecutive records, 134 paired spans, all five
passes, 39 script runs, and 12 bytecode compilations. No record was lost or
dropped, and every recorded span completed successfully.

| Measured interval | Sampled seconds |
| --- | ---: |
| Complete New Game dispatch | 273.987577 |
| Initial five startup-script passes, including surrounding bracket | 271.287733 |
| Before first interior scope | 264.673322 |
| First interior scope | 6.409280 |
| All bytecode compilation calls combined | 0.099589 |
| `Startup` execution | 188.156088 |
| `BMStartUpScript` execution | 69.547987 |
| `MarkTRStartScript` execution | 6.524440 |
| `CharGen` execution, including first interior | 6.429031 |

The first three scripts account for 264.228515 seconds, or 97.40% of the startup
bracket. Bytecode compilation accounts for 0.037%. The `CharGen` execution span
contains the complete first-interior scope during pass two. Interior cell
loading itself takes 6.019121 seconds; its rendering and physics passes take
4.365487 and 1.608039 seconds respectively. These are nested measurements and
must not be summed as independent costs.

This isolates the expensive script executions. It does not yet identify which
operations inside them consume the time. Their remote-reference initialization
and the PS3 streaming global-reference search are the next concrete target;
optimizing them must preserve quest effects, duplicate-reference ordering,
moved/deleted reference behavior, and the existing low-memory policy. Skipping
these scripts or precompiling them is not supported by this evidence.

Evidence is in `reports/input/wp1412-startup-attribution-v1.json`,
`reports/input/wp1412-loader-mono-review-v1.json`, and the closed
`reports/runtime/wp1412-startup-scripts-mono-0001` directory. This diagnostic run
does not measure a performance improvement over WP1411.

## Limits

These are nested emulator wall intervals, including diagnostic IO. They are
not CPU profiles, physical-PS3 timings, or a hardware FPS result. Parent and
child durations overlap. The existing cell trace limits object detail to 256
objects per insertion pass.

The original WP1400 physical logs already reached `Loading cell Imperial Prison
Ship`; the WP1411 pre-interior emulator delay does not establish that hardware
freeze's cause. The earlier 19-file hardware batch is already assessed. A newer
W1402 cell-load trace from the delivered package is still the relevant physical
evidence. The missing introductory movie mapping/staging issue is separate and
remains open. Full name entry/character creation and the complete port goal
remain unverified.
