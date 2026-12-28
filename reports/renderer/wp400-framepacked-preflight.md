# WP-400 frame-packed stereo preflight

Status: `rpcs3_preflight_complete_physical_framepacking_gate_open`; evidence
level: `host_policy_and_native_RPCS3_capability_preflight`.

## Outcome

The PS3 renderer now has an original frame-packed presentation policy and a
dedicated native mode path. The layout is exactly 1280x1470: left eye on rows
0--719, a 30-row blanking interval, and right eye on rows 750--1469. Eye
identity comes from pass order, so a zero depth scale still produces a left
pass and a right pass even though their projections become identical.

`stereo_depth_scale` is modeled as a presentation-only multiplier over eye
offset and off-axis frustum shift. Invalid values are rejected, the requested
value is clamped to supplied comfort limits, and a second clamp enforces the
parallax budget. The current 0/1/2 engineering values exercise the probe; they
are explicitly not the final user-facing safe range or default.

## Native probe

The dedicated compile option queries native resolution ID `0x81` and only
issues a blocking mode transition when the platform reports it available. For
safe test teardown it requires the PS3 to start at ordinary 1280x720. On a
successful switch it allocates two full 1280x720 eye targets, draws them in
left/right order, routes them with separate viewport/scissor regions, samples
the gap for contamination, and flips once for the pair.

The test writes `/dev_hdd0/tmp/openmw_ps3_wp400_framepacked.txt` and a complete
1280x1470 PPM, holds the single pair on screen for 12 seconds, then restores
ordinary 720p. The package contains only `PARAM.SFO` and `USRDIR/EBOOT.BIN` and
does not embed game data.

## RPCS3 boundary

Pinned RPCS3 starts at 1280x720 and executes
`videoGetResolutionAvailability(0, 0x81, 2, 0)`, but returns zero. The v0.51
probe records `available=0`, `configure_result=-1`, `depth_policy=1`, and zero
guest failures. It correctly does not pretend to configure or render a
1280x1470 mode. This is the precise point at which emulator evidence ends.

The separate macro-off v0.52 run completes schema 10 with all ordinary native
RSX gates green: clear/triangle, texture and fixed-function state, native world
backend, three synthetic shadow cascades, render targets, and upload epochs.
It reports zero guest failures at 1280x720.

## Verification and boundary

Release and ASan/UBSan CTest suites pass 10/10, including the new stereo policy
test and live OSG bridge tests. Dedicated and ordinary PS3 GCC 13 builds pass
with warnings as errors, and both RPCS3 runs exit cleanly.

This checkpoint proves the exact policy, comfort-clamp mechanics, native API
query path, honest unavailable-mode handling, and ordinary-mode regression
safety. It does not prove the native mode switch, HDMI 3D signaling, a physical
display result, final comfort settings, pair cadence, or dual-Move coexistence.

## Artifacts and next action

The physical probe is `wp400-v0.51-framepacked-preflight`; its finalized
package SHA-256 is
`19937b432e1ad5c42e75b5e755dc484b4306cb89f33c3082ded349da0b454a4a`.
The ordinary rolling baseline is `wp400-v0.52-stereo-policy-baseline`; its
package SHA-256 is
`2fcec691205fad5c3bb6e7d3c8a8a611280e6ca3032bcb5dabdaaf312657d790`.

The next action is the bounded real-PS3/display procedure in
`docs/wp400-hardware-framepacked-check.md`. No Quake II audit command from the
earlier screenshot is needed.
