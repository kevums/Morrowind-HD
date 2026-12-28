# ADR 0011: Repeat-safe single-batch interior lowering

- Status: accepted for the staged WP-130B route
- Date: 2026-08-13
- Work package: WP-130B

## Context

ADR 0010 selected compatible atlas batching for one object and required
WP-130B to test several placed objects, point lights, and material boundaries.
The authentic Census Office subset resolves 41 opaque leaves across twelve
textures and two material values. Some meshes repeat UVs across as many as
dozens of integer tiles, so expanding each repeated strip directly can exceed
the RSX 4096-pixel texture dimension.

The initial 41-batch vertex-array implementation produced every expected
silhouette and depth write in pinned RPCS3, but only the first world-textured
batch retained non-black color. Raising the cell ambient to full white did not
change that behavior. This observation cannot diagnose physical PS3 hardware,
but it prevents multi-batch RPCS3 output from serving as the current image gate.

## Decision

Keep every compatible source leaf as a logical direct record. Fail closed on
leaves whose resolved material differs from the selected physical batch; record
them as exclusions rather than silently changing their material.

For the compatible opaque set, pack one copy of every used texture into a
single cache-only atlas with one-pixel wrap gutters. Split source triangles at
integer UV tile boundaries, interpolate all vertex attributes at the split
edges, and remap each resulting polygon into its texture's atlas region. Enforce
the RSX 4096x4096 dimension limit and the fixture's 16-bit index limit. Submit
the resulting deindexed vertices as one physical `rsxDrawVertexArray` batch.

Describe camera, fog, ambient, and up to eight shader light slots in the same
cache-only fixture schema. Transform point positions and directional vectors
into view space at runtime. The CPU image oracle must reproduce the certified
shader's vertex-lighting model rather than substituting per-pixel lighting.

## Consequences

- Seven real placed references, three point lights, 38 logical records, and
  twelve source textures now pass as one native RSX world draw.
- Arbitrary repeated UV ranges no longer force atlas regions proportional to
  the full repeated strip length.
- The accepted scene expands 1,628 compatible source triangles to 2,890 physical
  triangles. This is a measurable memory/bandwidth tradeoff, not a free merge.
- Three material-incompatible detail leaves remain explicitly excluded.
- Generated content and the fixture-bearing package remain cache-only and
  nonredistributable.
- This is not a general cell renderer. The live OpenMW/OSG extraction boundary,
  additional material classes, alpha ordering, shadows, and streaming remain
  open.
- The RPCS3 multi-batch symptom is not evidence of a PS3 hardware defect.

## Revisit trigger

Revisit this lowering after the live render-leaf bridge exists, when a second
material class is required for visible correctness, if atlas subdivision causes
unacceptable vertex growth, or if physical hardware demonstrates reliable and
preferable multi-batch world rendering.
