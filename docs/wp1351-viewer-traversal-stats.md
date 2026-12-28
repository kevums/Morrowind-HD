# WP1351: viewer traversal statistics

WP1350 leaves 22.52% of measured rendering CPU time outside the native world,
UI and frame-lifecycle scopes. WP1351 observes the pinned OSG renderer's
existing cull/draw timestamps to locate that cost. This is a diagnostic-only
engine build; WP1350 remains the production baseline and WP1343 v2.38 remains
the hardware test package.

## Measurement and preservation

The engine temporarily enables only each active viewer camera's `rendering`
statistics for the existing bounded engine-sample window. It reads the six
current-frame begin/end/duration fields after rendering and restores the
previous collection flags. The observer holds at most eight cameras and
requires the existing viewer to be single-threaded. It does not change the
threading model or enable scene/GPU statistics.

Null or shared statistics, excess cameras, stale/missing timestamps, invalid
durations, replaced statistics and mismatched frames invalidate the evidence.
RAII restores collection flags if rendering throws. The parser additionally
rejects overlapping camera intervals and any negative exclusive remainder.

The source-level nesting is:

* `osgViewer::Renderer::cull_draw` measures `SceneView::cull` and `SceneView::draw`.
* Native world and UI callbacks execute within the draw traversal.
* `ViewerBase::renderingTraversals` performs context operations and buffer swaps
  outside those traversal intervals. The PS3 SDL window calls native frame
  begin/present from make-current/swap operations.

The resulting exclusive viewer remainder is cull time, draw time outside
native callbacks, and viewer time outside traversal/frame lifecycle. Their sum
must reconstruct the previously measured remainder on every accepted frame.
Setup and read/restoration costs are timed outside the existing rendering
interval. OSG's own statistics publication stays inside it, so the remaining
viewer cost includes that observer overhead. These CPU wall intervals are not
GPU execution time or physical PS3 FPS.

## Host and native checks

The real-OSG host test passes two-camera capture, original flag restoration,
exception cleanup, disabled observation, statistics replacement, and nine
invalid-evidence cases. The analysis test reconstructs known intervals and
rejects corruption, overlap, threading and non-restored flags.

The native builder starts from WP1350, reproduces its exact engine object,
then compiles one changed consumer and retains the other 33 controlled objects.
All seven applied engine source copies are retained except the diagnostic
engine overlay. It explicitly protects the selected original engine object,
bringing the protected-original inventory from 45 to 46. An initial preflight
retained the old count and stopped before mutation; that assertion was
corrected and the original failed log is preserved.

The controlled engine object reproduces exactly. The native audit passes
across 2,974 files, with 585 valid imports, zero savres branches and all
restoration checks passing. Verified scratch archives are removed.

* Native identity: `391e7a7083d923fb1a1478cbe0cd3f32f75abdefabfc9bcb4d77a86eccea822a`
* Raw ELF: `f7ed5b7f21e1323ad56e0122b9064a476cf3fa053f97b013a87be96944b6d0c5`
* Linked ELF: `4d8e80c5f8f369bea16ef88850050e9411bdf70101ba7c8cda3ca082afd4be41`
* EBOOT: `69ec66235d03af33f3012d1fd52f61e8945e7bd216ce6aec220d1334906117d1`
* Native root: `artifacts/diagnostics/wp1351-viewer-stats-nativepack-v1`

## Closed runtime result

Runner 2672 / tool 12299 exits 0 after 327.172 seconds, with zero fatal/ENOMEM
lines. RPCS3 stops, configuration and input restore, the temporary profile is
removed, all 411 payloads plus six owner files pass, and the shared lease
releases. MAG confirms its offline probe paused at simulated second 66 before
launch; it is notified after closure to resume. Its live services stay active.

All eleven scene/four hand gates pass, with 32 nonempty hand records. Coverage,
initial and activation IDs, kind totals and loading policy match WP1350:
142 residents, 141 near, zero eligible near omissions and 43 eligible far
omissions. No activation blocks or retirements occur. Last available memory is
12,951,552 bytes. The census at frame 203 takes 3,512 us with zero observed
heap-allocation delta. Heap at that point is 144,721,040 bytes; this diagnostic
has additional statistics storage, and that cross-run difference is not an
isolated allocation measurement.

Three lossless inspected captures show two NPCs each, buildings, ground,
chimney smoke and HUD; the hand/dagger appears in captures two and three.
Every sampled main pass contains fifteen base terrain, forty-four blend,
one water and three sky draws, with zero stereo-eye work and no fingerprint
overflow. Draws range 150–259, triangles 44,663–50,022 and repeats 1–8.
The inherited generic menu-action failure remains in the original raw result;
this direct-save fixture is evaluated by its separate scene/hand gates.

There are 256 valid current-frame camera records, one camera per frame,
single-threaded mode, restored collection flags and no overlapping intervals.
Across 250 ordinary frames after readback/census exclusions:

| Exclusive viewer work | Mean | Median | Share of viewer remainder |
| --- | ---: | ---: | ---: |
| Cull traversal | 24.342 ms | 22.439 ms | 88.66% |
| Draw outside native callbacks | 2.541 ms | 2.191 ms | 9.25% |
| Outside traversals and frame lifecycle | 0.572 ms | 0.478 ms | 2.08% |

Culling accounts for 19.82% of measured rendering CPU time. The three parts
reconstruct all 6,863,603 us of the viewer remainder over the selected frames.
Observer setup has a median cost of 12 us and read/restoration 52 us; OSG's
statistics publication cost remains inside the viewer remainder. Overall
engine median is 163.577 ms versus WP1350's 165.451 ms, while rendering median
is higher (117.565 versus 113.450 ms). This diagnostic does not establish a
speedup; actor work, scheduling and observer cost differ.

The diagnostic is accepted in `reports/renderer/wp1351-runtime-review.json`.
The detailed partition is in `reports/renderer/wp1351-viewer-stats-assessment.json`.
Final evidence seal session 48533 exits 0 after rehashing 6,973 distinct files;
`reports/renderer/wp1351-final-evidence-seal.json` records the passing seal.
Production stays WP1350, and hardware stays WP1343 v2.38.

Next measure `SceneUtil::RigGeometry::cull` within that culling interval. Source
inspection shows per-update bone-matrix allocation and CPU position/normal/
tangent transforms there. Their costs remain unmeasured; distinguish them
from generic traversal, bounds and render-bin preparation before choosing an
optimization. Explicit creature/enemy visibility still needs evidence, and
distant terrain remains disabled.
