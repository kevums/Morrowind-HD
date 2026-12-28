# WP1316: native particle snapshots

## Status

Host verification passes in `artifacts/wp1316-native-particles-host-v8.log`
(exec 42231, exit zero). Native V2 build (exec 36791) and finalization (exec 97587)
both completed with exit zero. All 39 protected inputs restored. The first
closed WP1316 street run reaches native particles, but one system is still
skipped after extraction: rendering acceptance fails. The original gates are
unchanged. The latest
hardware package remains WP1312 v2.37, with physical controller reconnection
confirmation still pending.

## Observed failure and change

The closed WP1315 street run reached transparent geometry but rejected a
`NifOsg::ParticleSystem` using `textures/tx_firealpha01.dds` in bin 10. Its draw
code generates geometry internally, while native extraction expects geometry
arrays. WP1316 gives the PS3 NifOsg class a particle snapshot provider base.
The desktop class continues to derive from osgParticle's original base.

NifOsg and osgParticle retain emitters, simulation, source quotas, sorting and
controllers. The provider reads particles under the existing OSG lock, records
draw-frame/delta bookkeeping and generates six vertices per visible quad.
It preserves billboard/fixed alignment, local/world scaling, independent particle
orientation, color multiplied by opacity, UV tiles and OSG's particle sequence.
QUAD and OSG's quad aliases are supported. LINE/POINT, shader-expanded arrays,
double-pass rendering and invalid/nonfinite state remain explicit rejections.

Each system owns reusable geometry and arrays. Capacity follows the live-particle
peak; it does not accumulate frames. Unchanged generated arrays retain their
modified counters, allowing a translated stereo eye with the same billboard
basis to reuse an upload. Rendering never advances simulation. An interrupted
generation discards its partial snapshot so recovery rebuilds correct primitive
counts and dirty stamps. This is host behavior verification, not PS3 frame-rate
or combined stereo/Move performance evidence.

Provider draws use the existing geometry, texture and finite shader validation.
Source alpha or SRC_ALPHA/ONE additive factors and depth state flow into native
world packets. Additive blending is admitted specifically for particle providers;
the existing rejection of unsupported ordinary additive materials remains.
NoSorter particles can inherit an already admitted parent bin. Unknown draw/bin
callbacks and unsupported environment routes still fail explicitly.

Nearby census output adds particle systems, empty systems and successful particle
submissions. Detailed rejection logging now budgets 32 distinct reason/drawable/
callback-type/bin identities instead of 32 repeated occurrences. The aggregate
rejection counters and acceptance requirements are unchanged.

## Verification

`scripts/check-native-particles-wp1316.sh` checks real osgParticle snapshots,
buffer reuse, stereo-eye behavior, alignment/scaling, UVs, opacity, filtering,
cloning and recovery after a finite-input overflow. Seven bridge variants cover
sorted/unsorted alpha/additive, empty, unsupported and invalid providers. Existing
ordinary-alpha invalid-state cases and all 29 terrain contract cases pass.
The original bridge from commit 49b09249 fails the new provider-routing test as
expected. The patched engine header compiles with its real PPU Ninja flags and
with host g++; the latter keeps the engine's unused-parameter warning policy.
The diagnostic policy test checks duplicate suppression, distinct failures, the
32-detail bound and reset. No native runtime success is claimed by these checks.

V1-V6 host attempts are retained: harness fixes included OSG array access,
multi-file patch framing, SDK/compiler selection and warnings; V5 also caught
a misplaced test edit, corrected before V6. V7 passed before native compilation.
Native V1 (exec 72929, exit one) then caught that the standalone RSX SDK lacks
`std::mutex`; this occurred before the OpenMW engine rebuild. All 19 protected
inputs restored and were independently rehashed in
`reports/renderer/wp1316-build-v1-restoration.json`. The detail budget now uses
a small atomic guard, with an added standalone RSX PPU compilation check. V8
passes the complete host suite and both toolchain checks. Native V2 completed
the RSX stage and all 285 engine build steps. Output:
`artifacts/diagnostics/wp1316-native-particles-nativepack-v2`; raw basename:
`openmw-wp1316-v2-raw.elf`. Host log:
`artifacts/wp1316-native-particles-build-v2.log`.

`tools/assess_native_particles_wp1316.py` reads a completed report from the
unchanged WP1315 street comparer. It verifies closed evidence identity, requires
particle counters in every main sample, consecutive successful submissions and
particles in the captured frame, and checks reached-system accounting and
post-run restoration. It records the resident delta separately and cannot
accept a failed inherited comparison. The old WP1315 evidence fails its particle
checks while restoration passes in
`artifacts/wp1316-old-particle-negative-control-v1.json`.

## Native build and runtime plan

