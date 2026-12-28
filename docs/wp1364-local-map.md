# WP1364: native local-map images

This candidate builds on the delivered WP1362 menu/map/name-entry update.
It gives each local-map camera a temporary native color/depth target and
publishes its completed pixels into the retained OSG texture. The target is
owned by camera pre/post callbacks, so multiple render bins share one clear
and an empty cell still produces its background. The existing culled terrain,
objects, static geometry and simple water use their normal native shaders.

Map cameras render once into a mono target even with stereo routing enabled.
Publication reads only that small target, with bounded transfer bands and
explicit GPU completion/cache synchronization. It converts ARGB storage to
bottom-first RGBA image rows. The main surface and draw state are restored
after publication or cancellation. Allocation failure and interrupted
callbacks cannot submit map geometry to the main scene; three unsuccessful
attempts terminate with an explicit failure marker. Resource cleanup retains
an allocation if unmapping fails rather than freeing mapped storage.

Fog-of-war RGBA pixels now use byte 3 for alpha on PS3. The old packed-integer
operations put alpha in the wrong byte on the big-endian PPU. Desktop code
retains its existing path.

The v2 host probe compiles actual OSG camera callbacks, MyGUI bridge and
resource lowering. ASan/UBSan checks cover orientation and band padding,
publication/lifetime, empty cells, retries and cancellation, preservation of
an existing image after failure, UI cache refresh and fog alpha. Only the
unlinked MyGUI bridge's vptr sanitizer is disabled to avoid dead singleton
RTTI references; other sanitizer instrumentation remains enabled.
Result: `artifacts/diagnostics/wp1364-local-map-host-v2/result.json`.

All six affected native consumers compile. Their controls reproduce the
accepted baseline exactly; 29 selected objects remain unchanged. Original
engine/platform sources, objects and archives are restored. Source snapshot:
`artifacts/diagnostics/wp1364-local-map-source-v2`. Native object evidence:
`artifacts/diagnostics/wp1364-local-map-native-objects-v2/compiler-result.json`.
The WP1359 640-entry UI capacity and WP1356 SDL fixes are retained.

Native linking, executable finalization and the independent 3,714-file audit
pass. All 585 imports validate and inline savres branches remain zero. Raw
ELF: `85057ba9edeb584b77f4da8d8612a5fb69b18477abd33c97a66f687fb39fdf5b`.
EBOOT: `00fd901f5b22138f281ef320a2211ed8d202355dedd39a7b1d66744cdcc88615`.
Evidence: `reports/renderer/wp1364-native-audit.json`.

The first runtime is CLOSED after 318.742 seconds. All 411 payloads and six
owner files audit unchanged; input/configuration restore and the shared lease
is released. No fatal/ENOMEM or UI failure is reported. Three pixel-hash
verified, losslessly converted native captures were viewed. Nearby buildings,
terrain, NPC and weapon remain visible before/after the menu, but the local
map and minimap are black apart from markers. All 12 map captures exhaust
three attempts without publishing. This candidate is **not accepted**.

Sampled map passes reject one blended drawable and skip five finite shader
draws. The simple-water map geometry is created separately from world water
and never receives `routePs3BoundedWater`; this is one concrete routing gap.
The exact shader skips still require scoped diagnostics. More critically,
`endLocalMapSurface` resets constant/binding flags but leaves fragment variants
and terrain shader epochs prepared. The main camera then rejects its different
lighting/fog state (`state_locked`, six observed transitions). The next
revision must isolate/reset these shader epochs only after GPU completion,
restore the prior frame state, admit map water using the existing validated
water path, and identify the skipped shaders without relaxing publication
checks. No stereo performance or physical PS3 result is accepted.

Runtime: `reports/runtime/wp1364-local-map-rpcs3-0001`.
Review: `reports/renderer/wp1364-runtime-review-v1.json`.
Global exploration publication still needs a deferred retry when its
local-map image arrives. Actor preview, tutorial binding labels and full
ordinary character creation remain separate unfinished work. WP1362 v2.40
remains the latest hardware package; production sources remain WP1350.

## Follow-up source revision v4

The next revision fences GPU users before resetting fragment variants and
terrain shader epochs, saves/restores the previous world frame state, and
excludes offscreen map draws from the main camera's clear-suppression count.
Map water receives the same native material tag as world water, while keeping
its original after-terrain render bin. Rejected map shader definitions are
captured only with the existing nearby diagnostic enabled, bounded to eight
identities and 1 MiB of shader text.

