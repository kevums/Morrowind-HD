# WP1334 reduce nearby texture slot churn

WP1333 measures 838 texture uploads and 838 capacity evictions across 19 selected
nearby callbacks, with zero modified-image changes. The 127 resident textures
occupy less than 3 MiB, below the existing 64 MiB byte budget. This candidate
addresses that slot pressure; it does not claim the 30/60-fps targets are met.

The backend total grows from 257 to 385 texture entries, giving the world 255
instead of 127 while preserving all 130 reserved UI entries. Texture and geometry
byte limits remain 64 MiB each. Allocation accounting still includes memory
awaiting GPU retirement, and the current-draw diffuse handle remains protected
when loading its blend texture. Native metadata grows with the resource and
retirement tables. PPU symbol sizes show the static NativeRsxRuntime growing
from 472,256 to 489,664 bytes, an increase of 17,408 bytes (17 KiB), recorded in
`reports/renderer/wp1334-native-footprint.json`. This is the compiled static
footprint; it does not measure the complete runtime memory cost.

The source snapshots in `artifacts/diagnostics/wp1334-source-v1` preserve the
complete before/after header. Apart from comments, the only header change is the
texture total. The five existing UI resource source checks pass after replacing
the fixed total assertion with the actual reservation relationship and updating
the old eviction-call spelling to include its protected handle. These are source
checks, not a hardware or complete UI stress test.

The native candidate rebuilds all four recorded consumers of the changed class
layout: GameShellBootstrap, LegacyGlRsxCommandSink, RsxNativeWorldBackend and
RsxRenderDevice. The other 28 game objects remain. It replaces the direct game
shell link input as well as the three affected RSX archive members, checking the
full ordered archive contents. No engine source overlay transaction is needed.

The closed comparison repeats the WP1333 stage, settings, save and delayed
weapon input under the shared RPCS3 lock. Its preselected gates require all
scene/hand checks and runtime UI reservations, all 19 resource joins, and more
than a 50% reduction in sampled texture uploads, capacity evictions and staging
bytes without changed-image or compressed-format confounds. All gates pass.

Native link/finalization pass. The audit rehashes 1,985 files, checks all 40
protected originals, and verifies zero inline savres branches and 585 imports.

| Artifact | SHA-256 |
| --- | --- |
| Raw ELF | `72b5c054cb56115a400232ac3ad04d3d445f40e59ef3bc16101833936faca03d` |
| Linked ELF | `a72b0e34955003d3d8d87ae16d1157bd7201b0228873ea78855902ffa8bb96e6` |
| EBOOT.BIN | `d208b248901f50c874f2093e19401898fe9718532a22cf12d21475c634da88ea` |

## Closed runtime result

`reports/runtime/wp1334-texture-slots-rpcs3-0001` completes in 327.901 seconds.
The shared runner (PID 11084) exits 0 after stopping RPCS3, restoring all input
and configuration identities, and auditing 410 payloads and six owner files.
The shared handle is released and MAG is notified. No fatal or cell-memory
errors occur. The generic menu-action gate is false for the direct-save fixture;
the renderer handoff and separate scene/hand gates pass. All 32 nonempty hand
records contain seven matching color/depth leaves, with 40 snapshot records.

| Work across 19 sampled callbacks | WP1333 | WP1334 |
| --- | ---: | ---: |
| Texture uploads | 838 | 75 |
| Texture capacity evictions | 838 | 0 |
| Texture staging bytes | 19,487,800 | 2,654,528 |
| Geometry uploads | 556 | 554 |
| Geometry capacity evictions | 0 | 0 |

Texture uploads fall 91.1% and staging bytes fall 86.4%. Changed-image
invalidations and compressed fallback attempts remain zero. The three later
samples each have zero texture uploads. Resident textures range from 184 to
253, occupying 2,952,068-4,306,564 bytes, within the unchanged 64 MiB limit.
The 255 world slots suffice for these samples; larger scenes can still evict.

All three later captures were inspected in
`artifacts/diagnostics/wp1334-texture-review-v1`: first holstered, then drawn
dagger and blue-gray hand, with buildings, terrain, moving actors, chimney smoke
and HUD retained. The third image has three actors visible. Full nearby visual
parity, close-wall hand depth and animation fidelity remain open.

Early submissions are 150-227 and callback samples are 79,281-176,267 us. Later
submissions are 176/190/240 with callbacks 114,758/135,941/161,869 us. Actor
activity and asynchronous loading differ from the baseline, so these are not
a controlled whole-frame timing comparison. Upload totals are selected-callback
work, not whole-run totals or an FPS measurement. Final scene residency is 108,
with 7,249,920 bytes available and activation blocked at the existing 8 MiB
floor. Geometry upload work and CPU memory pressure remain.

Accept the bounded texture-work reduction. Do not claim the frame-rate targets,
complete nearby rendering, stereo/Move or physical PS3 compatibility from this
run. Next measure whole-frame CPU phases and remaining geometry uploads, and
address nearby memory residency before distant land. The controller reconnect
hardware package remains WP1312 v2.37; no new package is promoted.

Reports: `wp1334-texture-routing.json`, `wp1334-texture-assessment.json`,
`wp1334-native-candidate-verification.json`, `wp1334-native-footprint.json`,
`wp1334-source-policy-check.json` and `wp1334-runtime-review.json` under
`reports/renderer/`. The unchanged policy baseline is WP1333 (`d11b7dc6`).
