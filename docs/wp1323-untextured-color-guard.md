# WP1323 - preserve the untextured material color contract

WP1322 is committed as `2b2727c1`: all host pipeline/regression checks and all
16 native compilations plus the raw link passed, but the executable was not
finalized or run because review found an incomplete color contract.

This correction changes only OsgConstantDiffuse.hpp and OsgFiniteShaderSink.cpp
in the native source set. Untextured draws now require no vertex-color array.
The finite sink also requires the live `colorMode` uniform to be integer zero.
It resolves the current StateSet stack with the same OVERRIDE/PROTECTED rules
as the leaf extractor, so changes made after culling cannot leave the check
using an outdated uniform map. Missing, wrong-typed and nonzero uniforms remain
incompatible draws. The existing material mode OFF check is retained.

The captured GLSL chooses material colors when `colorMode` is zero, while the
native WorldLit vertex shader multiplies material lighting and alpha by vertex
color. The missing-color lowering path supplies white. Those two conditions
therefore preserve the captured shader's material/alpha behavior. The pinned
NIF loader disables color mode when vertex colors are absent; ShaderVisitor
maps material OFF to zero and publishes the uniform. The closed runtime below
confirms that this guarded path submits the actual observed shape.

The combined host pipeline adds negative cases for color arrays, absent,
mistyped and nonzero color modes, inconsistent material mode, and inherited
override/protection changes after the StateSets have already been pushed.
It also verifies that a protected zero can override a conflicting parent and
that normal extraction recovers afterward. The same source-capture, geometry,
resource cache, texture mutation and existing resource/lifetime checks remain.

Host attempt 94335 failed because the test used a nonexistent StateSet setter;
it was corrected to the actual addUniform API. Attempt 61109 exposed the pinned
OSG version's non-const StateSet-stack accessor; the read-only resolver now takes
the same non-const State reference as the existing extractor. Host exec 67935
is terminal zero in `wp1323-untextured-host-pipeline-v3`; the new color cases
and the full prior pipeline/resource regressions pass with Werror. Renderer
regression exec 57354 also passes the leaf, terrain, mapper and additive-fog
checks. Negative-control exec 28451 links the new test against the retained
WP1322 objects: it fails exactly at the vertex-color rejection, as expected,
while its input hashes remain unchanged. The outer control check is terminal
zero. See `reports/renderer/wp1323-color-guard-host-verification.json`.

Native overlay exec 87735 is terminal zero in `wp1323-color-guard-nativepack-v1`.
It verifies the completed
WP1322 raw executable, original object/link controls, all 16 candidate object
identities and actual compiler dependencies. Only four native consumers include
the two changed inputs: finite sink, native resource sink, leaf extractor and
resource lowering. It recompiles those with pinned preflights and reuses the
other 12 objects, avoiding another full build. Shared layouts, shader binaries,
render budgets, stereo routing and cache lifetimes are unchanged.

All four native preflights/compilations and final link/input checks pass.
Raw ELF: `021aee972403caf97e77a3eb6a507dc30820dcce70d6254273a8d85d4c31c278`.
Finalizer exec 26790 is terminal zero: all 39 originals, zero remaining savres
branches and all five import checks (585 imports) pass. EBOOT is 18,560,016
bytes, SHA `30d1607fd92d1cb8955283597672bcba43c708f88fdc3bf9385f62c9921c48f1`.

Runtime exec 23596 is terminal zero after 316.433 seconds, using the unchanged street fixture in
`reports/runtime/wp1323-street-candidate-rpcs3-0001`, from stage
`artifacts/diagnostics/wp1323-street-candidate-rpcs3-v1`. Selected RPCS3 is
stopped; all configuration/input identities are restored and its temporary
profile removed. All 409 payloads and six owner files pass the post-run audit.
No fatal or CELL_ENOMEM lines occur. The generic nested menu-action gate is
inapplicable to this street run; outer collection/restoration succeeds.

The 16 main frames are 188-203. At frames 201, 202 and 203 the same Tri_Box02
drawable submits one native draw, with the captured untextured hash, 24 vertices,
36 indices, no UV array and zero resource skips. Passing the actual finite sink
also establishes that its live color guard succeeded. No missing-UV rejection
remains. All sampled lowering skips are zero.

## Explicit rejection transition

The original comparison passes all eight fixture/restoration checks and seven
render checks, but its exact rejection-count gate expects the missing-UV draw
to remain rejected in the last three samples. That raw failed result is retained
as `wp1323-transparent-street-comparison.json`.

`compare_untextured_street_wp1323.py` derives a separate comparison. Every
removed reason-13 count must match one exact native Tri_Box02 submission in the
corresponding main frame. All other counts and all seven other render gates
remain exact. The original WP1315 control exhausted its old detailed-log cap
before this late shape, so the comparator also requires the closed WP1321
identity control: all its original gates and per-frame rejection counts match,
and its source capture identifies this shape and shader. This preserves the
evidence chain without claiming an unavailable WP1315 leaf identity.

The derived comparison passes all three replacements. A committed-data test
rejects 12 malformed transitions, including missing/wrong shader proof, skipped
draws, wrong geometry, wrong/duplicate frames and unrelated rejection changes.
All eight particle gates, 11 additive-fog gates and six untextured gates pass
against that explicit comparison. The original failed gate and source-report
hashes remain visible in the derived report.

## Visual and performance limits

The viewed eighth-frame readback (frame 195) still shows the left building,
terrain, three actors, sky and HUD, with an isolated right-hand door. It precedes
the first untextured submission at frame 201. It cannot establish the new shape's
appearance or settled building visibility. Flame/smoke appearance also remains
unproven by that image.

Final residency is 108, matching the original control. Both runs contain one
actor retirement/cache-clear event; the first blocked residency differs by eight.
The timing samples precede retirement, so no isolated performance improvement
or physical PS3 frame rate follows. A later scene capture and first-person depth
routing remain next. Distant paging stays off; WP1312 v2.37 remains the hardware
reconnect package. This checkpoint accepts sampled untextured native submission,
not completion of all nearby rendering or the full port.
