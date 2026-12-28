# Nearby rendering baseline

Owner priority, 2026-09-04: make the ordinary nearby scene work and measure its
frame cost before improving distant land. A short draw distance with fog, similar
to the original Xbox presentation, is acceptable when needed to protect frame
time. The final game still needs all requested display and input modes.

The owner explicitly confirmed **wp1444-v2.71-traversal-r6** on 2026-09-28
as the best working, authoritative baseline for all future development.
Use [the baseline record](current-baseline.md) and its exact original executable
for future comparisons. It retains WP1441 UI/loading work and exterior
streaming, the 2048-6144 distance control, corrected fog and water ordering.
The later UI/recovery merge is excluded. Frame-packed 3D prevents boot on
original r6 and remains open; 720p 2D is the working reference. See
[full baseline delivery](wp1444-r6-standalone-baseline.md).
Earlier checkpoints are historical.

Earlier hardware delivery [WP1362 v2.40](wp1362-hardware-check.md) carried
WP1350 plus the menu, global-map and OSK corrections, a fresh menu-first
profile and isolated legacy triggers. All 36 RPCS3 menu/reconnect/isolation
checks, 43 ordinary name-entry/capture checks and the final package audit pass.
The owner reports good loaded-game FPS on preceding WP1353 hardware; WP1362
hardware performance and timeout recovery remain unverified. Older statements
below record their original checkpoint.

## Historical follow-up: menus, maps and ordinary New Game

The owner reports good loaded-game FPS on WP1353 hardware. WP1356 fixes
ordinary controller name entry; WP1358 verifies the visible prison ship, but
full chargen remains open. WP1359 removes measured menu cache thrashing
(534 to 34 geometry uploads, zero capacity evictions); menu CPU submission
falls about 10% in RPCS3 without a whole-frame or hardware speedup claim.
WP1360 restores visible global-map terrain/coastline/player marker. Local
maps and new exploration still need a native offscreen producer. WP1361's
conservative offscreen UI clipping passes native and CLOSED runtime checks:
356 offscreen batches skipped, 68.49% lower menu UI submission time, unchanged
gameplay UI counts and visible global Map. WP1362 combines these objects
with the accepted keyboard SDL fix. It is packaged and verified as the current
hardware update; production-source baseline remains WP1350. See
[current handoff](current-handoff.md) and their individual work-package docs.

## Prior diagnostic: WP1352 bounds the rig cost

Rig culling accounts for 6.05% of measured culling time; its skinning loop
accounts for 4.16%. The other 93.95% is the next performance target. All scene,
hand, near-set and restoration gates pass, but the view aims higher than in
WP1351 and late terrain counts differ. Establish a repeatable actual camera
pose before attributing cross-run timing changes. The within-run partition
is valid; no speedup is claimed. Production remains WP1350 and hardware
WP1353 v2.39. See [WP1352 evidence and limits](wp1352-rig-work-timing.md).

## Prior diagnostic: WP1351 locates viewer cost

The existing OSG camera statistics divide the unmeasured viewer interval:
88.66% cull traversal, 9.25% draw work outside native callbacks, and 2.08%
remaining viewer bookkeeping/publication. Culling has a 22.439 ms median in
this emulator run and accounts for 19.82% of measured rendering CPU time.
All 256 samples are current-frame, single-threaded and restored; 250 ordinary
frames reconstruct the previous remainder exactly.

All scene/hand, coverage, loading and restoration gates pass, with three
inspected images and no fatal/ENOMEM lines. This is diagnostic-only: production
remains WP1350 and hardware WP1343 v2.38. WP1352 measures CPU skinning within
`SceneUtil::RigGeometry::cull`; generic traversal and bin setup remain targets.
See [WP1351 evidence and limits](wp1351-viewer-traversal-stats.md).

## Historical baseline: WP1350 prepares uniform names

WP1350 initializes eighteen immutable query names on first use and reuses them
at the production call sites. Live uniform values/pointers remain uncached.
Real-OSG tests pass all 4,096 inheritance combinations and all live-edit,
replacement, removal and type checks; warm prepared-name lookup allocates zero
strings. The exact WP1349 renderer object reproduces before the new build.

