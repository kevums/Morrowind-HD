# WP1379 main scene clear candidate

The candidate corrects the blue horizon strip in the inspected frame-packed
RPCS3 scene. Native compilation, linking, independent audit and host checks
pass. The full goal remains active. No new hardware package is promoted;
WP1375 v2.45 remains the latest update. New Game and stereo hardware freezing
remain unresolved.

The WP1378 native trace established incorrect clear surface/coordinates and
global suppression of the later eye clear. This candidate gives each main
camera render stage an explicit eye identity during stereo cull. A RenderBin
draw callback scopes only the first clear, then delegates the normal stage
implementation. The sink validates camera, eye, frame, viewport and offscreen
ownership, binds the eye surface, uses its full rectangle, preserves supplied
color/depth/stencil values and color channels, and suppresses duplicate clears.
Empty main scenes are covered. Foreign stage callbacks are preserved, with a
bounded installation failure diagnostic instead of silently replacing them.

New helper headers:

- `platform/ps3/renderer/MainSceneClear.hpp`
- `platform/ps3/osg/OsgMainSceneClear.hpp`

The source preparer isolates changes to stereo manager and the legacy RSX
sink header/implementation. Existing production files are not overwritten.

## Reproduction and evidence

- `tools/control_main_scene_clear_wp1379.py`: original stereo-manager object
  reproduced byte-for-byte under the shared lease. All source inputs restored;
  runner PID 31452 released the lease and MAG was notified.
- `artifacts/diagnostics/wp1379-main-scene-control-v1/control-result.json`:
  successful control record. Stereo manager is a newly selected build unit
  beyond the 41 objects in the exact WP1375 baseline.
- `tools/prepare_main_scene_clear_wp1379.py`: candidate source preparation.
- `artifacts/diagnostics/wp1379-main-scene-source-v1/source-manifest.json`:
  SHA256 `862d83788bae51d4b9327cb74f3b75bf3f1dd924efb9dc83f8f05056622214ef`.
  Three changed source files and two helper headers are hash-pinned.
- `tools/probe_main_scene_clear_wp1379.py` and
  `tests/renderer/probe_main_scene_callback_wp1379.cpp`: host test source.
- `artifacts/diagnostics/wp1379-main-scene-host-v1/result.json`: successful
  ASan/UBSan report with compiler command and all input/output hashes.
  The compile log is empty; run log contains the explicit pass marker.

The host test extracts actual candidate sink methods and records RSX calls.
It links cached host OSG libraries and tests callback dispatch with a test
RenderStage implementation. Three stereo profiles and eight legacy cases
pass, including empty scenes, per-eye targeting, camera/frame/offscreen
guards, color masks, depth/stencil, nested scope and exception unwinding,
preservation of a foreign callback, and shared state across translation units.
It does not execute the RSX or the complete native RenderStage draw body.
The host runner session 55078 finished with exit 0. Work was preserved during
the prior pause and native validation resumed on the following continuation.

## Build preparation and remaining validation

The read-only plan in
`artifacts/diagnostics/wp1379-main-scene-native-plan-v1/compiler-result.json`
passed: three game consumers and one excluded standalone probe, 39 retained
units. It performed no source writes or native compilation. The first shared
lease attempt did not launch a build because Resistance 2 RPCS3 PID 8396 was
running. That process was left untouched and later exited. Compilation then
acquired the lease as runner 28520, session 31710. All three controls reproduced
exactly and three candidates compiled. Restoration and input identity checks
passed; that session is terminal and the lease was released. Compiler result
SHA256 is `18995f3046e997bfa5af76ea8d170be7b5097ef63b2d970b37fb025270fea88a`.
The native link pipeline acquired the lease as runner 7112, session 59406;
its completed outcome is recorded below.
MAG was notified at each transition.

Native compiler/linker/auditor tools and seven isolated runtime tools are
prepared. Python and PowerShell syntax checks pass. Runtime derivation first
stopped on an overlapping replacement assertion; completed files were reused
only after exact byte comparison, and the corrected derivation now succeeds.
No runtime outputs were produced by that preparation. Native source review
confirms that fixed stereo UI is deferred until `endWorldFrame`, which reduces
the menu-ordering concern below but does not replace visual runtime checks.

