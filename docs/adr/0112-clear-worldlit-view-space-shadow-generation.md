# ADR 0112: Clear WorldLit view-space shadow generation

## Context

WP919 emitted the complete WorldLit input/output interface, including the
normal-derived secondary color, but retained the earlier controlled
object-space shadow expressions. Its full RPCS3 frame was byte-identical to
WP918 and reproduced none of WP913's 160 outside-target pixels.

Production WorldLit first calculates `viewPosition = modelView * position`,
then applies all three shadow matrices to that value. The known diagnostic
triangle uses an identity model-view matrix, so the object-space and view-space
shadow values are numerically equal. Their compiled instruction paths are not
identical, making this a useful isolated program-form test.

## Decision

Add `diagnostic_world_view_shadows_vertex_color.vcg`. It retains WP919's exact
inputs, complete outputs, primary and secondary colors, known triangle,
constants, texture, fragment program, and render state. The only source-level
change is to calculate a shared `viewPosition` and use it for `TEXCOORD1` and
all three shadow-coordinate outputs, matching the production shadow-expression
chain.

RSX initialization fails closed unless all four reflected input indices match
WorldLit. The WP920 sentinel takes precedence over WP919, and its marker
requires the exact full output list and `shadow_space=view`.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp920-owned-goty-single-player-world-diagnostic-view-shadows-color-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 363.858
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP919. The independent comparison classifies the result
as `view_space_shadows_no_side_effect`: zero pixels differ between WP919 and
WP920, while both differ from WP913 at the same 160 pixels.

## Consequences and boundary

Production view-space shadow-coordinate generation is cleared as the cause of
WP913's 160-pixel effect in this controlled diagnostic. The WP920 shader now
differs from WP913's diagnostic shader by exactly one source expression: WP920
multiplies primary color by `saturate(normal.z)`, whose known value is one;
WP913 does not. Removing that factor is the next independently testable delta.

This does not establish correct production WorldLit lighting, use the
production fragment program, or make ordinary owner-world geometry visible.
Neither single-player nor TES3MP has displayed in-game geometry on physical
PS3. No WP920 hardware package or request is created; frozen WP891 v1.71
remains the only pending physical target, and CECHA/B remains deferred.
