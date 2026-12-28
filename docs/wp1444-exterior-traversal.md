# WP1444 — exterior distance, fog and water

The owner explicitly confirmed **wp1444-v2.71-traversal-r6** as the best
working, authoritative baseline on 2026-09-28. All subsequent work starts from
this original r6 executable and resources; the later r6-ui merge is excluded.
See [the baseline record](current-baseline.md) and
[the full r6 package](wp1444-r6-standalone-baseline.md).

The owner reports that WP1443 still loses reliable loading farther from town,
with slow scenery/texture appearance and fog that does not match the selected
distance. This candidate retains the WP1441 interface and loading-screen work.

Owner-accepted baseline as of 2026-09-28: **WP1444 v2.71 r6**, nativepack v19,
source/object set v16, radial fog v2, diagnostic stage v17. The exact update is
`artifacts/updates/wp1444-v2.71-traversal-r6/openmw-ps3-wp1444-v2.71-traversal-r6-update.gnpdrm.pkg`.
Its 401 payload files match the final RPCS3 test stage. The owner has accepted
this release as the baseline going forward and reports that enabling
frame-packed 3D prevents boot. That failure remains open. Acceptance does not
qualify target frame rates, massive-world traversal or advanced water.
The latest request selects a full original-r6 baseline PKG, excluding the
later UI/recovery merge. See [the current baseline](current-baseline.md).
Earlier packages in this chronological record are superseded experiments
and must not be installed; test-time statements below retain their original scope.

## Observed baseline

Closed run `wp1444-traversal-baseline-0001` uses the delivered WP1443 v2.70 r2
EBOOT (`5518ea8929aa155b6d636515672aa7b3f1d324dd4fa16282cd0e3a0d24f8c8eb`).
It loads 17 distinct cells and reaches a displacement of 16,195.81 units from
the supplied hill-facing save. Sampled path length is 19,532.693 units. Several
legs stop against obstacles; no complete return route was performed. This is
an outward baseline, not a repeated long-route acceptance test.

Despite the 4,096-unit setting, the observed activation radius is only 2,048,
1,792 or 1,536 units. Kernel availability ends at 11,509,760 bytes, below the old
12 MiB far-object gate. The old path also filters distant references by selected
object names. These limits explain missing detail independently of cell-grid
loading. Native geometry entries additionally hold strong references to CPU
geometry, its arrays, and indirectly its material/image graph.

The baseline closes normally, collects a complete native capture and restores
the emulator configuration, controller profile and owner content. Its receipt
is `reports/input/wp1444-traversal-baseline-review.json`.

## Candidate changes

- The persisted Camera viewing-distance setting controls the streaming radius
  directly. The settings slider spans 2,048–6,144 units. Independent quality and
  low-memory radius multipliers no longer silently reduce this choice.
- References prepare 768 units beyond that distance and retire 768 units beyond
  the preparation band. A 512-unit grid-shift threshold keeps that band inside
  the active 3×3 exterior grid. All registered reference types are eligible;
  the old far-scenery name whitelist and resident-count cap are not used.
- Nearest missing references receive priority, with collision promotions first.
  Work is bounded to 12 insertions or 4 ms between insertions per update. An
  individual synchronous insertion may exceed 4 ms; this is not a hard frame
  time guarantee. Failed insertions retain their retry state.
- Distant pure statics retain rendering but defer Bullet collision. Collision
  is present within 2,048 units of the player and near resident actors, with a
  separate 2,816-unit retirement threshold. Character-creation collision is
  excluded from this optimization. Lua membership follows scene membership;
  collision promotion/demotion does not duplicate scene events.
- Native geometry entries weakly observe CPU resources. Expired slots release
  their independent GPU handle before reuse. Cleanup updates live cache keys,
  prunes unused native entries, flushes deferred unrefs and trims freed arena
  pages, repeating every quarter second while exterior streaming runs.
- Admission accounts for reusable allocator memory once, capped at 12 MiB.
  Visible references use the established 8 MiB insertion reserve; preparation
  outside the selected fog endpoint requires 12 MiB. The final policy preserves
  2 MiB of kernel pages and guards positive allocator growth at that boundary.
  Earlier experimental floors are recorded below; final admission can reuse
  free arena blocks without requiring a second independent 4 MiB kernel floor.
- Exterior fog ends at the selected distance (or earlier for denser weather),
  and begins no later than 65% of that endpoint. Terrain quality changes retain
  the selected extent so they cannot expose a shorter terrain ring within it.
  The final native shaders use radial distance and explicitly materialize view
  coordinates before distance arithmetic. This avoids the pinned assembler's
  perspective-correction disable rule for input DP3 instructions. Stereo is
  unchanged.
- Water draws after terrain blend overlays instead of being overwritten by
  them. This preserves the existing animated texture/alpha/depth behavior;
  reflection/refraction and stereo-water correctness are still unqualified.
