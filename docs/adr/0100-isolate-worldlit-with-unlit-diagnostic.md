# ADR 0100: Isolate WorldLit with an unlit native-world diagnostic

## Context

WP-907 proved that a known three-vertex, three-index triangle is allocated,
bound, transformed, rasterized, and presented through the native world path in
RPCS3. Its exact projected silhouette appeared, but the requested emissive
magenta fragment output was black. The remaining boundary was between the
`WorldLit` shader path and the world color target or later composition.

## Decision

Add a further opt-in selected by
`/app_home/openmw/wp908-single-player-world-diagnostic-unlit.enabled`. It is
effective only with the WP903-WP907 single-player diagnostic sentinels.

Keep the same native world surface, viewport, suppressed-frame control,
three-vertex/three-index topology, white diagnostic texture, and stable seven
`WorldLit` source draws. At the native backend only, route the known triangle
through the already embedded and proven `ui_textured` vertex/fragment pair.
The vertex payload is magenta, the UI texture matrix is identity, blending and
alpha test are disabled, and the draw remains accounted to its source
`WorldLit` program. The ordinary UI bridge and screen-composition path are not
used.

The runtime marker must prove all stable source draws were submitted through
the unlit route, exactly one diagnostic geometry upload occurred, the topology
remained three vertices and three unsigned-short elements, and the selected
program was `ui_textured`.

The framebuffer verifier retains WP-907's exact projected triangle mask. It
separately classifies intended magenta output, a black rasterized silhouette,
and an eliminated triangle. It always forces ordinary owner-world visibility
false.

## Evidence

`reports/runtime/wp908-owned-goty-single-player-world-diagnostic-unlit-rpcs3-0001`
passes the WP908 emulator gate:

- WP795 presentation and independent RGB readback passed;
- WP800 failed only at the expected zero-depth-difference prerequisite because
  the inherited diagnostic disables depth writes;
- all session, owner-content, cell, native-world, stable A/B, 300-second
  survival, and fatal-line controls passed;
- one immutable diagnostic resource was uploaded and reused for all 7 stable
  unlit draws;
- the marker and TTY independently report 7 source draws, 7 submitted draws,
  1 upload, 3 vertices, 3 indexed elements, and `program=ui_textured`;
- the predicted triangle vertices remain `(480, 439.2)`, `(800, 439.2)`, and
  `(640, 259.2)` in the 1280 by 720 readback;
- 28,688 pixels in the 28,720-pixel triangle interior are magenta, none are
  black, and all 54,992 surrounding target pixels remain nonblack;
- 83,612 of 83,712 suppressed target pixels are black; the 100 exceptions are
  the fixed crosshair;
- the classification is
  `visible_with_unlit_single_player_diagnostic_triangle`.

## Consequences and boundary

The native world color target and later presentation/composition preserve a
known magenta fragment result. Native geometry allocation, vertex/index
binding, indexed draw execution, clip-space mapping, rasterization, color
write, and presentation are therefore no longer candidates for WP-907's black
output. The fault is bounded to the `WorldLit` vertex/fragment shader path,
including its constants, varying contract, sampling, or fragment microcode.

This is synthetic implementation evidence in RPCS3. It is not ordinary
single-player owner-world visibility, does not establish either gameplay mode
on physical PS3, and does not alter the separate TES3MP ordinary remote-actor
gate.

The next bounded experiment should keep the `WorldLit` vertex program and its
known triangle transform while substituting a constant-magenta fragment
program. That will split the remaining vertex/constants side from the original
fragment/constants/sampling side before returning to real owner geometry.

No WP908 hardware package or request is created. Frozen WP891 v1.71 remains
the only pending physical target, and no CECHA/B work is opened.
