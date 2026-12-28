# ADR 0099: Prove native world triangle rasterization in RPCS3

## Context

WP-906 proved that seven real indexed OpenMW world draws reached native
submission under a known on-screen transform, but no changed or magenta pixels
appeared inside the only region where those vertices could rasterize. The next
gap was to separate source geometry/index semantics from native geometry
allocation, indexed drawing, and world-pass ordering.

## Decision

Add an additional opt-in selected by
`/app_home/openmw/wp907-single-player-world-diagnostic-triangle.enabled`. It is
effective only with the WP903-WP906 single-player diagnostic sentinels.

The OSG native resource sink owns one immutable diagnostic geometry resource:
three white vertices at clip-space-compatible positions and one unsigned-short
index triplet `{0, 1, 2}`. It uploads that resource once and substitutes it for
every stable single-player `WorldLit` draw. Identity model-view/projection,
full viewport, diagnostic texture/material/raster state, and the existing
present-versus-suppressed capture remain unchanged.

The runtime marker must report all stable draws submitted, exactly one
diagnostic upload, three vertices, three elements, and indexed topology.

The verifier first looks for the intended magenta output. If it is absent, it
also evaluates the exact projected triangle mask. A result is accepted as
black rasterization only when at least 95 percent of predicted triangle pixels
are black, at least 95 percent of surrounding target pixels are nonblack, and
at least 95 percent of the suppressed target is black. This distinguishes the
known geometric silhouette from the broad world-pass lifecycle background.

## Evidence

`reports/runtime/wp907-owned-goty-single-player-world-diagnostic-triangle-rpcs3-0002`
passes the WP907 emulator gate:

- WP795 presentation and independent RGB readback passed;
- WP800 failed only at the expected zero-depth-difference prerequisite because
  the diagnostic disables depth writes;
- all session, owner-content, cell, native-world, stable A/B, 300-second
  survival, and fatal-line controls passed;
- one three-vertex/three-index geometry resource was uploaded and reused for
  all 7 stable diagnostic draws;
- the predicted raster vertices were `(480, 439.2)`, `(800, 439.2)`, and
  `(640, 259.2)` in the 1280 by 720 readback;
- 28,620 of 28,720 predicted interior pixels were black, while all 54,992
  surrounding target pixels were nonblack;
- 83,612 of 83,712 suppressed target pixels were black; the 100 exceptions in
  both masks are the fixed crosshair;
- the classification is
  `known_single_player_diagnostic_triangle_rasterized_black`.

Attempt `0001` is rejected because its marker incorrectly reported a
per-frame upload delta after the one-time resource had already become
resident. The accepted image result is deterministic across both attempts;
`0002` fixes the lifetime upload proof.

## Consequences and boundary

Native world geometry allocation, vertex/index binding, indexed draw
execution, identity transform, viewport mapping, and presentation are working
in RPCS3 for this known triangle. The diagnostic world shader still produces
black rather than the requested emissive magenta. This is implementation
evidence, not ordinary single-player world visibility and never physical-PS3
proof.

The next bounded experiment should force a constant-color fragment path for
the known triangle. A magenta result would isolate the defect to the current
`WorldLit` vertex/fragment constants, sampling, or fragment microcode; another
black result would implicate color-target state or later composition/clear.

TES3MP's ordinary remote-actor RPCS3 result remains separate. No in-game
geometry has been observed on physical PS3 for either mode. No WP907 hardware
package or request is created, and frozen WP891 v1.71 remains the only pending
physical target.
