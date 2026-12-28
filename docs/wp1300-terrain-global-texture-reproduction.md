# WP1300 terrain global texture routing (submission fix verified)

This began as a focused host reproduction using the actual OsgRenderLeafBridge
and pinned OSG libraries while WP1299 built. The candidate fix is now implemented
and passes host/PPU checks and the scoped RPCS3 submission audit.

The completed 318.385-second run restores all 21 terrain blend submissions in
each of 16 main frames (248–263). Main submissions rise from 24–27 to 45–48;
these are required material layers, not established duplicate objects. All
ExtraTextureUnit rejections disappear, with zero lowering skips. Ten base,
one water, three sky and 10–13 other draws remain. Eight bounded records show
source mask 0x8003 becoming native mask 0x3 with declared depth unit 15.

The 34 nearby/capture checks and ten routing checks pass. There are 94 exterior
updates over 189.201432 seconds, minimum available memory 22,716,416 bytes and
no reported faults. The generic final session-summary failure remains separate.
All 409 staged payloads and the pregame record verify after the run. Runtime:
`reports/runtime/wp1300-terrain-global-depth-routing-rpcs3-0001`; summary:
`reports/renderer/wp1300-terrain-global-depth-routing.json`.

Frame 255 was captured after eight primary terrain frames. Direct image review
shows textured coast/rock, water, wooden platform/rails, sky and fixed HUD, but
terrain transitions still have suspect pale/angular patches. Source inspection
confirms the old wp968 opaque-base workaround disables the first blendmap and
base blending. Adding the restored weighted layers on top of an unweighted base
does not implement OpenMW's weighted base plus additive layers. Fix this next;
terrain visual correctness, actors, hands, effects and full nearby correctness
are not accepted. The remaining exterior callback details identify
TransparentDepthBinCallback, DepthClearCallback and DebugCustomDraw.

The measured callback median is 29,819 microseconds under instrumented static
interpretation. Fog start changed to zero from WP1299's 1146.88, so this is not
a controlled weather/FPS comparison or a physical PS3 performance measurement.

Before the fix, `scripts/check-terrain-global-texture-wp1300.sh --expect-current-rejection`
passed all seven control cases: a two-texture terrain blend emitted one draw;
adding the view depth attribute at unit 15 rejects it with ExtraTextureUnit.
Publishing an explicit `ps3OpaqueDepthTextureUnit` integer did not then
change that rejection. Unknown material textures and malformed or mismatched
published units are also rejected.

Without the control option, the executable requires a valid published global
depth binding to leave the two material textures usable. Before the fix this
desired-behavior gate failed exactly that case (exit 1). The changed extractor
now passes all seven cases in normal mode, preserving source binding identity
and both selected material texture identities. The control option is historical,
not the acceptance mode for the changed renderer.

The PS3 source overlay publishes explicit unit metadata in
PerViewUniformStateUpdater::setDefaults. For the known terrain blend contract,
the extractor accepts exactly diffuse + blend + the declared global depth unit
when the global unit is 2–63. It leaves the OSG state unchanged and records only
the two sampled material units in the native draw. Unknown extra units, a
mismatched declaration or overlap with units 0/1 still fail. Other material
routes, sky/shadows and native raster checks are unchanged.

WP1299's detailed rejection budget was consumed in the cabin, so it did not
directly identify terrain bindings. The source and real host reproduction support
this candidate; the completed runtime verifies submission routing. Details start after the
first main-terrain frame. Up to eight new source/native mask records identify
normalization without claiming a successful GPU submission. The pass census
must show actual restored blend submissions and no extra-unit rejection afterward.

The existing full bridge regression also passes, including its 4,096 extraction
iterations. Both OsgRenderLeafBridge and OsgNativeWorldBridge pass syntax checks
with their configured PPU compiler commands. These are not PS3 FPS measurements.

Build entry: `scripts/build-openmw-terrain-global-depth-routing-wp1300.sh`.
Output: `artifacts/diagnostics/wp1300-terrain-global-depth-routing-nativepack-v1`,
raw `openmw-wp1300-v1-raw.elf`. The wrapper owns and restores the extra updater
source with SHA `0c4e1623c3fd207a726cfde8b715a72344aaa5ad4796ff917141b24a47415aee`;
audit its new UPDATER-SOURCE-RESTORATION-SHA256SUMS as well as the prior 13 checks.
The full build finished with four jobs; all 14 restoration checks pass.
Raw SHA: `7ed2d3b7f62b07ad81fd2b9f4ce0ae3c6781553036a580cd028724eadb4efc3f`;
OPD `281058`; EBOOT SHA:
`c7a4c287d6fc531d0096c79291fee9fb51748183137aadd64b62fcdbc33c81fd`.
Packaging verified zero inline savres branches and 585 linked imports.

Host executable: `/tmp/openmw-wp1300-terrain-global-texture` in Ubuntu-24.04.
The host script rebuilds small disposable executables in place. It does not
configure or mutate the PPU build, copy owner assets, or create a new game stage.
The 21 restored blend draws meet this scoped submission gate. Complete terrain
weighting and nearby objects/animation/performance remain broader gates.

## Runtime acceptance helper

After the ordinary WP1300 nearby runner finishes, run
`tools/analyze_terrain_depth_routing_wp1300.py --stage <stage> --evidence <runtime> --expected-eboot <actual-sha>`.
It revalidates the existing nearby capture audit and its input hashes, then requires
16 distinct main frames, 21 blend submissions in each, retained base/water/sky/other
categories, zero lowering skips, no new rejection count, no extra-unit rejection,
bounded valid source/native mask records, and rejection details from the main
terrain window. It writes a separate result without overwriting the capture audit.
Six focused tests pass, and the real WP1299 control is correctly rejected.
Its pass is still scoped to this material-routing fix; direct image review remains.

## Next callback source trail

The pinned TransparentDepthBinCallback already has a PS3 branch which bypasses
the unsupported GL FBO path and calls ordinary bin traversal once. However, the
native extractor rejects the callback before that branch can run because it differs
from the native root callback. A future explicit native traversal contract can
address this without permitting arbitrary custom callbacks. Ordinary alpha/material
support must also be checked after traversal becomes reachable.

DepthClearCallback is different: it handles first-person color rendering against
a proxy depth target and then a depth-only pass for postprocessing. NpcAnimation
assigns it to the first-person root using an override bin. It cannot be treated
as a plain traversal callback or simply removed without replacing its depth and
hand/weapon behavior. These are separate remaining nearby rendering requirements.
