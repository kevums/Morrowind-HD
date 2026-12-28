# ADR 0101: Split WorldLit vertex position from fragment output

## Context

WP-908 proved that the native world target, geometry binding, rasterization,
color write, and presentation preserve a known magenta triangle when both
`WorldLit` shader stages are bypassed. WP-907 had produced the exact triangle
silhouette in black through the original `WorldLit` pair. The next gap was to
retain the world vertex program while removing every fragment input, constant,
and sampler from the experiment.

## Decision

Add an opt-in selected by
`/app_home/openmw/wp909-single-player-world-diagnostic-world-vertex.enabled`.
It is effective only with the WP903-WP908 single-player diagnostic sentinels.

Reuse the WP907 white three-vertex/three-index resource, identity model-view
and projection, full viewport, diagnostic raster controls, native world
surface, and adjacent suppressed frame. Execute the complete `world_lit.vcg`
program and its normal vertex-constant upload path. Replace only the fragment
program with `diagnostic_constant_magenta.fcg`, which has no inputs, constants,
or samplers and writes `(1, 0, 1, 1)` directly to `COLOR0`.

Compile the diagnostic through the pinned Cg/PSL1GHT toolchain and embed its
microcode only in the PS3 runtime. The runtime marker must report all stable
source draws submitted, exactly one known-triangle upload, three vertices,
three indexed elements, `vertex_program=world_lit`, and
`fragment_program=constant_magenta`.

The verifier inherits WP-908's exact projected triangle mask and preserves
separate magenta, black-rasterized, and eliminated classifications. It always
forces ordinary owner-world visibility false.

## Evidence

`reports/runtime/wp909-owned-goty-single-player-world-diagnostic-world-vertex-rpcs3-0001`
passes the WP909 emulator gate:

- the pinned compiler emitted an 80-byte, one-instruction fragment program
  with no inputs or samplers and a constant magenta `COLOR0` output;
- WP795 presentation and independent RGB readback passed;
- WP800 failed only at the expected zero-depth-difference prerequisite because
  the inherited diagnostic disables depth writes;
- all session, owner-content, cell, native-world, stable A/B, 300-second
  survival, and fatal-line controls passed;
- the marker and TTY independently report 7 source draws, 7 submitted draws,
  1 upload, 3 vertices, 3 indexed elements, the original world vertex program,
  and the constant fragment program;
- the projected vertices remain `(480, 439.2)`, `(800, 439.2)`, and
  `(640, 259.2)` in the 1280 by 720 readback;
- 28,688 pixels in the 28,720-pixel triangle interior are magenta, none are
  black, and all 54,992 surrounding target pixels remain nonblack;
- 83,612 of 83,712 suppressed target pixels are black; the 100 exceptions are
  the fixed crosshair;
- the classification is
  `visible_with_worldlit_vertex_constant_fragment`.

## Consequences and boundary

The `WorldLit` vertex program's clip-position output and matrix-constant path
produce the exact expected raster footprint in RPCS3. The WP907 black output
is therefore not caused by the world vertex position transform. The remaining
fault boundary includes the vertex-generated lighting/specular varyings and
the original `WorldLit` fragment program, fragment constants, samplers, and
varying interpretation.

This is synthetic implementation evidence only. Ordinary single-player
owner-world geometry remains absent from the framebuffer evidence, TES3MP's
ordinary remote-actor result remains a separate gate, and no in-game geometry
has been observed on physical PS3 in either mode.

The next bounded experiment should retain the world vertex program and output
its `COLOR0` lighting varying directly through the already embedded
`solid_color` fragment program. Magenta would clear the vertex lighting
varying and isolate the original fragment logic; black would locate the fault
in vertex lighting constants or varying generation.

No WP909 hardware package or request is created. Frozen WP891 v1.71 remains
the only pending physical target, and CECHA/B remains deferred.