- The native world cache holds 1,024 geometries and 512 textures within the
  existing GPU byte budgets. Hidden UI vertex storage is released, and loose
  file paths retain strings instead of heavier parsed path objects. See the
  closed-run measurements below; these are not physical PS3 FPS measurements.

## Validation so far

Host ASan/UBSan tests pass for the distance/queue policy, invalid heap samples,
and 4,096 ownership/reclamation cycles using real OSG parents, geometry,
textures and the retained image cache. The negative control fails when strong
geometry ownership is restored. Synthetic traversals exercise candidate queue
coverage over a broad world; these are not native gameplay or physical RAM tests.

The first native compile was interrupted by an unclean WSL shutdown and has no
valid result. A second preparation was stopped before compiling objects to fix
repeated dependency-directory scans. The current isolated build memoizes input
paths, selects 22 replacement units and recompiles all 16 affected consumers.
The retained engine checkout and baseline build are unchanged. Native objects
v3 pass. Nativepack v2 reproduces the complete control executable, verifies all
585 imports and emits the isolated hardware EBOOT. The first link audit stopped
because the compiler eliminated the now-unused WP1117 far-scenery switch. The
revised audit explicitly records that one absent probe; other missing isolation
targets still fail validation. No source/code change was needed for that audit.

The v2.71 candidate package verifies all 401 files and retains all eleven WP1441
wallpapers and both menu resources. Package SHA256:
`71f398174fb0a9e956adf7949c1d29c3b6266bc01ac3d227e1a408648d93d79b`.
EBOOT SHA256:
`1ccd025c488e449f3c105b849d6d0626caa05a731d1f5a3c8fdaf4ee5cc8a9e6`.
This first package is **rejected and must not be installed**. Size: 61,269,264
bytes. Title `OMWP00010`, version `02.71`, input profile
`OPENMWPS3-W1444`. The first observation runner stopped before launch because
its inherited profile assertion still named WP1443; the corrected runner uses
new observation directory `wp1444-traversal-candidate-0002`.

That run closes after an actual native crash, with owner files, emulator config,
profiles and payloads restored/verified. PC `0x2006f0` resolves to
`RenderingManager::scaleObject`, called from `Scene::updateObjectScale`,
`Scene::addObjectToScene`, and the streaming update. The render-node pointer is
null. Forcing a scale update after insertion exposed references that legitimately
have no visible node. Source v3 guards rendering scaling while preserving physics
scaling. An extracted-method regression and a failing unguarded control cover it.

The same run exposes the old 12 MiB admission threshold starving visible objects
past 2,048 units: 167 references remain resident with 186 pending, kernel free
12,034,048 bytes and about 0.5–1 MiB of arena free blocks. The larger reserve now
applies to preparation beyond the requested distance, rather than withholding
objects that should already be visible. This uses the existing 8 MiB full-object
insertion reserve inside the view radius. It is not a reduction of the normal
insertion reserve. Source v3 / objects v4 / host v3 are the refinement in progress.

Candidate runtime acceptance and package delivery remain pending. No physical
PS3 performance, unlimited traversal, or stereo success is claimed here.

## Rejected r2 and current refinement

The r2 EBOOT is `078299623fdfb3c7c188735104b4ae56661d31a30da07e966a989a5440b22bc4`.
Run 0003 reaches 18 exterior cells and 15,946.79 units displacement but stops
because the host controller reads a partially written command JSON. It is not a
game crash or completed return test. Commands now publish by atomic rename.

Run 0004 completes an ordinary outward/return route: maximum displacement
10,702.92 units, sampled path 27,901.75 units, and a return within 115.89 units
of the starting position. Some buildings/trees return visually, but the final
state has only 38 residents with 384 pending. An ordinary save reload succeeds
yet settles at 113 residents and 246 pending. This is a failed streaming result;
r2 is marked REJECTED and is not a hardware deliverable.

After reload, kernel free is 5,873,664 bytes and allocator free is 4,208,992.
The 50% discount makes the apparent total 7,978,160 bytes, below the 8 MiB
admission reserve, although the actual aggregate free is 10,082,656 bytes.
Source v5 counts the reusable blocks once, retaining the 8/12 MiB aggregate
reserves and independent 4 MiB kernel floor. Failed allocations still retry;
aggregate free does not imply one contiguous block. The native trace now also
counts missing objects inside the selected radius and their nearest distance.

Run 0004's harness checks all pass except its overly strict settings suffix:
Options was closed before loading, so the game wrote Video settings without
the Saves character suffix. The next runner accepts either exact ordinary
suffix, allowing only the selected 2,048–6,144 Camera distance to vary.

