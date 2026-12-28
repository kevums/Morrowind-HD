# WP1377: stereo clear-color defect predates UI optimization

The unchanged WP1372 renderer reproduces the bright blue horizon strip seen
with WP1373. The UI optimization did not introduce this defect. Physical
New Game and first-flip freezes remain unresolved; WP1375 v2.45 is still the
latest hardware diagnostic update. No new package is made here.

## Matched control

The native identity is the exact baseline in the WP1373 source manifest:
`bdfccf0ddf726ab1e4a68f0e76ebca738258bd284a284a705657a173e007f807`.
Isolation reconstructs all 152 fixed-length string edits, checks five unchanged
executable sections and retains the allowed feature probes. The isolated EBOOT
is `fca136ac5752bc4a60968c4f6409218bfc5de8d131eec474410dfc150dfddbf3`.

The control fixture has 411 files. All 410 non-executable payloads are identical
to the WP1373 fixture, including save, settings and resources. Two private
diagnostic filenames use the W1372 namespace instead of W1373. The selected
display is frame-packed, depth step 10, with the same gamepad configuration.
Six owner game content files are verified separately and never packaged.

The first attempt stops before process launch: the base runner rejects
`WP-1377-CONTROL` against `^WP-[0-9]+$`. Its cleanup and shared-lease release
are verified, and its original runner and frozen inputs are preserved. The
separate v2 runner changes only the label to `WP-1377`. The corresponding
separate v2 assessor names that runner; it retains all other checks.

`reports/runtime/wp1377-control-frame-packed-rpcs3-0002` is CLOSED after
375.335 seconds. All 40 scoped checks pass, including payload/owner checks,
input/configuration/profile/capture/marker restoration, ordinary save loading,
both expansion masters and archives, and no fatal/ENOMEM/UI submission errors.
The generic session gate remains false. No movement, New Game or internal
chargen automation is used. Runner PID 16780 releases the shared lease; RPCS3
PID 2780 and helper exit, and the MAG task is notified.

The first 650ms inventory press has no visible menu response. A later 1200ms
retry opens inventory. Subsequent commands request one native capture, select
the global map, close it and finish. These six commands differ from WP1373's
five, so this is a matched scene comparison, not identical input timing.

## Images and evidence limits

Five native PPM captures pass their FNV checks and lossless PNG verification.
Two were visually inspected: scheduled world capture `wp1324_later_3` and the
external inventory capture `wp1182_post_chargen_visible_ui_frame`. Seven host
PrintWindow captures were also inspected. The inventory shows the character,
clothes and dagger in both eyes. Host capture 0006 shows the global map, and
0007 shows the world after closing it. Native world captures precede inventory;
there is no native post-menu world recovery capture. A host AMD notification
appears in capture 0004; it is not native framebuffer content evidence.

Both native images have two 1280x720 eye regions and a verified 30-row black gap.
The world capture contains exact initial-clear RGB (32,64,255) in both eyes:

| Eye | Unchanged control pixels | UI candidate pixels | Control bounds (inclusive) |
| --- | ---: | ---: | --- |
| Left | 14,012 | 13,463 | x=369..702, y=318..374 |
| Right | 5,615 | 4,869 | x=640..763, y=320..374 |

The blue masks overlap substantially; the scene includes moving NPCs, so full
images and counts are not expected to be identical. Presence of the same
defect in the exact pre-change executable establishes that it predates UI reuse.
This does not prove full pixel equivalence, correct stereo world output, or
anything about physical first-flip freezing. All 256 timing samples precede
menu opening again; no UI speedup or hardware FPS claim follows.

## Conditional legacy-clear witness

`tools/probe_legacy_stereo_clear_wp1377.py` verifies the unchanged sink source
hash against the WP1372 native audit and extracts eight actual methods/helpers:
color/depth packing, rectangle validation, rejection, viewport, scissor and
clear. It retains the actual statistics structure and GL ABI tokens. A host
C++ harness records RSX calls, with symbolic clear-bit tokens and mocked
device/world state. ASan/UBSan, eight scenarios and three invalid-input cases
pass. There is no GPU or simulated pixel rendering in this test.

The relevant results are:

- A 720-row rectangle with physical height 1470 is converted to viewport and
  enabled-scissor y=750. Its intersection with a 720-row eye is zero.
- Disabling scissor uses the full physical dimensions. The intersection covers
  the selected eye, but clear still emits no command to the other eye.
- At physical height 720, a half-width scissor covers only that half of the
  selected eye. Full width covers that eye, with no other-eye clear.
- Once native world draws exceed the frame baseline, the legacy clear is
  suppressed. Existing color/depth/stencil packing and invalid-input rejection
  are retained in these tests.

These are conditional source counterexamples, not observations of the actual
runtime clear order. `clearStereoEyeTargets` initially fills both eyes with the
constant clear color and leaves the right eye selected. Cached OSG RenderStage
source enables a viewport-sized scissor before `glClear`; SceneView produces
half-width viewports for horizontal stereo. The retained libosgUtil archive
hash is verified, but rebuilding those cached sources to reproduce its objects
has not been done. Closed runtime draw records directly confirm a 640x720
source viewport and log a later suppressed color clear; they do not expose
the clear's coordinates or bound surface.

## Next correction

Verify native clear call order/target ownership, then route main stereo camera
clears to eye coordinates and surfaces. Preserve the camera's weather fog color,
depth/stencil masks, later-world clear suppression and explicit preview, map,
shadow and first-person target ownership. Do not infer an offscreen camera's
purpose solely from dimensions, broadcast arbitrary legacy clears to both
eyes, or change the initial color merely to conceal missing routing.

The combined WP1376 source remains uncompiled. Any native change must retain
the current 41-unit baseline and both WP1374/WP1375 freeze diagnostics. ROOT is
still the older WP1350 tree; use the pinned reconstruction tools. No production
renderer source is modified or promoted by WP1377.

Compact reports:

- `reports/input/wp1377-control-isolation-recheck-v1.json`
- `reports/input/wp1377-control-prelaunch-failure-v1.json`
- `reports/input/wp1377-control-runtime-inputs-v1.json` and `-v2.json`
- `reports/input/wp1377-control-frame-packed-review-v1.json`
- `reports/input/wp1377-control-stereo-visual-v1.json`
- `reports/renderer/wp1377-control-fixture-comparison-v1.json`
- `reports/renderer/wp1377-control-tool-derivation.json`
- `reports/renderer/wp1377-legacy-clear-host-v1.json`
- `reports/renderer/wp1377-legacy-clear-source-review-v1.json`
