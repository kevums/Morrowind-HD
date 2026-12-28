# WP1309 — reproduce stale readback bands with a changing GPU source

The image-transfer helper returns stale pixels for GPU-produced sources in the
pinned RPCS3 runtime. The replacement raw-transfer helper passes the same source
comparison. `RsxRenderDevice::transferSurfaceToReadback` now uses that helper,
with its existing completion wait and cache handling. The first full-game run
has a clean color capture but an all-zero depth diagnostic. V1 is not accepted.
V2 restores the prior image-transfer path for depth and passes the full-game
color/depth readback checkpoint.
World draws, graphics settings, controller code, and the delivered WP1306
hardware package are unchanged.

## Evidence that selects the change

The new probe alternates two local RSX X8R8G8B8 color buffers and generates a
different pattern each round using scissored GPU clears. It uses 1280×720,
source pitch 7680, destination pitch 7808, and 134-row readback bands, with the
game's 1 MiB command / 2 MiB host memory. CPU code never fills the source image.
The RGB oracle identifies the current cell and round; undefined X8 alpha is ignored.

The first six-mode run completed in 9.457 seconds. All image-copy variants failed,
including additional reference waits before or after copy and a pre-copy cache
flush. Both raw-copy variants matched all 7,372,800 pixels per mode. Evidence:
`reports/runtime/wp1309-gpu-transfer-probe-0001` (probe v1).

Probe v2 uses the exact new production transfer helper and adds an image-then-raw
recheck of the same source, before any subsequent GPU write. Runtime
`reports/runtime/wp1309-gpu-transfer-probe-0002` completed in 11.343 seconds:

| Mode | Wrong RGB pixels | Same-source raw recheck |
| --- | ---: | ---: |
| GPU image / backend label | 1,205,040 | — |
| GPU image / reference completion | 1,227,504 | — |
| GPU pre-copy reference completion / image | 1,285,864 | — |
| GPU raw / backend label | 0 | — |
| GPU raw / reference completion | 0 | — |
| GPU image / pre-copy cache flush | 552,064 | — |
| Same-source image then raw | 418,432 | 0 |

Seven primary modes each check 7,372,800 pixels, and the paired raw recheck checks
another 7,372,800: 58,982,400 comparisons. All 22,118,400 raw-path comparisons match.
The first paired failure at (608,189), seed 49, returns `0x52bcd8` instead of
`0x6e08e4`: exactly the expected pixel 134 rows earlier in the source. This links
the failure to stale capture bands, consistent with the earlier coast PPM symptom.
It is not a hardware or complete-game-renderer proof.

Both runs verify the requested static interpreter, exit zero, restore prior
RPCS3 config/log/probe-file state, and contain no fatal/ENOMEM/trap condition.
The expected negative image controls mean `all_modes_pixels_match` is false.
The differential analyzer requires their failures AND successful raw controls,
including the same-source recheck; all ten checks pass. Reports:
`reports/renderer/wp1309-gpu-readback-differential.json` and
`reports/renderer/wp1309-readback-transfer-change.json`.

Final probe v2 EBOOT SHA-256:
`0468bd00ac435b167b49b4f4c9fdba89c1de4d57f39e74b5479271ad344ef311`.
Artifact `artifacts/diagnostics/wp1309-gpu-transfer-probe-v2` retains source,
shared helper, build script, map, hashes, and a zero-branch inline-savres audit.

## Implementation and checks

`platform/ps3/rsx/RsxReadbackTransfer.h` emits bounded M2MF operations through the
SDK's public Mode/Format/Offset APIs. It avoids the SDK's high-level unsigned-loop
bug found in WP1308. Transfers split at 2047 rows and fall back to separate rows
when pitches exceed the supported range. Source Y and destination padding are
retained. No new per-frame GPU wait is added to the game.

Five host cases check actual band addressing, multi-chunk copies, large pitches,
zero extents, and untouched padding/guard bytes. Six differential-analyzer tests
reject missing rechecks, missing failures, short samples, summary/trace drift,
timeout, and failed restoration. Two existing virtual-pad tests and three initial
terrain-skip tests pass. Three PowerShell scripts parse. The V1 full game build
completed successfully, including restoration transactions and a separate recheck
of four restored source hashes.

The shared probe builder/runner now accepts WP1309 while preserving WP1308's
defaults. The unchanged WP1308 static EBOOT was rerun through it in
`reports/runtime/wp1309-static-transfer-control-0001`: 11.662 seconds, all five
modes / 36,864,000 pixels pass, zero guest exit, and original files restored.

## Full-game V1: color succeeds, depth regression caught

Build session 45616 and packaging session 49633 both exited zero. Inline-savres
audit has zero branches and all five linked import-table checks pass. Native
artifact `artifacts/diagnostics/wp1309-readback-transfer-nativepack-v1` contains:

- Raw SHA-256: `46bd2ff406fe0bec6da0fa3cd26d5ca0653f8376fe63cf2f16251a54160f491a`.
- Linked SHA-256: `81ae87a0c347c4c562da36237e172b44ecfe2812be232238849cd04a625efb1f`.
- EBOOT SHA-256: `2c61df71173d88ce78e694589fdcebe9779caca5c1d999019238c6abe7ae0d2e`
  (18,546,464 bytes).