The CLOSED town run and three inspected captures preserve all 142 residents,
zero near omissions, loading updates, scene/hand gates and payload/input state.
Per-entry binding CPU cost is 18.20% lower; lighting is 3.83% lower. The ordinary
engine median changes only from 166.805 to 165.451 ms. Different actor work and
host scheduling prevent an isolated whole-frame or physical FPS claim.

Continue from WP1350's 34 objects, seven applied source copies and 45 protected
originals. Its native audit verifies 2,945 files. Hardware remains WP1343 v2.38.
WP1351 above partitions the remaining viewer-rendering block while preserving
the near set. Add explicit creature/enemy visibility
evidence before claiming full nearby parity. Keep distant land disabled.
See [WP1350 implementation and evidence](wp1350-prepared-uniform-names.md).

## Previous baseline: WP1349 bounds idle scans

WP1349 resets the existing 0.25-second timer when stationary loading is idle.
The near set and all loading guards from WP1348 remain: 142 residents, zero
near omissions, unchanged activation IDs/update fields and no memory blocks.
Host tests compile the actual time gate and idle branches; at a simulated
60 calls/second, idle scans fall from 586 to 40 over ten seconds. New enabled
near references, memory recovery and active-work timing remain covered.

The CLOSED RPCS3 run passes scene/hand gates, 256 timing partitions and three
inspected captures without fatal/ENOMEM lines. All payload/input restoration
checks pass. In 218 settled measurements per run, mean world CPU cost falls
from 2.033 to 1.295 ms (36.27%). This is about 0.737 ms per sampled frame;
physical FPS and an isolated whole-frame speedup remain unproven.

WP1349 retained 34 controlled objects, seven
applied source copies and 45 protected originals. Its native audit verifies
2,661 files. WP1350 above completes the prepared-name continuation while
retaining this cadence and live StateSet semantics.
See [WP1349 implementation and evidence](wp1349-idle-residency-cadence.md).

## Previous baseline: WP1348 completes the near set

WP1348 fixes the fourteen near references left dormant after the stationary
loading target. Both north and southeast views load exactly those additions
in batches of eight and six, ending at 142 residents / zero near omissions.
The 43 eligible far omissions remain dormant. Memory floors, update budget,
near-first ordering, distances and legacy movement/rebalance rules are retained.

Two CLOSED RPCS3 runs, six inspected images, all scene/hand gates, 256 timing
partitions per run and full payload/input restoration pass without fatal or
ENOMEM lines. The southeast view shows buildings, water, smoke and actors;
walls still obscure several additions. This verifies near-reference completion
for the fixture, not full nearby parity or every object's pixels.

Preserve all 34 controlled objects, seven applied engine source copies and
45 protected originals. The native audit verifies 2,630 files. The accepted
native identity is `ff2cb003d2d1d73208c91ff3973ecbe3e62ee7753b4e229c48533e0e0281fe03`.
Hardware remains WP1343 v2.38. The north-view median engine interval is
174.679 ms; different actor activity and host conditions prevent an isolated
speedup claim. World scanning rises from about 0.3 to 1.7 ms. WP1349 above bounds idle
scans to the existing 0.25-second cadence. Next reduce measured binding/lighting
preparation while retaining live uniform edits. Distant terrain stays disabled.
See [WP1348 implementation and validation](wp1348-stationary-near-completion.md).

## Previous baseline: WP1346 reduces initial collision pools

WP1346 retains all 33 WP1342 game objects and adds one controlled physics
consumer. Both Bullet pools start with 512 entries while their existing heap
overflow remains enabled. Real Bullet host checks compare 2,560 contacts,
68 ray/sweep queries, re-contact, overflow and release without tracked leaks.
Native verification covers 2,601 files, all 44 protected originals, 585 imports
and zero savres branches. Preserve all 34 objects and six applied source copies
in future builds.

All pre-physics startup measurements match the unchanged WP1345 fixture.
Physics construction then saves exactly 6 MiB of kernel usage. The closed
327.380-second run reaches 128 residents with no memory-blocked activation
records, versus 95 residents and 496 blocked records before. The same target
of 124 is crossed by an eight-object batch; the dormant total does not measure
missing visible objects. All scene/hand gates, 256 timing partitions, three
inspected captures, and payload/owner restoration pass with zero fatal/ENOMEM.

