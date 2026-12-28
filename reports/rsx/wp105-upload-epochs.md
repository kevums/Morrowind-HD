# WP-105 label-fenced upload epochs

Status: `emulator_tested`; WP-105 status: `complete`

The original `RsxUploadArena` provides three append-only RSX-local upload
segments. Each segment has its own backend retirement label and generation.
The PPU cannot reuse a wrapped segment until the RSX has written that segment's
expected value.

The final pressure checkpoint covers vertex, index, and constant staging in one
fenced arena. It renders one mono scene and the same scene independently into
both 1280x720 eye targets before composition.

| Check | Observed | Result |
|---|---:|---:|
| Segments / bytes each / total | `3` / `384` / `1152` | PASS |
| Allocations / bytes uploaded | `36` / `4224` | PASS |
| Vertex allocations / bytes | `12` / `1920` | PASS |
| Index allocations / bytes | `12` / `1152` | PASS |
| Constant allocations / bytes | `12` / `1152` | PASS |
| Per-segment high water | `352` bytes | PASS |
| Transitions / wraps | `11` / `3` | PASS |
| Submitted fences | `12` | PASS |
| Pending fence before fallback | `true` | PASS |
| CPU stalls / explicit finishes | `3` / `3` | PASS |
| Prevented reuses / violations | `3` / `0` | PASS |
| Expected / observed labels | `4,4,4` / `4,4,4` | PASS |
| Mono RGBA material pattern | red / green / blue / yellow | PASS |
| Left-eye RGBA material pattern | red / green / blue / yellow | PASS |
| Right-eye RGBA material pattern | red / green / blue / yellow | PASS |
| Mono / stereo FNV-1a 64 | `0x9c50cab76fefd3f3` / `0x77ba393406731583` | PASS |
| Clean-rebuild ELF SHA-256 | `c6ff9eb447541def82483f52907bc27477f0bf70907471b704177baf7b52c1b3` | MATCH |

Every pressure scene uploads four textured indexed quads. Each draw stages 160
vertex bytes, 96 index bytes, and a 96-byte constant block. A 384-byte segment
therefore holds one complete draw and reaches a measured 352-byte high water.
Across mono plus two eyes, the arena wraps three times.

Before each hazardous reuse, the probe observes the target label still pending.
It blocks reuse, performs the required explicit RSX finish, confirms retirement,
and only then overwrites that segment. All colors survive in mono and both eyes,
making an unsafe early overwrite visible rather than relying on counters alone.

The explicit finish is the exhausted-wrap fallback, not the steady-state path.
When a target segment's label has already retired, it is reused without a global
finish. Constant blocks are copied into RSX parameter commands, but remain under
the same conservative segment lifetime policy and separate telemetry.

## RPCS3 evidence boundary

The successful run used pinned RPCS3 `0.0.42-19745-2dc6cf01`, `--no-gui`, and
temporary `Write Color Buffers: true`. The runner restored the emulator config
byte-for-byte. The canonical TTY and RPCS3 log hashes are recorded in the JSON
report; the runtime evidence directory remains ignored because it is bulky and
machine-specific.

This is emulator evidence, not physical-console timing evidence. The invariant
is ready for renderer integration without a hardware request. Console timing is
measured later with representative OpenMW upload pressure; HDMI/frame-packed
stereo remains the first current hardware-only gate.

## Rolling update and provenance

The final WP-105 v0.6 update contains exactly `PARAM.SFO` and
`USRDIR/EBOOT.BIN`. Its tested final package SHA-256 is
`7b64b004182d667f519981679177857aa021425ec8036187e6b8e0b91ace50e8`.
NPDRM encryption remains byte-variable across packaging runs, so this identifies
the tested instance rather than a reproducible encryption transform.

No Quake II source, upload code, or generated shader microcode was imported.
The implementation follows the independently specified WP-105 safety policy;
the external Quake checkout remains read-only and concept-only.

## WP-105 closure

The label-fenced segmented policy, separate upload-class accounting, deliberate
wrap/stall path, explicit overflow finish, mono pressure, two-eye pressure, and
rendered-data integrity checks all pass. WP-105 is complete. WP-110 renderer
tracing is the next gate.
