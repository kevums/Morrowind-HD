# WP1373: reuse immutable UI program bindings

The user's physical 720p frame-packed and New Game freezes remain unresolved.
The latest delivered package is WP1375 v2.45. This candidate addresses
the separately reported menu cost while console diagnostic logs are pending;
it does not change video configuration, waits, or New Game behavior.

The recorded WP1368 inventory samples contain 537 UI bridge batches per
sample and a median 17,136 microseconds in UI submission, compared with
5,787 before inventory. These overlapping interpreter timings are not
hardware FPS or a controlled performance comparison. Preview rendering
completes three times in that observation, without a continuous retry loop.
See `reports/renderer/wp1369-menu-cost-review-v1.json`.

## Change

The previous `submitUi` uploads the UI vertex program, selected fragment
program and identity texture matrix for every packet. WP1373 retains that
binding across consecutive UI draws of the same mono/MRT kind. The first
draw and every mono/MRT switch bind all three again.

The state belongs to the backend instance. Every backend method that writes
programs or vertex constants invalidates it, as do all eight corresponding
render-device methods, including diagnostic paths. Frame, initialization,
shutdown, surface observation, external surface invalidation, map, hand-depth
and shadow boundaries invalidate it conservatively. The source preparer
discovers program writers and the host verifier independently checks their
entry statements against the final candidate.

Viewport, scissor, color masks, blend setup/teardown, texture-cache
invalidation, texture binding, vertex arrays, command-buffer headroom,
flush cadence and draw order remain per packet. The WP1205 fix that
invalidates both world bindings after UI is retained on every UI draw.
Preview registration, generation checks and borrowed ownership are unchanged.
The WP1372 bounded wait checkpoints are retained byte-for-byte except for
the explicit UI invalidations in unrelated render-device program writers.

Three candidate files are prepared over the pinned WP1372 native identity:
`RsxNativeWorldBackend.hpp`, `RsxNativeWorldBackend.cpp` and
`RsxRenderDevice.cpp`. ROOT remains the older WP1350 source between builds.
The preparer and compiler reconstruct the accepted controls transactionally.

## Host evidence

`reports/renderer/wp1373-ui-program-host-v1.json` records a passing ASan/UBSan
comparison with 351 hashed files. It compiles the actual control and candidate
`submitUi`, handle lookup, accounting, flush cadence, surface observation and
surface invalidation methods. The actual backend fields and inline program
invalidation are retained; only access and unused vtable plumbing are adapted
for the fixture. RSX calls and the unchanged texture-binding boundary are
recorded, not GPU executed.

Both versions submit 786 draws and the same 28,173 recorded commands and
draw-state entries. Program/identity uploads fall from 787 to 126 across the
full sequence, including a texture-binding failure. In the uninterrupted
537-draw inventory-style sequence, they fall from 537 to one. Test cases vary
geometry, textures, viewport, clipping, masks, blend factors, wrapping,
filtering, anisotropy, LOD and mono/MRT selection. They also cover foreign
program writes, borrowed previews, missing/stale resources, frame/shadow
rejection, command-buffer failure/rotation and texture-binding failure.

The comparison requires all non-program command records to match exactly
and verifies the effective programs and identity matrix at every draw. It
does not establish pixel output, actual command-buffer word savings,
emulator speed or physical PS3 performance.

## Native build

All four affected control translation units reproduce the accepted object
bytes exactly. The candidate rebuilds `GameShellBootstrap`,
`LegacyGlRsxCommandSink`, `RsxNativeWorldBackend` and `RsxRenderDevice`,
retaining the other 35 selected units. Consumer discovery includes Ninja's
dependency records and the previously retained objects. Link and SELF
generation pass with 585 imports and zero savres branches; ROOT and engine
sources restore. No RPCS3 process ran during the shared-lease build.

Nativepack: `artifacts/diagnostics/wp1373-ui-program-nativepack-v1`.
Identity: `d366a7a34448ebd2211ae847e8cad5ceb2173ba1274b6a0bda8858804c9f6002`.
Raw ELF: `0889d072319bf774937fc81e359e132dac4b75df6a567cadceb24f87a0380a6c`.
Linked ELF: `c73c5345526fc95009e7d41a3918575a40e6b310ed8e34691f275bb4c34205e5`.
Unisolated EBOOT: `e61651e00e73c31be8653a1249f1b2ec6c0c7365150c284ca4569ae8fc712f93`.

