# WP1378: native stereo clear routing observation

WP1378 adds a bounded CPU trace to the exact WP1375 v2.45 renderer. It does
not include the WP1373/WP1376 UI optimization or change clear routing. The
latest hardware package remains v2.45; physical New Game and stereo first-flip
freezes remain unresolved. No new physical results have arrived.

## Build and instrumentation

The three original renderer control objects reproduce byte-for-byte. Three
traced objects replace them; the other 38 selected objects remain unchanged.
All four New Game engine sources, GPU progress diagnostics and controller
reconnect changes are retained. ROOT is restored after compilation; it remains
the older WP1350 source tree and must not be built directly.

`StereoClearTrace.hpp` wraps existing surface, viewport and scissor calls in
the device, native world backend and legacy sink. Every original RSX command
is forwarded once with unchanged arguments. The wrappers record CPU-enqueued
state; they add no RSX commands, GPU reads or waits. One shared state instance
is verified across the linked translation units. The legacy clear sample is
taken immediately before the unchanged suppression decision.

The trace keeps the last 16 clear samples in memory until the first clear
after native world draws. It then writes that history and the next 32 clears,
at most 48 records and 33 file opens. It records requested masks/color, frame
and world counters, explicit target flags, actual surface/viewport/scissor,
their last writers, legacy rectangles and eye color offsets. File failures
stop tracing, preserve errno and never append a failed first-open run to an
old trace. Context changes invalidate the previous raster state.

The ASan/UBSan host test verifies forwarding, shared state, chronological
history, record/open bounds, exhausted-state forwarding, errno and three file
failure paths. These checks do not execute a GPU. The independent native audit
rechecks 4,684 files, exact controls, dependency closures, retained objects and
metadata, archives, one linked trace-state symbol, 585 imports, zero inline
save/restore branches and restoration seals.

Native identity:
`1d5ceb06bbd1c0714ea5f0cae4ae8da4e72812427392c250d346018bfd520998`.
Linked ELF:
`1197b80e0f6b92ee16b147393ce05215c74ded316d44defc231604f64ea096ed`.

Runtime isolation reconstructs 152 fixed-length string changes and verifies
five unchanged executable sections. It uses profile `OPENMWPS3-W1378` and
private `.w1378of` probes, retaining the W1372 wait, W1374 GPU progress, W1375
New Game and W1378 clear-trace paths. All 410 non-executable fixture payloads
match the preceding WP1377 control; two private filenames change namespace.
Owner game files are separately verified and are not packaged.

## Closed runtime

`wp1378-trace-frame-packed-rpcs3-0001` is CLOSED after 342.991 seconds with
isolated EBOOT
`c8a065f36c4892c99b92d0d35ce3b4ea818b53533af3f7b544f706a770c5a7ae`.
All 40 scoped checks pass: 411 fixture/six owner files, both expansions,
ordinary save load, preview publication, no fatal/ENOMEM/UI errors, and
configuration/input/profile/marker/capture restoration. The generic session
gate remains false. Five external commands open inventory, request a capture,
select global map, close it and finish. No movement or New Game is requested.
RPCS3 PID 31468/helper exit, runner PID 38820 releases the lease, and MAG is
notified. No build or emulator process remains active.

Five native images pass FNV/lossless PNG verification and visual inspection;
six owned-window host images are also inspected. The early nearby capture
shows buildings still appearing. Later captures 1 and 2 show the world and
blue strip. Later capture 3 and the external capture show inventory with
character, clothes and dagger in both eyes. Every native capture has two
1280x720 eyes and a verified black 30-row gap. The global map and post-menu
world recovery are host-window evidence only. No local-map acceptance follows.
The later-2 world capture contains 14,167 left-eye and 5,615 right-eye exact
initial-clear RGB (32,64,255) pixels; right-eye bounds start at x=640. Inventory
darkening changes that RGB, so zero exact matches there do not mean a fix.

Unlike the preceding control runs, the 256 timing samples include inventory:
166 pre-menu and 75 inventory samples remain after transition exclusions.
Median UI submission is 3,540.5us before inventory and 11,487us in inventory.
There are no post-menu samples. These are interpreter/diagnostic observations,
not a controlled optimization comparison or physical FPS. Nested render scopes
overlap and must not be added together.

## Observed clear routing

All 48 records are present, ordinals 362..409, frames 170..182. Context and all
three raster observations are known. The 16-record history ends at the first
nonzero-world sample, ordinal 377. All samples have game/stereo active,
shadow/map/preview inactive and first-person phase idle. Those flags do not
identify the upstream camera; do not use dimensions alone to infer its owner.

| Samples | Requested operation | Observed bound target and decision |
| --- | --- | --- |
| Frame 174, ordinal 377 | Color/depth/stencil, `0xffcee3ff` | Display-sized 1280x1470 surface, clear allowed, scissor `(0,750,640,720)` |
| Frames 175..182, first clear | Same color/depth/stencil | Right eye 1280x720, clear allowed, same scissor entirely below the eye |
| Frames 174..181, second color/depth/stencil clear | Same color | Left eye 1280x720, suppressed because world draws exceed the global frame baseline |
| Two intervening color-only clears per world frame | Black, legacy 160x180 viewport | Suppressed; actual native scissor is full eye, while legacy cached scissor still says 1280x1470 |

The earlier zero-world history also shows seven allowed 640x720 clears at
y=750 against the right 720-row eye, plus eight black clears with disabled
legacy scissor. The world clear RGB (206,227,255) matches the closed TTY's
weather/fog values (0.807843,0.890196,1.0). This establishes the actual
CPU-enqueued coordinate/target defect previously demonstrated only by a
conditional host witness. It also demonstrates why cached legacy state alone
is insufficient: native draws overwrite raster state before later clears.

This trace does not prove GPU execution, fully attribute the asymmetric blue
pixels, or explain the physical boot freeze. The retained first-frame GPU
trace reaches `flip_complete` in this emulator run. A corrected renderer and
native image comparison are still required for causal visual acceptance.

Next, give main stereo camera clears explicit ownership and route them to
the correct eye coordinates/targets before their draws. Preserve camera
weather color and masks, protect already-rendered eyes, and keep preview,
map, shadow and first-person targets independent. Do not broadcast arbitrary
GL clears or replace the initial color to conceal missing clear routing.
Retain all 41 baseline objects and both hardware freeze diagnostics through
any rebase. WP1376 UI source remains uncompiled. No production change or new
hardware package is promoted by this observation.

Reports and tools:

- `reports/renderer/wp1378-stereo-clear-native-audit-v1.json`
- `reports/renderer/wp1378-runtime-tool-derivation.json`
- `reports/renderer/wp1378-trace-fixture-comparison-v1.json`
- `reports/input/wp1378-trace-isolation-recheck-v1.json`
- `reports/input/wp1378-trace-runtime-inputs-v1.json`
- `reports/input/wp1378-trace-frame-packed-review-v1.json`
- `reports/input/wp1378-trace-stereo-visual-v1.json`
- `reports/renderer/wp1378-stereo-clear-observation-v1.json`
- `reports/renderer/wp1378-stereo-clear-cpu-trace.txt`
- `tools/prepare_stereo_clear_trace_wp1378.py`
- `tools/probe_stereo_clear_trace_wp1378.py`
- `tools/analyze_stereo_clear_trace_wp1378.py`
