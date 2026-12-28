# WP1344: retained CPU image data at the nearby loading boundary

The production baseline is WP1342; WP1343 v2.38 remains the delivered hardware
package. This diagnostic asks how much logical pixel storage ImageManager
retains after the first activation batch and at the first memory block. The
1,756 dormant references in WP1342 span nine cells; their count is not a count
of objects that should all be visible.

The original generic cache's zero-expiry bug was considered, then ruled out
as a new cause: the authoritative WP1330 production snapshot already carries
WP1314's tested live-reference retention fix. The restored external source is
not the production source and must not be mistaken for the linked implementation.
Both diagnostic consumers are controlled under the full production source
transaction before compiling the census, retaining WP1342's global-map copy.

The fixed-storage observer deduplicates osg::Image identities and unions their
logical pixel address spans, including mipmaps. Aliases and partially overlapping
views are not counted as independent storage. It records one-reference and
multiple-reference images without claiming to identify their owners, and lists
the eight largest images. Capacity or address overflow marks the inventory
incomplete; it does not silently pretend to have measured the omitted data.
Names are copied into bounded buffers while the cache lock protects their keys.
No pixel reads/writes, dirtying, references, expiry or resource-size policies
change. The collector uses less than 32 KiB of fixed local storage.

The actual OSG host tests pass padded RGBA/RGB layouts, duplicate keys,
reference counts, empty/null entries, exact and partial storage aliases,
a bridging interval, real mip metadata, name truncation, capacity saturation
and address overflow. Source modified counts/reference counts are unchanged.
The host output is `artifacts/diagnostics/wp1344-cpu-image-host-v1`.
`reports/renderer/wp1344-host-evidence.json` binds the passing executable,
object, dependency file and log to the native audit, records 315 input hashes,
and verifies the same real OSG/OpenThreads libraries used by WP1342.

ImageManager's existing reportStats method emits the census only when a private
stats collection flag is enabled. The scene enables it for two bounded snapshots
under the existing nearby diagnostic switch, and asks all resource managers for
their normal cache metrics. Stats uses temporary storage; before/after allocator
figures separately report the observer's retained allocation difference. There
is no assertion that this diagnostic has zero execution or allocation cost.

This measures ImageManager's logical pixel spans only. Generated global/local
maps, images owned elsewhere, scene nodes, array capacities, ESM records,
allocator overhead and RSX-local allocations are separate. Multiple references
are not proof that a resource can be freed. No memory floor, cache expiry,
activation radius/budget, fog, distant terrain, game content or hand routing is
changed. Native/visual evidence is required before selecting an optimization.

## Native verification

Native build session 73718 and finalization/audit session 56904 both exited 0.
The two original consumers reproduce their baseline objects exactly. The
candidate rebuilds ImageManager and Scene, retains the other 32 objects and all
five WP1342 applied source copies, and restores all 44 protected originals.
The unchanged RSX archive reproduces exactly. The final audit rehashes 2,264
files, checks 585 valid imports and finds zero inline savres branches. There
are no allocation linker wrappers. Reconstructed scratch archives are removed
after their member identities are verified.

Native output: `artifacts/diagnostics/wp1344-cpu-image-nativepack-v1`.

- Raw ELF: `3bbf119e4c2bcf0b80b2b1bf86404647b2d91cc585ef56f96e0072bcb5f5579b`.
- Linked ELF: `9b68735ec0290f3cf714b26431ac964d10b21426b7454477da6f4f8287e0b646`.
- EBOOT: `253e2370d3423f253853be38d965ec23133383a36984829e7db36bb2395802a7`.

See `reports/renderer/wp1344-native-candidate-verification.json` and
`reports/renderer/wp1344-cpu-image-source-v1.json`. The original scene, cache
policy and global-map fix remain part of the production controls; a comparison
against the pristine external source alone would not be sufficient.

## Cache ownership boundaries

