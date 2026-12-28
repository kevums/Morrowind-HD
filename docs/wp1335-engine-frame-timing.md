# WP1335 bounded engine and main-loop timing

WP1334 removes texture-slot churn in the sampled nearby scene but does not
establish whole-frame cost. Its 19 callbacks still upload 554 geometries, with
zero capacity evictions. Most recurring uploads invalidate existing mesh data;
animation can require these updates. Do not suppress them without identifying
their cause and preserving animated actors, equipment and effects.

This diagnostic adds CPU wall timing to the existing engine frame and outer
loop. It changes no rendering, visibility, cache, input or simulation policy.
`platform/ps3/renderer/EngineFrameTiming.hpp` is included by an additive engine
overlay after the verified WP1332 window fix, on the complete WP1334 native
game. One engine consumer rebuilds; the other 31 objects remain.

The existing nearby diagnostic opt-in enables timing. Reporting begins after
the first observed main-scene terrain pass and stops after 256 engine frames.
No diagnostic clock reads or output occur when disabled or after that bound.
The engine row splits prelude, input, sound, Lua synchronization, state,
scripts, mechanics, PS3 gameplay input, physics, world, TES3MP, GUI, resource
maintenance, events, scene update traversal, tracked hands, focus, Lua start,
rendering traversals and Lua finish. Compiled-out phases remain zero.

The outer loop records advance/setup, the engine call, post-frame work and
the frame limiter. Each row carries the starting and ending viewer frame,
since loading screens can render additional viewer frames inside one engine
frame. Durations must be nonnegative, phase sums must equal their total, and
the outer engine bucket must contain the inner total. Exceptions are flagged.
The report joins later scene samples to engine frames without nested viewer
frames and separately summarizes frames without the four diagnostic captures.

These are CPU-thread wall times, including waits and OS scheduling. Rendering
includes every traversal and native wait inside the viewer call. No GPU wait
or readback is added by the timing code. Engine timing output is excluded from
its own total and included in the outer engine bucket; loop output is excluded
from the outer total. Neither total establishes displayed FPS. The simulation
interval can be capped at 200 ms and must not be substituted for measured time.

The host probe verifies disabled and pre-terrain silence, exactly 256 reported
frame pairs, exact phase sums and outer/inner containment. Its controlled 2 ms
wait is attributed to physics. Native compilation/link/finalization pass with
one rebuilt engine consumer and 31 retained objects. The audit rehashes 1,986
files, checks all 40 protected originals, zero inline savres branches and 585
valid imports. Two unchanged archives reproduce exactly.

| Artifact | SHA-256 |
| --- | --- |
| Raw ELF | `7a0403e9eb6c2e20766b9451cfb3d8fd3e28262e051e9abb875ad9abe77765d3` |
| Linked ELF | `05a3a604c3892b7bbd96620da855d0c006bdb1f3640b8c604c0aa41432e2fe9d` |
| EBOOT.BIN | `eab91360a757c1d45288ed2ab66986edf229be9b5d28ee7304b42d6c09b0cc3d` |

## Closed runtime result

`reports/runtime/wp1335-engine-timing-rpcs3-0001` completes in 327.153 seconds
using the WP1334 settings, save and delayed weapon input. The shared runner
(PID 15300, tool session 74820) exits 0 after stopping RPCS3, restoring all
input/configuration identities and auditing 410 payloads and six owner files.
MAG is notified of release and takes the next slot. No fatal or cell-memory
errors occur. The direct-save fixture does not pass the unrelated generic
menu-action gate; renderer handoff and the separate scene/hand gates pass.

All 256 engine/loop pairs pass monotonicity, exact phase-sum and containment
checks, covering frames 180-435. No caught exceptions or nested viewer frames
occur. Frames 187/227/291/387 contain diagnostic captures; the ordinary summary
uses the other 252 frames. These selected frames are not the entire run.

| Ordinary-frame engine phase | Share of engine wall time | Median |
| --- | ---: | ---: |
| Rendering traversals | 74.0% | 185.239 ms |
| Physics | 11.2% | 28.836 ms |
| All remaining phases together | 14.8% | Not additive |

The outer frame limiter has a 2 us median and 1-4 us range. This observed run
is spending its time inside the engine rather than sleeping in that limiter.
The 74% rendering bucket includes CPU traversal, native draw submission and
waits inside `renderingTraversals`; it is not a GPU utilization measurement.
These RPCS3 static-interpreter values establish the next investigation priority,
not physical PS3 timing or a performance gain from the diagnostic itself.

Across the same 19 selected scene callbacks, geometry uploads remain 554,
invalidations 420 and capacity evictions zero. Texture uploads are 77 with
zero capacity evictions and 2,686,272 staged bytes, retaining the WP1334 slot
improvement. Early submissions are 150-227 and callback samples 97,915-170,917
us; later submissions are 176/190/240. Final scene residency is 103 with
8,167,424 bytes available, still below the unchanged 8 MiB activation floor.
Do not interpret residency variation across these animated runs as a gain.

All three later images in `artifacts/diagnostics/wp1335-timing-review-v1` were
inspected: first holstered, then drawn dagger and blue-gray hand, with buildings,
terrain, moving actors, smoke and HUD retained. The third capture shows three
actors. All 32 nonempty hand records contain matching seven color/seven depth
leaves; there are 40 snapshot records. Full nearby parity and animation fidelity
remain open.

Next separate rendering traversal, world/hand/UI draw submission and native
present/wait costs. The callback is `NativeWorldDrawCallback::drawImplementation`
in `OsgNativeWorldBridge.cpp`; `RsxRenderDevice::beginFrame/presentFrame` own the
native lifecycle. Do not add GPU waits to obtain timings. Identify changed
geometry arrays/modified counts before deciding which uploads can be avoided.
Nearby memory residency and missing content remain ahead of distant land.

The controller reconnect hardware package remains WP1312 v2.37; no new package
is promoted. The complete 30/60-fps, stereo/Move and content goals remain open.
Reports are `wp1335-engine-timing-assessment.json`, `wp1335-engine-timing-routing.json`,
`wp1335-runtime-review.json`, `wp1335-timing-host-check.json`,
`wp1335-geometry-cause-baseline.json` and `wp1335-native-candidate-verification.json`
under `reports/renderer/`.
