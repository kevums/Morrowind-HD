# ADR 0106: Isolate the additional WorldLit output signature

## Context

WP913 retained WorldLit's complete input and output signatures while routing a
known white vertex color through `COLOR0`. Its diagnostic target was identical
to WP912, which cleared the exact production input layout and index-3 color
binding. The full WP913 frame nevertheless contained 160 additional magenta
pixels outside the target in three horizontal strips. Input layout and output
signature therefore had to be separated before investigating lighting.

The split must keep `POSITION`, `NORMAL`, `TEXCOORD0`, and `COLOR0` live at
their production indices while removing the extra `TEXCOORD1..4` and `COLOR1`
outputs. The normal input cannot be optimized away.

## Decision

Add `diagnostic_world_input_vertex_color.vcg`. It retains the four WorldLit
inputs and emits only `POSITION`, `TEXCOORD0`, and `COLOR0`. The known normal
is consumed as `saturate(normal.z)`, which is a neutral factor of one for the
diagnostic triangle. The known white vertex color is multiplied by opaque
magenta and sampled through the already-cleared `ui_textured` fragment and
one-pixel white texture.

The pinned compiler must reflect `POSITION=0`, `NORMAL=1`, `TEXCOORD0=2`, and
`COLOR0=3`. RSX initialization compares all four indices with production
WorldLit and fails closed on any mismatch. Submission binds all four
`NativeWorldVertex` fields, the model-view-projection and texture matrices,
and the same indexed diagnostic triangle used by WP912 and WP913.

The owner-only sentinel is
`/app_home/openmw/wp914-single-player-world-diagnostic-input-color.enabled`.
It takes precedence over the WP913 signature diagnostic when both inherited
sentinels are present. The guest marker records indices, signature match,
neutral normal factor, known white input, magenta output, draw counts, and
upload count.

## Evidence

RPCS3 evidence
`reports/runtime/wp914-owned-goty-single-player-world-diagnostic-input-color-rpcs3-0001`
used the static PPU interpreter and exact WP914 EBOOT. The process completed
the guest handoff in 350.23 seconds, survived the 300-second grace policy, and
reported zero fatal lines. Seven source draws became seven submitted WP914
diagnostic draws with one triangle upload.

The target is visible magenta with 28,688 magenta pixels and zero black pixels
inside the expected triangle. The present-frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
That is byte-identical across the full 1280x720 frame to WP912. It differs from
WP913 at exactly 160 pixels, all outside the target, in the same
`x=512, y=599, width=192, height=36` three-strip region.

The direct comparison classifies the result as
`minimal_output_removes_signature_side_effect`. Thus the four-input WorldLit
layout and binding remain cleared, and WP913's strips are isolated to one or
more additional output semantics rather than to the production input layout.

## Consequences and boundary

The exact WorldLit input signature is now frame-equivalent to WP912 when paired
with minimal outputs. The next independently testable gap is to reintroduce
the additional WorldLit outputs one class at a time—first view-position,
shadow coordinates, then secondary color—to identify the semantic that causes
the strips. UI/world program-cache invalidation and WorldLit lighting remain
separate open gates and must not be assigned causality from this result.

This is synthetic RPCS3 implementation evidence. Production WorldLit lighting
is not cleared, ordinary single-player owner-world geometry is still not
visible in RPCS3, and TES3MP remains a separate explicit start-to-visible-world
gate over shared infrastructure. Neither mode has displayed in-game geometry
on physical PS3. No WP914 hardware package or request is created; frozen WP891
v1.71 remains the only pending physical target, and CECHA/B remains deferred.
