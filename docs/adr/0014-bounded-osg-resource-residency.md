# ADR 0014: Bounded OSG resource residency

- Status: accepted for the WP-130 live-world route
- Date: 2026-08-13
- Work package: WP-130E

## Context

The named OSG world bin and finite shader mapper expose accepted draws without
calling OpenGL, but those records still reference OSG arrays and images. The
PS3 route needs deterministic vertex, index, texture, sampler, material, and
fixed-function state that can be uploaded without a runtime GLSL compiler or
unbounded maps. OSG resources may also be dirtied in place, so pointer identity
alone is not a safe persistent-residency key.

Morrowind's Census Office sample uses mipmapped BC1 DDS textures. RSX exposes
compressed texture formats, but this port has not yet certified their byte and
block ordering on the big-endian PPU. The existing WP-130B path has certified
linear numeric `A8R8G8B8` words in RPCS3.

## Decision

Lower accepted static world draws into a fixed native boundary:

1. pack position, normal, UV, and color into the 52-byte vertex layout already
   consumed by the offline `world_lit` shader;
2. accept triangle `DrawArrays` and 16-bit `DrawElements`, validating every
   range and index before exposing an upload;
3. translate the common uncompressed OSG formats and BC1/BC2/BC3 into numeric
   `0xAARRGGBB` words for the proven linear RSX texture path;
4. retain resolved matrices, depth comparison/range, cull mode/front winding,
   complete sampler quality/LOD parameters, and front-face material constants
   in a native draw packet;
5. bound residency to 4,096 geometry/primitive pairs and 2,048 images, with no
   hidden eviction policy, while requiring caller-supplied geometry and texture
   byte budgets that are checked before upload; and
6. key cache hits by retained OSG identity plus array/image modified counts.

Dirty resources release and replace their backend handles. Destruction and an
explicit `clear()` release all remaining handles. Unknown programs and
unsupported resource formats are reported and skipped; a backend upload or
submission refusal aborts extraction. Staging allocation failure is also fatal
to the extraction instead of becoming an uncaught allocation exception.

For this correctness-first slice, source mip chains are recorded but discarded
and mipmapped minification filters collapse to their single-level nearest or
linear equivalent. Source row order is preserved. Native output has one level
and an explicit pitch. BC endpoints use the conventional RGB565 bit-replication
expansion before the per-component color interpolation defined by the
[Khronos DXT1 specification](https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_dxt1.txt),
matching the independent Pillow 12.3 BC1 decoder on every pixel in the real
12-texture corpus.

Keep actual allocation and command emission behind `NativeResourceBackend`.
This permits live desktop cull capture now and a concrete `rsxMemalign` backend
once the OSG/OpenMW PS3 overlay is cross-built, without placing PSL1GHT types in
the OSG-independent record contract.

## Consequences

- A resolved world draw can now reach bounded native resource handles and a
  complete basic draw packet without OpenGL.
- Image/array hot reload cannot silently reuse stale resource contents.
- The baseline decoder supports RGBA8, BGRA8, RGB8, BGR8, L8, LA8, A8, BC1,
  BC2, and BC3; other formats fail closed.
- BC1 base levels expand eightfold in memory. This is intentionally temporary
  and must be budgeted before large exterior cells or Tamriel Rebuilt content.
- Mip fidelity, alpha-tested world programs, light/fog/shadow uniforms, actual
  RSX allocation, and native command emission remain outside this slice.
- No source or decoded bytes from the user-owned game corpus are tracked.

## Revisit trigger

Replace ARGB32 expansion with direct BC residency only after a dedicated
RPCS3/console probe certifies RSX compressed-format byte ordering and sampling.
Add mip residency and eviction before raising scene breadth beyond a bounded
interior. Raise cache capacities only from measured live-cull residency, not by
guessing.