All seven controls reproduce. Source v3 compiled all seven changed consumers;
v4 reuses five after verifying their complete dependency hashes and compile
commands, and recompiles water/world-bridge for the water-order refinement
and diagnostic capture. All inputs restore. The CPU capture/fog helpers are
unchanged from the passing v2 host probe. GPU state isolation still needs the
next runtime check; no success is inferred from compilation.
Sources: `artifacts/diagnostics/wp1364-local-map-source-v4`.
Object report: `artifacts/diagnostics/wp1364-local-map-native-objects-v4/compiler-result.json`.

## Second runtime and exact terrain alias

Nativepack-v2 links and passes the 3,739-file audit with 585 imports and zero
inline savres branches. EBOOT:
`c43cecd9441daffe7378e8c6a16ac83cece43f55980f8df8aedfdecebae5d880`.
The second run is CLOSED after 316.567 seconds, with all 411+6 inputs unchanged
and input/configuration restored. Three hash-verified native captures were
converted losslessly and viewed. Nearby world/NPC/weapon remain visible;
local map around the player and minimap are still black. Four cameras now
publish on attempt one; eight fail after three attempts. There are no remaining
frame-state-lock rejections. See `reports/renderer/wp1364-runtime-review-v2.json`.

The remaining rejected shader is `63a2a99ba71a91f6ae5cfce41456a21389c8191123199f1b7d13c3b0dd7c5d2f`.
Four complete shader stages (25,713 bytes) were extracted with byte-counted
framing and source/closed-evidence hash verification. Only changing the
fragment guard `#if !1 && 1` to `#if !1 && 0` reproduces the previously certified
TerrainBase hash `0be5581e01d72c4b36d1792ab7f8d94356ab20d9634c852a5f632fa6bbb0d180`.
The writeNormals term changes, while disableNormals disables that normal-MRT
branch in both programs; all active color/lighting/texture/fog code is identical.

Source-v5 adds only this exact alias, retaining native raster/input checks.
`tools/check_local_map_shader_wp1364.py` compiles actual OSG resolution against
both control and candidate catalogs in isolated host source copies. ASan/UBSan
tests reproduce both exact identities, prove the old rejection/new mapping,
verify caching and reject mutations in every stage. Evidence:
`artifacts/diagnostics/wp1364-local-map-shader-host-v1/result.json`.
The shared catalog requires 18 native consumers to rebuild; 18 existing
selected units remain unchanged. Native compilation passes, all 18 controls
reproduce, and all sources restore. Nativepack-v3 details and the subsequent
runtime review follow. No new hardware delivery is claimed.

Source-v5 comments and the host report call the first guard `forceOpaque`;
inspection of the upstream `terrain.frag` names it `disableNormals`. This is
a terminology error in those immutable candidate records, not a code change:
the byte-for-byte reconstruction proves the same disabled branch in both.

Nativepack-v3 now links/finalizes and passes its 3,822-file independent audit:
585 imports, zero inline savres branches, full restoration.
Raw ELF: `884a92a0224ea28d2a8b86d662555fbfa1d17fe1e5cf2e28f446f73ba3607aad`.
Linked ELF: `7c33bbd9fc00b873c14819d6397106d11f11500a0cc3c1940f1f6241a41b61db`.
EBOOT: `e9cd5a5d5306c88b85b7a6e142ec33e21ae2e5a54e922f9f59c40e9fc7475cc3`.
Audit: `reports/renderer/wp1364-native-audit-v3.json`.
The third runtime (`wp1364-local-map-rpcs3-0003`) is CLOSED after 316.054 seconds
with the same external draw-weapon/open-map/close-map sequence. All 411+6 files
audit unchanged, input/configuration restore and shared lease release pass.
All twelve map cameras publish on their first attempt. Sampled map passes
submit terrain, objects and water without extraction rejection or shader skips;
no frame-state-lock, fatal, ENOMEM or UI failure is reported.

All three native captures were pixel/hash verified, converted losslessly and
viewed. Local map and minimap now show explored building/terrain detail around
the player; the unexplored area remains black. There are 3,149 newly visible
detail pixels over the prior black map interior. The nearby world, NPCs and
weapon remain visible before/after the menu. **Initial mono publication is
accepted**, while walking exploration, orientation/pan/zoom, visual water
coverage outside this explored patch, deferred global publication, stereo and
physical PS3 performance remain open. No production/hardware promotion yet.
Review: `reports/renderer/wp1364-runtime-review-v3.json`.
