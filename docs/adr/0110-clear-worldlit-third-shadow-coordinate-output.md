# ADR 0110: Clear the third WorldLit shadow-coordinate output

## Context

WP917 retained the exact four WorldLit inputs and the cleared output set through
`TEXCOORD2`, then added only `shadowCoord1 : TEXCOORD3`. Its full frame was
byte-identical to WP916 and reproduced none of WP913's 160 outside-target
pixels. The remaining added-output candidates were `shadowCoord2 : TEXCOORD4`
and secondary color in `COLOR1`.

## Decision

Add `diagnostic_world_shadow2_vertex_color.vcg`. It retains the production
WorldLit inputs at indices 0..3 and emits `POSITION`, `TEXCOORD0..4`, and
`COLOR0`. The three shadow coordinates apply `shadowMatrix0..2` directly to
object-space `position`, preserving the WP916/WP917 controlled value path. It does not
emit `COLOR1`.

RSX initialization fails closed unless the four input indices match WorldLit.
The draw binds the same known triangle attributes and loads all constants used
by the emitted outputs. The WP918 sentinel takes precedence over WP917 and its
marker requires the exact output list and `shadow_outputs=3`.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp918-owned-goty-single-player-world-diagnostic-shadow2-color-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 358.913
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP917 and differs from WP913 at the same 160 pixels;
none of those pixels is introduced by WP918. Classification is
`shadow2_output_no_side_effect`.

## Consequences and boundary

All three shadow-coordinate output semantics carrying controlled object-space
values are cleared as individual causes of WP913's side effect. `COLOR1` is
the sole remaining output-presence candidate and should be tested next on top
of WP918. Production WorldLit applies the shadow matrices to `viewPosition`,
so view-space shadow-coordinate value generation remains a separate open delta.

This does not clear secondary color, WorldLit lighting, shadow sampling, the
production fragment program, cache invalidation, or ordinary owner-world
visibility. Neither single-player nor TES3MP has displayed in-game geometry on
physical PS3. No WP918 hardware package or request is created; frozen WP891
v1.71 remains the only pending physical target, and CECHA/B remains deferred.
