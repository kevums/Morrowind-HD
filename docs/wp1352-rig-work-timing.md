# WP1352: rig cull, skinning and bounds timing

WP1351 located 88.66% of the previously unexplained viewer interval in culling.
The production `RigGeometry::cull` performs CPU skinning there. WP1352 measures
that work before selecting an optimization. It extends the WP1351 diagnostic;
WP1350 remains production and WP1343 v2.38 remains the hardware package.

## Scope

The existing single-threaded viewer opens two bounded observation windows:
update traversal and rendering traversal. The same 256-sample engine gate
controls both. The instrumented rig function records inclusive cull time and
seven exclusive phases:

* Prelude, including skeleton initialization and cached/update selection.
* Skeleton bone-matrix update.
* Array lookup, temporary bone-matrix allocation/fill and transform preparation.
* Influence-matrix blending and position/normal/tangent transforms.
* Array and drawable dirty notifications.
* Applying the resulting geometry to the existing visitor.
* Local cleanup, including temporary bone-matrix vector destruction.

Counters distinguish updated, cached and failed rig calls, bones, influence
groups, and position/normal/tangent writes. Counts use one update per existing
influence group; there are no per-vertex clocks or extra vertex traversals.
`updateBounds` is separately timed in the update window. No scene behavior,
geometry, skinning arithmetic, loading policy or viewer threading is changed.

Scope and window destructors clean up on early returns and exceptions.
Stale traversal numbers, overlapping scopes/windows, backward clock samples
and scopes escaping their window invalidate the frame. Atomic aggregation
does not add waits. The existing OSG observer still verifies the single-threaded
camera intervals and restored collection flags.

These CPU wall times include observer overhead. Rig entry/exit bookkeeping,
caller state push/pop, generic traversal and render-bin setup are outside the
measured rig scope. Skin time includes group counters and matrix blending.
This probe cannot establish an optimization gain or physical PS3 FPS.

## Verification

Host session 81187 exits 0. A deterministic clock verifies exact additive
phases, counts, disabled observation without clock reads, exception cleanup,
stale/nested/overlapping/escaped scopes, clock reversal and recovery. The
partition tests pass a known cull/bounds example and reject eleven corruptions.

A fresh WP1351 native audit (session 69771) passes 2,974 files. Native build
72283 reproduces both unchanged engine and rig objects exactly before adding
observers. It changes two consumers and retains 33; the inventory becomes 35
controlled objects, eight applied engine source copies and 48 protected
originals. Source/header/preparer/builder/test inputs are frozen during build.

Native build 72283 exits 0, with unchanged inputs and restored originals.
Finalization 74137 exits 0, with 585 valid imports, zero inline savres branches
and the full 39-input restoration recheck. The initial audit's stdout was
appended to its own checked finalizer log; its report is retained as
`wp1352-native-candidate-verification-initial-log-open.json` and is not the
accepted audit. Session 40940 re-audits the now-closed log, writing output to
a separate file, and passes all 3,009 files. No executable rebuild is needed.

* Native identity: `4b29b66b6da08a3d9ef59c7c47cf9a72a9c52bf23e5f5ce5b796d9337c7c46c7`
* Raw ELF: `a2e1aa2984ea0e3e56ac08d5925d8b45aaf988f1beee70b14677b6a0f6153c67`
* Linked ELF: `2b6ba1144c77c4fb44f62b76c910b67ee5a0f981fcd0619f1d476998bf99cd81`
* EBOOT: `8829647486e80f0bf01b0acfe2716ca2d48c512258b7acf55dd24bcbb0c8ac44`

Stage session 79425 exits 0 with 411 payloads and the unchanged north-facing
fixture script. Runner 23508 / session 76886 exits 0 after 333.988 seconds.
RPCS3 stops, main configuration and INPUTCFG restore, the temporary controller
profile is removed, all 411 payloads plus six owner files pass, and the shared
lease releases. MAG confirms its offline probe paused at simulated second 174
before launch and resumed after the CLOSED notice. Its live services remain
active throughout. No OpenMW compiler or emulator remains.

## Closed result and comparison limit

All eleven scene and four hand gates pass, with 32 nonempty hand records.
Initial/activation IDs, seventeen loading updates, kind totals and near-set
coverage match WP1351: 142 residents, 141 near, zero near omissions and 43
eligible far omissions. No memory blocks or retirements occur. Last/minimum
available memory is 13,082,624 bytes. Census frame 235 costs 4,701 us with zero
observer heap delta at 144,537,104 allocated bytes. Fatal/ENOMEM lines are zero.

The three inspected lossless captures show one, one and two NPCs respectively,
with textured buildings, ground, the ramp, chimney smoke and HUD. Captures two
and three show the hand/dagger. This view does not clearly expose the water
surface; each sampled primary pass routes one water draw and three sky draws.

The camera view differs visibly from WP1351: WP1352 aims higher. Base/blend
terrain draws change from 15/44 to 13/36 at frame 214 and remain 13/36 in all
three later captures; WP1351 retains 15/44. Draws range 150–269, triangles
39,746–49,820 and repeat fingerprints 1–7, with no overflow or stereo-eye work.
The startup script and near set match, but exact camera pose and draw membership
do not. The neutral virtual controller is recorded; the cause of the pose
difference remains unresolved. `reports/renderer/wp1352-camera-comparison.json`
records this limit. Establish a repeatable actual camera pose before comparing
speedups. The inherited generic menu-action failure remains in the raw result;
the separate direct-save scene/hand gates pass.

All 512 rig-window records and 256 OSG camera records pass frame, nesting,
partition and restoration checks. Across 250 ordinary frames:

| Work | Mean | Median | Share of cull time |
| --- | ---: | ---: | ---: |
| Rig cull, inclusive | 1.592 ms | 1.364 ms | 6.05% |
| Skinning loop within rig cull | 1.095 ms | 0.887 ms | 4.16% |
| Bone matrix preparation within rig cull | 0.197 ms | 0.169 ms | 0.75% |
| Other culling work | 24.710 ms | 24.350 ms | 93.95% |

Inclusive rig cull is 1.20% of rendering CPU; the skinning loop is 0.83%.
The seven rig phases sum to 397,986 us; the remaining culling work is
6,177,549 us. There are 3,700 updated rig calls, zero cached/failed calls,
20,199 bones, 78,495 influence groups and 385,104 position/normal writes.
No tangent writes occur in this fixture. Bounds updates have a 0.503 ms median
and account for 19.14% of the separate update traversal.

Overall engine/render medians are 190.689/131.428 ms versus WP1351's
163.577/117.565 ms. Actor work, host scheduling, observer cost and the changed
view prevent an isolated comparison. No speedup or hardware FPS is claimed.
The within-run diagnostic is accepted; production remains WP1350.

Final evidence seal session 30270 exits 0 after rehashing 7,459 distinct files.
The later camera-comparison addendum seal (session 59646) also exits 0: it
rehashes nine files, links the parent seal and verifies the camera evidence
matches those already sealed hashes. Both seals are retained in
`reports/renderer/wp1352-final-evidence-seal.json` and
`reports/renderer/wp1352-comparison-addendum-seal.json`.

Defer the affine skinning optimization hypothesis. First record actual camera
pose and resolve the view mismatch, then measure the remaining
`SceneView::cull/cullStage` setup, traversal/callbacks, reset/clean and sort/prune
work. Explicit creature/enemy visibility remains unproven; distant land stays
disabled.
