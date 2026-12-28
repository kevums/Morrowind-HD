# WP1348: finish nearby loading after the stationary target

WP1347 identified fourteen enabled references within the 2,048-unit near radius
that remained dormant after stationary loading crossed its target of 124.
WP1348 extends that stopped stationary path only enough to complete the near
set. It preserves the ordinary far-content target, activation and retirement
distances, near-first ordering, eight-reference update budget and 8 MiB near /
12 MiB far memory gates. Existing movement and camera-rebalance paths retain
their original rules. Newly enabled near references can be discovered after
settling; no cached completion flag suppresses that check.

The patch starts from WP1346 production, not WP1347's diagnostic scene. It adds
one decision helper and a near-only candidate filter. It retains a one-time
diagnostic census after no eligible near reference remains, with unchanged heap
and record-type accounting. The census is diagnostic-gated. The production
decision still scans for near candidates while stationary; its ongoing CPU
cost must be measured, not presumed negligible.

## Host and native evidence

The host simulation loads the observed gap in batches of eight and six while
43 far candidates remain dormant, even when those far candidates precede the
near candidates in the test vector. It covers the inclusive memory gate,
stop/resume after memory recovery, a newly enabled near reference, unarmed and
below-target cases, and unchanged filtering during legacy work. This test does
not claim to simulate actual engine allocations or native candidate ordering.
Host session 87887 exits 0. Its outputs and dependency closure are frozen.

A fresh WP1346 audit verifies 2,601 files. Native session 59384 exits 0 after
reproducing the original scene object exactly and compiling the candidate.
Finalization/audit session 67517 exits 0: 2,630 files, 45 protected originals,
585 imports, and zero inline savres branches. Only scene.cpp is rebuilt;
33 other game objects, including the collision-pool and map-copy fixes, are
retained. There are 34 controlled objects and seven applied engine source copies.
All external source/object inputs are restored. Scratch archives are removed
by the builder after verification; original evidence is retained.

Native root: `artifacts/diagnostics/wp1348-stationary-near-nativepack-v1`.
Identity SHA:
`ff2cb003d2d1d73208c91ff3973ecbe3e62ee7753b4e229c48533e0e0281fe03`.
Raw ELF SHA:
`31df16256ac1ab774f100b8e55d4e7c80bf4709e6a4d8e93bb191fc1ccc83df4`.
Linked ELF SHA:
`0c4d238dc0957638e998b2851a44b44187f1d22043a9586c6c84a60e6215fce8`.
EBOOT SHA:
`0938440bf8d0910accf1433dd67d038ce35e873e81309930168294a16ea79511`.

## Runtime fixtures

The standard 411-file fixture changes only EBOOT compared with WP1347 and
WP1346. It keeps the north-facing camera, Iron Dagger controller draw, 720p
mono, 4,096-unit far plane, weather fog, and disabled distant terrain/object
paging. The expected completion is 128 to 136 to 142 residents, reducing the
fourteen near omissions to zero while leaving 43 eligible far omissions.
Compare activation IDs and per-type census deltas as well as aggregate totals.
Frame costs must be reported against both WP1346 production and WP1347's
diagnostic, without interpreting emulator CPU measurements as hardware FPS.

Most of the missing references lie southeast behind the standard camera.
A separate fixture changes only camera yaw to 135 degrees at the same player
position. The pinned `mwscript/transformationextensions.cpp` implementation of
`OpSetAngle` converts degrees to radians. The fixture modifier verifies that
the one SetAngle line is the only script difference. This additional view is
for visual coverage and is separate from the unchanged-view timing comparison.
Reference residency alone does not establish visible pixels or occlusion.

The runtime review accepts WP1348 as the next engine baseline. Initial native
and assessor promotion fields retain their pre-review values; the subsequent
decision is recorded in `reports/renderer/wp1348-runtime-review.json`. Hardware
remains WP1343 v2.38. Full nearby parity, movement/cell-transition coverage and
physical PS3 performance remain unproven.

## Closed north-facing result

Shared runner 16364 / tool session 4759 exits 0. RPCS3 runs for 328.974 seconds
with zero fatal/ENOMEM lines. Shutdown, configuration/INPUTCFG restoration,
temporary controller/profile removal, all 411 payloads and six owner files,
and lease release pass. MAG is notified. Its offline population probes were
terminal before launch; its existing LAN server with 255 autonomous bots
remained in the background. This is not a globally isolated host benchmark.

