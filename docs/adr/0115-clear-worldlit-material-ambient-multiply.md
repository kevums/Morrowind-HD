# ADR 0115: Clear the WorldLit material-ambient multiply

## Context

WP910 used the production `world_lit` vertex program with controlled magenta
global ambient and material values, but its known triangle rasterized black.
WP911 through WP922 cleared geometry, the complete WorldLit input/output
interface, the neutral normal factor, and the direct `globalAmbient` read and
upload. The first unresolved material operation was
`materialAmbient * globalAmbient`.

## Decision

Add `diagnostic_world_material_ambient_vertex_color.vcg`. It retains the exact
WorldLit inputs and complete output interface while producing
`float4(materialAmbient.xyz * globalAmbient, materialAmbient.a) * vertexColor`.
The normal remains live through `COLOR1`; the known vertex color and sampled
texture remain white; and the controlled frame/material state supplies magenta
for both ambient constants.

Reflect `globalAmbient` and `materialAmbient` by their production names, fail
RSX initialization if either constant or any exact input binding is absent,
and upload both active values immediately after loading the diagnostic
program. The WP923 sentinel takes precedence over WP922, and its marker
records both values and the multiplication expression.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp923-owned-goty-single-player-world-diagnostic-material-ambient-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 362.19
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP922 and contains 28,688 magenta target pixels. The
independent three-way comparison classifies the result as
`material_ambient_multiply_reproduces_known_magenta`. WP923 differs from
WP910's black production-lighting frame at exactly 28,720 pixels, the known
triangle footprint.

## Consequences and boundary

WorldLit's production-named material ambient reflection, RSX upload, vertex
read, multiply with global ambient, `COLOR0` handoff, and `ui_textured`
consumption are cleared in this controlled RPCS3 probe. WP910's black result
therefore lies after the ambient product: in emission/light arithmetic or
another production-program interaction.

The next independently testable delta is adding
`materialEmission * emissiveMult` to the proven ambient product, using the
same complete interface and direct reflected uploads. This preserves a narrow
boundary before directional/point diffuse or specular lighting.

This does not establish correct production WorldLit lighting, use the
production fragment program, or make ordinary owner-world geometry visible.
Neither single-player nor TES3MP has displayed in-game geometry on physical
PS3. No WP923 hardware package or request is created; frozen WP891 v1.71
remains the only pending physical target, and CECHA/B remains deferred.
