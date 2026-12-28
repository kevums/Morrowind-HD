# ADR 0012: Dedicated OSG world-bin bridge

- Status: accepted
- Date: 2026-08-13
- Work package: WP-130C

## Context

WP-130A and WP-130B proved the native RSX route with cache-generated NIF and
lit-interior fixtures, but neither consumed the render leaves produced by
OpenMW's live OpenSceneGraph traversal. OSG 3.6.5 resolves state and order in
`RenderBin::drawImplementation`: negative child bins, the ordered leaf list,
state-graph leaf lists, then remaining child bins. A `RenderLeaf` applies the
ancestor state-graph path and its own leaf `StateSet` immediately before the
drawable.

Replacing the root `RenderStage` callback would also replace camera clear,
pre/post-stage, and other presentation behavior. Traversing scene nodes before
culling would lose OSG's visibility and RenderBin ordering decisions.

## Decision

Route OpenMW's `mSceneRoot` through a named bin-0 prototype,
`OpenMWPS3WorldBin`, using ordinary `USE_RENDERBIN_DETAILS`. Do not apply a
render-bin override: explicit transparent, water, first-person, shadow, and
utility bins must remain distinguishable.

The prototype's draw callback mirrors OSG 3.6.5's exact standard RenderBin
order. It uses `StateGraph::moveStateGraph` plus `State::pushStateSet` and
`popStateSet` to inspect resolved state without calling `State::apply`, a
drawable draw method, or OpenGL. The callback emits synchronous
`ResolvedDraw` views containing geometry arrays, primitive range, material,
base texture, shader-program identity, matrices, depth/cull state, and stable
within-process resource identities.

The first accepted subset is deliberately narrow:

- static `osg::Geometry` with no drawable callback;
- projection and model-view matrices;
- `Vec3Array` positions and per-vertex normals;
- per-vertex `Vec2Array` texture coordinates on unit zero;
- optional per-vertex float or unsigned-byte RGBA colors;
- one image-backed `osg::Texture2D` and one resolved `osg::Program`;
- opaque, non-alpha-tested, depth-writing state; and
- triangle `DrawArrays` or 16-bit indexed triangle primitives with validated
  ranges.

Unsupported leaf or child-bin behavior is reported and skipped before any part
of that leaf is emitted. Sink refusal aborts and unwinds inserted state. Dynamic
drawables, custom draw callbacks, extra texture units, unsupported depth
functions, instancing, strips, lines, and wider index formats remain outside
this slice.

## Consequences

- OSG continues to own update traversal, culling, state inheritance, and sort
  order for the accepted world path.
- The root RenderStage retains camera/presentation responsibilities.
- The bridge does not implement or emulate OpenGL.
- Render-record pointers are views valid during synchronous sink submission;
  deferred work must retain the referenced OSG resources explicitly.
- The resolved `osg::Program` identity is now visible, but the trace-compatible
  source/permutation SHA-256 lookup and finite shader-pack mapping are the next
  lowering step. Unknown mappings must continue to fail closed.
- This host gate uses genuine pinned OSG 3.6.5 classes and libraries, but not a
  complete OpenMW application frame or PS3 OSG build. Those remain later gates.

## Revisit trigger

Revisit the dedicated-bin route if a live OpenMW cull shows that ordinary child
bin inheritance cannot keep opaque world leaves isolated, or if maintaining
OSG's exact standard-bin order requires duplicating custom RenderBin callback
semantics. Do not broaden the bridge by silently accepting an unsupported
state.