Source v5 also adds Square to focus the existing Draw Distance slider, with
128-unit D-pad adjustments and a numeric value. It retains the WP1441 UI work.
Host v5 passes five sanitizer checks, including the recorded memory stall,
4,096 real-OSG lifetime cycles, and the null-render-node scaling regression.
Objects v6 successfully compile all three changed units; 22 coherent units are
selected for the new isolated link. Runtime acceptance remains pending.

Run 0005 tests source v5 / objects v6 / nativepack v4 / hardware v3 (r3).
Package SHA256 `875ae3aca1aed02a60e4dd54bf585cf4dc09cc076a30cc11923160c50ebcadee`;
EBOOT `84870dbb6e057ad59812ce8b19b7622657b0e1617ed9093c3d2ad00aed1769c5`.
It verifies Square focus and 2,048/4,096/6,144 slider values using ordinary
controller input. The first trip reaches 10,703.15 units and returns within
147.21 units of the start. The second outward leg hits a rock and is not a
second completed long route. Total sampled travel is 42,544.01 units over 15
distinct loaded exterior cells.

The run remains alive without ENOMEM, but streaming still fails: its final
pre-reload state has 42 residents, 314 missing visible references, and the
nearest missing object is 676 units away. Kernel free is 4,694,016 bytes and
allocator free is 3,322,784. Ordinary reload restores the nearby tree but
settles with 87 visible references missing at 4,096. Increasing to 6,144 leaves
320 missing, nearest distance 2,889. This candidate is also REJECTED.

Scene clear frees about 7 MB at the resource-cache-clear step, beyond 2.1 MB
released by draining newly unloaded rendering owners. Further memory ownership
investigation is required; the fully loaded selected radius has not passed.
The harness's only failed check is the settings suffix ordering: first Options
writes Video, and later Options appends Saves. The next runner accepts either
ordinary ordering with the same strict field/value validation. All owner
files, profiles and emulator configuration are preserved, and the exact RPCS3
process is stopped with the shared lease released.


## Resource census and radial fog preparation

Source v6 / objects v7 / nativepack v5 / hardware v4 are a diagnostic-only
copy of r3. Two resource units add wall-time-limited heap/cache observations;
streaming policy is unchanged. The native link selects 23 units (the package
report's old `native_units=22` literal is a reporting defect, corrected in the
packaging script). Actual object selection and dependency audits verify 23.
Package `36c3da1996deaa4a4811a0d0ec6a8e3991fcbae3bdef821c6e745bff240543b5`,
EBOOT `5b53b61abc15e9347e074ed0b9c415f62518c3906b507f357b36b07f931100f8`.
This is not a hardware deliverable. Run 0006 is closed, its exact RPCS3 process
stopped and the shared lease released. All 49 scoped harness checks pass, but
streaming acceptance fails: the route reaches 10,703 units displacement, returns
within 14.73 units of its start, and finishes with 174 references missing inside
the selected 4,096-unit radius (nearest 977 units). It spans 15 cells and about
27,521 units of sampled travel. No crash or ENOMEM is recorded.

The resource census rules out a stopped cache clock: reference time advances,
222 nodes, 257 images and 167 shapes expire, and terrain returns to nine lands
and 144 chunks. Image data totals 5.89 MB at the end, with no unused image bytes.
The final heap still holds about 150 MB; kernel free is 5,349,376 bytes and arena
free is 2,347,200. Resource eviction alone has not supplied enough headroom.

Source v7 / objects v8 add startup owner checkpoints and bounded per-insertion
allocation samples. They preserve streaming behavior and remain diagnostic
only. Three units compile; five host sanitizer checks pass. These measurements
separate UI/player/Lua startup allocation from world initialization before
choosing a memory reduction. Temporary insertion costs are not necessarily
retained model costs.

Run 0007 closes successfully as a stationary diagnostic, not a traversal test.
It uses EBOOT `08ccf06acf951c77e6bcd3df9b57094130914f5a66174481b506be668d50aac2`.
The heap rises from 66,442,400 to 90,703,136 bytes during UI initialization,
then to 93,992,832 after Lua post-load initialization. Map-window construction
and global-map preparation add 3.76 MB, inventory construction 4.67 MB, and
settings construction 4.66 MB. The first exterior cache sample is 137.87 MB.
Streaming stalls with 62 missing visible references at 4,096 units. All 49
scoped harness checks pass; the base runner's session-completion flag is false
because this is a deliberately ended ordinary-load observation.

Nativepack v7 adds diagnostic-only allocator wrappers without rebuilding game
units. Allocations of at least 64 KiB are associated with caller addresses and
matched frees in a bounded fixed table; smaller/internal library allocations
are outside this partial census. A host ASan/UBSan test verifies forwarding,
nested calls, failed realloc, shrinkage, alignment, exceptions and bounded
tracking. Stage `wp1444-traversal-diagnostic-v6` contains an audited executable
but produces no installable package. Run 0008 is its short allocation census.