Median sampled engine time stays broadly similar, 197.028 to 195.458 ms in
RPCS3's static interpreter. This is a memory and residency improvement; hardware
FPS remains unproven. Next count eligible nearby references still dormant and
partition rendering cost per object/pass before increasing residency targets
or enabling distant land. Hardware remains WP1343 v2.38.
See [WP1346 collision-pool validation](wp1346-collision-pools.md).

WP1347's diagnostic now counts the live coverage gap: 57 eligible references
remain dormant at 128 residents, including 14 within the 2,048-unit near radius.
Those fourteen are statics, doors, lights and activators; no eligible near NPCs
or creatures are missing at the sampled point. The nearest omission is about
1,779 units away. All native, scene/hand, capture and restoration checks pass;
the one 4.819-ms census leaves heap allocation unchanged. Production stays
WP1346 and hardware stays WP1343 v2.38.

WP1348 above completes the near set while preserving the memory floor,
per-update budget and far-content target, and measures its added frame cost.
Draw preparation remains costly: bindings and lighting account for roughly
one third of measured rendering time. Reference distances do not prove visual
coverage, and repeated fingerprints do not prove redundant draws.
See [WP1347 live-reference evidence](wp1347-nearby-coverage.md).

## Previous baseline: WP1342 removes transient map-copy buffers

WP1342 preserves all 32 controlled WP1339 objects and adds a verified global-map
copy replacement. The original global-map object reproduces exactly. Host tests
match real OSG pixels across 384 padded/offset layouts and remove two large
temporary allocations. Native `GlobalMap::copyResult` confirms the 756x846 RGBA
copy takes 4.97 ms with no conversion buffers; the complete update phase falls
from 768.545 to 8.422 ms. The closed run has zero allocation failures/fatal lines,
all scene/hand gates pass, 256 timing partitions pass and three captures are
reviewed. No steady-state or hardware FPS claim is made. The last reported
residency is 93 objects, still memory-limited. There are now 33 controlled game
objects and 42 protected originals; WP1346 retains and extends this baseline.
See [WP1342 copy validation](wp1342-global-map-rgba-copy.md).

WP1343 v2.38 delivers this exact game code in a menu-first hardware update.
All five executable sections are unchanged by startup-string isolation. Its
closed RPCS3 review passes menu, expansion registration, controller reconnect
and restoration checks with zero fatal/ENOMEM lines. The sole runtime settings
write normalizes line endings and records the existing 1280x720 mode; package
payloads and owner files remain unchanged. Physical FPS/timeout recovery remain
unverified. See [WP1343 hardware package and test notes](wp1343-hardware-check.md).
Future native builds start from WP1349's production identity above.

WP1344 is a validated diagnostic on that baseline. At the first memory block,
ImageManager's 156 images retain 6,158,504 logical pixel bytes, only 4.12% of
149,367,584 allocated heap bytes. NIF and Land cache counts fall as their
cleanup paths run. Two complete inventories, all scene/hand gates, 256 timing
partitions and three viewed captures pass with zero fatal/ENOMEM lines. No
production or hardware update is promoted. Next partition startup/exterior
heap growth and retained non-ImageManager data before changing resource quality
or lifetime; keep nearby correctness/performance ahead of distant terrain.
See [WP1344 retained image census](wp1344-cpu-image-census.md).

WP1345 enables an existing startup probe in the unchanged WP1342 executable.
All 410 original files remain identical, with one added diagnostic flag.
Nineteen checkpoints and the closed scene/hand/capture gates pass without
fatal/ENOMEM lines. Three-master loading adds 43.75 MiB of kernel usage, and
physics construction adds 6.875 MiB. This identified the default collision pools
as the candidate addressed by WP1346. The later UI/save-loading interval remains
a possible memory target. WP1345 itself made no source or hardware promotion.
See [WP1345 startup memory](wp1345-startup-memory.md).

## Previous investigation: WP1341 identifies transient image buffers

