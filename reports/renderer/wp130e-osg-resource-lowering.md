# WP-130E OSG resource lowering

Status: `bounded_slice_complete`; evidence level:
`pinned_osg_objects_and_real_census_dds_host_verified`.

## Outcome

Accepted OSG world draws now lower into bounded geometry and image residents
plus native draw packets. The packet retains the finite `world_lit` program ID,
resource handles, indexed/non-indexed range, projection/model-view/texture
matrices, depth comparison/range, cull mode/front winding, texture filter/wrap/
anisotropy/LOD state, and material constants.

The residency sink has fixed capacities of 4,096 geometry/primitive pairs and
2,048 images, plus caller-supplied geometry and texture byte budgets enforced
before upload. It retains the source OSG objects, validates OSG modified counts
on cache hits, replaces dirty resources, and releases handles on explicit clear
or destruction. Cache exhaustion, byte-budget exhaustion, staging allocation
failure, and backend rejection are explicit.

## Geometry and image boundary

The native world vertex is 52 bytes: `float4` position, `float3` normal,
`float2` UV, and `float4` color. Float and normalized unsigned-byte vertex
colors are accepted; missing colors become opaque white. Triangle draw arrays
and 16-bit triangle indices are range checked before upload.

The correctness-first image route accepts seven common uncompressed OSG layouts
and BC1/BC2/BC3. It emits numeric `0xAARRGGBB`, which gives the established
`A8R8G8B8` byte order on the big-endian PPU. Source orientation and mip counts
are recorded. Only the base level is emitted in this slice, and mipmapped
minification filters are deliberately collapsed to a single-level filter.
Non-default channel swizzles and texture borders fail closed because the
baseline native packet does not yet model them.

## Real Census Office DDS corpus

The optional cache-only probe statically registers pinned OSG 3.6.5's DDS
plugin. It loaded and lowered all 12 extracted, user-owned Census Office
textures:

- 12/12 ready;
- all `GL_COMPRESSED_RGB_S3TC_DXT1_EXT` (`0x83f0`);
- dimensions from 64x16 through 256x256;
- 2–6 source mip levels;
- all OSG origins bottom-left;
- 316,416 decoded base-level pixels;
- 158,208 BC1 base-level bytes; and
- 1,265,664 native ARGB32 bytes, exactly 8x the BC1 base-level storage.

Every ARGB SHA-256 independently matched Pillow 12.3's BC1 decode. Pinned OSG's
CPU `Image::getColor()` differed for 287,692 pixels because it interpolates in
quantized RGB565 space before expanding channels. That helper is not OSG's GPU
texture upload path and is retained only as a diagnostic comparison; the
tracked decoder follows the Khronos RGB-color interpolation model and the
independent Pillow convention.

| DDS | Size | Mips | ARGB SHA-256 |
|---|---:|---:|---|
| `tx_carvedwood_beam_01.dds` | 256x32 | 3 | `347260e2b50b5cefcd1dc7e0cda684ec585be3a95058582f95a338dd64198c5e` |
| `tx_carvedwood_detail_knots.dds` | 128x64 | 4 | `0e0c41c8aa21219571dfaeec46bc334016c15409d20f833e333e29318f0a722a` |
| `tx_fabric_blue_bed.dds` | 256x128 | 5 | `d3a3c5f7c380a2e29562b2ddae66b3ff4deb658fe19d7fd68dfa326e329fd3e4` |
| `tx_wall_plaster_interior.dds` | 256x256 | 6 | `b5b014927f3bae4f9b0139c86efd00f19141ab7948d0cf3cec3010c0746c0b42` |
| `tx_wood_ceilingpanel_02.dds` | 128x128 | 5 | `4bed6e83ba3dae956b927aa5fb357564c3749d39045e4d94abca523dda5f6ac5` |
| `tx_wood_cherry.dds` | 128x128 | 5 | `392818e9a06a75ac0778a02cbb213cee4aec613386943611221bf174ac352134` |
| `tx_wood_cherry_block.dds` | 64x64 | 4 | `bdca7225ce23d55fbc7c9d80fe94e1197715ac557207693c71643f8a96fbb497` |
| `tx_wood_cherry_engraving.dds` | 256x256 | 6 | `48fb8bb9a857c7185ebc23418072cfd03ce60766ddbdef6179387a08cf0cb161` |
| `tx_wood_cherry_strip_01.dds` | 64x16 | 2 | `bc01ba889d1d7c06d1080a9625d5f750789b638edeb4802f6c48ef56ccfce410` |
| `tx_wood_interior_plain.dds` | 64x256 | 4 | `3b2b23b9db9aa4f8aaff2171c2e0340463d771f9f3d2100557bca2620f4b1447` |
| `tx_woodfloor_brown.dds` | 256x256 | 6 | `baee456febaebb515984bf2a9de1cd52e4923bec7faf413aa9009be61942f114` |
| `tx_woodpillar_shadowed.dds` | 64x256 | 4 | `a4079ff994719d8ad9ce109182fca364ba6b0457caf2aae072ab57696f4d8052` |

## Verification

- pinned OSG 3.6.5 host CTest suite: 8/8 passed;
- renderer Python suite with the bundled runtime: 13/13 passed;
- Release GCC 13.3.0 with `-Wall -Wextra -Wpedantic -Werror` passed;
- AddressSanitizer and UndefinedBehaviorSanitizer: 8/8 tests plus the 12-image
  corpus probe passed with leak detection enabled;
- geometry range, index, color-layout, dirty-resource, cache-hit, release, and
  backend-refusal cases passed;
- synthetic RGBA/BGRA/row-length and BC1/BC2/BC3 cases passed;
- all 12 real DDS images loaded and lowered;
- independent Pillow 12.3 ARGB digests: 12/12 exact;
- no-assets and donor-import policies passed; and
- the clean PS3 probe cross-build passed and remains byte-identical at SHA-256
  `f034572fb0c5019b6efdcfee4f6b92cb8ce65c044df282b71c961c003b57e474`.

Cache-only executable evidence:

| Executable | Bytes | SHA-256 |
|---|---:|---|
| `osg_resource_lowering_test` | 2,530,440 | `0fa02a3c4bac9f7efcd8eec7856a0c34cfbc7f85c8788f8cf39add59a1767216` |
| `osg_dds_corpus_probe` | 3,623,600 | `6b9ba9c9d6a4264d0bde2c08417d3c7c709fc353775f5528b9fc52a1eb5f6e98` |

## Evidence boundary

- Geometry tests use genuine OSG objects but not yet a complete live OpenMW
  cull.
- DDS files and decoded pixels remain cache-only and untracked.
- `NativeResourceBackend` is a tested contract; no concrete PSL1GHT/RSX
  allocator or command emitter is claimed yet.
- The resource sink currently accepts only static `world_lit` draws; dynamic
  drawables and the other five finite programs remain on separate routes.
- World light, fog, shadow, alpha-test, and scene-global uniforms are not yet
  present in the packet.
- Mip chains are not yet resident, and direct RSX BC sampling is unproven.
- No new package or RPCS3 run is justified because the clean PS3 ELF is
  byte-identical to the tested rolling baseline.
- WP-130B v0.10 remains the current runtime package.
- No physical-hardware request is justified at this checkpoint.

## Next gate

Install the named render-bin route in the live OpenMW rendering-manager overlay
and capture a real Census Office cull. Use that capture to add the missing
scene-global uniforms and size a concrete RSX resource backend from measured
resident geometry and image demand.
