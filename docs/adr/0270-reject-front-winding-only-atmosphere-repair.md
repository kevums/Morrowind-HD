# ADR 0270: Reject a front-winding-only atmosphere repair

## Decision

Do not promote clockwise front winding as the production atmosphere fix.
Although WP1105 proves that the source counter-clockwise contract culls every
visible pass-0 triangle, WP1106 proves that making those triangles front-facing
is not sufficient to produce framebuffer output under the ordinary production
depth and blend ordering.

The next bounded diagnostic will keep pass 0 clockwise/front-eligible and
separate depth rejection from fragment/blend output in a same-submit condition
atlas. It must remain release-disabled and must not affect cloud pass 2,
terrain, buildings, or the production renderer.

## Evidence

The accepted WP1106 run compares the exact same atmosphere packet twice at the
settled Seyda Neen panorama. Both control and variant receive the ordinary late
depth-test-enable and LEQUAL reassertion after fragment-program and texture
binding. The variant changes only front winding from counter-clockwise to
clockwise; back-face culling, depth writes, shader, texture, blend, geometry,
viewport, surface, and scissor remain unchanged. Source winding is restored
after the diagnostic draw and cloud pass 2 is not touched.

The complete 1280x720 control and clockwise captures are byte-for-byte
identical, both with SHA-256
`463d10a98d0bcaf39541a5bcf6f1136b29879e9c07b806a0558613d43f4f5ef0`.
The clockwise draw changes zero RGB bytes and zero pixels. The panorama still
shows textured land, buildings, dock structures, and an NPC against the pale
blank background.

The first WP1106 run is rejected because its diagnostic branch bypassed the
ordinary late depth-state reassertion. It is retained only as an audit trail and
does not support this decision. The corrected v2 image and accepted run restore
that production ordering before both A/B draws.

## Remaining boundary

WP1105's CPU raster census remains valid: with source counter-clockwise winding,
all ten clip-visible atmosphere triangles are back-face culled. WP1106 adds that
front-face eligibility alone does not make pass 0 write pixels. Depth rejection,
fragment output, or their interaction remains to be separated at this exact
frame.

RPCS3 remains implementation evidence only. Kevin's physical observation is
still limited to cabin or wooden-door geometry. No WP1106 hardware package is
created or requested. Foliage, broad-world coverage, and the physical
single-player start-to-visible-world gate remain open. TES3MP remains separately
open and deprioritized.
