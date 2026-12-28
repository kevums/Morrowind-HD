# WP1301: Restore the first terrain layer's weight

**Result: candidate rejected.** RPCS3 completed, but the terrain capture is dark
and largely untextured. The weighted routing audit also fails: the first sampled
main frame is incomplete. Do not promote this build or relax the failed checks.
Report: `reports/renderer/wp1301-weighted-terrain-base.json`.

WP1300 restores the 21 additional terrain blend submissions in the nearby coast
fixture, but the inherited wp968 workaround still draws the first texture at
full strength. The original material uses SRC_ALPHA/ZERO for the first layer
and SRC_ALPHA/ONE for subsequent layers. With weights summing to one, this
composes one terrain color and one fog contribution. An unweighted base plus
the other weighted layers overcounts both.

The WP1301 source overlay retires that opaque-base override even when its old
sentinel exists in the installed stage. It retains the original blendmap,
BlendFuncFirst and LEQUAL state and labels the first layer explicitly. The
extractor uses the existing finite two-texture terrain material contract,
including WP1300's declared global-depth routing, while retaining TerrainBase
accounting. It requires SRC_ALPHA/ZERO for both RGB and alpha, depth testing,
depth writing and LEQUAL. Subsequent layers retain additive/EQUAL state.

The native sink accepts that specific base route using the existing TerrainBlend
shader, preserves both texture resources and texture matrices, and emits a new
WeightedReplace raster mode. The RSX backend selects destination factor ZERO
for this mode and ONE for later additive layers. No new shader microcode, terrain
pass, distance increase or fog change is introduced. The ordinary single-texture
base shader remains for unweighted materials and rejects WeightedReplace.

The bounded census adds terrain_weighted_base, a subset of terrain_base counted
only after an actual native submission. For this unchanged coast fixture, require
ten weighted base draws and 21 other terrain layers in every one of 16 primary
samples. The separate audit is:

    python tools/analyze_terrain_depth_routing_wp1300.py --weighted-base --stage <stage> --evidence <evidence> --expected-eboot <actual-sha>

It reads wp1301-nearby-result.json, revalidates its hashes and checks, and writes
wp1301-terrain-routing-result.json without overwriting prior evidence. Four new
tests cover missing/partial/extra weighted bases and invalid source composition.
The six WP1300 audit tests still pass; real WP1300 evidence fails the two new
weighted-base requirements as expected.

Fourteen real extractor cases pass, including wrong destination factors,
mismatched alpha, wrong depth, missing declarations and unknown material units.
The existing full extraction regression and resource-lowering regression pass.
Lowering tests verify resource reuse, the actual packet's matrices/raster state,
base versus blend counters, and rejection of invalid routes/resources/shaders.
The first host build exposed an existing host-only unused timing snapshot;
its declaration is now inside the PS3 guard matching its uses, with no change
to PS3 behavior. The retry passes the host regressions and three OSG PPU syntax
checks. The RSX command lookup initially failed on its quoted source path; it
now tokenizes before matching and independently passes the configured RSX PPU
syntax check. Logs: artifacts/wp1301-host-checks.log and artifacts/wp1301-rsx-syntax.log.
All four changed PPU units compile in syntax-only mode; no objects are written.

Build entry: scripts/build-openmw-weighted-terrain-base-wp1301.sh. It wraps the
cumulative WP1300 producer and additionally owns/restores terrain/material.cpp,
whose pinned SHA is 92e0c54acb2b1c48ee38109b6301b9372d30c957a32641ff1f607b745c371efa.
Audit TERRAIN-SOURCE-RESTORATION-SHA256SUMS plus the prior 14 restorations.
Output: artifacts/diagnostics/wp1301-weighted-terrain-base-nativepack-v1;
raw name: openmw-wp1301-v1-raw.elf. Use actual linked-image hashes for packaging.

The 238-step full build finished, all 15 restorations passed, and packaging
verified zero inline savres branches and 585 imports. Raw SHA
cb662d694e9a760b3326903b2cdff6f12bbf15944e4aa63a391c6183214a79c9;
OPD 281040; EBOOT SHA
030568d046e0ad3a8b5d7d11621cfc4d6a228652edc96d5061569956dc5585dd.
The coast stage verifies all 409 payloads after the run. RPCS3 session 3025 is
finished; evidence is reports/runtime/wp1301-weighted-terrain-base-rpcs3-0001.
All 34 general nearby/capture checks pass. The run lasted 319.425 seconds with
94 exterior updates over 188.731204 seconds, minimum available memory 20,750,336
bytes and no reported faults. The pregame record was restored. The generic
final session-summary failure remains recorded separately.

The strict weighted audit fails four checks. Frame 254 has six weighted base
draws, no later terrain layers and one lowering skip (a SinkRejected summary).
The following 15 frames, 255–269, each have ten weighted base draws plus 21 later
layers and no skips. Those later samples do not excuse the first sample or
establish correct pixel output. Frame 261 was captured after eight main terrain
frames, with the full expected terrain submission counts already present.

Direct review of artifacts/diagnostics/wp1301-nearby-readback.png shows dark or
black terrain silhouettes with a fog gradient, lacking the diffuse ground
textures visible in WP1300. Nearby rock, water, platform/rails, sky and fixed HUD
remain visible. PPM SHA:
76075b13c356e25c964827157003c9e14dafe46911808e13106519ce6cbae524.

Next trace blend-map data, native sampling and fragment/raster behavior. Pinned
ESM terrain storage initializes vertex alpha to 255. The CPU Alpha8 conversion
preserves its byte as ARGB alpha. The compiled terrain_blend.fpo.dump assigns
diffuseMap to sampler 0 and blendMap to sampler 1 and multiplies blend-map alpha
by primary-color alpha. These source/compiler observations do not prove actual
runtime values or GPU output. Do not infer the cause from submission counts.
Treat initial-frame readiness separately without retrospectively changing this
failed audit. No new runtime or build remains active.
Nearby actors, first-person depth behavior, effects and frame cost
are still separate unfinished requirements. Do not promote this as complete
terrain rendering or infer PS3 FPS from static-interpreter diagnostics.