WP1341's bounded native trace resolves both large malloc callers to OSG's
`gluScaleImage`: two 5,116,608-byte requests, with the second returning null.
The closed run has one CELL_ENOMEM, so no candidate is promoted. All other
sampled scene checks pass and three images are reviewed. A real OSG host test
reproduces the same pair when copying a 756x846 RGBA image, with byte-identical
output; those dimensions match the saved global-map overlay. Confirm the actual
higher-level caller and copy layout before replacing the conversion buffers.
WP1339 was retained at this point. See [WP1341 caller evidence](wp1341-large-allocation-trace.md).

## Previous experiment: WP1340 rejected

WP1339 remains the verified production baseline. WP1340's bounded stationary
prune finds zero cache-only geometry/images and frees zero bytes. It fails the
native acceptance gate with one libc shared-memory allocation failure before
the prune; all other scene/hand checks and timing partitions pass. The candidate
is reverted, its patch/evidence preserved, and no hardware package promoted.
Investigate heap-growth/transient allocations and engine cache ownership next;
this result does not justify clearing active resources or lowering memory floors.
See [WP1340 rejection and memory evidence](wp1340-unused-native-cache.md).

## Initial fixture

WP1297 uses the existing WP1296 executable and full Morrowind/Tribunal/Bloodmoon
registration, the same cabin save and readiness-controlled exterior input.
Only `settings.cfg` changes in the staged payload. Owner content is shared by
junction. The runner temporarily selects Balanced quality and mono 720p in the
pre-game record and restores the exact original bytes afterward.

- Camera viewing distance: 4,096 units, versus 16,384 in the distant fixture.
- Distant terrain, object paging and groundcover: disabled.
- Standard weather-dependent linear fog: enabled through `use distant fog=false`.
- Existing nearby residency limits, simple water and disabled shadow/navigation
  settings remain inherited limitations, not completion of those features.

The source uses the camera distance as the projection far plane with explicit
far-plane culling and no automatic near/far recomputation. Standard fog normally
ends at that distance and starts according to weather density. Zero fog density
disables land fog in the existing implementation. The native world and terrain
paths receive fog start/scale values. These source observations justify testing;
they do not prove that every runtime object follows the intended limit.

Disabling distant terrain selects `TerrainGrid` instead of `QuadTreeWorld`.
This can change terrain detail and residency as well as remove distant work.
Measure the resulting submissions and memory; do not assume the off switch
always produces the cheaper terrain implementation.

## Acceptance order

WP1339 reuses each uniform string query across inherited StateSets. Host tests
prove identical resolution across 4,096 combinations and 32-to-1 allocations
for a long query across 32 states. Native per-entry costs fall 58.21% in bindings,
42.59% lighting and 61.48% view resolution; unchanged stages do not show a similar
fall. All frame/scene/hand gates pass and three captures are reviewed. Both runs
reach 72 residents during the measured window. WP1338's later retirement frees
cache memory and permits more activation; WP1339 has no such late event. Inspect
memory-floor reclamation next, preserving active objects and GPU safety. Full
frame/hardware FPS remains unproven. See `wp1339-uniform-query-reuse.md`.

WP1338 divides native object extraction into twelve measured phases. All 256
frame joins, exact partitions, 19 scene/index/resource joins and three reviewed
captures pass. Bindings, lighting and view resolution consume 55.25% of measured
rendering wall time; state entry/exit together consume 3.96%. Investigate their
shared uniform lookup next, preserving live values and override semantics.
Added clocks increase diagnostic cost; no physical FPS or performance gain is
claimed. Final residency remains memory-limited at 102 objects and 8,036,352
available bytes. Nearby completeness and memory pressure still precede distant
land. See `wp1338-leaf-phase-timing.md`.

WP1337 caches unchanged primitive index validation in 256 bounded entries.
All host mutation/lifetime checks, 19 index/scene joins, 256 timing joins and
three inspected later captures pass. Sampled index checks fall from 2,697,555
requested to 94,635 actually scanned (96.49% avoided), using 12,408 bytes of
native metadata. No draws are dropped by cache pressure; all ordinary rejection
checks remain. The observed world-callback median falls 150.013 to 106.253 ms,
but unchanged categories also fall and actor activity differs, so the full
timing difference is not attributed to this change. Its accepted result is
reduced validation work. Split the remaining world-callback state/resolution/
draw-preparation cost next; do not tune away required animation or geometry.
See `wp1337-primitive-validation.md`.

