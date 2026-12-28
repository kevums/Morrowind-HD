# ADR 0097: Isolate single-player world raster state in RPCS3

## Context

WP-904 retained real depth, culling, winding, and alpha state while replacing
the single-player world texture/material path with a known diagnostic. All seven
controlled draws still had zero RGB framebuffer contribution. The next gap was
to separate source raster state from geometry, transforms, and projection.

## Decision

Add an additional opt-in selected by
`/app_home/openmw/wp905-single-player-world-diagnostic-raster.enabled`.
It is effective only with WP904's diagnostic-material sentinel. The combination
retains real geometry, model-view, projection, viewport, and scissor, while the
established diagnostic path disables depth test/write, culling, and alpha test
and uses the white/emissive diagnostic material.

Reuse WP903's stable adjacent-frame A/B. The existing diagnostic marker must
report positive diagnostic draws, zero raster-preserved draws, zero
source-texture/material-preserved draws, and a positive diagnostic texture
upload count.

Disabling depth writes intentionally makes WP800's historical
`depth_different > 0` prerequisite false. WP905 may bypass only that exact
condition. It independently requires the WP795 presentation gate, captured RGB
marker/image, draw trace, valid PPM, independent RGB verification, zero depth
difference, single-player/content/cell/handoff controls, stable A/B controls,
300-second survival, and zero fatal lines.

## Evidence

`reports/runtime/wp905-owned-goty-single-player-world-diagnostic-raster-rpcs3-0001`
is accepted after the fail-closed WP905 postprocessor classified the expected
depth-probe bypass:

- WP795 presentation passed and independent framebuffer verification passed;
- WP800 failed only because diagnostic depth writes intentionally produced
  zero differing depth pixels;
- all single-player, owner-content, cell, native-world, presentation, readback,
  and survival controls passed with zero fatal lines;
- the stable present frame submitted 7 diagnostic draws with 0
  raster-preserved draws and one diagnostic texture upload;
- the adjacent frame suppressed all 7 draws with stable first sequence 0 and
  projection hash `11a107ac15cb05cb`;
- both 1280 by 720 RGB images had SHA-256
  `18594232ef079db2921b687f993ed4781694f8ddb3197dab093ae477963d3177`;
- differing pixels and RGB absolute delta were both zero.

The WP905 visibility gate remains open. The accepted result is a decisive
negative isolation, not visible-world evidence.

## Consequences and boundary

Replacing source texture, material, lighting dependence, depth, culling, and
alpha state still does not recover visible single-player world pixels. The
remaining boundary moves before those fragment/raster inputs: real geometry
data, model-view/projection application, viewport/scissor handoff, or later
ordering/clear behavior must be isolated next.

TES3MP's ordinary remote-actor RPCS3 result remains passed and separate. No
in-game geometry has been observed on physical PS3 for either mode. No WP905
hardware package or request is created, and frozen WP891 v1.71 remains the only
pending physical target.
