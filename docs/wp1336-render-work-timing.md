# WP1336 nested rendering work timing

WP1335 attributes 74.0% of the ordinary measured engine wall time to
`renderingTraversals`, with the outer frame limiter almost idle. That rendering
call contains drawing, traversal and waits, including the native swap hook
starting the next native frame before returning. This diagnostic identifies
where that time is spent; it does not change rendering or cache policy.

`RenderWorkTiming.hpp` collects 12 inclusive categories only within the bounded
WP1335 rendering window. Sixteen scopes cover world callbacks, finite shader
dispatch, native resource emission, geometry and texture ensure paths, UI and
cursor submission, frame begin/present, flip waits, idle waits, presentation
pacing and first-person target operations. The scopes add no GPU waits and
emit no per-draw logs. One aggregate row joins each engine timing row.

The counters are atomic. A scope still active at the end of rendering makes
the frame invalid. A scope from an old collection epoch is not credited to a
new frame. Host tests cover nested timings, disabled observers, unfinished
workers, epoch crossover and recovery, plus all 256 existing engine/loop pairs.
The initial host compile rejected a nested static atomic-counter declaration;
moving that counter type outside the enclosing class resolved it before native
compilation. Successful host evidence is in `wp1336-render-work-host-v2`.

## Interpretation

Raw counters include their child scopes and must not be summed. The mono
assessor checks the source nesting and nonnegative subtraction before using
the following partition:

| Parent measurement | Included child work removed for exclusive remainder |
| --- | --- |
| World callback | Shader dispatch and first-person target operations |
| Shader dispatch | Native resource emission |
| Native resource emission | Geometry and texture ensure paths |
| Frame begin | Flip wait |
| Frame present | Presentation cadence and idle waits |
| Engine rendering window | World callback, UI submission, frame begin and frame present |

The last remainder is unattributed viewer work, not a pure cull-time metric.
The renderer scopes are CPU wall times including synchronous waits and
diagnostic overhead. They are not GPU execution timings or displayed FPS.
The partition is only accepted for this mono fixture; stereo sequencing and
other concurrent rendering models need their own evidence.

The comparison retains the WP1335 settings, saved scene, delayed Iron Dagger
input and later captures. It excludes capture/nested-viewer frames from the
ordinary timing summary. Source snapshots preserve all six existing files
before modification and all seven candidate files. Five `.cpp` changes only
add the include and scope declarations; the existing engine timing header
opens/closes the collection window and reports it. The new header introduces
the counters. The native plan rebuilds six consumers and retains 26 objects.

Native compilation and finalization pass. The audit rehashes 2,074 files,
verifies six rebuilt consumers and 26 retained objects, all 40 protected
originals, zero inline savres branches and 585 valid imports. The finalized
EBOOT SHA-256 is
`d6abe2b3c14fe388d93b5459d97377d2babc4b91239dec6648932039b344fc1f`.

## Closed runtime results

The identical 410-payload fixture completes in 334.462 seconds under shared
runner 6028 (tool session 83900, exit 0), after MAG's explicit handoff. RPCS3
stops, input/configuration restore, all 410 payloads and six owner files pass
the audit, and the shared handle releases. MAG is notified and has the next
slot. Closed evidence is `reports/runtime/wp1336-render-work-rpcs3-0001`.

All 256 engine/loop/scope rows join on frames 205-460, with valid epochs, zero
active scopes, no caught exceptions, exact phase sums, outer containment and
nonnegative mono subtraction. Excluding four capture frames leaves 252:

| Exclusive partition | Share of rendering wall time | Median per frame |
| --- | ---: | ---: |
| World callback remainder | 69.94% | 150.013 ms |
| Viewer unattributed | 13.80% | 29.789 ms |
| Resource emission remainder | 9.88% | 20.940 ms |
| UI submission | 2.49% | 5.294 ms |
| Shader routing remainder | 1.67% | 3.559 ms |
| Geometry ensure | 1.16% | 2.344 ms |
| Flip wait | 0.40% | 0.816 ms |
| Texture ensure | 0.26% | 0.481 ms |
| Other present work | 0.26% | 0.543 ms |
| Other frame-begin work | 0.12% | 0.156 ms |
| Hand-target operations | 0.014% | 0.032 ms |
| Presentation cadence | 0.002% | 0.004 ms |
| Idle waits | 0% | 0 ms |

Shares are sums over all ordinary frames; independent medians do not add to
the median frame. Rendering is 75.23% of ordinary engine wall time, with a
212.999 ms median. The outer limiter median is 2 us. These are instrumented
static-interpreter measurements. The increased median over WP1335 cannot be
assigned solely to observer overhead: actor activity and loading also differ.
Neither a hardware FPS result nor a performance gain is established.

Scene checks pass for terrain layers, water/sky routing, zero lowering skips
and 32 nonempty hand records with seven color and seven depth leaves. All three
later captures were inspected: two actors, nearby buildings, terrain, chimney
smoke and HUD remain; captures 2-3 show the drawn dagger and blue-gray hand.
Resource totals over 19 selected callbacks are 570 geometry uploads, 436
non-capacity invalidations, 76 texture uploads and zero capacity evictions.
Final scene residency is 95 with 8,167,424 bytes available at the 8 MiB floor.
Full visual parity, nearby object completeness and all requested modes remain open.

## Next optimization target

The world-callback remainder includes extraction/state resolution, validation,
callback setup/finish and observer overhead outside the nested shader/hand
scopes. It is not exclusively index validation. Source inspection identifies
one concrete repeated path: `OsgRenderLeafBridge.cpp:2145` invokes
`validatePrimitive` before every draw, whose line 2383 scans every UShort index,
including unchanged static meshes. Evaluate bounded validation reuse keyed
to primitive lifetime, modified count and vertex count. Preserve mode/type/
range rejection and test changed, deleted and replaced inputs. Measure the
result in the same scene before accepting an optimization; the loop's own
cost is not yet separately established.

Reports are `wp1336-render-work-assessment.json`, `wp1336-render-work-routing.json`
and `wp1336-runtime-review.json` under `reports/renderer`. No hardware package
is promoted. Hardware testing still uses WP1312 v2.37; the nearby, stereo/Move
and 30/60-fps goals remain open.