WP1336 narrows the rendering cost with 256 valid engine/loop/scope joins.
The 252 non-capture frames place 69.94% of rendering CPU wall time in the
world-callback remainder outside shader dispatch and hand-target operations;
13.80% is unattributed viewer work and 9.88% the resource-emission remainder.
Geometry ensure is 1.16%, texture ensure 0.26%, flip waits 0.40%, and idle waits
zero. Scene/hand gates and all three inspected captures pass. Investigate
repeated extraction and validation work next, including the per-draw UShort
index scan. That loop has not been measured separately. Do not drop required
objects or animation to reduce the remainder. Observer overhead and changing
actor activity preclude a frame-rate comparison; hardware FPS remains unproven.
See `wp1336-render-work-timing.md`.

WP1335 measures 256 real engine/main-loop frame pairs on the WP1334 renderer.
After excluding four capture frames, rendering traversals account for 74.0%
of engine CPU wall time and physics 11.2%; the outer frame limiter has a 2 us
median. All scene/hand checks pass and all three later captures are inspected.
This identifies rendering as the first area to split into traversal, world/hand/UI
submission and native present/waits; it does not measure GPU execution or PS3 FPS.
The 19 scene samples still have 554 geometry uploads, 420 non-capacity
invalidations and zero texture evictions. Preserve required animation while
identifying invalidation causes. See `wp1335-engine-frame-timing.md`.

WP1334 raises world texture capacity from 127 to 255 entries while retaining
130 reserved UI entries and the same 64 MiB byte budgets. All 19 selected
resource/scene/hand checks pass: texture uploads fall 838 to 75, capacity
evictions 838 to zero, and staging bytes 19,487,800 to 2,654,528. Three inspected
later captures retain the scene and drawn weapon; all three later samples have
zero texture uploads. Resident native texture bytes peak at 4,306,564 and static
metadata grows 17 KiB. This accepts reduced upload work, not an FPS gain. Actor
activity differs across runs, geometry uploads remain, and final scene residency
still reaches the 8 MiB activation floor. Measure whole-frame CPU phases and
nearby memory costs before distant land. See `wp1334-texture-slots.md`.

WP1333 establishes texture slot pressure in the corrected nearby scene. Across
19 selected callbacks, all 838 texture uploads require capacity evictions and
none reflect changed image contents. The 127 resident slots hold only 1.8-2.9
MiB versus the 64 MiB byte limit. Scene/hand gates and captures remain valid.
Evaluate more world slots while preserving byte limits, UI reservation and GPU
retirement safety; measure the resulting upload work before claiming a frame
gain. Geometry uploads, CPU memory pressure and full nearby completeness still
need work. See `wp1333-resource-census.md`.

WP1332 corrects the native projection aspect using the logical display size.
The old 800x600 settings stretched a 1280x720 window horizontally by 4/3. A
same-binary settings experiment and the subsequent native fix both match a
pinned desktop reference landmark; the native fix needs no settings override.
Delayed hand rendering remains valid. The reference supports the coarse grip
shape, while animation and close-wall depth remain open. Correcting the view
adds visible geometry and does not establish an FPS improvement. The native
run has 150-228 early submissions and still reaches the 8 MiB activation floor.
Investigate the observed repeated texture uploads and 127-slot world texture
limit, preserving UI reservations and memory safety, before distant land.
See `wp1332-native-window-projection.md`.

WP1331 skips attachment/clear/depth-pass work for empty hand bins, preserving
ordinary scene traversal and all 32 hand trace observations for a later draw.
The ordinary street and delayed equipped-dagger runs pass their closed RPCS3
checks. The first delayed capture is holstered; the next two show the hand and
weapon, with seven color and seven depth leaves per observation. The opaque
snapshot remains. This establishes avoided empty work and delayed visibility,
not GPU memory savings or a frame-rate improvement. Final ordinary/equipped
resident counts are 109/108 and still reach the 8 MiB activation floor. Validate
grip/animation and nearby-wall depth, and continue residency/frame-cost work
before distant land. See `wp1331-empty-hand-passes.md`.

