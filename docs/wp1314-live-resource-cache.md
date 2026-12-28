# WP1314: retain live resources when cache expiry is zero

The PS3 town stage sets `[Cells] cache expiry delay = 0`. The original
`GenericObjectCache::update` refreshes a live object's timestamp, then compares
it to `referenceTime - expiryDelay`. With zero delay the two are equal, so it
removes the cache key despite external owners. The original resource remains
allocated, and a later lookup can load a second copy.

The candidate returns without erasing a live entry after updating its usage
timestamp. Unreferenced resources still follow the existing expiry rules,
including immediate expiry at zero. Explicit `clear()` retains its documented
behavior. This preserves resource sharing without adding a cache delay or
lowering the exterior loading reserve.

The pinned source's `docs/source/reference/modding/settings/cells.rst` defines
expiry in terms of resources no longer referenced or required. Its
`apps/components_tests/resource/testobjectcache.cpp` tests live ownership with
positive expiry but does not cover zero expiry. The new test covers that gap.

`tests/content/test_live_resource_cache_wp1314.cpp` instantiates the actual
upstream cache template with real OSG nodes. The original fails the three live
identity/repeated-loading checks; the candidate passes all 15 checks. Tests
also cover last-owner release, positive expiry boundaries, new entries,
explicit clearing and negative-cache null entries. The authoritative source
header remains unchanged during host testing. Log:
`artifacts/wp1314-live-resource-cache-host-v1.log`.

The native build uses Ninja's full dependency graph because this template is
included by many translation units. It includes WP1312's controller fix and
the same bounded WP1313 heap census. The source header, scene source and SDL
archive are restored afterward, along with the cumulative producer's original
executable and OSG inputs. OpenMW compilation objects/archives advance to this
candidate; the old WP1312/WP1313 relink controls must not be bypassed if they
reject those newer objects.

The completed fixed-town comparison accepts the cache fix for subsequent
engine builds. WP1312 v2.37 remains the hardware test package. The full port,
nearby-scene completeness and hardware frame-rate targets remain unverified.

`tools/compare_live_cache_town_wp1314.py` compares the closed WP1313 baseline
and candidate, including initial references, activation prefix, camera/fog,
reserve trace, allocator use at 51 residents and final residency. Renderer
checks remain separate. The unchanged baseline correctly fails both improvement
checks in `artifacts/wp1314-unchanged-town-negative-control-v2.json`. The V2
parser preserves reference IDs containing spaces; the first control is retained.
The inherited WP1313 census's generic `policy_changed` field is not used as
proof of cache behavior: WP1314 changes retention while preserving the loading
reserve. Runtime results must establish the practical benefit.

## Closed runtime result

`reports/runtime/wp1314-nearby-town-rpcs3-0001` completed in 321.907 seconds
with the static interpreter, zero fatal errors and zero CELL_ENOMEM. All seven
comparison checks, three memory checks and six sampled-rendering checks pass
in `reports/renderer/wp1314-live-cache-town-comparison.json`. The run stopped,
input files restored and its temporary profile was removed. All 409 staged
payloads and six owner-content files reverified afterward.

At the identical 51-resident activation point, allocator use falls from
149,451,744 to 148,851,632 bytes: 600,112 bytes saved (about 586 KiB). Final
residency increases from 54 to 82 references, with the same initial references
and activation prefix. The 1,767 remaining dormant references span nine cells;
this does not mean all should be visible. The fix is useful but insufficient
to complete nearby loading.

The 8 MiB loading threshold is unchanged. It is a pre-activation check, not
a guaranteed free-memory reserve: after activating `flora_bc_tree_02`, the
first blocked sample has 7,512,064 kernel-free bytes. The later minimum is
7,380,992 bytes, and 549 of 557 residency updates are blocked. The allocator
at first block reports 150,218,352 allocated bytes and 321,936 free bytes;
only 7,776 are reported as releasable. Do not lower the threshold on this
evidence or claim that the candidate maintains an 8 MiB reserve.

Main frames 194–209 retain seven weighted bases, 23 blends, one water and
three sky draws, with zero lowering skips and three extractor rejections.
Other draws increase from 101 to 124 as additional references activate;
the last sampled frame has 158 draws / 33,086 source triangles. The added
submissions need gameplay and frame-cost review; they are not a measured FPS
improvement. The two startup map passes retain 170 draws / 58,986 triangles
and 143 texture uploads each. Geometry uploads continue during activation;
no stable final-residency upload rate is established by the 16-frame census.

The eighth-frame RGB capture (frame 201, buffer 0) is byte-identical to WP1313:
SHA 6dfcf89e581e0e005b692810af417d683308d979090adc922a7bf15d36a823ad.
It precedes the later added submissions and does not show their final pixels.
The PNG was visually reviewed: nearby scenery gaps and the map tutorial popup
remain. Depth differs from clear at 594,132 pixels. A later unobstructed
gameplay capture is still needed.

## Cumulative build entry point

Use `scripts/build-openmw-live-resource-cache-wp1314.sh` for the next nearby
engine candidate. It carries WP1312's controller connection IDs, WP1311's
current bridge code, the weighted-terrain source stack, live cache retention
and the bounded WP1313 heap census together. Calling the older weighted-terrain
producer directly would omit the cache/SDL changes. The physical package
baseline remains separate until hardware testing confirms it.

Both this producer and `scripts/finalize-live-resource-cache-wp1314.sh` now
accept `OPENMW_PS3_WP1314_OUTPUT_ROOT` and `OPENMW_PS3_WP1314_RAW_NAME` for the
next incremental candidate. The raw name must be a basename ending in
`-raw.elf`; the finalizer derives the corresponding `-linked.elf` name and
still requires the completed raw SHA argument. Existing outputs remain
protected from overwrite. These path controls were syntax/guard checked after
the completed run; they do not alter the tested engine code.

Nativepack: `artifacts/diagnostics/wp1314-live-resource-cache-nativepack-v1`.
Raw SHA 25415679ec18a112913d2218d6b7356683b1dc30df53cad3ce75d106f1a632a5;
linked 215c29a0e1be3d6b7c6a826d55cb0b22f2fe8963f2480052fc463b45cbf08ef5;
EBOOT 9e81f561fcff3f2e129b05aeddd24411b82e69e03055b108edff58cbc08e91e8
(18,549,312 bytes). All 15 original-input restoration checks pass, with zero
savres branches and all five import-table checks passing (585 imports).