Run 0008 is closed with no crash/ENOMEM. Its final reporting step fails because
the diagnostic stage omitted `raw_payloads_verified`; this occurs after the
runner's cleanup and process shutdown. `manual-closure.json` records the exact
PID absence and current config hash. It is not an all-checks-pass receipt.
The stage generator now supplies that count for subsequent runs. The partial
census records 213 large allocations and 122 frees, retaining 23.16 MB at close,
so the majority of the roughly 150 MB heap consists of smaller allocations.
Nativepack v8 / diagnostic stage v7 sample one in 256 smaller allocations and
all large allocations to locate the dominant owners; weighted totals are
estimates, not an exact heap census. Run 0009 uses that diagnostic executable.

Completed WP1444 link scratch v3 through v7 is removed after checked containment,
symlink and open-descriptor checks, reclaiming 2,248,532,799 bytes. All source,
object, native output, package audit and runtime evidence remains available.

An independent shader build identifies the fog-distance mismatch: the native
fragment programs use forward Z distance whereas streaming uses horizontal
radial distance. The candidate world/terrain shaders use view-space length,
which covers the streaming circle at screen edges and while looking up/down.
Shadow fade still uses forward depth. All three compile with the pinned Cg
toolchain and unchanged input/output/sampler/constant interfaces; instruction
counts change 75 to 78, 8 to 11, and 9 to 12. These shader objects are not linked
into r4 and have no runtime acceptance yet.
The separate fog-selection check also matches all three original microcode
payloads exactly against the retained RSX archive and verifies that replacing
them changes only those three archive members. This is still a link-selection
check, not an in-game fog result.

Run 0009 is now closed: all 49 scoped harness checks pass, but this stationary
allocator census is not traversal acceptance. Its sampled allocation owners
identify dialogue records as a significant retained owner. The initial claim
that this was a deep duplicate was incorrect: the restored source header is
older than the compiled baseline, which already contains WP1296's list splice.

Source v8 attempted to release that loading workspace after PS3 finalization and made the
FillJournal console opcode read the same finalized list as ordinary gameplay.
Repeated finalization preserves the runtime list. The real record types and
finalization code pass ASan/UBSan checks for expansion ordering, overrides,
deleted records, scripts and repeated/empty finalization; the retained-copy
negative control fails as expected. Objects v9 rebuild the two affected units
and retain 25 coherent selected units. The native memory benefit remains to be
measured. Nativepack v9 combines that experiment with radial fog, and removes all
allocator wrappers used by diagnostic nativepacks v7/v8. No hardware update is
qualified by these compilation and host checks alone.

Nativepack v9 passes exact baseline reconstruction, 25-unit archive selection,
three audited radial-fog replacements, PowerPC inline savres validation and all
585 imports. EBOOT SHA256 is
`fbae074ba5c4d87251094cb319ccd5b0a0edb76a98eba91a4826cbbabf00fc6e`.
The ESM3/ESM4 archive has duplicate `loaddial.cpp.obj` basenames: selection now
requires the exact ESM3 payload to be the first matching member and checks that
the ESM4 payload and all other ordered members stay unchanged. Runtime stage
v8 verifies 401 files; no installable package is produced. Run 0010 is the
ordinary-save traversal check for this candidate.

## Run 0010 rejection and water correction

Run 0010 is closed; all 49 harness checks pass, but streaming acceptance fails.
The route covers 15 cells and roughly 27,140 sampled units, with a maximum
10,703-unit displacement. Returning leaves 179 visible references missing at
4,096 distance. A normal save and reload succeed, and Options persists 6,144.
Reloading the original save then stalls for 659 samples at seven residents,
482 visible pending references, kernel free 3,121,152 bytes and heap free
10,757,616 bytes. The independent 4 MiB kernel floor permanently rejects reuse
of that free arena. There is no crash or ENOMEM in this run.

Comparing actual baseline objects and WP1296's retained patch disproves the
dialogue-copy hypothesis. Source v9 starts from v7 and keeps the original
optimized dialogue objects; the v8 dialogue experiment is not promoted.

Source v9 / objects v10 restore water's native bin to RenderBin_Water (9),
after opaque scenery and terrain layers. WP1113 had overridden this to zero,
so later terrain layers could overwrite transparent water. Existing water
geometry, UV animation, depth testing, read-only depth and alpha are retained.
This is a code-level ordering correction, not yet a water appearance pass.

The candidate retains the 8/12 MiB aggregate insertion reserves, but permits
arena reuse down to a 2 MiB system-page reserve. A separate sbrk growth guard
checks rounded 128 KiB region requests against that reserve; reuse does not
call sbrk. Query errors fail closed, and shrink/zero requests pass through.
This changes memory policy and still requires native traversal acceptance;
it does not establish sufficient capacity for every scene at 6,144 distance.

