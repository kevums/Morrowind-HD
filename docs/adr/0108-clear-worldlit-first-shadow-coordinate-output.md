# ADR 0108: Clear the first WorldLit shadow-coordinate output

## Context

WP915 retained the exact four WorldLit inputs and added only the
view-position output in `TEXCOORD1`. Its complete 1280x720 frame was
byte-identical to WP914 and reproduced none of WP913's 160 outside-target
pixels. The remaining incremental output candidates were the three shadow
coordinates in `TEXCOORD2..4` and secondary color in `COLOR1`.

The next split must add exactly the first shadow coordinate while retaining the
same inputs, cleared WP915 output set, fragment program, geometry, texture, and
render target.

## Decision

Add `diagnostic_world_shadow0_vertex_color.vcg`. It retains
`POSITION/NORMAL/TEXCOORD0/COLOR0` at production indices and emits `POSITION`,
`TEXCOORD0`, `TEXCOORD1`, `TEXCOORD2`, and `COLOR0`. `TEXCOORD2` receives the
controlled object-space `mul(shadowMatrix0, position)` first shadow coordinate. It
does not emit `TEXCOORD3`, `TEXCOORD4`, or `COLOR1`.

RSX initialization fails closed unless all four input indices match WorldLit.
The draw binds the same four `NativeWorldVertex` fields and loads the
model-view, texture, and first shadow matrices. The sentinel
`/app_home/openmw/wp916-single-player-world-diagnostic-shadow0-color.enabled`
takes precedence over inherited diagnostics. Its marker names the exact output
set and one-shadow-output requirement so a stale or broader program cannot
satisfy the gate.

## Evidence

RPCS3 evidence
`reports/runtime/wp916-owned-goty-single-player-world-diagnostic-shadow0-color-rpcs3-0001`
used the static PPU interpreter and exact WP916 EBOOT. The guest completed its
renderer handoff in 353.972 seconds, survived the 300-second grace policy, and
reported zero fatal lines. Seven source draws became seven submitted WP916
diagnostic draws with one triangle upload.

The target remains visible magenta with 28,688 magenta pixels. The WP916
present frame has SHA-256
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical over all 1280x720 pixels to WP915. The three-way comparison
reports zero WP915-to-WP916 differences and zero pixels matching WP913's
160-pixel side effect. Classification is `shadow0_output_no_side_effect`.

## Consequences and boundary

The presence of the first shadow-coordinate output in `TEXCOORD2`, carrying
the controlled object-space value, is cleared as the cause of WP913's strips
in this diagnostic. Production WorldLit instead applies the shadow matrix to
`viewPosition`; that value-generation difference remains open. The remaining
output-presence candidates are `shadowCoord1 : TEXCOORD3`,
`shadowCoord2 : TEXCOORD4`, and secondary color in `COLOR1`.

This does not clear the remaining outputs, WorldLit lighting, shadow sampling,
the production fragment program, UI/world program-cache invalidation, or
ordinary owner-world visibility. This is synthetic RPCS3 implementation
evidence only. Neither single-player nor TES3MP has displayed in-game geometry
on physical PS3. No WP916 hardware package or request is created; frozen WP891
v1.71 remains the only pending physical target, and CECHA/B remains deferred.