WP1330 reconstructs the production engine source, reproduces 15 original engine
objects, rebuilds all 28 affected consumers and links the game. The ordinary
street and equipped Iron Dagger runs pass their scene/routing checks in RPCS3;
21 nonempty hand observations carry seven leaves through each of the two passes.
Three later images retain visible hands/weapon, buildings, actors, smoke and HUD.
Animation/pose fidelity, close-wall depth, translucent equipment, stereo, Move
and hardware/FPS acceptance remain open. WP1331 addresses the empty attachment
work identified here; residency/caching costs remain open before distant land. See
`wp1330-first-person-game-candidate.md`.

| Gate | Required evidence |
| --- | --- |
| Nearby scene | Coast and populated settlement captures: terrain, buildings, NPCs/enemies, water, effects, equipment/hands and fixed UI render correctly. |
| Animation | Ordinary actor, equipment and effect animation reaches the native renderer and updates; loading a model alone is insufficient. |
| Visibility | Same scene and camera at short/long distance; record effective far plane and fog, submitted geometry, and objects culled. Check fog edge, sky, water and pop-in. |
| Frame cost | Whole-frame CPU phases and RSX work, submissions, triangles and pass counts. Separate new uploads from steady-state work. |
| Stereo | Repeat the accepted nearby scene in required stereo modes; identify expected per-eye work and unintended duplicate world/UI/shadow/reflection passes. |
| Distant land | Add terrain and distant objects separately; measure incremental memory and frame cost under explicit budgets. |

Keep image identities, settings, save, camera, weather and input comparable.

## Populated fixture source survey

`reports/renderer/nearby-town-fixture-source-survey.json` records a read-only
survey of the owner's three masters for Seyda Neen (-2,-9). The base master
contains 237 static references, 12 NPC references, one creature reference, doors,
lights and activators. Tribunal has a CELL record with no references counted by
this inspector; Bloodmoon has no matching CELL. These are raw master inventories,
not merged reference resolution, enabled-state checks or runtime rendering proof.

The earlier verified player position (-9776.242188, -72490.976562, 104.877937)
is only 44 units from the base master's chargen dock guard placement. Check
occupancy and camera direction when preparing a town fixture; do not assume
that a previously valid player coordinate establishes actor visibility now.
Fargoth's base placement is approximately 1,472 units away. A future fixture
must directly show relevant actors/buildings and establish their submitted,
animated geometry rather than only passing startup markers. No town runtime
fixture has been created by this survey.

Pinned WeatherManager::changeWeather queues or starts weather transitions in
the current region. playerTeleported forces a region's selected weather only
when changing region. A startup console command alone therefore does not prove
weather is stable at capture. Verify the actual fog, clock and weather state
before treating later runs as a performance A/B.

## Remaining callback installation

Pinned postprocessor.cpp installs mTransparentDepthPostPass on the global
DepthSortedBin prototype. The callback's existing PS3 branch performs only
ordinary bin traversal; the native extractor rejects the callback before that
branch executes. A PS3-specific change at this known installation point can
preserve ordinary sorted traversal without admitting arbitrary foreign
callbacks. Required alpha/material behavior still needs validation afterward.
DepthClearCallback has separate first-person color/depth attachment semantics
and cannot use that same treatment. These observations are source findings,
not implemented callback fixes.
Do not derive physical PS3 FPS from RPCS3's static interpreter or compare the
full-GOTY mono fixture directly with the earlier Morrowind-only stereo fixture
as a performance A/B test. The 16.67 ms mono-60 and 33.33 ms 30-fps budgets remain
targets to validate on hardware; 30-fps stereo means complete stereo pairs.

## Historical investigation

WP1319 passes the unchanged populated-street transparency and particle routing
gates with ten weighted terrain base draws, 29 later terrain layers, water,
sky and the original ordinary draw floor retained. The exact captured additive
fire shader now maps and submits; fire and ordinary fog use distinct immutable
fragment-cache entries with same-frame local microcode verification. The
captured eighth main frame contains a submitted particle. See
[WP1319 evidence](wp1319-additive-particle-fog.md).