Host v8 passes the five traversal/ownership checks with ASan/UBSan, including
the captured stalled-reload snapshot and rounded heap-growth boundaries.
Water-order host v1 executes the candidate's routing function through real OSG
bins and native extraction: opaque and terrain draws precede alpha water with
read-only depth. Restoring bin zero fails the ordering assertion.

Nativepack v10 reproduces the baseline exactly, selects 24 units and three fog
shaders, passes inline savres and all 585 imports. Its EBOOT SHA256 is
`dfbd2f20f99fbe4d1296c4609491710d4926bbc14c34187622ebe2bc48f4fc76`.
Diagnostic stage v9 audits 401 files and creates no installable package.
Run 0011 is the native traversal and water observation for this candidate.
It reached the menu, but was deliberately stopped before loading after a host
controller command used unsupported `dpad_down` instead of `down`. The helper
failed before applying input; its failed checks remain recorded. The exact
emulator process stopped, the lease released and owner/config files were
restored. The command writer now rejects unsupported buttons before publishing
them. Run 0012 repeats the same executable and payload for gameplay testing.

Run 0012 is closed and rejected. Water is visible on the shoreline in
`06-return.png`; the old terrain-over-water ordering is corrected in this view.
The route spans 15 cells, 10,681 units maximum displacement and approximately
24,875 sampled travel units. It activates 940 references and retires 791,
but finishes with 94 visible references pending (nearest 2,478) at distance
4,096. This is not complete streaming acceptance.

The ordinary new save is written, but reloading it fails during a 512x512 UI
texture upload: `OPENMW_PS3_UI_STAGING_OOM kind=texture` and a MyGUI exception.
The prior 49-check harness still passes because it did not check this failure;
the next harness explicitly rejects save-load/UI allocation exceptions.
After recovery the heap reports 31.9 MB free and kernel free 2.33 MB, so
aggregate memory is not a guarantee of a contiguous staging allocation.
Source v10 / objects v11 retain a bounded 1 MiB UI texture staging buffer,
matching the installed 512x512 artwork, instead of freeing it after each upload.
Larger buffers are still released. Host v9 passes seven ASan/UBSan checks,
including 1,024 alternating uploads without reallocating this buffer and an
old-threshold negative control. Nativepack v11 is the next candidate; no
hardware package is qualified. Closed v8/v9 link scratch copies were removed
after containment/open-file checks, reclaiming 899,754,278 bytes.


## Run 0013 and compact asset paths

Nativepack v11 / source v10 closes run 0013 with all 50 scoped checks passing.
Retaining the 1 MiB UI workspace fixes the observed ordinary reload exception:
a new 1 p.m. save and the original Hill_Return save both reload successfully.
The Options slider reaches and persists 6,144. Water is visible along the
shoreline in `07-save.png` and `08-reload.png`. This establishes the corrected
surface ordering in this view, not all water effects or physical PS3 validation.
The traversal covers 15 cells, 10,681 units displacement and approximately
24,238 sampled units. Its return misses the exact starting point by 1,870 units;
it is not a perfect reverse route. Streaming remains incomplete: 89 visible
references are pending before reload, and 324 at 6,144 after original-save reload.
The EBOOT is `75536b62340f8eb432a6542453d383d6d6e4eeb05da6e89549c55a21308741c7`.

Source v11 / objects v12 compact PS3 loose-file index entries. FileSystemArchiveFile
stores the native path string instead of retaining libstdc++'s parsed components
for every file. Open/stat/stem still construct an ordinary filesystem path,
retaining spelling, case, encoding and errors. Both header consumers are rebuilt.
Host checks exercise the actual class/methods with a host stream adapter, including
mixed-case/Unicode/dotted names, modification times, copies and missing files.
ASan/UBSan pass for compact and control variants. Twenty thousand sample entries
retain 1,919,904 bytes versus 12,447,344 in the control on this host; this is not
a PS3 memory measurement. The prior sampled native census attributed roughly
6 MiB to parsed-path allocations, making this a measured target for further work.
Nativepack v12 selects 26 units (the initial console message incorrectly says 24;
the exact selection assertion and manifest use 26). No hardware package is qualified.


Run 0014 rejects nativepack v12 at startup, before content loads. The exact
process is stopped and the shared lease is released; no gameplay/capture success
is claimed. PC 0x430b10 resolves to shared-count destruction in BSAFile::open,
called by the rebuilt registerArchives unit. Its restored engine BSA header
omitted WP1254's shared-reader member, while the linked production implementation
already uses it. The stream headers were also stale: the production object uses
WP1266's shared-reader/bool constructor and 16 KiB buffer. This is a build-input
coherence defect. Source v13 restores those existing production headers from the
retained WP1260/WP1263 snapshots and WP1266 production patch. Source v12 was only
an intermediate header reconstruction and was never linked or tested in RPCS3.
A native unchanged-source object control is required before the next link.


