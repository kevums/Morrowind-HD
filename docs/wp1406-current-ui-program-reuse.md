# WP1406: UI program reuse on the current renderer

WP1406 reapplies the reviewed WP1373 UI binding optimization to the native
WP1403 renderer delivered in WP1405 v2.50. Consecutive UI draws using the same
mono or stereo program reuse the shader bindings and identity texture matrix.
Viewport, clipping, masks, blending, textures, vertex arrays, command-buffer
checks, flush cadence and draw order remain per draw. Every UI draw still
invalidates the world renderer's binding caches.

The backend and header produce the exact reviewed WP1373 candidate bytes.
The current render device differs only by invalidation at eight foreign shader
or vertex-constant writing methods. Nineteen backend boundaries also invalidate
reuse. The latest composition constant-before-bind ordering and retained
map, save-preview and New Game/loading diagnostics are preserved. ROOT remains
the parked WP1350 source; this work uses retained candidate source copies.

## Host command comparison

The existing actual-body recording harness passes with AddressSanitizer and
UndefinedBehaviorSanitizer. It executes the real submitUi, resource-handle
lookup, accounting, header fields and surface invalidation bodies. The texture
binding boundary and GPU commands are recorded test boundaries, not GPU rendering.

| Measure | Control | Candidate |
| --- | ---: | ---: |
| Accepted UI draws | 786 | 786 |
| Other recorded command/state entries | 28,173 | 28,173 |
| Shader-binding sets | 787 | 126 |
| Binding sets in 537 consecutive menu draws | 537 | 1 |

The non-program command streams match byte for byte, including shader state at
every draw. Cases cover mono/stereo transitions, poisoned foreign bindings,
surface changes, invalid packets/resources, borrowed previews, command-ring
failure/recovery and texture-binding rejection. This proves a command reduction
in the harness; it does not measure menu speed or physical PS3 FPS.

Source: `artifacts/diagnostics/wp1406-ui-reuse-current-source-v1`.
Host evidence: `artifacts/diagnostics/wp1406-ui-reuse-current-host-v1/result.json`.

## Native build

The class-layout change affects four linked consumers: GameShellBootstrap,
LegacyGlRsxCommandSink, RsxNativeWorldBackend and RsxRenderDevice. The current
baseline has 45 tracked replacement objects; the other 41 must remain exact.
Both retained object dependencies and the generated build dependency records
are used to identify consumers.

The first compile attempt stopped before any object was built: its inherited
copy loop attempted to copy the retained MainSceneClear.hpp onto itself.
The failed v1 report confirms all sources restored and inputs unchanged. The
v2 tool adds only a self-copy guard; v1 tools, report and output remain preserved.
The corrected attempt passes. All four control objects reproduce their retained
hashes exactly; all four candidate consumers compile, with exactly the intended
source dependency changes. The other 41 objects remain unchanged. Preprocessor
dependency checks run before each compile and agree with the final dependency
files. Transactional restoration and the independent review pass; the review
rehashes 5,475 files and reconstructs the host and compile tool derivations.

Evidence: `artifacts/diagnostics/wp1406-ui-reuse-current-native-objects-v2/compiler-result.json`
and `reports/renderer/wp1406-ui-reuse-current-review-v1.json`.
The full link succeeds with three reconstructed archive controls. The shared
scene-clear and save-preview state symbols each have one definition. The
corrected PNG library and controller-reconnect library remain unchanged.
Finalization verifies all 585 PS3 imports, zero inline save/restore branches,
and restoration of all 39 protected inputs.

Native identity: `a7851f442701c94d0b25399cbfc9a4aa470179b291c13a8aee61eeb071742e90`.
Raw ELF: `b7d123ea12ab4460a6288c88026db7f4169ad8304b27d5479b8a1dbd4277a4e7`.
Linked ELF: `74f1ba4eb2589b9a9b58c35fa54a069e22fd753bbe45e0f754a243a4766be88e`.
The final independent native audit passes with 5,486 checked files:
`reports/renderer/wp1406-ui-reuse-current-native-audit-v1.json`.
Boot isolation changes 152 embedded strings and leaves all five executable
sections unchanged. Its independent reconstruction and 585-import check pass.

Isolated runtime executable:
`artifacts/diagnostics/wp1406-ui-reuse-current-isolated-nativepack-v1/EBOOT.BIN`.
SHA-256: `b411f0191e1412f2bb0937d2aa274216c843a709c28c46aabc8f3c453da9aa63`.
Linked SHA-256: `22ab73e62ae047262641f47b1d3af863641e6aea2a6d9a9ae3e9d7e89888a065`.
Fresh settings profile: `OPENMWPS3-W1406`. The W1372 wait, W1374 GPU progress,
W1375 New Game and W1402 cell-load log names are retained.

All host/native sessions are terminal and the shared lease was independently
verified available, with its lock retained. No emulator ran in this work package.
Closure: `reports/input/wp1406-native-closure-v1.json`.
Completion seal: `reports/input/wp1406-native-completion-v1.json`.

The review patch is
`overlays/openmw-0.51.0/wp1406-ps3-ui-program-reuse-current.patch`.
It describes the change against the retained WP1403 source, not the parked ROOT.

The installed hardware candidate remains WP1405 v2.50. No WP1406 runtime,
hardware freeze resolution, FPS improvement or baseline promotion is claimed.
New hardware evidence from WP1405 remains needed to localize the reported
New Game and stereo freezes.

Next: validate this isolated candidate in a fresh runtime fixture, including
inventory/preview/world recovery and stereo UI. Measure menu work during an
actual open-menu interval; the old WP1373 timing samples all preceded inventory
and cannot establish an improvement. The user-stopped WP1401 UI session remains
stopped. No hardware package or new performance claim should be made from this
native-build checkpoint alone.
