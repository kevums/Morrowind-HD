# ADR 0269: Isolate atmosphere pass 0 to its front-winding contract

## Decision

Treat the blank Seyda Neen background as an atmosphere pass-0 raster failure.
At the canonical panorama, the source counter-clockwise front-face contract
rejects every visible atmosphere triangle after the PS3 negative-Y viewport
transform. The next bounded diagnostic will repeat the exact ordinary pass-0
submission once with clockwise front winding, capture the immediate framebuffer
delta, and restore the source state. Do not alter production sky routing,
shaders, depth, blend, cloud pass 2, terrain, or the display format yet.

## Evidence

WP1105 instruments the WP1103 production renderer at the settled Seyda Neen
camera. Its raster census observes 46 atmosphere triangles, ten surviving the
clip volume. All ten have clockwise window-space winding, while the draw uses
back-face culling and counter-clockwise front winding. Therefore all ten are
classified back-facing and culled; there are zero raster candidates, including
zero alpha-bearing raster candidates.

The backend passively captures the complete 1280x720 main framebuffer directly
before and after that one ordinary production atmosphere draw. It changes no
render state, issues no clear, and does not duplicate the draw. Both captures
have SHA-256
`463d10a98d0bcaf39541a5bcf6f1136b29879e9c07b806a0558613d43f4f5ef0`:
zero RGB bytes and zero pixels change. This directly confirms that the ordinary
atmosphere draw does no framebuffer work at the target frame.

The panorama still shows production textured land, buildings, the dock, and an
NPC. The pale blank area is therefore not evidence that the world content
loader has failed. Sky creation, traversal, lowering, and native submission
were already established by WP1104; WP1105 localizes the missing contribution
one step further to rasterization under the source winding/cull contract.

## Guardrails

The earlier WP1005-WP1017 cloud history does not authorize blindly applying its
rejected cloud front-face experiment to production. WP1106 must be pass-0-only,
same-submit, and causal: an unchanged control capture followed by one otherwise
identical clockwise-front diagnostic draw. Only a measured atmosphere-colored
framebuffer contribution may justify a production correction.

RPCS3 remains implementation evidence only. Kevin's physical observation is
still limited to cabin or wooden-door geometry. No WP1105 hardware package is
created or requested. Foliage, broad-world coverage, and the physical
single-player start-to-visible-world gate remain open. TES3MP remains separately
open and deprioritized.
