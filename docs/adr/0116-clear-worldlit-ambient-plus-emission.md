# ADR 0116: Clear the WorldLit ambient-plus-emission expression

## Context

WP923 proved that production-named `materialAmbient * globalAmbient` reaches the
known triangle through the complete WorldLit interface. The next unresolved RGB
operation in the production primary-lighting expression was the reflected
`materialEmission` value multiplied by `emissiveMult` and added to that ambient
product.

## Decision

Add `diagnostic_world_ambient_emission_vertex_color.vcg`. It retains the exact
WorldLit inputs and complete output interface while evaluating the production
RGB subexpression
`saturate(materialAmbient * globalAmbient + materialEmission * emissiveMult)`.
The diagnostic keeps WP923's alpha convention, leaves the normal live through
`COLOR1`, and multiplies the result by the known white vertex color.

Use channel-separated controls so a missing emission term cannot be hidden by
the ambient term: global ambient is blue, material ambient is white, material
emission is red, and the emissive multiplier is one. The expected primary RGB
is therefore magenta. The known sampled texture remains white.

Reflect the four production-named constants at registers 24 through 27, fail
RSX initialization if any constant or exact input binding is absent, and upload
all four active values immediately after loading the diagnostic program. The
WP924 sentinel takes precedence over WP923, and its marker records every value,
the expression, and the expected color.

## Evidence

The accepted static-interpreter RPCS3 run is
`reports/runtime/wp924-owned-goty-single-player-world-diagnostic-ambient-emission-rpcs3-0001`.
It completed renderer handoff and the 300-second grace policy in 363.524
seconds, remained alive, and reported zero fatal lines. Seven source draws
became seven submitted diagnostic draws with one triangle upload.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP923 and contains 28,688 magenta target pixels. The
independent three-way comparison classifies the result as
`ambient_emission_addition_reproduces_known_magenta`. WP924 differs from
WP910's black production-lighting frame at exactly 28,720 pixels, the known
triangle footprint.

## Consequences and boundary

WorldLit's production-named material-emission reflection, scalar emissive
upload, vector-scalar multiplication, addition to the proven ambient product,
saturation, `COLOR0` handoff, and `ui_textured` consumption are cleared in this
controlled RPCS3 probe. WP910's black result therefore lies after this RGB
subexpression: in directional/point diffuse arithmetic, specular or another
production-program interaction.

The next independently testable delta is the production directional diffuse
term: normalized view normal, normalized slot-zero light direction, saturated
dot product, `lightDiffuse[0]`, and `materialDiffuse`. Blue ambient, green
emission, and red directional diffuse can keep all three contributions
channel-separated before point lights or specular are restored.

This does not establish correct production WorldLit lighting, use the
production fragment program, or make ordinary owner-world geometry visible.
Neither single-player nor TES3MP has displayed in-game geometry on physical
PS3. No WP924 hardware package or request is created; frozen WP891 v1.71
remains the only pending physical target, and CECHA/B remains deferred.
