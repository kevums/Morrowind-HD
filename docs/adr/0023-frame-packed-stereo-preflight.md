# ADR 0023: Native frame-packed stereo preflight

- Status: accepted for physical-console validation
- Date: 2026-08-14
- Work package: WP-400

## Context

The PS3 frame-packed profile is not a side-by-side image. Its native HDMI 1.4
scanout is 1280x1470: a 1280x720 left-eye picture, 30 non-picture rows, then a
1280x720 right-eye picture. Eye identity is determined by render-pass order.
Reducing the stereo depth to zero must make the projections identical without
collapsing the pair into one pass or one ordinary 720p frame.

Pinned RPCS3 can execute the video capability call but cannot establish a real
HDMI InfoFrame, television mode transition, or shutter-glasses result. The
local Quake II checkout remains a provenance-controlled concept reference;
none of its implementation is copied into this module.

## Decision

Introduce an original, host-testable `StereoPresentationPolicy` with a fixed
frame-packed layout and a presentation-only off-axis projection calculation.
The depth scalar is clamped first to supplied comfort limits and then to a
maximum parallax budget. It changes eye offset and off-axis frustum shift only;
it does not alter simulation, camera orientation, or head tracking. The final
release range and default remain uncertified until a physical display run.

Build the native mode path only when `OPENMW_PS3_FRAME_PACKED_PROBE=ON`. It:

1. queries `VIDEO_RESOLUTION_720_3D_FRAME_PACKING` availability;
2. requires an ordinary 1280x720 baseline so restoration is bounded;
3. requests the 3D mode with blocking `videoConfigure`;
4. verifies resolution ID `0x81` and a 1280x1470 surface;
5. renders left and right 1280x720 targets in pass order;
6. routes them to rows 0--719 and 750--1469 with viewport and scissor;
7. verifies all three sampled blanking rows remain untouched;
8. submits exactly one flip for the pair;
9. writes a full frame-packed PPM and text result to `/dev_hdd0/tmp`;
10. leaves the pair visible for 12 seconds, then restores ordinary 720p.

An unavailable mode is a successful preflight limitation rather than a fake
stereo pass. The code does not call `videoConfigure` for mode `0x81` when the
availability result is zero.

## Consequences

Release and sanitizer host tests establish the exact layout, left/right pass
identity at zero depth, numeric validation, range clamping, and parallax
clamping. Both dedicated and ordinary native binaries compile under pinned PS3
GCC 13 with warnings as errors.

RPCS3 starts from 1280x720, calls the native availability API for mode `0x81`,
and returns zero. The dedicated probe records `depth_policy=1`, does not attempt
the mode transition, and exits with zero guest failures. A separate macro-off
schema-10 run passes the full existing native RSX suite. This proves the
emulator boundary and regression safety, not frame-packed output.

The finalized v0.51 package is now the physical-console gate. A successful
hardware run must provide result ID `0x81`, size 1280x1470, two eye passes, one
stereo pair, one flip, an intact 30-row gap, a written PPM, visible television
3D-mode engagement, and safe restoration to 720p. Only then may the native
mode path be promoted from preflight to hardware-verified.

## Revisit trigger

After physical validation, replace the probe-local engineering comfort limits
with the measured safe release range/default and integrate the policy into the
OpenMW video settings and live two-eye world frame graph. Pair cadence,
dual-Move coexistence, and the required 30 stereo pairs per second remain later
performance gates.
