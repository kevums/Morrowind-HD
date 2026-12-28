# WP-130C OSG resolved render-leaf bridge

Status: `bounded_slice_complete`; evidence level:
`pinned_osg_host_object_verified`.

## Outcome

The direct-render route now has a real OSG 3.6.5 boundary. A dedicated
`OpenMWPS3WorldBin` callback consumes sorted `osgUtil::RenderLeaf` objects,
resolves their inherited state without invoking OpenGL, validates the first
opaque static-geometry subset, and emits synchronous `ResolvedDraw` views.

This closes the architectural gap between a culled OSG RenderBin and the native
renderer interface. It does **not** yet claim a complete live OpenMW frame: the
finite shader-pack lookup, RSX resource-cache sink, and application overlay
that installs the route on `RenderingManager::mSceneRoot` remain the next
steps.

## Boundary and order

The walker duplicates the observable order of pinned OSG
`RenderBin::drawImplementation`:

1. negative-numbered child bins;
2. the ordered `RenderLeafList`;
3. each listed `StateGraph`'s leaves; and
4. remaining child bins.

It preserves the OSG `previous` leaf and final ancestor-state-stack semantics.
Bin state sets are inserted at OSG's own position relative to the prior leaf.
The current leaf state set is pushed only while its record is resolved, then
popped before continuing. No state application or drawable draw call occurs.

The scene-root routing helper uses bin zero with normal, non-override render-bin
details. This avoids replacing `RenderStage` behavior and leaves explicit child
bin choices visible. A child bin with a custom callback is reported and skipped
rather than guessed.

## Accepted and rejected content

The first accepted path is a static, opaque, image-textured `osg::Geometry`
with matrices, a resolved shader program, positions, per-vertex normals and UVs,
optional supported vertex colors, and triangle `DrawArrays` or
`DrawElementsUShort`. Every primitive set is validated before the first one is
emitted, preventing partial-leaf submission.

The explicit rejection taxonomy covers missing state, dynamic/custom
drawables, missing arrays or matrices, malformed bindings and ranges,
out-of-range indices, missing or extra textures, missing program, blending,
alpha testing, disabled depth writes, unsupported depth functions, primitive
modes/types, custom child-bin callbacks, and sink refusal.

## Host verification

The test links against a cache-only static build of exact OpenSceneGraph 3.6.5
commit `a827840baf0786d72e11ac16d5338a4ee25779db`. OSG source, libraries, and the
test executable are not tracked or packaged.

The genuine-object test verifies:

- negative/ordered/state-graph/post-bin order;
- final `previous` leaf and ancestor state-stack position;
- texture, material, program, depth, and matrix resolution;
- OSG `OVERRIDE` and `PROTECTED` mode behavior;
- out-of-range index rejection before submission;
- dynamic-object completion accounting;
- sink-abort cleanup; and
- named-bin prototype cloning plus non-override scene-root routing.

All six configured host CTests pass. The 13 Python renderer tests also pass.
The no-assets and donor-import checks pass, and the independent donor-policy
verification remains `verified` with the same three known local Quake II drift
files.

## Extraction microbenchmark

A release host build repeatedly resolves 38 valid leaves, matching WP-130B's
logical record count. Three 4,096-iteration runs measured:

| Run | Time per 38-leaf extraction |
|---:|---:|
| 1 | 13.657 us |
| 2 | 12.604 us |
| 3 | 12.423 us |

The median is `12.604 us` per synthetic 38-leaf frame on x86-64 GCC 13.3.0.
This includes state transitions, full validation, record construction, and a
hashing sink. It is a host regression measurement only—not translated PPU,
physical PS3, OpenMW frame, or RSX execution time.

## Evidence boundary

- The test graph uses genuine OSG objects and implementation behavior, but is
  synthetically assembled rather than produced by a complete OpenMW cull.
- No OSG code is yet cross-compiled for PS3.
- No new RPCS3 run is justified because this checkpoint changes the host-side
  extraction boundary, not the existing clean native RSX probe.
- The tested WP-130B v0.10 package remains the current rolling runtime baseline.
- Pointer identities are stable only for the lifetime of their OSG resources;
  they are not persistent asset IDs or cross-process hashes.
- No physical-hardware request is justified at this checkpoint.

## Next gate

WP-130D must derive the trace-compatible shader permutation from each resolved
`osg::Program`, map it to the finite offline pack, and lower `ResolvedDraw`
resources into the RSX cache/command sink. It must then install the named bin on
the OpenMW scene root through the overlay build and capture a live Census Office
cull before extending strips, alpha testing, multiple textures, dynamic actors,
or custom bins.
