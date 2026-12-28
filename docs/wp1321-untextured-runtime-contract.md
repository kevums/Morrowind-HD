# WP1321 - capture the rejected untextured material

The closed runtime capture identifies the missing-UV shader and actual material
state. Its only differences from the verified ordinary WorldLit source are four
conditionals disabling the diffuse sampler and UV varying. The two sampled debug
buffers have empty internal queues. Native admission is unchanged; untextured
geometry still needs implementation.

## Controlled native overlay

`build_census_overlay_wp1321.py` reconstructs the exact WP1319 executable from
the retained 16 replacement objects and original archives. It recompiles only
the census's single linked consumer, OsgNativeWorldBridge.cpp, verifies its
actual dependency closure, and verifies every replaced and unchanged archive
member. Fifteen unchanged WP1319 objects are reused. All original objects,
archives, Ninja files and protected inputs stay unchanged. Scratch archives
and the duplicate unchanged control ELF are removed after verification.

Control exec 14512 is terminal zero. The bridge object reproduces
`d2b2eedc14a53ec1ab7826a669c09462603804ba9b6e7e2d69b52654468e941b`;
the full raw executable reproduces WP1319's
`171b80aabb233ffdf7bf5c4ac0278a29523c75d07c6b0508a10b3093d55a98e1`.

Only OsgNearbyRenderCensus.hpp changes for the candidate. Eight existing pinned
headers enter that object's compiler dependency closure: seven OSG attribute
headers and the engine debug-draw header. A dependency-only preflight identifies
them; the real compilation verifies the resulting 368 paths. See
`reports/renderer/wp1321-census-source-manifest.json`.

Candidate exec 97576 and finalizer 78163 are terminal zero. The original native
compiler flags report eight enum/unsigned conditional warnings in diagnostic
printf arguments; no format or link errors occur. All 39 protected originals,
zero register-save branches and five import checks with 585 imports pass.
The new diagnostic markers are present in both raw and linked ELF files.

Native directory: `artifacts/diagnostics/wp1321-untextured-capture-nativepack-v1`.

- Raw ELF: `71f91a3f9870bc1ca667c7782e290d16479f7bbc76d528244f604a71527d442c`.
- Linked ELF: `3833175b299e73b4aab897b85cb6396d3a99aeb1bd551c6e2ef38041a0e17889`.
- EBOOT: `90551a80c4f324c1e4775e094c3734907f0e59ad0ccfef1cdef1a9fe1e6fe270`.

## Bounded diagnostic

Within the existing opt-in nearby census, the first rejected `Tri Box02` leaf
captures its resolved program, material, sampler state, up to 16 texture bytes,
and a bounded unambiguous parent chain. Raw shader sources and effective defines
are preserved separately, with per-payload hashes and a completion footer.
Capture permits at most eight stages and 1 MiB combined source/define data.
It uses the SDK-supported bounded unsigned format, not the unsupported C99
size format that caused WP1318's first capture failure.

The live program cache is untouched: this leaf is rejected before program
mapping. The host reconstructs its identity and then verifies it through actual
OSG Program/Shader objects and the production ProgramPermutationCache.
The runner's `-CaptureUntexturedShader` option collects the one exact guest file
after RPCS3 stops and restores pre-existing files. Two separate observations
inspect the actual alternating debug queues without changing their contents.

## Closed runtime and contract

Runtime exec 72828 is terminal zero after 319.591 seconds. The selected RPCS3
is stopped, all four configuration/input identities are restored, and the
temporary controller profile is removed. All 409 payload and six owner-file
identities pass the post-run audit. There are no fatal or CELL_ENOMEM lines.

Stage: `artifacts/diagnostics/wp1321-street-candidate-rpcs3-v1`.
Closed evidence: `reports/runtime/wp1321-street-candidate-rpcs3-0001`.
The original street, particle and additive-fog gates all pass in the 16 main
frames 180-195. The generic nested menu-action gate remains inapplicable to
this street fixture; outer collection/restoration succeeds.

At frame 193, the rejected shape's shader is:
`bb3a6146118341ad331946d657b8ade3224881c42371f3af3c4ad63311e37c29`.
All four stages are captured with empty effective defines. Two vertex and two
fragment `#if 1` branches become `#if 0`; every other source byte matches the
verified ordinary WorldLit program. The active fragment branch starts with
`vec4(1.0)` and retains the same material lighting, alpha and fog logic.
The actual host OSG mapper reproduces this hash and reports UnknownPermutation.
Cache reuse and an unreviewed-source rejection pass; host compile uses Werror.
Parser controls reproduce the known fire/smoke hashes and reject 12 damaged
or mismatched captures. Host exec 11806 is terminal zero.

The material is opaque with purple diffuse RGB approximately
`(0.545098, 0.192157, 0.517647)`, zero emission/specular, and color mode OFF.
Blending and alpha testing are disabled in the resolved mode stack. The 1x1
RGBA unsigned-byte placeholder is exactly `ffffffff`; no TexMat or TexGen
attribute is present. Missing depth/cull/front-face attributes are explicitly
marked absent: their zero sentinel fields are not resolved default values.
The live drawable has three parents, so the diagnostic stops at that branch
and does not claim a unique parent/model identity.

At frames 181 and 182, both debug buffers have zero queued shapes, zero line
vertices and zero indices in their one line primitive set. This proves those
two queues were empty at observation; it does not prove every future debug
draw will be empty.

Detailed source and joins:

- `reports/renderer/wp1321-untextured-shader-source.json`.
- `reports/renderer/wp1321-untextured-shader-difference.json`.
- `reports/renderer/wp1321-rejected-contracts-assessment.json`.
- `reports/renderer/wp1321-untextured-host-verification.json`.

## Next implementation and limits

Add the exact untextured shader contract with a constant white diffuse factor,
preserving material color, alpha, lighting and weather fog. Both the leaf
extractor and resource lowering currently reject absent UVs outside the sky
path, so they need corresponding guarded support along with the finite mapping.
Arbitrary unreviewed shaders and malformed textured geometry must remain rejected.
Remove the completed full-source capture when its diagnostic work is finished.

The eighth-frame image still shows the left building, terrain, three actors,
HUD and isolated right-hand door during streaming. A later capture is required
to establish settled visibility and actual flame/smoke appearance. The current
early capture is unchanged; a later observation can use a separate diagnostic
request while retaining the original comparison window.

Final residency is 88 versus the original control's 108. The candidate has no
actor-retirement/cache-clear event, while the control has one. AI is unpaused;
the timing window does not cover the last residency update. No isolated memory
or performance conclusion follows. First-person depth routing and physical
video/Move performance targets remain open. Distant terrain/object paging remain
disabled, and WP1312 v2.37 remains the hardware reconnect package.