`build-openmw-native-particles-wp1316.sh` wraps the cumulative WP1315 producer.
It pins and durably backs up the original particle header/source, applies the
PS3 overlay, rebuilds all class-layout consumers through Ninja, then restores
both inputs and records build/restoration hashes. The legacy standalone manifest
covered 19 inputs. The expanded V2 expectation in
`reports/renderer/wp1316-restoration-expected-v2.json` covers 39 temporary inputs:
it adds four DDS pins, three durable parked-source identities and 13 reversible
overlay files. Reverse/forward overlay application was verified in scratch,
including agreement with the two existing overlapping pins. Active inputs were
unchanged. The negative control correctly rejects the still-patched build state.
Finalization now verifies all 39 hashes before the existing particle/transparent
source and restoration/import/savres checks. All 39 inputs passed, the savres
branch count is zero, and all five import checks passed with 585 imports.
The executable identities are in `reports/renderer/wp1316-native-particles-build.json`.
Use one compiler job and run the selected RPCS3 only after the build
has ended; a prior concurrent run exhausted Windows commit and restarted WSL.

## Closed street runtime

`reports/runtime/wp1316-street-candidate-rpcs3-0001` completed via exec 17407
(outer collection exit zero; 320.289 seconds). The generic menu-action gate
remains false because this fixture does not perform that menu sequence.
The selected RPCS3 stopped and all four input/configuration identities restored.
Post-run checks passed for all 409 staged payloads and six owner content files.
The EBOOT is `4f48bddc6efcab8ee91efcb2f524aa1c84842b1aac81e2d9afeceaabab2a889c`.

The unchanged WP1315 street comparer passes all eight common checks and seven
of eight rendering checks. Terrain retains ten base/weighted passes and 29
blends; water retains one draw and sky three. The ordinary draw floor and
original remaining rejection counts pass. The **no lowering skips** check fails.
There are no fatal or CELL_ENOMEM lines. Main samples cover frames 184-199.

Samples 3-7 reach no particles. Samples 8-15 reach one system but submit none,
with exactly one downstream skip each. Samples 16-18 reach two systems and
successfully submit one, while that single skip remains. Neither unsupported
particle-system rejection nor empty-system counts appear. The eighth-main-frame
capture therefore has no successful particle submission. The particle assessment
correctly fails: no rendering or hardware baseline promotion is permitted by it.
See `reports/renderer/wp1316-transparent-street-comparison.json` and
`reports/renderer/wp1316-native-particles-street-assessment.json`.

The saved image was reviewed at
`artifacts/diagnostics/wp1316-street-candidate-readback.png`. It still shows an
isolated right-hand door without its surrounding building. Expanded rejection
details now identify the late missing-UV geometry as `Tri_Box02` (24 positions,
one primitive, bin 0, reason 13, four-shader program, 1x1 unnamed base image).
Its relationship to the missing building is not established. Bin 12's depth
callback and the existing DebugCustomDraw remain rejected.

Final residency is 108 in both control and candidate. Both retire one Imperial
Guard and clear native caches; the candidate clears 246 geometries and 127
textures at that event. First memory-blocked occupancy is 88 versus control 80.
Unpaused actor activity and different retirement timing prevent an isolated
performance claim. The closed analysis is
`reports/renderer/wp1316-particle-street-retirement-analysis.json`.

The remaining particle skip needs a targeted downstream diagnostic. The existing
first-terrain-skip record is limited to the first terrain frame, before this
system arrives, so it cannot identify this failure. Preserve all current gates,
the exact street fixture, mono 720p, balanced quality, far plane 4096 and disabled
distant terrain/object paging. First-person depth routing, other missing objects
and physical hardware performance remain unresolved.

## Exact unchanged-link control

`tools/reproduce_native_link_wp1316.py` V3 completed via exec 31535, exit zero.
It reconstructs two OSG archives in scratch using the preserved Geometry and DDS
members, substitutes the tested WP1312 SDL archive and reuses completed engine
objects. The resulting raw ELF is byte-identical to the full build:
`793049fd9ef1c3e88de4652d79d95248561af7b99f2125d68983dc362b9168dd`.
All 39 protected inputs and all explicit link inputs remained unchanged.
The duplicate 94,658,728-byte control ELF was removed after verification.
Small reconstructed OSG archives and the exact command remain in
`artifacts/diagnostics/wp1316-exact-native-relink-v3`; the report is
`reports/renderer/wp1316-exact-native-relink.json`.

V1 stopped on archive-byte mismatch before linking. Original archives contain
timestamps and uid/gid/mode metadata, so deterministic replacement need not
reproduce archive headers. The revised check requires identical ordered member
payloads except the two recorded candidate replacements, and still requires the
exact final ELF. V2 passed member checks but the PPU driver refused to start
without PSL1GHT. V3 explicitly matches the producer's PS3DEV/PSL1GHT selection.
Both failed attempts left authoritative inputs unchanged; their logs remain.

This proves only the unchanged link. Every affected source/header consumer must
still be recompiled under the correct cumulative input state for a new candidate;
it does not authorize skipping class-layout or template dependency rebuilds.
