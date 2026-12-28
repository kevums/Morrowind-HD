# ADR 0095: Bound ordinary single-player world visibility in RPCS3

## Context

WP-902 proved that an ordinary textured TES3MP remote actor contributes
attributable framebuffer pixels in RPCS3. That result strengthens the shared
OpenMW, OSG, RSX, input, display, and owner-content implementation, but it does
not close the separate single-player start-to-visible-world gate.

The existing single-player evidence reached a real owner-backed cell, submitted
native `WorldLit` draws, presented frames, and rendered the HUD. It did not
attribute any visible framebuffer pixels to the ordinary owner-world draws.

## Decision

Add a single-player-only framebuffer A/B selected by
`/app_home/openmw/wp903-single-player-world-ab.enabled`.

The OSG bridge waits until eight consecutive frames submit the same positive
number of ordinary `WorldLit` draws. It then records the stable present frame.
The RSX presentation path captures that frame, requests suppression, captures
the adjacent frame after every `WorldLit` draw has been suppressed, removes the
request, and records both readbacks. Geometry, transforms, raster state,
textures, samplers, material, lighting, fog, shadows, frame state, HUD, and
presentation remain ordinary. Only draw attribution, bounded suppression, and
readback instrumentation are added.

The verifier accepts either a bounded owner-world framebuffer difference or an
exact-zero result as decisive. Broad uncontrolled framebuffer changes remain
inconclusive. Only a bounded nonzero difference closes the visibility gate.

## Evidence

Attempts 0001 and 0002 under `reports/runtime` were diagnostic-design
iterations and are not accepted:

- 0001 wrote the suppression marker after only the first suppressed draw and
  over-constrained adjacent-frame identity with a changing projection hash.
- 0002 reported the completed suppression count and exposed the initial cell
  transition: 15 present draws versus 7 suppressed draws.

Attempt 0003 under
`reports/runtime/wp903-owned-goty-single-player-world-ab-rpcs3-0003` is the
accepted controlled result:

- the selected session was single-player and skipped the network layer;
- owner-backed GOTY content, cell activation, native-world handoff, readback,
  presentation, and 300-second engine-loop survival passed with zero fatal
  lines;
- the stable present frame submitted 7 ordinary `WorldLit` draws;
- the adjacent control frame suppressed all 7 draws;
- the first draw sequence was 0 and the projection hash was
  `11a107ac15cb05cb` in both frames;
- both 1280 by 720 RGB images had SHA-256
  `18594232ef079db2921b687f993ed4781694f8ddb3197dab093ae477963d3177`;
- differing pixels and RGB absolute delta were both zero.

The WP903 visibility runner therefore exits with its gate open. This is an
accepted negative implementation result, not a successful visible-world result.

## Consequences and boundary

Ordinary single-player owner-world `WorldLit` submissions do not contribute
visible RGB pixels in the accepted RPCS3 observation, even though the HUD and
presentation path are active. The next independently testable gap is the
single-player world fragment/material path: repeat the stable A/B with an
opt-in diagnostic material before changing ordinary behavior.

TES3MP's ordinary remote-actor RPCS3 result remains passed and separate. Neither
single-player nor TES3MP has shown in-game geometry on physical PS3. No WP903
hardware package or hardware request is created, and frozen WP891 v1.71 remains
the only pending hardware target.
