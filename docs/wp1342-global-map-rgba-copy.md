# WP1342 global-map RGBA copy candidate

WP1341 traced two 5,116,608-byte malloc calls to OSG's `gluScaleImage` and
reproduced them through a 756x846 RGBA `Image::copySubImage` on the host.
The staged save's global-map PNG has those dimensions, but the native caller
above GLU was still unconfirmed. WP1342 tests the global-map copy boundary.

`OsgRgbaImageCopy.hpp` copies a rectangle row by row only for existing RGBA
unsigned-byte, single-layer, non-mipmapped images. It validates nonnegative,
in-bounds offsets, row length, packing, row-step arithmetic, address arithmetic
and non-overlapping source/destination spans. Rejected cases return without
modifying either image. The original OSG call remains as the fallback. The
fast path makes no allocations and preserves destination padding and the
original copy method's modified-count behavior.

An OpenMW overlay applies this helper only in `GlobalMap::copyResult`. The
existing callback frame delay, camera removal, pending-image lifetime and all
other map behavior remain. At most eight records under the existing nearby
diagnostic report direct/fallback selection, source and destination dimensions,
formats, data types, packing, row lengths, strides, offsets and elapsed copy
time. Normal operation does not read the timer or print these records.

Host attempt v1 failed compilation on a copied range-loop variable in the test;
v2 reached the semantic checks but used `Image::setDataType` to create an invalid
fixture, which OSG deliberately refuses. Both test fixtures were corrected.
The unchanged helper passes v3: 384 real-OSG layout comparisons, the 2,558,304-byte
map copy, bounds/alias/overflow/format guards and a real unsigned-short conversion
fallback. Padding and source bytes are preserved. The original large copy makes
two 5,116,608-byte allocations; the helper makes none. Host core dumps are disabled.

The native builder first reproduces the original `globalmap.cpp.obj` exactly,
then applies the retained engine overlays and compiles the candidate. It retains
the other 32 controlled game objects, verifies all archive member substitutions,
requires two unaffected archives to reproduce exactly, and restores 42 protected
originals including the newly controlled global-map source/object. Allocation
wrappers are absent from the candidate link. Scratch archives are removed after
successful verification.

## Accepted native result

WP1342 is the new verified production baseline. Native build session 39682 and
finalization/audit session 87719 completed with exit 0. The native audit verifies
2,230 files, all 42 protected originals, 585 imports and zero inline savres
branches. There are now 33 controlled game objects: the new global-map object
plus all 32 retained WP1339 objects. Future links must retain the new object and
the global-map entry in `engine_applied_copies`; starting again from WP1339
would silently discard this fix.

Native root: `artifacts/diagnostics/wp1342-rgba-copy-nativepack-v1`.
Candidate identity SHA:
`25354b49e87fc550e476732d83a886967d6f82d5634f74bd647edede5a63fb84`.
Raw ELF SHA:
`7b4a2ce832d990eb21694db6bc43601c12de68bc1ab579caa307acb079deb3fa`.
EBOOT SHA:
`44719b49f9d71ac5ee2fe24e2b8d5f5e4a8c673ce8333224d27be84c33dbd8a1`.

Shared runner 11780/tool session 68115 completes in 327.521 seconds with exit 0.
RPCS3 is stopped, input/configuration restored, temporary profile removed, all
410 payloads and six owner files audited, and the shared lease released. MAG is
notified. CLOSED evidence: `reports/runtime/wp1342-rgba-copy-rpcs3-0001`.

The native marker confirms `GlobalMap::copyResult` executes two direct copies:

| Source | Destination | Offset | Source/destination stride | Copy time |
| --- | --- | --- | --- | --- |
| 756x846 RGBA bytes | 954x864 RGBA bytes | 198,0 | 3024 / 3816 bytes | 4,970 us |
| 18x18 RGBA bytes | 954x864 RGBA bytes | 486,180 | 72 / 3816 bytes | 9 us |

Both images are single-layer, packing 1 and row length 0. The large copy lands
exactly at the right edge of the destination and remains in bounds. It avoids
10,233,216 bytes (about 9.76 MiB) of GLU intermediate buffers. The former pair
of 0x4e0000 kernel allocation requests is absent. The entire corresponding
updateTraversal phase is 8,422 us, versus WP1339's successful 768,545-us sample.
That is a measured update-hitch improvement, not a claim about steady-state or
physical PS3 FPS.

The run reports zero CELL_ENOMEM and zero fatal lines. All sampled scene gates
pass, including the unchanged camera/fog, nearby terrain/water/sky, no lowering
skips and later captures. All 256 engine timing partitions are valid. There are
40 hand snapshots and 32 nonempty hand rows. Three reviewed images show buildings,
ground and HUD, with 2/1/1 visible actors; views 2-3 show hand/dagger.

The last reported residency is 93 objects, 1,756 dormant and 8,101,888 kernel
bytes available, still blocked by the 8 MiB floor. WP1339 ended at 72 residents.
These runs differ in actor activity and memory layout; do not attribute every
residency or whole-frame difference solely to the copy. Continue nearby object
completeness and memory/frame-cost work before enabling distant land.

The WP1312 v2.37 hardware package is unchanged and its physical controller-timeout
test remains pending. Full nearby correctness, requested hardware FPS, stereo,
Move and the complete original port requirements remain unproven.
