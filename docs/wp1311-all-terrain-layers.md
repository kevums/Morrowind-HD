# WP1311: complete the existing terrain layer route

WP1310's Seyda Neen fixture rejects seven terrain blend layers per main frame.
The third, fourth and later material labels fall outside a historical diagnostic
selection even though they use the same two-texture additive material contract.

The renderer now recognizes any blended TerrainBlend category as a candidate
for that contract. It still requires valid diffuse and blend-map images, the
two expected sampler units (with only the published view-depth unit ignored),
SRC_ALPHA/ONE for both color and alpha, EQUAL depth and a supported finite shader
mapping. The weighted first layer retains SRC_ALPHA/ZERO and LEQUAL. Arbitrary
blended objects remain unsupported by this route. Missing maps and incorrect
blend/depth states still reject; geometry, fog and camera distance are unchanged.

Host validation passes all 29 cases in the texture/state test and the renderer
bridge regression suite. Evidence: `artifacts/wp1311-terrain-contract-host-tests.log`.
The baseline's intentionally incomplete deep-layer tests now reject specifically
for their missing blend map. Tests also cover third/fourth/later layer admission,
unknown maps, wrong replacement blending, alpha mismatch and incorrect depth.

Build: `scripts/build-openmw-all-terrain-layers-wp1311.sh`; package executable:
`scripts/package-openmw-all-terrain-layers-wp1311.sh`; isolated town stage:
`scripts/stage-nearby-town-candidate-wp1311.ps1`. V1 kept all 410 town payload
identities except EBOOT. V2 uses that same executable and removes the inherited
`wp1134-terrain-blend-third-write-normals.enabled` diagnostic, leaving 409
payloads. `-RetainLegacyThirdLayerSelection` reproduces V1 staging. Use the
existing town runner with the candidate hash and `-WorkPackage WP-1311`.

`tools/compare_town_terrain_wp1311.py` compares closed runtime directories. It
requires 16 distinct main frames, identical camera/fog fields, all 23 blend
draws, seven weighted bases, water/sky/other draws, no blending rejection or
lowering skip, and restored input state. Running the unchanged WP1310 evidence
as a negative control correctly fails the three terrain completion gates.

V1 closed evidence is `reports/runtime/wp1311-nearby-town-rpcs3-0001`.
The comparison report `reports/renderer/wp1311-town-terrain-comparison.json`
correctly fails: 20 blend draws replace 16, but three third-layer draws still
reject. The old diagnostic sentinel is actually enabled (`exact=0`,
`write_normals=1`), so its exact-permutation gate rejects those three. The
shader gate is retained for explicitly selected historical diagnostics; V2
removes its sentinel so all layers reach ordinary native program validation.
This isolates the staging correction without another executable change.

V1 retains seven weighted bases, one water and three sky draws, zero main-frame
lowering skips, and 101-103 other draws. Geometry uploads remain 26 per steady
frame. The two startup map passes each now upload 137 textures, exceeding the
127 world texture slots; this suggests cache churn that needs separate work.
Those map passes have not been shown to repeat each gameplay frame. Town
residency remains at 43 references with memory-blocked activation. The color
capture shows scenery gaps and the tutorial popup, with no obvious banding.

V2 closed evidence is `reports/runtime/wp1311-nearby-town-rpcs3-0002`.
All eleven comparison gates pass in
`reports/renderer/wp1311-town-terrain-comparison-v2.json`: frames 189-204 submit
all 23 blend layers, seven weighted bases, one water and three sky draws, with
no main-scene blending rejection or lowering skip. Three existing non-terrain
extractor rejections remain. Total draws rise from 128-130 to 135-137 and
triangles from 27,299-27,450 to 30,883-31,034: the restored layers cost seven
draws / 3,584 triangles in this view. Steady geometry uploads stay at 26/frame.
The 409 V2 payloads, 410 V1 payloads and six owner ESM/BSA files reverify after
both runs. Input records and profiles are restored.

V2 ran 317.829 seconds with the requested static interpreter and no fatal or
CELL_ENOMEM lines. Generic session-ready/finished gates remain false because
this fixture uses a bounded observation stop, not normal menu interaction or
peaceful exit. Frame 196 / buffer 1 RGB is complete, with no obvious repeated
banding; depth has 594,132 pixels different from the cleared value. See
`artifacts/diagnostics/wp1311-v2-nearby-readback.png`. The separately saved
displayed image has an unknown later guest frame; it is not an exact-frame pixel
comparison. Scenery gaps and the tutorial popup remain visible.

Residency reaches 54 references (up from 43), then blocks in 546/551 updates,
with a minimum 8,167,424 bytes available and 1,795 dormant references across nine
cells. This is still severe memory pressure. The two 128x128 startup map passes
each submit 170 draws / 58,986 triangles and upload 143 textures; they retain
one blend rejection, one bin rejection and five lowering skips each. These
map defects are outside the passing main-scene terrain gate. Nothing here
certifies hardware FPS, all terrain/map permutations, final pixels or complete
nearby rendering. WP1312's controller candidate is not in this executable.
