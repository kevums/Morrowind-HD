# ADR 0109: Clear the second WorldLit shadow-coordinate output

## Context

WP916 retained the exact four WorldLit inputs and the cleared WP915 output set,
then added only an object-space first shadow coordinate in `TEXCOORD2`.
Its complete 1280x720 frame was byte-identical to WP915 and reproduced none of
WP913's 160 outside-target pixels. The remaining incremental output candidates
were `shadowCoord1 : TEXCOORD3`, `shadowCoord2 : TEXCOORD4`, and secondary
color in `COLOR1`.

The next split must add exactly the second shadow coordinate while retaining
the same inputs, outputs through `TEXCOORD2`, fragment program, geometry,
texture, and render target.

## Decision

Add `diagnostic_world_shadow1_vertex_color.vcg`. It retains
`POSITION/NORMAL/TEXCOORD0/COLOR0` at production indices and emits `POSITION`,
`TEXCOORD0`, `TEXCOORD1`, `TEXCOORD2`, `TEXCOORD3`, and `COLOR0`.
`TEXCOORD2` and `TEXCOORD3` receive the controlled object-space first and second
shadow coordinates. It does not emit `TEXCOORD4` or `COLOR1`.

RSX initialization fails closed unless all four input indices match WorldLit.
The draw binds the same four `NativeWorldVertex` fields and loads the
model-view, texture, first-shadow, and second-shadow matrices. The sentinel
`/app_home/openmw/wp917-single-player-world-diagnostic-shadow1-color.enabled`
takes precedence over inherited diagnostics. Its marker names the exact output
set and two-shadow-output requirement.

## Evidence

RPCS3 evidence
`reports/runtime/wp917-owned-goty-single-player-world-diagnostic-shadow1-color-rpcs3-0001`
used the static PPU interpreter and exact WP917 EBOOT. The guest completed its
renderer handoff in 355.861 seconds including the 300-second grace policy,
remained alive, and reported zero fatal lines. Seven source draws became seven
submitted WP917 diagnostic draws with one triangle upload.

The target remains visible magenta with 28,688 magenta pixels. The WP917
present frame has SHA-256
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical over all 1280x720 pixels to WP916. The three-way comparison
reports zero WP916-to-WP917 differences and zero pixels matching WP913's
160-pixel side effect. Classification is `shadow1_output_no_side_effect`.

## Consequences and boundary

The presence of the second shadow-coordinate output in `TEXCOORD3`, carrying
the controlled object-space value, is cleared as the cause of WP913's strips.
Production view-space shadow-coordinate value generation remains open. The
remaining output-presence candidates are `shadowCoord2 : TEXCOORD4` and
secondary color in `COLOR1`.

This does not clear the remaining outputs, WorldLit lighting, shadow sampling,
the production fragment program, UI/world program-cache invalidation, or
ordinary owner-world visibility. This is synthetic RPCS3 implementation
evidence only. Neither single-player nor TES3MP has displayed in-game geometry
on physical PS3. No WP917 hardware package or request is created; frozen WP891
v1.71 remains the only pending physical target, and CECHA/B remains deferred.
