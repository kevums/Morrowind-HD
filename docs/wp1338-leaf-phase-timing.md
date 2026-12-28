# WP1338 leaf phase timing

WP1337 removes 96.49% of repeated index scans in the sampled native scene,
but the world callback outside shader dispatch and hand-target operations
still accounts for 68.29% of rendering wall time. WP1338 divides object
extraction into twelve non-overlapping intervals to choose the next
optimization from measured work.

The phases are entry checks, state entry, route selection, geometry,
bindings, raster state, lighting, view state, indices, draw preparation,
sink emission and state exit. Repeated primitives accumulate preparation
and emission separately. Early rejection only records phases reached;
exception unwinding closes the current phase. The observer rejects backward
clocks and overlapping leaf scopes. Disabled instrumentation reads no clock.

Totals live on the native world callback stack under its existing mutex.
They use the existing bounded engine/rendering diagnostic window and emit
one record per callback, after the census observes the first terrain frame.
No geometry, texture, index-validation algorithm, draw ordering, fog policy,
hand target, GPU wait or resource budget changes. The ordinary extraction
entry point remains uninstrumented. The cached entry point accepts an
optional totals pointer.

The planned native candidate rebuilds the two consumers of the new header
and retains 30 game objects from WP1337. Source snapshots and the incremental
builder bind this change to the preceding native identity. The audit also
checks that removing the new forward declaration and API parameter leaves
the primitive validation header identical to WP1337.

Host verification covers exact timing partitions with a deterministic
clock, disabled clocks, repeated phases, unwinding and invalid clocks.
Actual extraction retains cache hits, sink aborts and invalid-index rejection.
The original pipeline, seventeen cache comparisons and all five ordinary,
indexed and instrumented hand profiles are regression checks.

The closed-run assessor requires 256 exact engine/loop/render/leaf frame
joins, 19 scene/index/resource joins, valid closed scopes and exact phase
sums. It excludes four capture frames from ordinary timing summaries.
Leaf emission includes downstream shader/resource work; the detailed
partition subtracts nested measurements instead of counting them twice.
World time outside leaves includes bin traversal, callback setup/finish
and diagnostic reporting. All derived intervals must be nonnegative.

These are CPU wall intervals, including scheduling, synchronous waits and
observer overhead. Adding per-phase clocks can itself slow this diagnostic
build. They are neither RSX execution timings nor physical PS3 frame rates.
This work does not promote a hardware package or prove a performance gain.

## Verified results

Both host runs pass. Host v1 preceded a PS3-only reporting-order correction;
host v2 reruns the full suite on the snapshotted final source. On resumption,
all 56 files in the host evidence manifest rehash correctly. The historical
host report records the pause before native work; the completed runtime
review supersedes that status without altering the earlier evidence.

Native build session 99166 exits 0. Finalization and audit session 56092
exits 0 with 2,070 files checked, two consumers rebuilt, 30 objects retained,
40 protected originals restored, zero inline savres branches and 585 imports.
Native root: `artifacts/diagnostics/wp1338-leaf-phases-nativepack-v1`.
Identity SHA: `caa4ca035dc2446ffde8b0d1a5f2deca4763deb4be1062d88b82fe6110c21d8c`.
EBOOT SHA: `1938d47ffad6b97490428ad6db05115161bf27e71656c5e02f7afe09ae8f7383`.

Shared runner 23636, tool session 20435, completes in 331.793 seconds and
exits 0. The selected emulator is stopped, input/configuration restored,
temporary profile removed, and 410 payloads plus six owner files audited
before the shared lease releases. MAG is notified; its independent PS3
server and DNS are untouched. CLOSED evidence is
`reports/runtime/wp1338-leaf-phases-rpcs3-0001`.

All 256 engine/loop/render/leaf frame joins pass on frames 191-446. The four
capture frames are 198, 238, 302 and 398, leaving 252 ordinary frames. Every
leaf phase sum, active-scope check, source-derived nested subtraction and
scene leaf-count join passes. Ordinary frames cover 50,594 visited leaves
and 50,342 emissions. The measured rendering window has a 164.778 ms median
and accounts for 73.04% of engine wall time; the limiter median is 2 us.

| Detailed rendering interval | Share of rendering wall time | Median per frame |
| --- | ---: | ---: |
| Bindings | 28.22% | 46.815 ms |
| Lighting resolution | 19.58% | 32.584 ms |
| View resolution | 7.45% | 12.273 ms |
| State entry | 2.28% | 3.724 ms |
| State exit | 1.68% | 2.768 ms |
| Draw preparation | 2.91% | 4.774 ms |
| Index validation | 1.40% | 2.286 ms |
| Resource emission remainder | 9.99% | 16.510 ms |
| Viewer work outside named scopes | 14.09% | 22.086 ms |

Bindings, lighting and view resolution together occupy 55.25% of rendering
wall time. State entry/exit together occupy 3.96%. This directs the next
investigation toward uniform resolution, which is shared by the three costly
stages. `resolvedUniform` currently passes a `const char*` to OSG's
`getUniformPair(const std::string&)` inside the StateSet loop. Evaluate reuse
of that query string, preserving live values and OVERRIDE/PROTECTED semantics.
The measurements do not assign all three stage costs to string construction;
prove avoided work and compare the resulting native cost before claiming gain.

All 19 index/scene/resource joins pass. The retained validation cache serves
3,425 hits and 232 scans from 3,657 requests, scanning 84,009 of 2,700,993
requested indices (96.89% avoided). It rejects no index and still occupies
12,408 bytes. Resource samples show 567 geometry uploads, 433 non-capacity
invalidations, 76 texture uploads and zero geometry/texture capacity evictions.

All three saved views are inspected. The first is holstered with two actors;
the second shows the dagger/hand, one whole actor and part of the other at
the left edge; the third shows the angled dagger/hand and two actors. Buildings,
terrain, smoke and HUD remain. Routing retains terrain/water/sky, zero lowering
skips, 40 opaque snapshots and 32 nonempty hand observations with seven color
and seven depth leaves. Full visual/nearby coverage is not established.

Final residency is 102 objects, 1,747 dormant and 8,036,352 bytes available at
the activation floor. Loading and actor activity differ from WP1337. Rendering
median rises from 155.290 to 164.778 ms with the added clocks; this diagnostic
is no performance improvement and does not establish a causal overhead figure.
Full nearby coverage, memory pressure, stereo/Move and physical 30/60-fps
validation remain open before distant-land efficiency work.

Reports use the WP1338 prefix under `reports/renderer`; the combined checkpoint
is `wp1338-runtime-review.json`. WP1312 v2.37 remains the hardware package.
No hardware package is promoted, and the full port goal remains active.
