# ADR 0194: Select late cloud depth reassertion as the repair

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1015
- Production behavior changed: no

## Context

WP1014 localized the remaining cloud failure to depth-state ordering after the
production sky fragment program and texture are bound. A final exact A/B was
required before changing ordinary behavior.

## Decision

Keep the same pass-2 packet, source culling and scissor, production fragment
program, cloud texture, alpha blend, geometry, MVP, viewport, and disabled
depth writes. Capture the ordinary control draw, then change only two command
positions: reissue depth-test enable and `LEQUAL` immediately before drawing
the variant.

The variant changes 5,346 pixels across `x=0..1279`, `y=0..46`. All changed
pixels have the exact RGB delta `(0,-1,-1)`, which is the subtle uniform result
expected from an additional alpha-blended cloud contribution. WP1007's
cull-only same-submit redraw changed zero pixels, ruling out a plain duplicate
draw as the cause.

## Consequence

Select a source-preserving production repair: after binding the sky fragment
program and texture, reassert depth-test enable and `LEQUAL` immediately before
the native sky draw. Do not change the source depth contract, shader, texture,
blend, culling, or geometry. Validate the adopted repair in an unsentinelled
ordinary RPCS3 cabin-to-exterior run before considering any hardware package.

RPCS3 remains implementation evidence only. WP1015 creates no hardware package
or hardware-test request.