This is a sampled routing/fog checkpoint, not full nearby rendering acceptance.
WP1324's three separate later captures show the right-hand building surrounding
the previously isolated door, with chimney smoke visible in each image. This
resolves that sampled facade concern as an early loading-stage effect. It does
not establish complete nearby loading or the separate flame's appearance. First-person
DepthClearCallback requires its separate depth/color contract. WP1321 observes
both alternating developer-debug queues as empty at capture, with no guarantee
about future draws. The matching 24-vertex
Tri_Box02 source shape is opaque untextured geometry with no hidden ancestor
or editor-marker tag. Only the chimney-smoke model matches among the eight
models activated just before rejection, although a direct runtime-parent
identity has not been captured. WP1321 captures the actual untextured shader:
four diffuse-map conditionals differ from the verified WorldLit program, with
constant white diffuse input and the same material/lighting/alpha/fog logic.
WP1323 implements that guarded material path and submits the observed 24-vertex,
36-index shape in three sampled native frames. Each removed missing-UV rejection
is matched to a successful submission; all other rejection counts stay exact.
The live integer-zero colorMode, absent vertex colors, white diffuse input and
material state are checked before submission. Host negative controls and the
particle/fog regressions pass. See
[WP1323 native evidence](wp1323-untextured-color-guard.md).

This establishes sampled submission, not identification of the shape's pixels.
WP1324 preserves the original 16-frame census and eighth-frame image, then
captures three later primary-scene passes with zero lowering skips. Surrounding
records show 88 residents and repeated memory blocking; the later retirement and
final 109-resident state occur after those images. Complete loading, every nearby
building, and physical frame-rate targets remain unproven. See
[WP1324 images and loading context](wp1324-later-scene-captures.md).

WP1325 adds live color-write masks through native packets, RSX pipelines and
capture/replay as a prerequisite for the first-person depth traversal. Host and
native build checks pass, as do the same early and later street gates. Later
images retain the building facades and chimney smoke; all three native passes
retain terrain, water, sky and particles with zero lowering skips. This run stays
at 88 residents without a retirement/cache clear; differing actor events prevent
isolating a performance change from earlier final counts. Non-all-mask GPU pixel
behavior and the complete first-person target/pass route remain unproven. See
[WP1325 mask and runtime evidence](wp1325-native-color-write-masks.md).

The static-AI street pair is prepared but has not been run. Unpaused actors can
retire and trigger a global native resource-cache clear, changing residency,
activation and frame cost. Identical final resident counts do not isolate that
cost. Preserve controls for camera, weather, loading policy and runtime state,
and measure whole-frame/RSX cost once the nearby scene is correct. Physical
720p/60, 1080p/30 and complete 30-fps stereo pairs remain unverified targets.
Distant terrain/object paging remain disabled in this correctness fixture;
the earlier object-paging worker freeze is still unresolved for the full port.

WP1326 adds provisional native first-person depth ownership and per-eye routing.
Synthetic mono/frame-packed/SBS probes verify color suppression and separated
depth at sampled positions. The final eight launches pass, but an earlier mono
restoration failure remains unexplained and passed on an unchanged rerun. The
actual hand callback and transparent-boundary producer are not integrated; the
nearby scene and frame-cost gates remain open. Hardware stays WP1312 v2.37. See
[WP1326 provisional depth evidence](wp1326-first-person-depth-targets.md).

WP1327 proves that the diagnostic depth reader can return a preceding plane
without any source writes. Independent GPU depth checks pass at the sampled
locations, but stronger visible-draw restoration checks fail in every final
profile. All three final probes remain failed; production rendering and hardware
delivery are unchanged. The next isolation must distinguish actual drawing from
color-readback visibility before accepting the hand route. See
[WP1327 depth and restoration controls](wp1327-depth-readback-and-restoration.md).

WP1328 isolates that observation as stale raw color readback in controlled
ordinary draws. An independent GPU texture consumer confirms the synthetic hand
passes and restoration in all three profiles; raw failures remain explicit.
Production target code and waits are unchanged. Proceed to the actual opaque
producer and two-pass hand extraction, then full-game nearby verification. See
[WP1328 GPU color evidence](wp1328-gpu-color-visibility.md).
