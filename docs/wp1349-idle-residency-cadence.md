# WP1349: bound idle residency scans

WP1348 completes the eligible near set, but an inherited idle return leaves
`mPs3ExteriorResidencyElapsed` expired after the first completed check. Later
frames repeat the registry scans even when the player and loading set are idle.
WP1349 resets that existing timer immediately before this idle return. The
native scene patch adds one assignment and braces; all eligibility, distance,
memory, loading-budget and active-work code is retained from WP1348.

The existing interval is 0.25 seconds of the game-loop duration supplied to
the scene. An object enabled immediately after an idle check can wait that
interval plus frame quantization before being discovered. Movement that begins
after idle is similarly subject to the existing interval. This is not a new
wall-clock deadline: slow frames and the engine's duration clamp affect elapsed
real time. Active loading/rebalance paths already reset the timer and retain
their cadence. No cached near-completion flag suppresses later changes.

## Host checks and source scope

The host runner extracts and compiles the actual time gate, old/new idle
branches, interval constant and active reset from the hash-pinned native scene
source. Loading decisions are explicit model inputs; this is a timing test,
not a complete host port of the scene or its memory allocator.

Over ten seconds of supplied frame deltas, idle scans change as follows:

| Calls per second | Original idle scans | Candidate idle scans |
| --- | ---: | ---: |
| 4 | 40 | 40 |
| 30 | 293 | 37 |
| 60 | 586 | 40 |
| 120 | 1,171 | 40 |

These are synthetic call rates with corresponding input deltas, not measured
hardware FPS or an assertion that the engine supplies unclamped deltas. Tests
also cover the exact interval boundary, zero duration, a long frame without
catch-up bursts, the eight-and-six near batches, a newly enabled near reference,
memory recovery, unchanged active-work timing and bounded response after idle.
Host session 87041 exits 0. Its fragments, outputs and compiler dependencies are
frozen in the source manifest. The source transformation reverses exactly to
WP1348; its original near-completion/census markers remain unchanged.

A fresh WP1348 audit, session 10991, exits 0 after checking 2,630 files.
The native build reproduces WP1348's production scene object as its control,
rebuilds that one object and retains 33 others. Both builds protect the same
45 original source/object files and seven applied engine source copies. Native
build session 69480 and finalization/audit session 6334 exit 0. The new audit
verifies 2,661 files, 585 imports and zero inline savres branches. All source
and object inputs are restored, and verified scratch archives are removed.

Native root: `artifacts/diagnostics/wp1349-idle-residency-nativepack-v1`.
Identity SHA:
`60f946eb49344c9bf51cd85d8f43a1f26f361672ee43fb1f2ff039fe441f9a71`.
Raw ELF SHA:
`34bc9c0c9373433bd8d1396e902c0b9f1b545261b2f45e962c6785c46812d2ee`.
Linked ELF SHA:
`e398e53db6463e2f97b9abe5054858668d93f95edb2043b0d1dc5aaf3ed4e389`.
EBOOT SHA:
`8328b57f8de3f12a9a60c0cb4e1ccc62f3cc80b8f2659a200ec7ceec9e4beb9a`.

The runtime review accepts WP1349 as the next engine baseline. Initial native
and assessor promotion flags retain their pre-review values; the acceptance
decision is in `reports/renderer/wp1349-runtime-review.json`. Hardware remains
WP1343 v2.38, with physical FPS still unverified.

## Closed runtime result

The 411-file north-facing fixture differs from WP1348 only in EBOOT. Shared
runner 16708 / tool session 67238 exits 0 after 326.715 seconds. RPCS3 stops,
configuration and INPUTCFG are restored, the temporary controller/profile is
removed, all 411 payloads and six owner files pass audit, and the lease releases.
MAG is notified. No OpenMW compiler or emulator remains active.

All eleven scene and four hand gates pass, with 32 nonempty hand records and
256 valid timing partitions. There are zero fatal/ENOMEM lines. Three captures
are inspected: images 1-2 show one actor each; image 3 shows four actors with
a guard clipped at the left/bottom edge and the left building door open.
Buildings, ground, smoke and HUD remain visible; hand/dagger appear in images
2-3. The generic menu-action gate remains false as in the baseline; separate
nearby gates pass and the original runtime results are preserved.

The initial-reference IDs, all 134 activation IDs, and all seventeen loading
updates retain the WP1348 counts/budgets/distances. At frame 229, the census
still has 142 residents, 141 near residents, zero eligible near omissions and
43 eligible far omissions. Every per-type count and nearest-dormant record
matches. No update is memory-blocked or retires an object; the last available
memory reading is 13,213,696 bytes. The census takes 3,272 us once and leaves
allocated heap unchanged at 144,498,080 bytes.

The settled comparison excludes loading, readbacks and the census interval,
leaving 218 world-phase measurements in each run. Mean world time falls from
2,032.711 to 1,295.390 us, a measured reduction of 737.321 us (36.27%). Median
world time falls from 1,511.5 to 1,098 us; the 90th percentile falls from 3,894
to 3,190 us. Native scan counts are not directly instrumented. The source and
host tests establish the timer behavior; these are measured CPU phase costs.

Across 250 ordinary engine samples, median total time is 166.805 ms versus
174.679 ms in WP1348. Actor activity and host scheduling differ; no isolated
whole-frame speedup or hardware FPS gain is established. MAG's heavy probes
were terminal at launch, while its existing LAN server/DNS and 255 autonomous
bots remained. Near the end, MAG announced plans for a user-requested server
restart; overlap with measurement was not verified. Retain that limitation.

The nineteen sampled main passes contain 150-319 submissions and
43,745-56,075 source triangles, with 1-8 repeated fingerprints and no capacity
overflow. Each keeps 15 terrain base, 44 terrain blend, one water and three
sky draws, with no stereo-eye routes. Short distance/fog and disabled distant
terrain/object paging remain. This checkpoint does not prove full nearby
parity, movement/cell-transition performance or the physical 30/60-FPS targets.

## Next rendering-cost investigation

`OsgRenderLeafBridge.cpp` still passes character strings into the resolver's
`const std::string&` query argument. In particular, the three
`shadowSpaceMatrixN` names are constructed for every leaf, and
`maximumShadowMapDistance`, `openmwPs3StereoEye` and
`ps3OpaqueDepthTextureUnit` also use literal queries. `resolvedFloat` and
`resolvedInt` currently accept `const char*`, creating the string when they
call the resolver. The WP1339 real-OSG test already distinguishes one allocation
for an ordinary long-name query from zero allocations for a prepared name.
It tests both present and missing uniforms at several state-stack depths.

Investigate reusing immutable query-name strings at these call sites, with
lazy initialization after startup. Keep resolving the live StateSet lists on
every query; do not cache resolved uniform pointers or values. Verify live
replacement/removal/type changes and the actual call-site allocation work,
then measure the native binding/lighting phases. This is a concrete candidate
within those costs, not evidence that all binding/lighting time is string
allocation. No renderer resolver change is included in WP1349.
