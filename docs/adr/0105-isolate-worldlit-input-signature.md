# ADR 0105: Isolate the complete WorldLit input signature

## Context

WP912 proved that a compact diagnostic layout can consume known white vertex
`COLOR0` and produce the same visible magenta triangle as a constant-`COLOR0`
vertex program. Its reflected inputs were `POSITION`, `TEXCOORD0`, and
`COLOR0`, however, so the color occupied reflected input index 2 rather than
WorldLit's production index 3. The exact production
`POSITION/NORMAL/TEXCOORD0/COLOR0` layout remained open alongside lighting
math and constants.

The next split must preserve every WorldLit input and output semantic while
bypassing lighting. `NORMAL` must remain live so the compiler cannot collapse
the diagnostic back to WP912's compact layout.

## Decision

Add `diagnostic_world_signature_vertex_color.vcg` with the same four inputs
and eight outputs as `world_lit.vcg`. Position, view-position, texture, and
three shadow-coordinate transforms remain present. The known white vertex
color is multiplied by opaque magenta and written to `COLOR0`; the known
normal is written to otherwise-unused `COLOR1` to keep `NORMAL` reflected
without invoking lighting.

The pinned compiler must reflect both programs with identical input indices:
`POSITION=0`, `NORMAL=1`, `TEXCOORD0=2`, and `COLOR0=3`. RSX initialization
also compares the four diagnostic attribute indices with WorldLit's reflected
indices and fails closed on a mismatch. The diagnostic binds all four
`NativeWorldVertex` fields and every retained matrix constant, then uses the
already-cleared `ui_textured` fragment and one-pixel white texture.

The owner-only sentinel is
`/app_home/openmw/wp913-single-player-world-diagnostic-signature-color.enabled`.
The guest marker records the exact input indices, signature match, known white
input, magenta output mask, draw counts, indexed geometry, and upload count.

## Evidence

RPCS3 evidence
`reports/runtime/wp913-owned-goty-single-player-world-diagnostic-signature-color-rpcs3-0001`
used the static PPU interpreter and exact WP913 EBOOT. The process survived the
300-second post-session grace period with zero fatal lines. It reported seven
source draws, seven submitted signature diagnostic draws, one upload, three
vertices, and three indexed elements.

The diagnostic target is visible magenta. Its central target has 28,688
magenta pixels and is pixel-identical to WP912's accepted target. This proves
that the exact input layout and index-3 vertex color binding deliver the known
white value without lighting.

The complete present frames are not identical. WP913 adds 160 magenta pixels,
all outside the diagnostic target, in three horizontal strips bounded by
`x=512..703` and `y=599..634`. The direct comparison classifies this as
`worldlit_signature_input_cleared_with_output_side_effect`: the input-layout
gate passes, while the complete-output-signature side effect remains open.

## Consequences and boundary

The production WorldLit vertex buffer layout and reflected input binding are
cleared, including `NORMAL` and color input index 3. The remaining black
WorldLit result is no longer attributed to general or production-layout
vertex-color delivery. Lighting math/constants and output-program behavior
remain live defect candidates.

WP913 does not clear the complete output signature as equivalent to WP912.
The next diagnostic should retain all four WorldLit inputs but emit only
`POSITION`, `TEXCOORD0`, and `COLOR0`, using the known normal as a neutral
factor so it stays reflected. If that frame matches WP912, the 160-pixel side
effect is isolated to the additional WorldLit outputs rather than the input
layout.

The separately observed UI/world constant-cache invalidation gap also remains
unassigned and requires its own interleaving test.

This is synthetic RPCS3 implementation evidence. Ordinary single-player
owner-world geometry remains nonvisible, TES3MP remains a separate explicit
gate, and neither mode has displayed in-game geometry on physical PS3. No
WP913 hardware package or request is created; frozen WP891 v1.71 remains the
only pending physical target, and CECHA/B remains deferred.
