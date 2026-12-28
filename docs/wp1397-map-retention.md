# WP1397 — native map retention round trip

The audited WP1396 executable preserves all explored-map pixels through a native
load/save/reload/save route in RPCS3. It follows the WP1396 bounded map-restoration
change and the WP1395 map-save clone removal.
The full port goal remains active. Hardware New Game and stereo freezes remain
unresolved; WP1385 v2.47 remains the latest hardware update.

## Scope and provenance

The private runtime starts from the WP1394 5 p.m. office save, whose world map
contains 192 explored pixels. The route is load, save, reload that new save, then
save again. The original fixture and two resulting saves are compared after the
emulator closes. This is an interior persistence test, not a performance or
stereo test. No new native code or hardware package is produced here.

The payload retains 398 files from the WP1393 payload, changing only EBOOT.BIN.
The native identity is
`0402aa752832f0f97c42c0c5545e45b224d36a30e493a9128f2878d4f9ef335b`;
the isolated EBOOT SHA-256 is
`65f89e8f96fc4fb443e81514206ca7d5cf31476bc3db66b1ed8e8b0978a6227b`.
The executable includes the corrected PS3 PNG error formatter. ROOT stays parked
at WP1350 and is not built directly. The retained title metadata still displays
WP1385; executable identity is established by hashes, not that window title.

Twenty-two inputs were frozen before launch. Runner/helper derivation, executed
copies, native audit, runtime payload, content ownership, controller receipts,
and host-window observations are retained for independent checking. The shared
RPCS3 lease protects the run. Only host process information, host command receipts,
runner progress, and the owned window are observed while it runs. Guest files
are read after the selected process has stopped.

## Observations

The first save at 6 p.m. returned to gameplay. Its Load dialog displayed a real
office thumbnail. Confirming the normal load dialog returned to the office;
the world map opened and the Caius Cosades journal entry remained readable.
The local map observed before that reload was mostly dark with a small room
shape and door icons; this test does not establish finished local-map rendering.

Pause-menu highlighting can disagree with logical controller focus on entry:
the old Load/Save highlight persists while navigation begins from Return.
Command 8 initially inferred focus from that highlight, selected Exit, and was
corrected through fresh observations without activating Exit. Subsequent menu
navigation verifies each selection. Command 24 used Select while checking the
journal and had no observed journal response; the established L1 binding opened
it with command 25. The first attempt at the second save proposed another 6 p.m.
name, so it was cancelled and gameplay resumed to advance the clock.

Host screenshots come from Computer Use `sky.get_window_state`, with original
JPEG bytes retained. Their `observed_utc` field records archival time immediately
after capture, except the first image, archived about a minute later. These are
host-window observations, not proof of native framebuffer bytes. No hardware
frame-rate claim follows from the static-interpreter window's FPS display.

## Closure and result

The run closed normally through the host finish command after 1,365.29 seconds.
This is a controlled host stop, not an in-game Exit/shutdown validation. The
owned emulator and runner stopped, restoration checks passed, an exclusive lease
probe succeeded, and the shared-slot release was communicated. The lock remains.
No guest file reads occurred while the emulator was live.

The frozen runner passes all 60 checks: two loads, two completed saves, three
save files, two successful schema-2 map restores, the native session, content,
and restoration. The independent reviewer passes all nine map/session checks.
All three 954x864 RGBA maps contain 192 explored pixels, zero changed pixels,
and zero lost explored pixels. Bounds and the visited marker are unchanged.
All decoded maps have SHA-256
`12d59cc5588bef51b2f304e8374edea81f3f0e5c42cd12ef755cc8cf99be5ea9`.

The native decoder reports a 262,760-byte workspace, a 61,768-byte arena peak,
and two complete decodes on both restores. These native values differ slightly
from the host figures in WP1396. Native restoration at the old 8,101,888-byte
free-memory level was not specifically forced by this run; the earlier host
low-memory tests remain separate evidence.

The 6 p.m. save contains an 88,858-byte 518x266 JPEG. It was decoded for the Load
menu at 259x133 and visually matches the office. The 7 p.m. save has no screenshot.
Its omission occurs before any GPU transfer: the capture check sees 11,116,544
kernel-free bytes, below the 11,534,336 bytes required by the unchanged reserve
plus scratch estimate. The shortfall is 417,792 bytes. The first capture had the
same free-memory reading but reused an existing 1 MiB readback buffer, reducing
its additional estimate from 3 MiB to 2 MiB. Reload cleanup demonstrably released
that buffer. This test therefore does not prove capture without a preexisting
readback buffer. Do not retain diagnostic allocations or reduce the reserve
merely to make this test pass.

The runner's preview flags are aggregate observations: admitted/captured/decoded
true means at least one occurrence. Its `skipped=false` covers only the outer
screenshot policy; it does not cover the inner capture rejection. The companion
preview review records per-save outcomes. Earlier failed WP1393/WP1394 preview
gates are preserved; this run does not make thumbnail capture consistently work.

The final native 1280x720 RGB frame matches its logged FNV
`d475e29af04b588c`. A lossless PNG conversion was verified against every RGB byte
and visually inspected. The office, guard, lamps, crosshair and HUD are visible.
The first save's original JPEG was extracted and inspected without re-encoding.
There are 46 completed controller commands and 54 archived host observations.

Evidence is under `reports/runtime/wp1397-map-retention-0001`, with the private
runtime under `artifacts/diagnostics/wp1397-map-retention-live-0001`. The reviews
are `reports/input/wp1397-map-retention-review-v1.json`,
`wp1397-map-retention-preview-review-v1.json`, and
`wp1397-map-retention-visual-v1.json`. Repeated ICU missing-resource messages for
some formatted labels remain visible in the log. This is not an error-free UI.

## Remaining work

Preserve this map-retention result. Investigate the preview scratch budget and
allocation lifetime without weakening memory protection or relying on the
diagnostic buffer. Pause-menu highlight/focus agreement, local-map presentation,
native load-error behavior and physical-hardware performance remain open.
The user-reported New Game and stereo freezes still require their dedicated
hardware path; do not repeat the pending hardware engine-log question. No new
hardware package is promoted by WP1397.
