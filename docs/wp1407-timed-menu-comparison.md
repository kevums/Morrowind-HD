# WP1407: measured inventory work on the current renderer

WP1407 compares the WP1403 executable delivered in WP1405 with the isolated
WP1406 UI program-reuse candidate. It does not rebuild either executable.
Both use the same saved scene, GOTY masters/archives, conservative visibility,
graphics settings and controller sequence. Owner data stays shared; immutable
fixture files are hardlinked. The test fixture is not a distributable update.

The corrected mono observations pass the scoped runtime checks and independently
verified menu/recovery sampling checks. Native captures show the textured
inventory character and equipped dagger, followed by the restored world/HUD
with nearby buildings, ground, NPCs, fence and smoke.

| Mono inventory median | Control | Candidate |
| --- | ---: | ---: |
| Accepted menu samples | 57 | 57 |
| UI submission calls per frame | 554 | 554 |
| UI submission time | 13.667 ms | 12.633 ms |
| World callback time | 81.070 ms | 84.518 ms |
| Whole engine frame time | 138.706 ms | 141.706 ms |

UI submission is 7.57% lower in this pair; whole-frame time is 2.16% higher.
This is one RPCS3 static-interpreter pair with overlapping timing scopes and
host/scene variability. It does not establish an overall FPS improvement or
physical PS3 performance. Cache medians match: 553 batches, 12 geometry uploads,
230 geometry hits, zero capacity evictions and zero texture uploads.

Control has 58 pre-menu and 123 post-menu samples; candidate has 77 and 104.
Sampling discards the first 12 pre-menu frames and the first three frames in
each menu/recovery group. The UI group requires over 500 submissions per frame;
each accepted menu frame in the comparison has exactly 554.

## Input calibration and preserved failures

Control attempts 0001 and 0002 collected inventory but no post-menu samples.
Their reviews remain failed. Short presses and the earlier schedule did not
establish the intended open/close sequence; initialization includes a very
long first gameplay frame. The exact cause of each missed event is unproven.
V3 holds B for two seconds at 140 and 150 seconds, requests native inventory
readback at 145 seconds and ends observation at 190 seconds. Both matched mono
runs then contain the intended inventory and recovery phases.

The first comparison utility incorrectly required the isolated selection SFOs
to be identical. They differ in exactly the expected profile byte, W1403 versus
W1406. V2 verifies that one expected profile string per SFO is the only
difference; selection record and effective emulator configuration remain exact.
All 402 normalized payloads match except EBOOT. The six owner files match.
The first utility and its recorded failure are preserved.

The PowerShell closure invocation after attempt 0002 also had an invalid
external-exit-code guard on a PowerShell function. Closure itself succeeded;
the reviewer was subsequently run directly. Later invocations test `$?`.

## Observation boundaries

These are fresh bounded CLI observations using a virtual controller. The
user-stopped WP1401 Computer Use test remains stopped. Helpers read a host
launch record and fixed schedule; no guest log, memory or native capture is
inspected while its process is running. Guest evidence is collected and
reviewed after closure. Every input is recorded and the pad is neutralized.

The five native images per completed observation pass size, FNV and lossless
PNG conversion checks. Host PrintWindow screenshots are retained but are not
accepted as phase proof: attempt 0001 produced identical host images across
different requested phases. Native captures and timing establish the reported
phases. Rendering correctness outside the inspected frames remains untested.

Every runtime retains the generic session gate as false: the bounded host
observation stops before a normal session-summary/peaceful-shutdown boundary.
Separate scoped checks cover executable identity, content, renderer handoff,
survival, absence of assessed fatal/ENOMEM/UI failures, and restoration of
temporary profiles, configuration, title junction and diagnostic markers.

## Frame-packed result and closure

The frame-packed pair also passes all scoped checks and menu/recovery gates.
Its schedule keeps the same input/readback timings and extends only the
observation tail to 240 seconds. Control has 25 accepted menu and 186 recovery
samples; candidate has 27 and 181. Each menu frame again has 554 UI submissions.

| Frame-packed inventory median | Control | Candidate |
| --- | ---: | ---: |
| UI submission time | 13.312 ms | 12.854 ms |
| World callback time | 188.097 ms | 183.025 ms |
| Whole engine frame time | 285.017 ms | 269.633 ms |

The observed UI median is 3.44% lower and whole-frame median 5.40% lower in
this pair. Geometry-upload/cache-hit medians differ (15/227 versus 12/230),
so this is not an isolated shader-binding cost measurement. These results do
not establish a repeatable overall speedup; the mono total moved the other way.

All five captures in each stereo run contain two nonblank 1280x720 regions in
a 1280x1470 image, separated by a black 30-row gap. The inventory and later
recovery images were visually inspected in both eyes. They contain the preview,
UI and world, without a newly observed rendering regression in these frames.
Physical HDMI signaling, stereo comfort/depth accuracy and refresh timing
remain unverified. Sequential, side-by-side and Move behavior are not tested
by this work package.

All six runtime attempts and helpers are stopped. Independent closure checks
verify each owned process has exited and the shared lease is available; the
lock file is retained. Sessions are 77398, 22823 and 31442 for mono control,
78066 for mono candidate, and 84625/18219 for frame-packed control/candidate.
Native executables and the parked ROOT source are unchanged.

Evidence summaries are `reports/input/wp1407-mono-comparison-v1.json` and
`reports/input/wp1407-frame-packed-comparison-v1.json`. The completion seal
rehashes the observations, visual records and tool inputs and reconstructs
all generated runtime tools plus the corrected comparison tool.

Next, investigate the much larger world-rendering cost behind the open menu.
No physical freeze resolution, baseline promotion or new installable package
is claimed. WP1405 v2.50 remains the hardware update; newer hardware traces
are still needed for the New Game/stereo freezes. The full port goal is active.