The recovered production headers reproduce both unchanged native VFS objects
byte for byte: `wp1444-path-control-v3/result.json` passes. An earlier control
attempt accidentally let sibling BSA headers include the old local header;
copying that header family into the control include tree corrects the test.
Objects v13 rebuild both VFS consumers against source v13 with the correct
production BSA and stream-buffer layouts. The main build now requires this
exact object control and checks the actual consumed header hashes. Closed link
scratch v10-v12 was removed after containment and open-descriptor checks,
reclaiming 1,350,564,552 bytes; native outputs and evidence are retained.

Nativepack v13 passes the exact full-link control, 26 selected units, 585 imports,
inline savres audit, and consumed-header checks. EBOOT SHA256 is
`d46d302d8360d850b56b57dd5c9d1e443eeacb382dd302e37a6404a81f024a92`. Diagnostic stage v12 verifies 401 files;
run 0015 is the next memory and traversal observation. No PKG has been created.

## Run 0015 and empty UI buffers

Run 0015 closes normally with all 50 scoped harness checks passing. The compact
path index reduces `world_init_before` allocated bytes from 65,249,632 in run
0013 to 60,041,344 (5,208,288 bytes). UI completion is 86,546,720 and post-Lua
initialization 89,836,512. This is a measured native memory saving.

The first route covers 15 cells, reaches 10,686 units displacement, and passes
within 90 units of the start on the return; its final position is different.
It activates 1,083 and retires 920 references, peaking at 459 residents. The
final 4,096-distance state nevertheless has 138 visible references pending,
the nearest at 2,053 units. A new noon save and the original owner save both
reload. The UI reaches 6,144, but the original reload ends with 298 visible
references pending. This fails full-distance streaming acceptance. The water
surface remains visible around the dock in `05-return.png` and `07-reload.png`.
No physical PS3, complete water effects, or stereo result is established.

Source v14 releases OSG UI vertex storage when MyGUI detaches its last draw
item. MyGUI marks that render item dirty on detach/attach, so reattachment
rebuilds through `lock()`; queued OSG batches preserve their own references.
Nonempty cached data is retained. A zero-count lock safely returns null.
An exact capacity census will distinguish real retained UI arrays from the
earlier sampled allocation-owner estimates. This refinement is not yet native
qualified and no hardware update is ready.

Run 0016 (nativepack v14) is a short menu/load measurement only. It survives
and restores owner files/configuration; 49 harness checks pass, while native
capture collection fails because the observation was closed immediately after
requesting capture. PrintWindow images are retained; no native capture success
or traversal acceptance is claimed. Its initial 4,096-distance load eventually
reaches zero visible pending references, with 257 residents, before the stop.

The exact UI census measures 5,428 allocated arrays retaining 9,712,944 bytes
in gameplay. Their declared required capacity is 9,652,464 bytes; empty attached
item counts are not the main cause. MyGUI hides widgets without detaching them,
and RenderItem allocates its maximum capacity before those hidden widgets
produce zero vertices. Nativepack v15 additionally changes that private MyGUI
implementation: restore capacity before an invalidated rebuild; release it
when the completed batch contains zero visible vertices. Visibility changes
mark the batch dirty via the existing SubSkin method. No public class layout
or vtable changes. The original native RenderItem object reproduces exactly
(`5813c09ed5a178c224c43306ff8a97df5ae9226473035673e1ca86114c98ccb8`).
Host tests run the actual RenderItem and SubSkin visibility methods with actual
OSG buffer methods: 256 hide/show cycles, 32,768 cached hidden frames, cached
visible geometry, forced rebuild and manual rendering pass ASan/UBSan. Both
the old retained-storage control and missing-capacity-restore control fail.
The next native link replaces only that additional archive member and verifies
all other MyGUI members. Physical-memory benefit is still to be measured.

Before launching v15, object inspection caught that standalone MyGUI defines
`__PPU__`, not the engine's `__PSL1GHT__`. Its v1 object differed only through
source-path strings and did not contain the intended functional change. V15
was not run or packaged. MyGUI native v2 accepts either macro, again reproduces
the control object, and grows the actual render function from 636 to 700 bytes.
The selector now audits that function's native size, in addition to object and
source hashes. Host v2 repeats the real-method checks. Nativepack v16 is the
next candidate, still using engine source/objects v14 and diagnostic stage v14.
Closed link scratch v13/v14 was removed after containment and open-file checks,
reclaiming 900,695,224 bytes while keeping outputs and evidence.

## Run 0017: maximum distance survives return and reload

