# WP1337 primitive validation reuse

WP1336 places 69.94% of measured rendering wall time in the world callback
outside shader dispatch and hand-target operations. This does not identify
one loop as the entire bottleneck. Source inspection does identify repeated
index validation: every indexed draw scans every UShort index before resource
lowering, even when the primitive and its vertex count are unchanged.

WP1337 adds a 256-entry, four-way cache owned by `NativeWorldDrawCallback`
under its existing mutex. It stores successful index-range validation only.
Mode, type, instance count and index-count divisibility remain checked before
lookup. A hit requires the same live primitive, dirty count, storage address,
index count and vertex count. A miss scans the original indices; an invalid
index still rejects the draw. Cache pressure replaces metadata and never
rejects or drops a draw. OSG observers do not retain the mesh itself and
prevent reuse after destruction, including allocation at the same address.
Index edits must call `dirty()`, as required for OSG buffer uploads and the
existing native geometry cache; storage/size changes are additionally checked.

The ordinary extraction API retains its uncached path. The native callback
uses an explicit cached entry point, so cache ownership and serialization
are visible and no global lock or thread-local runtime is added. Two native
consumers change; the engine, timing headers, resource cache, RSX device and
30 other previously linked objects remain unchanged.

Host checks compare original and cached extraction outcomes, ordering,
continuation state and exact rejection reasons across changed inputs. Direct
cache tests cover dirty edits, shrinking/growing vertices, buffer relocation,
index-size changes, capacity churn and destruction/address reuse. The existing
pipeline and first-person suites run as regressions; an indexed version of
the hand fixture additionally traverses the cache in all five profiles.

Bounded runtime records accompany existing nearby census callbacks, reporting
requests, hits, scans, requested/scanned indices, rejections, replacements and
cache size. The assessor joins them to the same 19 scene samples. Avoided scans
are measured against indices requested by those same candidate calls, avoiding
an assumption that actors moved identically in two runs. The existing 256-frame
rendering observers remain unchanged. Wall-time comparisons remain emulator
evidence, not physical PS3 FPS or GPU timings.

Host v2 passes all 17 extraction comparisons, lifetime/eviction checks, original
pipeline regressions and both ordinary/indexed hand fixtures across five
profiles. The host cache occupies 12,408 bytes. The initial v1 test compile
attempted to call OSG's protected destructor; the placement-lifetime fixture
now uses an explicit subclass with a public destructor. The failed log is
retained separately from passing evidence.

Native compile/link/finalization pass. The first audit caught an inherited
WP-1336 work-package label in the WP1337 builder's metadata. Only that label
was corrected, preserving the as-built identity and builder alongside a
hash-bound correction record; every other build field and the executable is
unchanged. The second audit passes with 2,071 files, 40 protected originals,
585 imports, two rebuilt consumers and 30 retained objects. EBOOT SHA-256:
`9ae6aa73dd0b89db10a1c87f3156d9095d92b5d712ad58eba02c1fafcde49e91`.

## Closed runtime results

The identical 410-payload fixture completes in 327.702 seconds under shared
runner 5180, tool session 91275 (exit 0). Input/configuration restore, all
payloads and six owner files pass the audit, and the shared handle releases.
MAG is notified. There are no fatal or CELL_ENOMEM lines. Closed evidence is
`reports/runtime/wp1337-index-validation-rpcs3-0001`.

All 19 validation/scene joins pass. The cache performs 275 scans and serves
3,370 hits over 3,645 requests. It scans 94,635 of the 2,697,555 requested
indices, avoiding 2,602,920 checks (96.49%). Native cache metadata is 12,408
bytes. There are 182 metadata replacements, no index rejections and no draws
lost to cache pressure. Each late sample has five misses totaling only 822
indices. Increasing cache size to remove those small scans is not the next
priority.

All 256 engine/loop/scope rows join on frames 199-454. Epochs, phase sums,
containment and the nonnegative mono partition pass. After excluding four
capture frames, the remaining 252 frames show:

| Measurement | WP1336 median | WP1337 median |
| --- | ---: | ---: |
| World callback remainder | 150.013 ms | 106.253 ms |
| Unattributed viewer work | 29.789 ms | 21.596 ms |
| Resource emission remainder | 20.940 ms | 16.012 ms |
| Engine rendering window | 212.999 ms | 155.290 ms |

Unchanged categories also become faster, while actor activity and loading
differ. These observations do not establish a causal whole-frame speedup or
physical PS3 FPS. The accepted improvement is reduced validation work in the
same candidate calls. The world-callback remainder still consumes 68.29% of
rendering wall time, warranting finer measurement of state-stack operations,
raster/uniform resolution and draw preparation. Existing clocks are CPU wall
timings and include waits, scheduling and observer overhead.

All three saved views are inspected: two actors in the first, one in the
second and two by the left stairs in the third; buildings, terrain, chimney
smoke and HUD remain. The second and third show the drawn dagger and blue-gray
hand. Scene checks retain water/sky and terrain-layer routing, zero lowering
skips, 40 opaque snapshots and 32 nonempty hand records with seven color and
seven depth leaves. Resource totals are 565 geometry uploads, 431 non-capacity
invalidations, 76 texture uploads and zero capacity evictions. Final residency
is 95 with 8,036,352 bytes available at the activation floor.

Full nearby coverage and visual parity, memory pressure, stereo/Move and
30/60-fps targets remain open. Reports are under `reports/renderer` with the
WP1337 prefix, including `wp1337-runtime-review.json`. No hardware package is
promoted; WP1312 v2.37 remains the hardware package.
