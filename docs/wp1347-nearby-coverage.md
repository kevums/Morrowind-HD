# WP1347: nearby reference coverage and frame cost

WP1346 frees 6 MiB of initial physics memory, and the fixture reaches 128
residents without memory-blocked activation. The existing stationary target is
124; loading crosses it in a batch of eight and then stops. The 1,721 dormant
registry entries are not equivalent to missing visible objects, because many
lie outside the eligible nearby area.

This diagnostic observes the real registry once after that target is reached.
It uses the existing eligibility predicate, separates inactive/deleted/disabled
records, counts eligible and radius-bounded references by native record type,
and reports the nearest sixteen eligible dormant references. Distances are
planar reference-origin distances, matching the current loading policy; bounds,
view-frustum visibility and occlusion are not inferred. No object, distance,
quality, memory floor, controller, collision or rendering policy changes.

The fixed-storage census host test passes ordered-nearest selection against a
full sort, ties, more entries than detail capacity, all exclusion cases, exact
radius boundaries, invalid positions and zero detail capacity. Aggregate counts
remain complete when the sixteen detailed entries fill. Host tool session 87224
finishes with exit 0. Its four outputs and compiler-generated dependency closure
are frozen in the source manifest.

A fresh WP1346 native audit (tool session 15757, exit 0) verifies 2,601 files
before building. The original production scene consumer reproduces exactly and
the candidate compiles. Build session 69026 and finalization/audit session 14285
finish with exit 0. The audit verifies 2,627 files, 585 imports and zero inline
savres branches. All 33 other game
objects, including the collision-pool and global-map fixes, are retained. The
new scene object extends protection from 44 to 45 originals; this is a diagnostic
build, not a new production baseline.

Native root: `artifacts/diagnostics/wp1347-nearby-coverage-nativepack-v1`.
Identity SHA:
`f318237763ec19b7f028004c7e1bca2a8f8fea354db48e70ee6b3b2228493770`.
Raw ELF SHA:
`45937f50b02d0d0a2b4a997fce7cd9b6eb9410539f776e8d5ea75f8bf2b90c3c`.
Linked ELF SHA:
`466a370193fb0bbbf9dd5df4eff610fec053e03d5757e2a4a624891b0e22f67e`.
EBOOT SHA:
`3c19817831561652cc42656f7aec1f8adb2e355a2023db084e6e5e7d8e846fc9`.

The staged 411-file fixture differs from WP1346 only in EBOOT. Shared RPCS3 tool
session 80914, runner 16124, finishes with exit 0. The emulator stops, input and
configuration are restored, the temporary controller/profile is removed, all
411 payloads and six owner files pass audit, and the lease releases. MAG is
notified. CLOSED evidence is `reports/runtime/wp1347-nearby-coverage-rpcs3-0001`.

## Existing closed WP1346 frame evidence

The analysis reconstructs non-overlapping CPU intervals from the existing
engine, renderer and leaf scopes. All 256 partitions join exactly; removing
four framebuffer capture frames leaves 252 ordinary samples. Their render
shares include 19.64% viewer work outside named scopes, 16.91% bindings, 16.56%
lighting and 14.47% resource work outside geometry/texture cache preparation.
Viewer unattributed work is not a pure culling measurement. These proportions
include interpreter, scheduler and instrumentation overhead and do not measure
GPU execution or physical PS3 FPS.

The nineteen sampled primary passes contain 150-240 submissions, 43,597-49,932
source triangles, and 1-8 repeated fingerprints, without fingerprint overflow.
All sampled passes are mono: no left/right eye routes occur. Each has 15 terrain
base draws, 44 terrain blend draws, one water draw and three sky draws. This
neither proves global absence of overdraw nor licenses removal of repeated
fingerprints, since shared meshes and material passes can be valid.

See `reports/renderer/wp1347-wp1346-frame-cost.json`. Production stays WP1346;
hardware stays WP1343 v2.38.

## Accepted coverage evidence