Stage `artifacts/diagnostics/wp1309-nearby-readback-rpcs3-v1` changes only EBOOT
from the WP1307 coast fixture. Runtime
`reports/runtime/wp1309-nearby-readback-rpcs3-0001` ran 320.767 seconds and passes
all 34 nearby and 15 terrain checks. Frames 268–283 each have ten weighted bases,
21 blends, one water draw, three sky draws and zero lowering skips. The three
existing extractor rejections remain. Eighty-two exterior update samples span
165.48731 seconds; minimum available memory is 22,585,344 bytes. These are static
interpreter diagnostic timings, not hardware FPS. All 409 payloads and six owner
files reverify; input record and pad profiles restore. Generic session-ready and
session-finished flags remain false; the harness stops the bounded runtime.

Frame 275 / buffer 0 produces a complete 1280×720 color PPM. Direct inspection of
it and an independent native-window image shows terrain, rocks, water, sky, ship
geometry and HUD, with one crosshair and no duplicated band. Files:
`artifacts/diagnostics/wp1309-nearby-readback.png` and
`artifacts/diagnostics/wp1309-displayed-coast.jpg` (+ sidecar). Exact simultaneous
frame identity is not established. Across x=0–1023, rows 402–535, the old WP1307
capture repeats 135,840 of 137,216 pixels from the preceding 134-row band; this
capture repeats only 22. This is a symptom comparison, not a whole-scene oracle.

The depth diagnostic regresses: V1 returns `depth_first=0x00000000` and
`depth_different=0`, whereas the prior control retains the cleared `0xffffff00`
and 536,071 different pixels. This does not establish a depth-rendering failure;
it makes the new depth readback unusable. V1 must not be promoted. Full report:
`reports/renderer/wp1309-coast-readback-v1.json`.

`tools/analyze_coast_readback_wp1309.py` adds six checks tying color completeness
and nonconstant depth to the existing executable/capture audits. It rejects V1
and passes the prior WP1307 control run 0003. Six analyzer tests cover the observed
zero plane, clear-only depth, missing depth, truncated RGB and ambiguous markers.

## V2 color/depth checkpoint verified

The completed V2 build was recovered after its original tool handle expired.
Completion markers and the native artifact are present; all eleven authoritative
restoration identities reverify in `RESTORATION-RECHECK.json`. Packaging exits
zero, with zero inline-savres branches and all five import-table checks passing.
Artifact `artifacts/diagnostics/wp1309-readback-transfer-nativepack-v2` contains:

- Raw SHA-256: `07b8280b5086f5b3605c22338943700f2b8888084707a764dfbbe89c1f745a32`.
- Linked SHA-256: `00dfe2f8ebeb17095f3c153dc6201bf8c6c9ad9156213876738d3b7ef5c63c7c`.
- EBOOT SHA-256: `b52058814353bed758d5214618c37853a29f6932bde5e85da01391ca8de50277`
  (18,547,056 bytes).

`transferDepthSurfaceToReadback` preserves the original image-copy commands for
main and shadow depth diagnostics. Color retains the bounded raw helper. No
extra per-frame wait is added. Runtime
`reports/runtime/wp1309-nearby-readback-rpcs3-0002` completes in 327.575 seconds,
with 34 nearby, 15 terrain and six color/depth checks passing. Frames 266–281
retain ten weighted terrain bases, 21 blends, one water draw, three sky draws and
zero lowering skips. Minimum available memory is 22,585,344 bytes. Eighty-four
exterior updates span 169.032913 seconds. These timings do not establish FPS.

Depth again has its cleared `0xffffff00` sky value and 520,625 different pixels.
The color PPM and independent display have no repeated band; one crosshair is
visible. Files: `artifacts/diagnostics/wp1309-v2-nearby-readback.png` and
`artifacts/diagnostics/wp1309-v2-displayed-coast.jpg` (+ sidecar). Their frame and
camera positions do not match exactly. The PPM is frame 273, before two additional
other-category draws appear at frame 274. It has fewer rocks than the V1 image,
consistent with continued object loading; exact object identities were not
traced. This capture is not a settled-scene or complete-rendering oracle.

All 409 payloads and six owner files reverify. Input state and temporary pad
profiles restore; the selected emulator stops. An unrelated project's idle
RPCS3 remains running. The process guard now compares executable paths, retaining
conservative rejection of unknown paths. Six guard cases and a live matching /
unrelated process check pass. Shutdown still targets only the launched PID.

Two preflight failures were resolved before this successful run. The first guard
incorrectly rejected the unrelated executable. The second allowed launch after
a 20-second helper wait expired without readiness, leaving the requested profile
missing. The harness now requires READY plus the profile file, with a 90-second
bound and owned-helper cleanup on failure. The successful retry observed READY
in 400 ms. Logs are preserved as `artifacts/wp1309-nearby-readback-runtime-v2.log`,
`...-v2b.log`, and successful `...-v2c.log`. These host fixes do not fix physical
PS3 controller timeout recovery.

Report: `reports/renderer/wp1309-coast-readback-v2.json`. The readback checkpoint
is accepted; full nearby rendering, settled object readiness, frame cost and the
production hardware package are not promoted. The next fixture targets Seyda
Neen buildings and an existing NPC through a startup script using this EBOOT.

Nearby buildings, actors, effects, hands, whole-frame cost, hardware FPS, stereo
and the owner's physical controller timeout recovery remain open. A read-only
review confirms the SDL PS3 driver reuses port numbers as instance IDs, and SDL
can retain detached handles with those IDs. OICS can also open an existing
controller twice but retain one map entry. This remains a reconnect hypothesis;
no SDL/controller fix or physical timeout reproduction was made here. Distant
terrain stays off while nearby requirements are addressed.