The independent audit passes with 4,605 rehashed files in
`reports/renderer/wp1373-ui-program-native-audit-v1.json`. It verifies each
selected dependency set and compile command, exact control bytes, only the
three intended source changes, retained objects and engine archives, link
input replacement, executable seals, imports and restoration. Native build
and audit are terminal; the shared build lease was released.

## Closed isolated runtime observations

`wp1373-mono-ui-rpcs3-0001` (347.848s) and
`wp1373-frame-packed-ui-rpcs3-0001` (350.355s) are CLOSED. Both pass all 40
scoped checks, with no fatal/ENOMEM/UI submission errors. Each verifies 411
fixture files and six owner content files and restores input, configuration,
profile, marker and capture state. Their generic session gates remain false.
Frozen runner/helper inputs were unchanged; guest evidence was read only after
closure. Shared leases were released and the MAG task was notified.

Both use isolated EBOOT
`cf416ce8350d33a3d7b0e84a4690a8ac83743e9059453e8264933d9e07f8c173`.
Isolation rechecks exactly 152 fixed-length replacements and five unchanged
executable sections. The fixture loads the existing Seyda Neen Autosave;
neither run performs New Game, chargen automation or movement. The cosmetic
WP1193 SFO title is inherited; executable identity is checked by hash.

Mono uses seven explicit commands: inventory, native capture, global map,
local map, global map, close, finish. Frame-packed uses five: inventory,
native capture, global map, close, finish. Five native captures per run pass
FNV and lossless PNG checks; two per run were visually inspected. Inventory
shows the character, clothes and equipped dagger, including both stereo eyes.
Seven mono and five frame-packed host window captures were inspected. They
show global-map selection and world recovery after closing inventory. Native
world captures precede inventory, so post-menu world recovery has only host
PrintWindow evidence. Mono local map remains a small revealed patch in a large
black field; this is not a map fix or map acceptance.

All 256 rendering samples in each run end before inventory. There is no
runtime speed comparison or accepted physical FPS gain. Frame-packed native
images have two 1280x720 eye regions separated by 30 black rows, but a bright
blue horizon strip remains visible in the world. The inspected world image
has 13,463 left-eye and 4,869 right-eye pixels matching the initial clear RGB
(32,64,255). Stereo world visual acceptance is explicitly false.

The initial frame-packed assessment rejected the profile byte because it
expected mono. Its failure report is retained; the separate v2 assessor
validates profile<<2 for profiles 0 and 2. The original mono assessor, runtime
inputs and other checks remain unchanged. Evidence:

- `reports/input/wp1373-isolation-recheck-v1.json`
- `reports/input/wp1373-runtime-inputs-v1.json`
- `reports/input/wp1373-mono-ui-review-v1.json`
- `reports/input/wp1373-mono-ui-visual-v1.json`
- `reports/input/wp1373-frame-packed-assessment-v1-failure.json`
- `reports/input/wp1373-frame-packed-ui-review-v2.json`
- `reports/input/wp1373-frame-packed-ui-visual-v1.json`
- `reports/renderer/wp1373-stereo-clear-observation.json`

The device's beginFrame and clearStereoEyeTargets bodies are unchanged from
the WP1372 control. Legacy viewport/scissor coordinates use physical display
height, and legacy clears target the current surface; these are investigation
leads. The subsequent WP1377 unchanged-baseline run reproduces the blue strip
with the same save, assets and settings. It therefore predates this candidate.
That comparison and a conditional host clear witness are recorded in
`docs/wp1377-stereo-clear-control.md`. Neither explains the physical boot freeze.

## Remaining work

Preserve the clear-color defect and verify the native clear call order and
target ownership before promoting a routing fix. Validate the WP1376
source-only rebase over v2.45 separately;
this older candidate does not include both latest freeze diagnostics. Neither
candidate is promoted or packaged. Hardware FPS, physical stereo timing and
the reported freezes remain unaccepted.

Reproducible preparation, host comparison, native compilation/linking and
independent audit are in the `*_ui_program_reuse_wp1373.py` tools and
`scripts/build-ui-program-reuse-wp1373.sh`. Do not boot the unisolated
nativepack or replace the delivered v2.45 package with this candidate.
