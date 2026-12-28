# ADR-0066: Persist the PS3 display profile and stereo-depth menu contract

- Status: accepted for renderer integration
- Date: 2026-08-20
- Work package: WP-635

## Context

The product requires explicit 720p/60, 1080p/30, and 720p frame-packed
stereoscopic profiles, with a player-adjustable stereo-depth multiplier. The
WP-400 code proved the 1280x1470 frame-packed layout and projection clamp as a
probe, but the production pre-game record still persisted only input mode and
presentation filter. Display selection therefore had no durable handoff into a
future game renderer.

WP-625 remains the current physical renderer-handoff diagnostic. Its finalized
package must not be replaced while that one trace is pending, so this work is a
source-only successor and does not alter the package being tested.

## Decision

Define three exact `DisplayProfile` values:

| Profile | Presentation surface | View | Views | Target cadence |
| --- | ---: | ---: | ---: | ---: |
| `Hd720p60` | 1280x720 | 1280x720 | 1 | 60 Hz |
| `FullHd1080p30` | 1920x1080 | 1920x1080 | 1 | 30 Hz |
| `FramePacked720p30` | 1280x1470 | 1280x720 | 2 | 30 stereo pairs/s |

The frame-packed profile exposes a depth multiplier from 0.0x through 2.0x in
0.1 increments, defaulting to 1.0x. The integer step is persisted; floating
point is derived only when the renderer consumes it. The existing WP-400
parallax clamp remains authoritative, and the final comfort default/range still
requires physical display validation.

Version 2 of the fixed 16-byte `OMPI` record packs display profile and depth
step into previously reserved bits and retains the CRC-32 over bytes 0 through
11. Version-1 records remain readable and migrate to 720p/60, 1.0x depth while
preserving their input and filter settings. Reserved bits and out-of-range
profiles/depth steps fail closed.

The pre-game page always shows `DISPLAY PROFILE`. It shows `STEREO DEPTH` only
for frame-packed output. Input remains the first row, the 720p/60 gamepad path
remains the default, and changing video settings never restarts Move tracking.

## Consequences

The complete selection now survives savedata and is returned by
`Ps3PreGameRuntimeResult`, ready for the renderer handoff. This work does not
yet configure the PS3 video mode, route live OpenMW left/right traversals to eye
targets, apply the multiplier to OpenMW's stereo matrices, or prove target
frame rates. Those remain required before a package may expose frame-packed
gameplay as functional.

Host release tests cover all profiles, depth bounds, navigation, v1 migration,
v2 corruption/reserved-bit rejection, and deterministic page rendering. The
pinned GCC 13 Cell build compiles and links the updated native pre-game probe.

## Revisit trigger

After the WP-625 physical handoff trace identifies and fixes the current device
initialization boundary, connect this selection to `RsxRenderDevice`, the
OpenMW stereo manager, per-eye native draw routing, fixed-UI duplication, and
physical 3D/performance acceptance.