The 329.845-second run has zero fatal/ENOMEM lines, all 11 scene and four hand
gates, all 256 timing partitions, and three inspected images. The first and
third images show two full actors. The second shows one full actor and one
partial actor at the left edge. Buildings, ground, smoke and HUD remain in all
three; hand/dagger are visible in images 2-3. The inherited generic menu-action
gate remains false as in the baseline; separate nearby scene/hand gates pass,
and original runtime results are preserved.

The one coverage snapshot occurs at frame 237, player (-11300, -70950, 217).
It enumerates all 1,849 registry entries: 128 resident, 22 disabled, and 1,699
enabled dormant. No entry is inactive, deleted, or position-invalid at that
point. All 128 residents are eligible. Of the enabled dormant entries, **57 are
eligible under the current policy**, including **14 within the 2,048-unit near
radius**. Another 22 dormant entries are geographically within the 3,072-unit
activation radius but excluded by its far-content type restrictions.

| Reference type | Resident | Eligible dormant | Dormant within near radius |
| --- | ---: | ---: | ---: |
| NPC | 6 | 0 | 0 |
| Creature | 0 | 0 | 0 |
| Door | 12 | 7 | 2 |
| Static | 93 | 46 | 8 |
| Activator | 5 | 2 | 2 |
| Container | 7 | 0 | 0 |
| Light | 5 | 2 | 2 |
| Other | 0 | 0 | 0 |

The nearest unloaded reference is `active_chimney_smoke02` at 1,778.790 units.
The fourteen near-radius omissions also include a boat sound emitter, two
lantern hooks, two lanterns, a dock piling, doorframe, platform, balcony, gate,
window, rock and balcony door. The last of these is 2,017.251 units away. These
are actual enabled dormant registry entries; their reference origins do not
establish screen visibility, object extents or occlusion.

The observer takes 4,819 us once and leaves allocated heap unchanged at
144,096,576 bytes. The final activation record still has 128 residents and no
memory block, with 13,475,840 bytes available. The collision-pool marker and
all loading-policy fields match WP1346 exactly.

After excluding four framebuffer capture frames and the observation's reported
frame/next frame, 250 candidate timing samples remain. Their median engine
interval is 212.095 ms versus WP1346's 194.984 ms over 252 ordinary samples.
Actor activity and interpreter timing differ; the one-time observation is
excluded and no speedup or isolated steady-state regression is established.
Render shares remain similar: bindings 16.96%, lighting 16.50%, resource work
outside cache preparation 14.34%, and viewer unattributed work 19.98%.

Next finish eligible near-radius realization after the stationary target,
preserving the existing 8 MiB memory floor and eight-per-update budget. Keep
the far-content target intact and measure the incremental render cost before
accepting that change. Do not indiscriminately activate all 57 eligible entries
or all 1,721 raw dormant entries. Draw-state binding/lighting cost remains a
separate measured optimization target. This diagnostic does not prove complete
nearby rendering or advance the production/hardware baseline. See
`reports/renderer/wp1347-nearby-coverage-assessment.json` and
`reports/renderer/wp1347-runtime-review.json`.

## Draw-state optimization constraint

The current `resolvedUniform` in `OsgRenderLeafBridge.cpp` scans live StateSet
uniform lists and preserves ON/OVERRIDE/PROTECTED precedence. WP1339 reduced
query-string reconstruction but did not cache resolved uniform pointers. The
existing real OSG test intentionally replaces, removes and changes uniform
types while StateSets remain pushed; that behavior must survive future work.

The pinned OSG `State` header exposes `getUniformMap()` (line 1071), and
`pushUniformList` (line 1472) stores resolved pointer/override pairs in
`uniformVec`. That push-time structure alone is not a substitute for the
resolver's live-list semantics after replacement/removal. A direct switch
requires stronger mutation handling and real OSG comparison evidence. Consider
bounded query batching within one unchanged leaf-state interval instead of
caching values across arbitrary StateSet edits. No resolver change is included
in WP1347.
