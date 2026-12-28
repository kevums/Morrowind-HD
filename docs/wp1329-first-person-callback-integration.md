# WP1329: OpenMW first-person callback integration

The native extractor now implements the pre-transparency opaque-depth snapshot
and two hand traversals through an explicit callback contract. This checkpoint
has host and PS3 compiler checks, not a linked game candidate or runtime acceptance.
The hardware package remains WP1312 v2.37. The physical controller timeout/reconnect
result is still pending; do not ask the owner again.

## Implemented behavior

`OsgFirstPersonCallback.hpp` is separate from `SingleTraversalCallback`.
The engine overlay `wp1329-ps3-first-person-callbacks.patch` follows WP1315 and
adapts the actual `TransparentDepthBinCallback` and `DepthClearCallback`.
Direct OSG callback invocation routes through the installed native world bridge;
recursive native extraction recognizes the same explicit contract.

- The transparency callback uses the original primary/MSAA/resolve FBO identity
  check. Reflection, unrelated and null attachments do not become main-scene
  depth sources. Matching primary depth is copied before ordinary transparent
  traversal. The optional alpha-clipped transparent postprocess pass remains
  omitted, as in WP1315; this is a separate unfinished feature.
- The hand callback requires its real PostProcessor/FBO metadata and conventional
  depth. Reversed AutoDepth is rejected rather than misinterpreting its stored
  comparison function. The target API clears only private hand depth/stencil,
  renders color, switches to the opaque snapshot, renders again, then restores.
- The second traversal replaces the bin state with the engine's actual depth
  state set. It does not mutate the bin object or force every leaf's write mask.
  Inherited OVERRIDE/PROTECTED behavior, depth range/function/write state, alpha
  inputs, blending and the already culled matrices remain intact. In particular,
  a protected leaf color mask still takes effect, matching the original callback.
- Camera and frame identity come from the actual stage/RenderInfo. Eye identity
  is resolved from the current culled leaf's state graph without submitting it.
  An empty transparent bin can use the enclosing native root's view. The
  renderer supplies physical target dimensions: frame-packed 720p uses 1280x720
  per eye even though OSG's source eye viewport is 640x720. SBS uses 960x1080.
- A first-person scope admits supported dynamic geometry. Existing geometry
  pointer/dirty-count keys and lowering remain responsible for current vertex
  contents. Drawable callbacks and other unsupported geometry remain rejected.
  OSG completion is owned once for the entire native callback and deferred until
  target cleanup, including failures before the hand bin is reached. No extra
  count scan is needed when OSG has no pending dynamic objects.
- Explicit failures cover missing snapshots/providers, wrong eyes, nested target
  callbacks, unsupported hand leaves and failed sinks. Temporary bin/leaf state
  and active target scopes use scoped restoration, including sink exceptions.

No GPU witness copies, extra CPU waits, scene depth clears, larger draw distances
or distant-land work were added. Existing target operations and the WP1328 GPU
evidence retain their meaning; raw diagnostic readbacks remain unreliable.

## Verification and retained evidence

`tests/renderer/test_first_person_extraction_wp1329.cpp` uses actual OSG render
stages, bins, state graphs and leaves with a recording target provider. It checks
mono, both frame-packed eyes and both SBS eyes; exact pass order; replaced bin
state; protected masks; depth/alpha/blend inputs; preserved matrices; dynamic
completion; failure/exception cleanup; wrong-eye/nested/unsupported callbacks;
primary FBO identity; an empty transparent bin; and changed hand vertex lowering.
These are CPU-side integration checks, not GPU or full-game observations.

The full host driver also runs existing shader mapping, resource lowering/cache,
all 16 color masks, untextured color, single-traversal alpha and particle routing
regressions. The final host root is `artifacts/diagnostics/wp1329-host-v5`.

Native compiler checks are retained in
`artifacts/diagnostics/wp1329-native-compiler-v2/compiler-check.json`.
Five translation units compile using their original PPU Ninja rules, sequentially:
OsgNativeWorldBridge, OsgRenderLeafBridge, RsxRenderDevice, npcanimation and
transparentpass. Compiler dependency preflights match actual generated closures;
inputs remain stable, the three temporarily overlaid source files restore, and
all 39 protected originals reverify. Applied source copies are retained for
auditing those dependency hashes after restoration. These objects are explicitly
compile-only and must not be used as a production link.

The first native attempt failed to apply the new patch because its concatenated
unified diffs lacked `diff --git` separators needed by `--recount`. No compiler
ran; the rollback restored all originals. Its failure report remains unchanged.
The final patch includes the separators. Earlier host fixture failures were
test construction issues (pinned OSG array constructors and matrix packet index
expectations); the final tests use the existing extractor's matrix convention.

Audit: `tools/audit_first_person_integration_wp1329.py` and
`reports/renderer/wp1329-first-person-integration-verification.json`.
The source manifest is `reports/renderer/wp1329-first-person-source-manifest-v1.json`.

## Required production build gate

The read-only dependency planner finds **27 affected native objects**, with
31 retained-plus-new objects in the replacement plan. Fifteen affected engine
objects belong to `apps/openmw/libopenmw-lib.a`; rebuilding only the two callback
objects would leave inconsistent callback declarations. The plan is retained in
`artifacts/diagnostics/wp1329-native-plan-v3/native-build-plan.json`.

Several authoritative engine files are parked/restored after production builds.
Compiling all newly affected engine objects against only WP1315/WP1329 would lose
earlier production source changes. Reconstruct the retained engine source recipe
and reproduce the original selected engine objects before creating a candidate.
Relevant recipes are the WP1316/WP1315/WP1314/WP1301/WP1300/WP1298 wrappers and
`build-openmw-small-dds-16k-stream-buffer-production-wp1266.sh`. They include
particle-provider layout, cache retention/scene census, terrain/depth publication,
dialogue handoff, shared BSA/NIF/stream changes, and the parked input/save-dialog
base files. Preserve the exact verified SDL, OSG and runtime link inputs.
The planner intentionally performs no compilation, patching or linking.

After coherent compilation/linking and finalization, test actual equipped hands
in a nearby scene, animation, alpha-tested/blended equipment, view restoration
and both stereo eyes. Continue the established nearby object/performance gate
before distant land. No physical PS3 frame-rate target is established here.