Nativepack v16 closes with all 50 scoped harness checks passing, including the
native framebuffer capture. EBOOT SHA256 is
`5a63786caf496f1feed2b4673126c081420d4d9f72890c6f9d8acd61bc9d8459`;
TTY SHA256 is `ab69ea1b07b16056f50b13c75431ef76f76bf08c8972489b9f439396db53b0d0`.
Hidden UI vertex storage falls from run 0016's 9,712,944 bytes to 93,600 bytes
in settled gameplay. The main-menu sample falls to 149,904 bytes. The cumulative
release counter still grows during forced UI updates; it is bytes released over
time, not retained memory or additional savings.

The ordinary Options slider reaches 6,144. The route loads 12 distinct cells,
travels a sampled 15,956 units and reaches 7,829 units displacement. Its final
position is 1,666 units from the starting save, near the dock; this is not an
exact closed loop. It activates 1,300 references, retires 698, and peaks at 716
residents. The final state has 610 residents and zero visible pending references.
Fifty-six preparation references beyond 6,144 remain pending under memory pressure.

A separate 1 p.m. save loads normally and settles at 615 residents with zero
visible pending. The original 10 a.m. hill save then loads normally and settles
at 555 residents, zero total pending. Original owner files, emulator settings,
and shared ownership are restored. Water remains visible around the dock before
and after reload (`06-return.png`, `09-reloaded.png`). This remains basic animated
water, not reflection/refraction qualification or physical PS3 evidence.

The engine/platform patch applies with zero fuzz to isolated retained production
baselines; all 18 output files match the selected source text. The separate
MyGUI patch also applies and matches. See `wp1444-exported-source-verification.json`.

Source v15/nativepack v17 adds bounded render-cache and per-material fog census
to distinguish loaded references from actual draw/upload behavior on the next
repeated route. Run 0017's native texture cache reaches its 255-slot ceiling
while retaining only 3,485,492 bytes; upload churn is a hypothesis to measure,
not yet a demonstrated cause. No new hardware package has been qualified.

## Run 0018 and resource table expansion

Run 0018 (nativepack v17) closes normally with all 50 scoped checks passing.
At 6,144 distance its final 601 residents have zero visible references pending;
39 preparation references beyond the visible radius remain pending. The route
loads 12 distinct cells, reaching 4,161 units displacement and returning within 980
units of the start. It does not include a new save/reload or a second loop.

The render census records 585 texture evictions and 666 geometry evictions,
with zero skipped submissions. The final 255 texture residents consume
4,685,508 bytes; texture uploads/evictions stop growing while standing still.
Thus travel-related churn is observed, but continuous stationary thrashing is
not established. Animated geometry accounts for many geometry uploads.
Per-material constants reach ordinary objects, terrain and water: at 6,144,
fog starts at 1,720.32 with scale 0.00022605613, ending at 6,144. This checks
constant delivery, not complete visual fog acceptance. Dock water is visible.

Source v16 expands world entry tables from 448 to 1,024 geometries and from
255 to 512 textures. Fixed UI reservations and both 64 MiB byte budgets stay
unchanged. All four native header consumers reproduce their original objects
byte for byte before rebuilding against the expanded layout. Actual PPU layout
measurement is 1,588,904 -> 1,711,408 bytes (122,504 extra CPU metadata bytes).
The builder checks the consumed header for every consumer and replaces the
direct GameShell object as well as the three RSX archive members.

Nativepack v18 reproduces the full baseline executable exactly before selecting
30 units, the separate MyGUI member and three fog shaders. Its 585 imports and
inline savres audit pass. EBOOT SHA256:
`8212b638e21694cceadfbfd8e5e8f8f4bb61e8067735673e254075345d6e47f8`.
Diagnostic stage v16 verifies 401 payload files. The exported engine/platform
patch now contains 19 files; zero-fuzz application and the separate MyGUI
patch verification pass.

## Closed run 0019 and remaining fog defect

Run 0019 tests nativepack v18 for 2,092 seconds, with two outward/return routes,
the full 2,048-6,144 slider range, a newly created 2 p.m. save reload and the
original 10 a.m. save reload. All 50 scoped runner checks pass. All three load
segments end with zero visible pending references, and ordinary draws record
zero skips. This is a bounded emulator observation, not massive-world or PS3
hardware qualification. The first segment loads 12 distinct cells including
neighbors; sampled maximum displacement is 7,844 units and closest return
after the furthest point is 226 units. These are not claims that every loaded
cell was visited by the player.

The expanded tables record zero geometry-capacity evictions and 132 texture
evictions across this longer route, UI interaction and two reloads. Absolute
upload counts include animation and UI activity and are not a frame-rate
benchmark. Final gameplay UI storage is 93,600 bytes. Screenshot 11 shows town
and dock water after the second return; screenshots 26 and 28 show the new
and original saves loaded. TTY SHA256:
`c3f8b26ecbef21a5652030d4296fc946c536130fcb76cc4951feebdfe068217e`.

