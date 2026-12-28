# ADR-0067: Route OpenMW stereo traversals through native frame-packed RSX targets

- Status: accepted for source integration; physical validation pending
- Date: 2026-08-20
- Work package: WP-640

## Context

WP-635 persisted the required 720p/60, 1080p/30, and frame-packed 720p/30
profiles, but it deliberately stopped before changing the running renderer.
OpenMW 0.51 already has a brute-force stereo path: OpenSceneGraph culls the
scene once for each eye and draws the results through left-half and right-half
viewports. OpenMW normally restores the full viewport for its fixed GUI.

The PS3 scanout for 720p frame packing is 1280x1470. It contains a 1280x720
left image, a 30-row blanking interval, and a 1280x720 right image. Exposing
that physical height to OpenMW would corrupt camera and GUI layout, while
rendering the two OSG half-width views directly would reduce horizontal eye
resolution.

WP-625 v1.17 remains the current physical renderer-handoff diagnostic. This
work must not replace that finalized package while its trace is pending.

## Decision

Expose a logical 1280x720 frame surface to SDL, OpenSceneGraph, and OpenMW for
the frame-packed profile. Keep the physical RSX display buffers at 1280x1470.
OpenMW's horizontal-split cull therefore emits exact 640x720 left and right
viewports. The native packet boundary now retains OSG viewport and scissor
state, and a fail-closed routing policy expands either half to one full
1280x720 eye target.

Disable OSG's horizontal-split automatic aspect correction on PS3. That
correction is appropriate when two eyes remain side by side on one ordinary
window, but the native backend expands each half to a full-resolution target.
Leaving both corrections active would double the horizontal projection scale.

For native frame packing, do not apply OpenMW's full-viewport GUI override.
OSG already culls the GUI once inside each eye traversal, so its left-half and
right-half packets are expanded exactly once to their respective targets. The
backend never adds an eye translation to those packets, so their disparity is
zero without duplicate alpha blending. A genuinely single-pass exact full
1280x720 fixed-UI packet may still target both eyes. Perspective packets with
a full, partial, missing, or otherwise ambiguous viewport fail closed.
Scissors are intersected with the source eye and remapped into its full target.

At frame start, clear two independent color/depth eye targets. At frame end,
copy them once into physical rows 0--719 and 750--1469, leaving the 30-row gap
blank. Presentation filters continue to run on the composed physical surface
with their existing eye-isolated scissors.

The pre-game presentation selection is now part of the immutable gameplay
binding. `RsxRenderDevice` configures the selected native video resolution
before allocating display buffers. The OpenMW overlay enables brute-force
stereo only for the frame-packed selection, forces multiview and custom-view
input off, and multiplies OSG eye separation by the persisted 0.0x--2.0x
depth scale. This changes binocular separation only; it introduces no head
tracking.

## Consequences

The source path now connects selection, video mode, OpenMW stereo matrices,
OSG draw classification, per-eye RSX targets, fixed GUI duplication, and one
physical frame-packed composite. Mono profiles retain one native target and do
not invoke stereo routing.

This is compile and host-policy evidence, not a claim that a television accepts
the transition or that gameplay sustains its target cadence. Unsupported 3D
output fails initialization instead of silently falling back to a mismatched
mode. Physical comfort, UI appearance, HDMI negotiation, memory headroom, and
30 stereo-pair performance remain acceptance gates after the WP-625 startup
failure is localized and fixed.

## Revisit trigger

Revisit after the first physical frame-packed gameplay capture. Use native
submission counters and a camera image to verify one left traversal, one right
traversal, fixed UI in both eyes at zero disparity, an untouched blanking gap,
and no unexpected duplicate UI batches before performance tuning.
