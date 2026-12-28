# WP1361: omit fully offscreen menu batches

Inactive controller menu panes can retain geometry outside the viewport.
After the WP1359 cache correction, the measured menu still submits 534
batches. This candidate rejects a batch only when all its vertices lie
strictly outside a common X or Y clip plane. The actual native UI vertex
shader passes XYZ directly to clip space with W=1, making this conservative
test independent of mono/stereo viewport dimensions.

Existing pointer/count, viewport and blend validation runs first. Empty or
nonfinite bounds are not culled, and partially visible or edge-touching
batches retain the original rendering path. A rejected batch returns success
without geometry/texture uploads or draw submission. It does not alter the
world resource cache or the 640-entry UI cache layout from WP1359.

The host probe compiles both actual bridges with the 640-entry header. It
verifies that offscreen batches avoid uploads and draws, movement back into
view uses current vertices, partial/edge batches still render, invalid input
is rejected, and resources are released. The 563-file sealed result is
`reports/renderer/wp1361-ui-clip-host.json`.

The native control reproduces the WP1359 640-entry bridge byte-for-byte. Only
that consumer is rebuilt over WP1360; the other 33 objects and global-map fix
remain unchanged. The temporary header/engine overlays are fully restored.
The 3,144-file audit passes, with 585 imports and zero inline savres branches.
Native identity: `22afdd841ad3101f717b248131e5cf2f0966737d9c957923299037a0e059f8af`.
EBOOT: `879c9b7e4f907ebdf72341115b440f4e523f48ba729a79ad27c9e4b1a2d7af57`.

The CLOSED 375.626-second test is
`reports/runtime/wp1361-ui-clip-rpcs3-0001`. All 411 payloads and six owner
files audit, configuration/input restore, the temporary input profile is
removed, and the shared lease is released. No fatal/ENOMEM or UI failures.

The same Map menu still calls the bridge 534 times (plus the cursor), but
356 wholly offscreen batches return before geometry/upload/draw work. Batches
reaching geometry fall from 534 to 178; geometry uploads fall from 34 to 13,
hits from 500 to 165, and capacity evictions stay at zero. Median UI submission
time falls from 31.474 to 9.918 ms (68.49%). World callback time during the
menu is almost identical, 87.342 versus 87.311 ms. Measured whole-menu-frame
time is 171.328 versus 142.947 ms; this is a diagnostic RPCS3 comparison, not
a physical PS3 FPS result. Before/after gameplay retains its 88 batches, 50
uploads and 38 hits, with no offscreen skips.

All three native captures were pixel-hash verified, losslessly converted and
viewed. The global Map, tab strip and controller labels remain visible, as do
buildings, ground, NPCs and weapon before/after. The map interior rectangle
(256,80)-(1020,650) is pixel-identical to WP1360. Scoped offscreen-menu
optimization is accepted in RPCS3. Stereo, local maps, new exploration and
hardware performance remain open. Comparison and visual evidence are
`reports/renderer/wp1361-ui-clip-comparison.json` and `wp1361-visual-review.json`.
Production remains WP1350; a combined WP1362 menu/map/OSK candidate is next.