The build reconstructs exact WP1375 inputs, preserves the New Game/GPU
diagnostics and excludes the unshipped WP1373/WP1376 UI optimization. ROOT
remains older WP1350 and must not be built directly. Future validation must
retain the source transaction, shared lease, MAG coordination and closed-run
evidence boundary. Native captures and host-window observations remain distinct.

## Completed native build and runtime

The native compiler result is
`artifacts/diagnostics/wp1379-main-scene-native-objects-v1/compiler-result.json`.
Three controls reproduce exactly and three candidates compile: bootstrap,
legacy clear sink and stereo manager. The 39 remaining selected units are
unchanged (42 total). Three library control archives reproduce exactly before
replacements. [Native audit](../reports/renderer/wp1379-main-scene-native-audit-v1.json)
passes across 4,692 files, 585 imports, one shared clear context, complete
consumer closure and source restoration. Native identity SHA256:
`9b2b628da7ca52e11fd41d7a35257635d0220620d3b8d19b439912d15c7774fb`.
[Boot isolation](../reports/input/wp1379-main-scene-isolation-recheck-v1.json)
verifies 152 fixed-length string replacements with all five code sections
unchanged. Isolated EBOOT SHA256:
`e303a73788b536ed98d2a15cf0f40403dfefcbac2ea6d5931edc407485f47623`.
The compact [host result](../reports/renderer/wp1379-main-scene-host-v1.json)
is also preserved in the repository.

`reports/runtime/wp1379-main-scene-frame-packed-rpcs3-0001` is CLOSED after
349.398 seconds. The [closed-run review](../reports/input/wp1379-main-scene-frame-packed-review-v1.json)
records all 40 scoped checks passing, 411 fixture/six owner files preserved,
restoration passing and no fatal/ENOMEM/UI submission errors. The inherited
generic session gate is false; this does not establish full gameplay.
[Fixture comparison](../reports/renderer/wp1379-fixture-comparison-v1.json)
confirms all 410 non-executable payloads match WP1378 after private-name mapping.
[Twenty frozen inputs](../reports/input/wp1379-main-scene-runtime-inputs-v1.json)
verify after closure. No live guest logs/memory/native captures were read.

Six host commands opened inventory, requested its native capture, selected
global map, toggled local map, closed the menu and finished. The local-map
selection is additional to WP1378; no controlled timing comparison follows.
No movement, New Game or save changes were requested.

The [visual record](../reports/input/wp1379-main-scene-stereo-visual-v1.json)
seals five inspected native frames and seven inspected owned-window images.
Native frames are 1280x1470 with a black 30-row gap. Their hashes, GPU readback
FNV and lossless PNG conversion verify. The early frame shows buildings still
arriving, as in the control; three later frames show the loaded world without
the blue strip. Exact initial-clear RGB (32,64,255) pixels are zero in both eyes
of all five frames, versus 14,167 left/5,615 right in WP1378 later-2. Native
inventory retains character, clothing and dagger in both eyes. This accepts
the main-scene-clear smoke test in this fixture, not all stereo behavior.

Global map and return to world have host-window evidence only. Local map shows
a small revealed central area; its correctness remains unaccepted. Twelve map
and four character-preview publications appear in the closed trace. No main
clear installation failure is logged. Empty-scene suppression is observed with
world draws/baseline both zero. The inherited first-frame GPU trace reaches
`flip_complete`, command/backend labels both 3132. These are RPCS3 results.
All 256 sampled render timings precede inventory; no menu speedup or physical
FPS conclusion follows.

Next: check mono behavior, then sequential/SBS profiles with the correction.
Obtain physical validation before claiming the boot freeze fixed or promoting
an update. Continue New Game/local-map diagnosis and the remaining original
requirements. All 11 Downloads files still match the preserved sequential
failure bundle. Do not repeat the pending engine-log request.

All host/native/runtime sessions are terminal. Compile runner 28520, link
runner 7112 and runtime runner 19652 released their leases. RPCS3 PID 5364 and
controller helper exited; MAG was notified. Unrelated edits/scratch remain
untouched. No bulk cleanup occurred. The full goal stays active.
