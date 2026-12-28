# WP1322 - untextured WorldLit geometry

The captured untextured mesh now has an explicit path through leaf extraction,
finite shader mapping, geometry lowering and the resident cache. Host tests
pass using the actual WP1321 shader sources and observed material. All 16 native
consumers compile and link; runtime acceptance awaits the color guard below.

## Rendering contract

The exact program `bb3a6146118341ad331946d657b8ade3224881c42371f3af3c4ad63311e37c29`
maps to WorldLit. WP1321 established that its active fragment starts with
`vec4(1.0)` and keeps the ordinary material, lighting, alpha and linear weather
fog logic. The native shader obtains this factor from the existing white 1x1
RGBA texture. Source GL_CLAMP becomes native edge clamping, so a zero UV cannot
sample a dark border. No new shader binary, material override or global texture
mutation is introduced.

The extractor allows a missing-UV resource candidate only for ordinary geometry
with that white image, safe wrap modes and no TexMat/TexGen attribute. The finite
sink then checks the exact program, opaque ordinary route, absent UVs, material
color mode OFF, identity texture matrix and white RGBA input. Only that sink
sets `ResolvedDraw::constantWhiteDiffuse`, on a local copy of the draw. A known
textured shader with missing UVs remains incompatible, and unknown shaders
remain unknown. An upstream caller cannot supply the trusted marker.

Resource lowering and the native resource sink independently recheck the marked
draw's input contract, including before a geometry cache hit. Synthetic native
UVs are zero and the existing missing-color path supplies white vertex color.
Material colors, normals, lights, depth, blending and fog follow their existing
paths. The ordinary textured path does not run the white-image check during
extraction. Cache limits and GPU resource lifetime rules are unchanged.

The completed WP1321 full shader/material capture is removed from the census.
A replacement observation is limited to four main-scene, missing-UV results
after terrain is present, within the existing opt-in census. It records the
actual finite mapping and downstream native submission count. The original
16-frame comparison window and eighth-frame screenshot remain unchanged.

## Host validation

Pipeline exec 24523 and renderer regression exec 94905 are terminal zero. All
compilation uses Werror. The pipeline test constructs actual OSG program,
geometry, state graph and render leaf objects, runs the production extractor,
finite sink and native resource sink, and inspects the backend's uploaded
geometry, texture and packet. It checks the captured material RGBA, weather
fog, opaque depth/blend state and resident front-cache reuse.

Negative cases cover a known textured shader without UVs, changed cached RGB
and alpha, border wrapping, TexMat/TexGen, an unreviewed shader, a spoofed marker,
and standalone lowering of an unverified candidate. Valid textured and
untextured draws still submit after these cases. Existing resource/lifetime,
leaf extraction, terrain global-texture and program-mapping tests pass, along
with the actual fire/smoke mapper and additive-fog fragment-key checks.

The broader strict build exposed a missing historical particle rejection name.
OsgLiveCullCapture now names it and the new `IncompatibleDraw` status. That
recorder source is a host-only change; it is not in the native linked objects.
The initial include-path/guard and enum-label build failures are recorded in
`reports/renderer/wp1322-untextured-host-verification.json`.

The runtime assessor's negative control uses the real closed WP1321 evidence.
It rejects that run because there is no WP1322 native submission observation
and the missing-UV rejection is still present. Rejection identity comes from
the detailed leaf records, not the aggregate rejection counters.

## Native scope and remaining evidence

Review during the native build found a remaining contract gap. The captured
GLSL uses the `colorMode` uniform to select material versus vertex colors;
the native WorldLit vertex shader multiplies material lighting by vertex color.
The observed shape has no color array, but the current helper does not yet
require that. Before any runtime acceptance, require absent vertex colors and
resolve the actual `colorMode` uniform as integer zero using the same live
StateSet override/protection rules as the extractor. Add negative cases for
color arrays, missing/wrong/nonzero uniforms and inherited overrides.

The pinned NIF loader explicitly disables material color mode when vertex
colors are absent (`components/nifosg/nifloader.cpp`, around line 1600), and
ShaderVisitor maps material OFF to zero and publishes `colorMode` (around
lines 515 and 651). That supports the proposed contract; WP1321 did not capture
the uniform value itself. Do not finalize or run the v1 native executable as
an accepted candidate before closing this gap. All active build inputs are
kept unchanged through terminal build completion.

The new draw field requires every linked consumer to be rebuilt. Dependency
inspection finds the same 16 reviewed native units: 11 engine and five runtime
units, plus three excluded unlinked probes. The build tool reconstructs the
WP1319 control from its verified retained objects, requires the exact raw ELF,
then compiles all 16 candidate units in isolation. Dependency-only preflights
must match actual compiler dependencies and use only pinned inputs. Original
objects, archives and all 39 protected inputs are retained. Temporary archives
and the duplicate control executable are removed after successful verification.

Source manifest: `reports/renderer/wp1322-untextured-source-manifest.json`.
Native exec 15464 is terminal zero. The raw control reproduces WP1319 exactly;
all 16 actual dependency preflights and compilations, final link and input audit
pass with no reported compiler warnings. The 94,724,520-byte raw ELF is
`82041d96226751fb635a0e74dfe835c2670e326a85684b1307b88dd47932398e`, in
`artifacts/diagnostics/wp1322-untextured-nativepack-v1`. Temporary archives and
the duplicate control ELF have been removed. All 39 protected originals pass.
No WP1322 executable has been finalized, runtime-accepted or promoted.

Untextured submission does not establish settled scene visibility, particle
appearance, first-person depth routing, or physical PS3 frame-rate targets.
Distant terrain/object paging remain disabled. WP1312 v2.37 remains the hardware
controller-reconnect package, with physical reconnect confirmation pending.
