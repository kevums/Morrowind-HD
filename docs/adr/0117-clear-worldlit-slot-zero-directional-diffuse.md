# ADR 0117: Clear WorldLit slot-zero directional diffuse

## Context

WP924 proved the production RGB ambient-plus-emission subexpression through the
complete WorldLit interface. The next unresolved primary-lighting operation was
the unconditional slot-zero directional term: transform and normalize the
vertex normal, normalize `lightPosition[0]`, saturate their dot product,
multiply by `lightDiffuse[0]`, and apply `materialDiffuse`.

## Decision

Add `diagnostic_world_directional_diffuse_vertex_color.vcg`. It retains the
exact WorldLit inputs and complete output interface while evaluating the
production directional-diffuse, ambient, and emission RGB expression. Unlike
the earlier incremental probes, it also uses the production primary alpha
expression based on material diffuse and vertex alpha.

Keep every contribution channel-separated. Global ambient is blue, material
ambient is white, material emission is green, the emissive multiplier is one,
material diffuse is white, and slot-zero diffuse is red. The known normal and
direction are both positive Z, so the saturated directional dot is one. The
expected primary color is therefore white; without the red directional term it
would be cyan.

Reflect `lightPosition[0]`, `lightDiffuse[0]`, `globalAmbient`,
`materialAmbient`, `materialDiffuse`, `materialEmission`, and `emissiveMult`
by their production names. Fail RSX initialization if any constant or exact
input binding is absent, and upload every controlled value immediately after
loading the diagnostic program. The WP925 sentinel takes precedence over
WP924, and its marker records the complete control set and expression.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp925-owned-goty-single-player-world-diagnostic-directional-diffuse-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 368.536
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`5422083dcbaf1b935a96b3ebf4819e92074443580b6a4c656653d4cc170f5644`.
All 28,720 expected triangle-interior pixels are white. The independent WP924
to WP925 comparison classifies the result as
`directional_diffuse_reaches_expected_white`: exactly 28,720 target pixels
change, zero pixels outside the target change, and WP925 differs from WP910's
black production-lighting frame at the same 28,720-pixel footprint.

The initial white verifier inherited a magenta probe's suppression-frame
locality rule. That rule compared the normal dark-green world clear against a
black suppression clear and therefore rejected the otherwise valid white
triangle. The accepted result reuses the same immutable RPCS3 logs, marker, and
frame after correcting the color-specific verifier. The independent WP924
comparison supplies the intended non-target locality check.

## Consequences and boundary

WorldLit's normal transform and normalization, slot-zero direction
normalization, saturated dot, reflected light diffuse upload, material diffuse
multiply, combination with ambient and emission, saturation, complete varying
handoff, and white-texture consumption are cleared in this controlled RPCS3
probe.

The next independently testable delta is the production point-light loop with
`pointLightCount` fixed to one. That retains the proven white result while all
indices 1 through 7 take the false branch, separating loop/control-flow safety
from point-light distance and attenuation arithmetic. A subsequent probe can
then add one channel-separated point-light contribution.

This does not establish correct production WorldLit lighting, use the
production fragment program, or make ordinary owner-world geometry visible.
Neither single-player nor TES3MP has displayed in-game geometry on physical
PS3. No WP925 hardware package or request is created; frozen WP891 v1.71
remains the only pending physical target, and CECHA/B remains deferred.