Screenshot 19 confirms the minimum slider value; screenshot 20 exposes a sharp
terrain/scenery cutoff with inadequate fog. Earlier images 12-17 have misleading
filenames because brief controller presses were missed at low menu frame rate;
they are not minimum-distance verification. Longer presses reached the correct
control. Fog remains a release limitation despite correct CPU fog coefficients.

The pinned `cgcomp` parser disables perspective correction on DP3 texture-input
reads. The radial shader starts with exactly that operation. Shader candidate
v2 materializes the view coordinate with MOVR before computing length. Unchanged
assembly controls reproduce all three v1 microcodes exactly; input/output and
constant interfaces are unchanged. A separate binary instruction check confirms
that v1's direct DP3 reads set the disable bit and v2's sole view-input MOV does
not. Run 0020 screenshots 04, 06 and 08 now visibly show fog at default, minimum
and maximum draw distances, respectively. Nativepack v19 changes
only these three shader objects from v18; production engine units are retained.

## Final candidate: closed run 0020

Nativepack v19 completes the 951-second scoped RPCS3 observation with all 50
runner checks passing, no fatal/ENOMEM report, and complete restoration of
owner files and emulator settings. The inherited new-game runner's generic
`passed=false` is not this test's acceptance result: this run loads saves and
ends through the observation wrapper. The WP1444 scoped result is `passed=true`.
EBOOT SHA256:
`59f4e81e6c7506b746c0fff49f7d07b5637917166323e390fa76e6ae6bbf568d`.
Closed TTY SHA256:
`ec611869b0b478d1022c8a49ece8a985da667226668d7938c81eb8939f395ebe`.

The final shader candidate is observed at 4,096, 2,048 and 6,144 draw distance.
Screenshots `04-world-fog.png`, `06-minimum-world.png` and
`08-maximum-world.png` show visible fog following those changes. The return
image `10-return.png` shows town buildings restored. The first load segment
activates 1,144 references, retires 549, peaks at 675 residents and ends with
zero visible pending references. Its sampled displacement reaches 3,231 units;
obstacles limit the route. The nine loaded cells include neighboring cells,
not nine cells traversed by the player. The longer repeated route remains
run 0019 evidence on the identical engine objects, before the fog-only change.

A newly created noon save reloads, followed by the original 10 a.m. hill save.
Both finish with zero visible references pending (623 and 555 residents,
respectively). `17-persisted-distance.png` confirms the 6,144 setting after
both reloads. `18-settled-hill.png` shows the original hill's trees returned.
The earlier reload image still has scenery pending: completion is progressive,
not instantaneous. Ordinary draws report zero skipped submissions, zero
geometry-capacity evictions and 29 texture evictions. These counters are not
an FPS measurement or a guarantee against later memory pressure.

`16-water.png` visibly confirms the shoreline surface after the original save
reload, with terrain, buildings and water fading into fog. This corrects the
terrain-overlay ordering defect; it does not add advanced reflections or
refraction. Water appearance under other weather, underwater rendering,
stereo modes, sustained massive-world travel, and physical PS3 performance
remain unqualified. Interior transitions are not newly retested in this run.

Closed evidence is retained in `reports/runtime/wp1444-traversal-candidate-0020/`
and the matching review, census and render JSON files under `reports/input/`.

## Hardware-test delivery

WP1444 v2.71 r6 installs over OMWP00010. Package size is 61,279,952 bytes;
SHA256 is `641e2feb731cdbce272d36ba85e9e0bc25c07a030e87bce5240d25fbd9571a5b`.
The package includes the same 401 payload files used in run 0020, including
all 11 WP1441 loading images and both new menu resources. No saves are included.
Use the fresh `OPENMWPS3-W1444` input/display profile and start in 720p 2D.
In Options, Square focuses Draw Distance and D-pad Left/Right adjusts it.

`reports/input/wp1444-hardware-package-v6.json` records successful full raw
payload verification, finalized package-header checks, baseline preservation,
and the exact tested EBOOT. The first packaging invocation completed its
payload checks but failed while writing the receipt because a loop variable
shadowed the capacity result. The corrected `--verify-existing` path repeated
all runtime, stage and payload checks without rewriting the package or EBOOT;
it then completed the receipt and hardware-test notes successfully.

`reports/input/wp1444-final-visual-review.json` records the eight inspected
screenshots and their hashes. Host/native tests and bounded emulator routes
support this next hardware test; they do not qualify sustained whole-map
travel, instant texture availability, target frame rates, or stereo.

After package verification, hash-checked cleanup removed 48 superseded WP1444
native binary outputs, reclaiming 2,721,482,232 bytes. Sources, objects, identity
receipts, nativepack v18 comparison control, nativepack v19 delivery and all
owner files are retained. The cleanup receipt names each removed file.
