# WP-130J native shadow-cascade producer

Status: `rpcs3_shadow_producer_complete_live_handoff_open`; evidence level:
`synthetic_alpha_cutout_casters_into_three_distinct_native_RSX_targets`.

## Outcome

The native world backend can now render `shadow_alpha` packets into three
separate 256x256 RSX targets. Each target stores normalized caster depth in
X8R8G8B8 color, begins at white (`1.0`), and uses MIN blending so the nearest
surviving caster wins. The color encoding avoids relying on fragment-kill
ordering relative to hardware depth writes.

The fixed finite shader permutation multiplies diffuse, material, and vertex
alpha, applies a `0.5` cutoff, and emits `1.0` for rejected coverage. A rejected
fragment is consequently a no-op under MIN blending. The native submission
path binds caster geometry and texture state, uploads the caster matrices, and
registers all three completed color surfaces as canonical frame textures.

## RPCS3 result

Pinned RPCS3 `0.0.42-19745-2dc6cf01`, firmware 4.93, passed the producer-only
v0.35 probe with zero guest failures. The three target offsets were
`0x0edb0480`, `0x0ed30380`, and `0x0ecb0280`. Samples in the transparent half
remained `0xffffffff`; the opaque halves encoded `0xff333333`, `0xff808080`,
and `0xffcccccc`. Their full-map FNV-1a hashes were also all different:

- `0xb0dd7687cf7ccf03`
- `0x09a7d1ab279b2e83`
- `0x0c0a183da10a512b`

The runtime submitted three cascade passes and three caster draws, registered
three frame textures, rejected no draws, and ended with
`OPENMW_PS3_RSX_PROBE_END failures=0`. TTY SHA-256 is
`b114147983f3032e0c2f450644f70d04dedf772796a29d04a76488a0cc22b268`;
RPCS3 log SHA-256 is
`5e8fee358aad437e7d456d13964d30e260321352c8cfb3bbe238ca83326b76b1`.
Release and ASan/UBSan CTest suites each pass 9/9; the renderer evidence suite
passes 31/31, and the offline shader lock verifies exactly.

## Certification split

This result deliberately does not embed the live Census fixture. The previous
WP-130I v0.33 package preserves a historical 280-draw `world_lit` execution
and Census Office image hash `0x65f9af7a320f7b6c`. Later reruns showed it was
not a stable baseline. WP-130K supersedes this repeatability claim; the
producer-only evidence in this report remains valid.

Running that legacy replay after the synthetic caster producer in one probe
process repeatably produces a black world image. Blend/microcode resets,
neutral clears, disabled-shadow matrices, idle/finish barriers, backend
reinitialization, warm-up draws, readback barriers, and duplicate fragment
storage did not yield a repeatable pass. An isolated passing attempt was
rejected as unstable rather than promoted as evidence.

Accordingly, this checkpoint proves the producer and the distinct storage,
not a live producer-to-consumer handoff. It also does not yet prove outdoor
OpenMW caster traversal or actual outdoor cascade matrices. The `0.5` alpha
cutoff is fixed; other packet `alphaRef` values fail closed and remain future
finite permutations. Native lowering also still needs a diffuse texture;
untextured casters require a bounded white fallback before outdoor closure.

## Rolling update

`wp130-v0.35-shadow-cascades` remains a two-file rolling update containing
only `PARAM.SFO` and `USRDIR/EBOOT.BIN`. Its finalized package SHA-256 is
`47d3bc5934eab5bf151dc152dba33d39b8fc9bdc9d0172158557e00216b2a4a7`;
the EBOOT SHA-256 is
`f2fbc346cb6d7c9f6aa2346977658290c4f26bed9eab5e58371ebbdbdd4accb7`.

## Next gate

Diagnose and fix the same-process producer-to-world handoff, then capture an
outdoor OpenMW traversal with real shadow-caster packets and cascade matrices.
Only that combined result can close the distinct-outdoor-shadow gate. No
physical-console action is requested at this checkpoint.
