# ADR 0111: Clear the WorldLit secondary-color output

## Context

WP918 retained the exact four WorldLit inputs and emitted every production
output except `COLOR1`. Its complete RPCS3 frame was byte-identical to WP917
and reproduced none of WP913's 160 outside-target pixels. Secondary color was
therefore the last untested output semantic in the incremental output series.

The audit also found an important expression boundary: WP916 through WP918
applied their shadow matrices directly to object-space `position`, while the
production WorldLit shader applies them to `viewPosition`. The diagnostic
bridge supplies an identity model-view matrix, so those expressions have equal
runtime values for the known triangle, but they are not the same shader form.
ADRs 0108 through 0110 and their reports are corrected accordingly.

## Decision

Add `diagnostic_world_secondary_vertex_color.vcg`. It retains WP918's exact
inputs, output set, controlled object-space shadow expressions, primary-color
calculation, known triangle, constants, texture, fragment program, and render
state. It adds only `specularOut : COLOR1 = float4(normal, 0.0)`.

RSX initialization fails closed unless the four input indices match WorldLit
and reflects `COLOR1` in addition to `POSITION`, `TEXCOORD0..4`, and `COLOR0`.
The WP919 sentinel takes precedence over WP918, and the marker requires the
exact output list, three shadow outputs, and the normal-derived secondary
color.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp919-owned-goty-single-player-world-diagnostic-secondary-color-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 354.22
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP918. The independent comparison classifies the result
as `secondary_color_no_side_effect`: zero pixels differ between WP918 and
WP919, while both differ from WP913 at the same 160 pixels.

## Consequences and boundary

Secondary `COLOR1` export with the production normal-derived value is cleared
as the cause of WP913's 160-pixel effect in this controlled diagnostic. Taken
together, the incremental series clears the presence of each WorldLit input
and output semantic. It does not clear the remaining shader-expression and
compiled-program-layout differences between WP919 and WP913.

The next independently testable delta is production view-space shadow
generation on top of WP919. This does not establish correct production
WorldLit lighting, use the production fragment program, or make ordinary owner
world geometry visible. Neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP919 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
