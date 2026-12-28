# ADR 0094: Prove an ordinary WorldLit TES3MP actor in RPCS3

## Context

WP-898 through WP-901 progressively proved that real actor geometry,
transforms, resolved raster state, and the source texture remain visible when a
diagnostic emissive material is retained. Material and ordinary lighting were
the last diagnostic overrides. TES3MP and single-player still require separate
start-to-visible-world gates even though they share the engine, OSG lowering,
RSX backend, input, display, and owner-content infrastructure.

## Decision

Add a final actor diagnostic flag that suppresses the WP-898 material override.
Together with the WP-900 and WP-901 flags, this leaves the updated actor's
entire WorldLit draw ordinary: geometry, transforms, texture and sampler,
material constants, lights and frame state, fog and shadows, depth, culling,
winding, and alpha state. The remaining instrumentation only attributes and
counts the selected actor draws and captures the adjacent present/suppressed
frames.

Do not mutate global ambient per draw. The RSX backend intentionally freezes
frame constants after its first world constant upload. Attempts 0001 and 0002
tested such a mutation and were rejected because the backend correctly refused
the late frame-state change before any updated actor draw could be accepted.

## Evidence

Corrected attempt 0003 under
`reports/runtime/wp902-owned-goty-remote-actor-material-rpcs3-0003` passed:

- stock anchor connection, transform/stat update, and clean disconnect;
- remote actor creation, 60 interpolated frames, two stat updates, render, and
  deletion;
- 21 updated WorldLit draws with raster state, source texture, and source
  material all preserved, and zero diagnostic white-texture uploads;
- stable draw sequence 7 and projection hash `11a107ac15cb05cb` across adjacent
  captures;
- preservation of the existing TES3MP server, zero fatal lines, and survival
  through the 300-second grace period;
- 54,816 differing pixels in a 231 by 438 bottom-clipped bounding box at
  x=527, y=282, including 27,376 pixels in the upper 540 scanlines.

The inherited WP-898 gate still reports failure because its historical
contract requires one diagnostic white-texture upload and its verifier does not
accept bottom-edge clipping. WP-902 independently requires zero diagnostic
uploads, positive ordinary material/raster/source-texture draw counts, every
lifecycle and readback control, and its edge-aware classification.

## Consequences and boundary

The ordinary textured TES3MP remote actor produces attributable framebuffer
pixels in RPCS3. This closes the TES3MP ordinary remote-actor visibility
implementation gate in the emulator. It also strengthens confidence in the
shared engine/OSG/RSX path.

It does not close the separate single-player ordinary owner-world visibility
gate. The next work should build an equivalent owner-world present/suppressed
A/B in a single-player session rather than infer it from TES3MP.

This is RPCS3 implementation evidence only. It does not prove visible geometry,
playability, or scanout on physical PS3 for either single-player or TES3MP. No
WP-902 hardware package or hardware request is created, and WP-891 v1.71 stays
frozen pending Kevin's physical result.
