# ADR 0113: Clear the WorldLit normal-factor expression

## Context

WP920 retained the complete WorldLit input/output interface, view-space shadow
generation, secondary color, and the known diagnostic triangle. Its shader
differed from WP913's diagnostic source only by multiplying primary color by
`saturate(normal.z)`. The diagnostic normal is `(0, 0, 1)`, so the factor is
numerically one, but a compiled-program-form effect still needed to be ruled
out.

WP913's accepted image contained 160 magenta pixels outside the diagnostic
target that were absent from WP914 through WP920. Those images came from
different full OpenMW links, so source equivalence alone could not assign the
historical difference to the normal-factor expression.

## Decision

Add a WP921 sentinel and marker that select the existing
`diagnostic_world_signature_vertex_color` path. No duplicate shader is added:
WP921 reuses WP913's exact checked-in source and its exact pinned 1,376-byte
vertex microcode. The known geometry, complete interface, matrices, reflected
input indices, white texture, `ui_textured` fragment program, render state, and
single-player owner-content path remain controlled.

Compare WP920, WP921, and the historical WP913 present frames independently.
The gate requires WP921's own marker, seven submitted draws, one upload, a
visible or black known-triangle raster, and preservation of the evidence
boundary that ordinary owner-world visibility remains open.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp921-owned-goty-single-player-world-diagnostic-normal-factor-removed-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 359.112
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP920. The independent comparison classifies the
result as `normal_factor_removal_no_side_effect`: zero pixels differ between
WP920 and WP921, while both differ from the older WP913 image at 160 pixels
outside the diagnostic target.

## Consequences and boundary

The `saturate(normal.z)` expression is cleared as the cause of both the black
WP910 production-lighting diagnostic and WP913's historical 160-pixel
difference. Because the exact WP913 shader now produces the WP920 frame, those
160 pixels are not a reproducible shader-source effect; they remain an
unattributed cross-build artifact and cannot be used as evidence of correct
world rendering.

The next independently testable gap is the production WorldLit lighting
constant and arithmetic chain, starting with a shader that emits the uploaded
global-ambient constant directly through the already proven complete
interface and fragment consumer.

This does not establish correct production WorldLit lighting, use the
production fragment program, or make ordinary owner-world geometry visible.
Neither single-player nor TES3MP has displayed in-game geometry on physical
PS3. No WP921 hardware package or request is created; frozen WP891 v1.71
remains the only pending physical target, and CECHA/B remains deferred.
