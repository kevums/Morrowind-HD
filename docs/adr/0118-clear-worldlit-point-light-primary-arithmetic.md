# ADR 0118: Clear WorldLit point-light primary arithmetic

## Context

WP925 proved slot-zero directional diffuse through the complete WorldLit
interface. The next unresolved primary-lighting work was the indices-one-through-
seven point-light path: `pointLightCount`, position delta, distance, normalized
direction, attenuation, point diffuse, and point ambient.

The first WP926 program copied production WorldLit's dynamic Cg loop. RPCS3
reported that its vertex-program block aborted prematurely. Its larger constant
upload also exposed a separate FIFO-fragment boundary defect: the existing
1,024-word packet headroom allowed the 32 light-vector uploads to cross
PSL1GHT's reserved fragment jump and desynchronize the FIFO.

## Decision

Add `diagnostic_world_point_light_primary_vertex_color.vcg` with the exact
WorldLit inputs and complete output interface. Set `pointLightCount` to two so
index one is active and indices two through seven are inactive. Replace dynamic
vertex control flow with seven literal-index calls, each predicated by
`saturate(pointLightCount - index)`. This preserves integer light-count
semantics from zero through eight without emitting `BRA` or `ARL` instructions.

Keep the contributions channel-separated. Global ambient and slot-zero diffuse
are zero. Point light one is at positive Z with green ambient, red diffuse, and
attenuation `(1, 0, 0, 100)`. Material ambient and diffuse are white; material
emission is blue with emissive multiplier one. The known triangle's point-light
dot is greater than 0.94 and its influence is one, so every interior pixel must
be a bright distance-shaded white. Missing point diffuse would remove red;
missing point ambient would remove green; missing emission would remove blue.

Reflect all eight point positions and diffuse values and indices one through
seven of ambient and attenuation. Cg correctly removes unused ambient and
attenuation slot zero. Fail initialization unless this exact reflection and the
production input indices are present. Upload only reflected constants.

Increase `SubmissionPacketHeadroomWords` from 1,024 to 2,048. A complete
WorldLit diagnostic packet includes the vertex microcode, six matrices, thirty
reflected light vectors, materials, texture state, and draw state; it must stay
within one 32 KiB PSL1GHT FIFO fragment.

Do not change production `world_lit.vcg` in WP926. Fully literal-unrolling its
diffuse, ambient, and specular work crashes the pinned 2012 Cg compiler. That
production replacement remains an explicit open gate.

## Evidence

RPCS3 attempt
`reports/runtime/wp926-owned-goty-single-player-world-diagnostic-point-light-primary-rpcs3-0001`
is rejected: it crossed the FIFO fragment during
constant upload, produced two fatal lines, and never produced the WP926 marker
or frame. Attempt
`reports/runtime/wp926-owned-goty-single-player-world-diagnostic-point-light-primary-rpcs3-0002`
is also not accepted for arithmetic: the 2,048-word headroom removed the fatal
FIFO failure, but the dynamic vertex block still aborted and the triangle
rasterized black.

The accepted static-interpreter run is
`reports/runtime/wp926-owned-goty-single-player-world-diagnostic-point-light-primary-rpcs3-0003`.
It completed in 366.752 seconds, remained alive through the 300-second grace
period, and reported zero fatal lines. Seven source draws became seven submitted
diagnostic draws with one triangle upload. Its log contains neither the vertex-
block abort nor a FIFO error.

The 1280x720 present frame SHA-256 is
`e3305c27b885269d56f6721ad3dfa83e1021323ae843dc84ac441abc5a7e492f`.
All 28,720 known triangle pixels satisfy the bright-white verifier. The
independent comparison classifies the result as
`point_light_primary_reaches_distance_shaded_expected_white`: WP926 differs
from WP925's exact directional white at exactly those 28,720 pixels and differs
from WP910's black production-lighting frame at the same footprint, with zero
outside changes in both comparisons. Across the covered edge-inclusive
triangle, red ranges from 198 to 252, while 28,634 pixels retain green and blue
at least 250; coverage blending accounts for the remaining edge pixels.

The final verifier requires the expected visible result rather than accepting a
black raster. It was reapplied to the same immutable attempt-0003 RPCS3 log,
marker, and frame; the accepted classification remains visible.

## Consequences and boundary

The complete WorldLit interface now has controlled RPCS3 evidence for
`pointLightCount`, the active and inactive point slots, delta, distance,
direction normalization, attenuation, point diffuse, point ambient, material
combination, saturation, varying handoff, and white-texture consumption. The
larger shared RSX packet is also protected from the observed FIFO-fragment
crossing.

Production WorldLit's dynamic point/specular loop still emits unsupported
vertex control flow in this RPCS3 version, and the straightforward full unroll
still exceeds the pinned Cg compiler's stability. Production point-light and
specular output, the production fragment path, and ordinary owner-world
visibility therefore remain open.

This is RPCS3 implementation evidence only. It does not show ordinary
single-player geometry, and neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP926 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
