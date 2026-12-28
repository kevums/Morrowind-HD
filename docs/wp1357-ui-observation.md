# WP1357: menu cache and map texture observation

WP1355 establishes a roughly sixfold increase in UI submissions when the
menu is open. It does not establish why those submissions cost more CPU time.
The current bridge retains 128 geometry arrays. A full menu has about 535
submissions, but submissions are not necessarily distinct arrays. Measure
cache hits and misses before changing capacity or geometry update policy.

The isolated observer records per-frame deltas of the existing UI counters,
separating expired arrays, modified arrays and capacity eviction. It reports
up to 256 frames, 64 texture/image revisions and 64 large quad identities per
draw thread. It runs only with the existing nearby/render-work diagnostics.
It never enters the production bridge source. The additional diagnostic
overhead means its timings are not production performance measurements.

Texture records include declared and CPU-image dimensions, format/type,
modified count and four source bytes. Large-quad records link the geometry to
the actual texture and report finite positions/UVs. This should distinguish
missing map pixels from missing UI bindings or malformed geometry.

The global base texture has an image but no explicit Texture2D size before
GL realization; OSGTexture's constructor reads the declared size. This is
a metadata discrepancy, not yet an established cause of the black map.
The planned host probe checks whether the native bridge still obtains the
correct dimensions from the image, along with 89-array and 535-array cache
behavior. Actual menu cache behavior still requires a native observation.

The host probe now passes on its first run, sealing 556 files. Both the original
bridge and observed snapshot preserve draw results and release all resources.
A second 89-array traversal has 89 hits; a second traversal of 535 distinct
arrays has 535 uploads/evictions and zero hits. The observer distinguishes a
dirty-array update from capacity eviction. The zero-declared-size RGB image
still reaches the native backend with correct 954x864 dimensions and color,
so that discrepancy alone is not a demonstrated map failure. Evidence:
`reports/renderer/wp1357-ui-observation-host.json` and
`artifacts/diagnostics/wp1357-ui-observation-host-v1`.

## CLOSED native observation

The native build replaces one UI object and retains 33 game objects. All
3,019 audited files, 45 protected originals and 585 imports pass. The EBOOT
is `54fd17c89d47deaa7f93c7fdd66e855e62533bd491fa5b7a8baabe3d6b9e68b1`.
`reports/runtime/wp1357-ui-observation-rpcs3-0001` is CLOSED after 378.814 s;
411 payloads and six owner files pass the post-run audit. Configuration and
input are restored, the lease released, and MAG notified. No fatal/ENOMEM.

Actual cache thrashing is now established. All 49 stable Map-menu samples
contain 534 geometry uploads and capacity evictions, zero geometry hits,
zero modified/expired invalidations, and no texture uploads. Gameplay before
and after returns to about 88 observed batches, 50 modified-array uploads,
38 hits, and zero capacity eviction. The separate renderer submission count
includes the cursor, giving 89/535 calls. The two trailing `%zu` byte counters
print as literal `zu` on this target; they are unavailable and are not treated
as zero. Other counters parse consistently. Evidence is
`reports/renderer/wp1357-ui-observation-runtime-review.json`.

All three native capture hashes pass, lossless PNGs were inspected, and the
world remains visible before/after. The global Map panel is still black except
for the player marker. Its base texture carries a 954x864 RGB image, while
the overlay arrives as an image-less 18x18 texture. OSG's `copyTexImage2D`
explicitly clears its image and adopts the copied rectangle's dimensions;
the remaining legacy overlay-camera fallback is therefore a probable
detachment path. This is a source inference, not a traced invocation. Large
quad identities were captured before the tab moved into view, so their early
offscreen bounds are not evidence that the captured Map was drawn offscreen.

WP1359 prepares a bounded 640-entry UI geometry cache and matching 641-slot
backend reservation, retaining all 448 world slots and existing byte budgets.
The stereo packet queue grows to 1,024 to accommodate the observed menu.
That candidate still needs host/native checks and a same-tab runtime comparison.
The global overlay and native local-map producer remain separate open work.
