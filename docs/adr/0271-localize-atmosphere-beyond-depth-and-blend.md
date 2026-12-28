# ADR 0271: Localize atmosphere failure beyond depth and blend

## Decision

Do not select a production depth or blend repair for atmosphere pass 0.
WP1107 holds the packet clockwise/front-eligible and shows that disabling depth
testing and alpha blending, independently and together, still produces no
framebuffer output.

The next diagnostic must disable culling and compare the production fragment
program with a known constant fragment program under LEQUAL and depth-disabled
conditions. This will distinguish RSX front-face/cull behavior from a pass-0
shader-path failure without changing the production renderer.

## Evidence

At the settled Seyda Neen panorama, WP1107 passively captures the control frame,
then draws the exact pass-0 packet into four 320-pixel bands: LEQUAL with blend,
LEQUAL without blend, depth disabled with blend, and depth disabled without
blend. All four use clockwise front winding and back-face culling. The complete
atlas and control are byte-identical with SHA-256
`463d10a98d0bcaf39541a5bcf6f1136b29879e9c07b806a0558613d43f4f5ef0`.
Every band changes zero pixels.

This rules out ordinary depth rejection and alpha blending as sufficient
explanations. It does not yet prove that the RSX recognizes the clockwise
front-face command; cull-disable plus a known constant fragment output is the
smallest remaining discriminator.

The panorama continues to show textured land, buildings, dock structures, and
an NPC. RPCS3 remains implementation evidence only. No WP1107 hardware package
is created or requested. Foliage, broad-world coverage, and physical
single-player start-to-visible-world remain open; TES3MP remains separately open
and deprioritized.
