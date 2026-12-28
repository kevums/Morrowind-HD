# ADR 0098: Isolate single-player world geometry bounds in RPCS3

## Context

WP-905 retained real geometry, model-view, projection, viewport, and scissor
while replacing texture, material, depth, culling, and alpha state with a known
diagnostic. All seven controlled draws still had zero RGB contribution. The
next gap was to separate real geometry and topology from source transform and
viewport state without introducing synthetic vertices.

## Decision

Add an additional opt-in selected by
`/app_home/openmw/wp906-single-player-world-diagnostic-bounds.enabled`. It is
effective only with the WP903-WP905 single-player A/B, material, and raster
sentinels.

For every finite `WorldLit` source draw, retain the real vertex arrays,
per-vertex attributes, primitive set, and indices. Derive a finite local-space
bound, map its two largest axes into clip coordinates `[-0.32, +0.32]`, use an
identity projection and full native viewport, and neutralize fog and shadow
darkening. The existing white-texture, emissive-magenta, depth/cull/alpha
diagnostic remains active.

The runtime marker must prove that every stable present draw received the
bounds transform and must report positive real vertex/element counts and at
least one indexed draw. Host coverage independently proves that the diagnostic
flag does not alter uploaded positions, colors, or indices.

The framebuffer verifier evaluates a one-percent-inset central target implied
by the exact clip-space bound. Diagnostic geometry is visible only if the
present frame gains magenta pixels inside that target. A full-frame or
outside-target lifecycle change is never treated as geometry visibility.

## Evidence

`reports/runtime/wp906-owned-goty-single-player-world-diagnostic-bounds-rpcs3-0001`
is accepted as a controlled negative isolation:

- WP795 presentation and independent RGB readback passed;
- WP800 failed only at the expected zero-depth-difference prerequisite because
  the diagnostic disables depth writes;
- all session, owner-content, cell, native-world, stable A/B, 300-second
  survival, and fatal-line controls passed;
- the present frame submitted 7 transformed indexed draws containing 1,435
  source vertices and 5,343 source elements;
- the adjacent suppressed frame removed the same 7 stable draws;
- the full images differed at 816,926 pixels because the active world pass
  exposed a uniform background outside the diagnostic bound;
- the 384 by 218 inset diagnostic target had exactly 0 differing pixels and 0
  magenta pixels in either image.

The classification is
`diagnostic_single_player_bounds_transform_eliminated`. The WP906 visibility
gate remains open.

## Consequences and boundary

Real geometry and indexed topology demonstrably reach native submission under
a known on-screen transform, but still produce no diagnostic pixels within the
only region where those vertices can rasterize. The outside-target change is
world-pass lifecycle evidence, not in-game geometry evidence.

The next bounded experiment should replace the real geometry resource with one
known native triangle while retaining the same world shader, texture/material,
raster, transform, framebuffer, and presentation path. That separates source
geometry/index semantics from native draw execution and later clear/ordering.

TES3MP's ordinary remote-actor RPCS3 result remains separate. No in-game
geometry has been observed on physical PS3 for either mode. No WP906 hardware
package or request is created, and frozen WP891 v1.71 remains the only pending
physical target.