The source review confirms existing cleanup paths, rather than establishing
that their retained contents are dispensable. `NifFileManager` uses zero expiry
because converted scene/collision objects no longer need its parsed NIF file.
`SceneManager::updateCache` updates its node cache and prunes shared states.
`SceneManager::cloneNode` deliberately adds a `TemplateRef` to live instances
to retain their template and protect shallow copies. Land and terrain managers
have separate cache metrics, and generated blendmaps are outside ImageManager.
These observations do not justify clearing active caches or treating every
multiply referenced image as a leak.

## Closed runtime result

`reports/runtime/wp1344-cpu-image-rpcs3-0001` is CLOSED. Shared runner 5876
(tool session 40530) exited 0 after 329.157 seconds, with zero fatal/ENOMEM
lines. Shutdown, input/configuration restoration, temporary-profile removal,
410 payload hashes and six owner-file hashes pass. MAG was notified after
lease release and took the next emulator window. The first launch attempt
was rejected before starting any OpenMW emulator because MAG held the lease.

All 11 scene gates and four hand gates pass, with 32 nonempty hand records,
256 exact engine timing partitions and both complete image inventories.
All three 1280x720 captures were viewed: one actor, buildings, ground, HUD and
chimney smoke are visible in each; the hand and Iron Dagger are visible in
captures 2-3 after the draw input. Water and sky submission checks pass;
this street view is not a separate visual certification of the water surface.
The generic menu runner retains its original exit 1 / `passed=false`, as in
WP1342. The nearby wrapper explicitly separates that menu-action gate from
closed scene acceptance. Its original result has not been overwritten.

| Observation | First activation batch | First memory block |
| --- | ---: | ---: |
| Resident references | 16 | 72 |
| ImageManager images | 129 | 156 |
| Unique logical pixel bytes | 5,708,864 | 6,158,504 |
| Allocated heap before observer | 143,084,656 | 149,367,584 |
| Kernel available bytes | 14,786,560 | 8,364,032 |
| Observer retained allocation delta | 32 | 32 |
| NIF cache entries | 66 | 2 |
| Land cache entries | 24 | 9 |
| Node cache entries | 65 | 80 |
| Collision shape cache entries | 10 | 33 |
| Terrain chunk cache entries | 144 | 144 |

There are no duplicate images, overlapping spans, empty images, overflows or
capacity truncations in either inventory. Every image has multiple references.
The two largest are the clear and cloudy sky images, each 512x512 BGRA bytes
with one mip level and 1,048,576 logical bytes. The largest moon/star entries
retain compressed DXT3 pixel data. These observations do not establish whether
a sky image was decompressed unnecessarily or whether its CPU data can be freed.

At the first block, ImageManager pixels are 5.87 MiB, or 4.12% of the 142.45 MiB
allocated heap. Between samples, image growth is 449,640 bytes, while allocated
heap grows by 6,282,928 bytes; image growth accounts for 7.16% of that difference.
The NIF expired counter reaches 90 and Land expired reaches 15, confirming that
these cleanup paths execute. The final report is still memory-blocked at 95
residents and 1,754 dormant references, with 8,364,032 bytes available. The
lowest reported availability is 8,101,888 bytes. The difference from WP1342's
93 final residents is not an isolated optimization result.

The next investigation should partition startup and exterior heap growth and
then measure retained non-ImageManager storage: scene/terrain arrays, collision
data and generated maps. Already 120,132,224 bytes are allocated before leaving
the cabin, so attributing the whole heap to the town's visible objects would
also be incorrect. Cache entry counts do not measure their byte costs. Keep
the 8 MiB floor and nearby content while identifying the allocation owners;
do not reduce texture quality or clear live caches based on this inventory.

See `reports/renderer/wp1344-cpu-image-assessment.json`,
`reports/renderer/wp1344-cpu-image-routing.json` and
`reports/renderer/wp1344-runtime-review.json`. WP1344 remains diagnostic only;
future production builds start from WP1342's 33-object identity, not this
34-object census build. WP1343 v2.38 remains the hardware package. Full nearby
parity, physical FPS and physical controller timeout recovery remain unproven.
