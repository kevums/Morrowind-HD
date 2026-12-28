# WP1355: global-map image candidate and menu observation

WP1354 reproduces the shipped UI bridge replacing image-less local/global map
textures with opaque black. WP1355 first connects the global overlay to its
existing CPU image. The PS3 path handles transparent clearing and image-backed
updates directly, including saved-game images with changed bounds/resolution.
It uses the original quad's top-left rectangles, linear/clamp sampling,
overwrite operation and land alpha mask. A completed update dirties the image
once; unchanged UI frames reuse the uploaded texture.

The helper validates layout, dimensions, source rectangles and non-overlap
before modifying destination pixels. It supports the current RGB/RGBA byte
map images and GL_ALPHA land mask, respects row padding, and allocates no
temporary images. Unsupported inputs retain the previous camera path. The
non-PS3 engine path is unchanged. Same-size saved images keep the destination
separate from the source so a clear cannot erase its own input.

Host tests compile the actual OSG/MyGUI bridge. They cover orientation,
cropping, bilinear interpolation, mask modulation, a 756x846 saved image at
198,0 in a 954x864 map, RGB/padded rows, rejected inputs, transparent clear and
cache invalidation after changes. They pass on the first run. Evidence is
`artifacts/diagnostics/wp1355-global-map-image-host-v1/result.json`.

The WP1350 baseline audit rechecks 2,945 files. Its first invocation supplied
the wrong finalization-log path and failed without mutation; the corrected
invocation passes. The builder reproduces the existing global-map object
exactly, replaces that one consumer, retains the other 33 controlled objects,
verifies archive contents and restores all 45 protected originals. The raw
candidate ELF is `910b13a6f9bbaf8c9b68c269d91e604084225db230a09088e4a9ad38dca3ac25`.

This is not a complete map fix or a promoted package. Image-less local-map
targets still use the old path. A native local-map producer must publish its
pixels before the global map copies an explored cell. Simply allocating a
blank local-map image would make the synchronous global copy run too early;
preserve producer/compositor ordering when adding that path. Menu slowdown and
ordinary New Game completion remain separate pending issues.

The runtime fixture selects the global map through its ordinary setting and
uses an external controller to draw the weapon, open inventory after the first
later capture and close inventory after the second. It checks only marker file
existence during execution; guest logs and framebuffer contents are inspected
after shutdown. Three captures should distinguish world/menu/world, but actual
screens must verify that the actions succeeded. The inherited generic menu
gate and diagnostic collection exit status are not acceptance criteria.

## Native audit and CLOSED observations

Native finalization resolves 585 imports with no unresolved savres symbols.
The final audit verifies 2,985 files and all 45 protected originals. Candidate
EBOOT SHA-256 is
`fbdf36d42a6f3af44276470ea3596d612bbb98fe495589b9e49593e88441af58`.
No production baseline or hardware package is promoted.

Control `reports/runtime/wp1355-map-menu-control-rpcs3-0001` runs 377.198 s;
candidate `reports/runtime/wp1355-map-menu-candidate-rpcs3-0001` runs 375.679 s.
Both are CLOSED, with 411 payload and six owner files verified, input and
configuration restored, temporary profiles removed and MAG notified after
lease release. Neither has fatal/ENOMEM output. Their inherited generic gate
remains false. Each directory retains its actually executed runner/helper.

All six late PPM captures match the native pixel hashes, were converted
losslessly to PNG and viewed. Both builds show nearby buildings, ground,
NPCs and a dagger before and after the menu. NPC poses and elapsed simulation
differ, so these are not pixel-identical comparisons. The control's middle
capture is the Inventory tab with a black actor-preview field. The candidate
adds L2 to select Map; the tab is visibly selected, the button reads Local
(global mode), and the map field remains black apart from the player marker.
This fails map visibility acceptance. The CPU image work alone is insufficient;
the native local-map producer and remaining map texture path need attention.

Do not compare these different menu tabs as an optimization benchmark.
Within the control, median UI submission rises from 3.847 ms / 89 calls to
30.416 ms / 538 calls. Within the candidate, it rises from 3.723 ms / 89 calls
to 31.673 ms / 535 calls. World callbacks remain similar within each run.
Paused menu simulation reduces other work, so whole-frame totals do not prove
a menu FPS regression. These are emulator CPU observations, not PS3 timings.
UI cache upload/eviction counters are a next diagnostic, not an established
cause. Reviews are `reports/renderer/wp1355-map-menu-*-review.json` and the
additive `reports/renderer/wp1355-map-menu-visual-review.json`.
