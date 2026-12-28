# ADR 0114: Clear the WorldLit global-ambient constant

## Context

WP910 used the production `world_lit` vertex program with controlled magenta
global ambient and material values, but its known triangle rasterized black.
WP911 through WP922 cleared geometry, the `COLOR0` semantic, all WorldLit
inputs and outputs, view-space shadow generation, the secondary color, and the
neutral normal factor. The first unresolved production-lighting dependency was
the `globalAmbient` vertex constant and its RSX upload.

## Decision

Add `diagnostic_world_global_ambient_vertex_color.vcg`. It retains the exact
WorldLit inputs and complete output interface, but replaces all lighting
arithmetic with `float4(globalAmbient, 1) * vertexColor`. The normal remains
live through `COLOR1`, the known vertex color and sampled texture remain
white, and the diagnostic frame state supplies magenta global ambient.

Reflect `globalAmbient` by its production name, fail RSX initialization if it
or any exact input binding is absent, and upload the active
`mWorldFrameState.globalAmbient` value immediately after loading the diagnostic
program. The WP922 sentinel takes precedence over WP921, and its marker
records the constant value and frame-state source.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp922-owned-goty-single-player-world-diagnostic-global-ambient-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 362.082
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP921 and contains 28,688 magenta target pixels. The
independent three-way comparison classifies the result as
`global_ambient_constant_reproduces_known_magenta`. WP922 differs from WP910's
black production-lighting frame at exactly 28,720 pixels, the known triangle
footprint.

## Consequences and boundary

WorldLit's `globalAmbient` reflection, RSX constant upload, vertex read,
`COLOR0` handoff, and `ui_textured` consumption are cleared in this controlled
RPCS3 probe. WP910's black result therefore lies after the direct global
ambient read: in the material/light arithmetic or another production-program
interaction.

The next independently testable delta is `materialAmbient * globalAmbient`,
using the same complete interface and direct reflected uploads. This preserves
a one-operation boundary before adding emission, diffuse lighting, or
specular lighting.

This does not establish correct production WorldLit lighting, use the
production fragment program, or make ordinary owner-world geometry visible.
Neither single-player nor TES3MP has displayed in-game geometry on physical
PS3. No WP922 hardware package or request is created; frozen WP891 v1.71
remains the only pending physical target, and CECHA/B remains deferred.