All eleven scene and four hand checks pass, with 32 nonempty hand records and
256 valid timing partitions. Three losslessly converted captures are inspected:
one actor in each of images 1-2, and two actors in image 3 (the guard partly
obscured by the weapon). Buildings, ground, smoke and HUD remain visible; the
hand/dagger appears in images 2-3. The inherited generic menu-action gate stays
false, as in the baseline; separate nearby gates pass. Raw results are retained.

The two added batches are exactly eight and six, increasing residency from
128 to 136 to 142. Their ID multiset matches all fourteen near omissions from
WP1347, including the duplicate lantern/hook IDs. The original 120 activations
and initially retained IDs are preserved. Every added activation starts with
at least 8 MiB kernel availability, and no update is memory-blocked or retires
an object. The final update has 13,213,696 bytes available.

The final census at frame 198 counts 1,849 entries: 142 resident, 22 disabled,
and 1,685 enabled dormant. All 141 eligible near references are resident, with
zero near omissions. The 43 eligible far omissions remain dormant. Type deltas
are exactly eight statics, two doors, two lights and two activators; every
type's near-dormant count reaches zero. The observer takes 9,437 us once with
unchanged allocated heap, 144,493,536 bytes.

Excluding readback and census frames leaves 250 ordinary timing samples.
Median engine time is 174.679 ms versus WP1346's 194.984 ms and WP1347's
212.095 ms. Actor activity and host conditions differ; no isolated speedup or
physical FPS gain is established. The world phase rises from 0.304 / 0.297 ms
to 1.731 ms, consistent with the additional near-candidate scan. Rendering
still dominates: bindings and lighting together account for 32.49% of measured
render time, versus 20.64% viewer work outside named scopes and 14.43% resource
work outside cache preparation. These CPU intervals do not measure GPU time.

The nineteen sampled primary passes contain 150-268 submissions and
43,747-49,936 source triangles, with 1-8 repeated fingerprints and no capacity
overflow. Every sampled main pass retains 15 terrain base, 44 terrain blend,
one water and three sky draws, with no stereo-eye duplication. This does not
establish global absence of overdraw or visible coverage of every reference.

The new near scan runs after the existing elapsed-time gate, but the inherited
idle return does not reset that timer. Consider bounding idle scans to the
existing update cadence in subsequent performance work, with explicit tests
for new enabled references and movement responsiveness. WP1348 intentionally
does not change that cadence as part of the loading fix.

## Closed southeast result and acceptance

Shared runner 13856 / tool session 86501 exits 0 after 327.406 seconds. Shutdown,
input/configuration restoration, temporary profile removal, all 411 payloads
plus six owner files, and lease release pass. MAG is notified. Its three
bounded offline comparisons were active during this visual test. No OpenMW
compiler or emulator remains active after completion.

All scene/hand checks and 256 timing partitions pass, with 32 nonempty hand
records and no fatal/ENOMEM lines. The same fourteen additions load in batches
of eight and six. At frame 204, all counts and type deltas match the north
view: 142 residents, 141 near residents, zero near omissions and 43 eligible
far omissions. The last available-memory reading is 13,082,624 bytes. The
one-time census takes 6,810 us and leaves heap unchanged at 144,605,696 bytes.

Three additional captures are inspected. All show buildings, the stone wall,
water through the opening, rooftop smoke and HUD. Image 1 shows two guards,
one clipped by the lower edge. Image 2 shows three actors, two close enough
to be clipped by the lower edge. Image 3 shows one actor. The hand/dagger is
visible in images 2-3. Several newly resident parts are behind the stone wall;
no claim is made that all fourteen objects have individually identified pixels.

The changed view has 85-334 sampled submissions and 26,400-49,456 source
triangles, with 10 terrain base, 25 terrain blend, one water and three sky
draws per sampled main pass. Its 274.190-ms median engine interval is recorded
only as a contended, different-view measurement, not a paired regression.

The accepted scope is completion of the eligible near set for this fixture,
retention of the existing loading guards and far policy, and stable sampled
rendering in two directions. Six images and both closed evidence sets are
bound by the runtime review. Further work must address idle scanning and
render preparation cost without enabling distant land prematurely. This
checkpoint does not meet or establish the requested physical 30/60-FPS targets.
