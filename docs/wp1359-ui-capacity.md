# WP1359: retain the complete menu traversal

WP1357 measured 534 capacity evictions/uploads and zero geometry hits in each
of 49 stable Map-menu frames. The same traversal makes no texture uploads.
The 128-entry geometry cache cannot retain it. This candidate raises that
cache to 640 entries and the backend UI reservation to 641, including the
cursor. Total geometry slots grow to 1,089, preserving all 448 world slots.
Texture limits and both 64 MiB resource byte budgets remain unchanged.
The stereo UI packet queue grows from 256 to 1,024; its larger bookkeeping
allocation is not part of those unchanged resource-byte budgets.

`tools/prepare_ui_capacity_wp1359.py` produces isolated header snapshots.
The host probe compiles both actual bridges: the control reproduces 535
uploads/evictions on a warm 535-array traversal, while the candidate gives
535 hits and zero uploads. It also verifies all deferred traversal handles
remain resident, a dirty array still uploads, and resources are released.
The 561-file host evidence is `reports/renderer/wp1359-ui-capacity-host.json`.

The native builder reproduces all six original consumers byte-for-byte before
compiling the candidate: GameShellBootstrap, OsgMyGuiBridge, MyGUI's render
manager, LegacyGlRsxCommandSink, RsxNativeWorldBackend and RsxRenderDevice.
It retains the other 28 game objects, checks reconstructed archive membership,
and restores the two headers and all engine source before linking. No
authoritative object/archive is overwritten. The raw link succeeds with SHA
`f2e00a87114b9a5f3cc62a01038b3328ea807d21ed4684feba3ba3393d24e098`.
Native identity SHA:
`4bb1f27b57691c65894dc990922762becc01d99892529af0a0012370b0a5d626`.

This remains an observed diagnostic candidate atop WP1357. It still uses the
old SDL library, and the global overlay remains the unaccepted WP1355 path.
Finalization and a 3,076-file audit passed, including 585 imports and zero
inline save/restore branches. The CLOSED 377.294-second same-tab comparison
is `reports/runtime/wp1359-ui-capacity-rpcs3-0001`: 411 payloads and six owner
files remained unchanged, configuration/input were restored, and there were
no fatal or ENOMEM lines.

Across 49 stable menu frames, geometry uploads fell from 534 to 34 (median),
hits rose from zero to 500, and capacity evictions fell from 534 to zero.
The remaining uploads correspond to modified geometry. Texture uploads stayed
at zero. Gameplay before/after retained the earlier 88-batch workload with
50 uploads, 38 hits and no capacity evictions. Median menu submission time
fell from 35.817 to 32.278 ms (about 9.88%). Whole-frame time did not improve:
other measured work varied and increased, so this is evidence for removing
cache thrashing, not a whole-frame or hardware FPS claim.

All three native captures were hash verified and inspected: buildings,
ground, NPCs and the dagger remain visible before and after the menu; the
global Map panel is still black. Reports are
`wp1359-capacity-comparison.json`, `wp1359-visual-review.json`, and the native
and runtime reviews in `reports/renderer`. Hardware performance and stereo
rendering remain untested; production/hardware baselines are not promoted.
