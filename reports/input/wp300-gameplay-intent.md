# WP-300 gameplay-intent input boundary

Status: `software_contract_complete_native_device_adapter_pending`; evidence
level: `host_tested_and_ps3_compile_linked`.

## Outcome

One device-independent input path now represents all three pre-game profiles.
It produces the same `GameplayIntent` vocabulary for OpenMW mechanics and a
maximum of two explicit `HandPose` values. The selected profile is locked when
the router starts; missing hardware produces a precise readiness result and
never silently falls back to another mode.

Gamepad remains the default and exposes fixed hands. Move plus Navigation maps
one Move to the user-selected hand and uses the Navigation analog nub for
movement. Dual Move maps both tracked hands and structurally rejects any
locomotion-axis binding: its only movement intent is visible continuous
ArcDash aim followed by a release-to-commit edge. Every profile keeps fixed UI
panes and disables head tracking.

The default bindings are ordinary data tables and can be replaced by a future
settings UI. Move look supports clutch, snap, and smooth policies. Gesture
attacks require optical or predicted-optical tracking at the configured
confidence threshold. A low-confidence gesture is reported as suppressed,
while the trigger binding remains an unconditional fallback into the same
attack state machine.

## Navigation Controller result

The Navigation Controller is a separate pad, identified as Sony VID `0x054c`
and PID `0x042f`; it is not the Motion Controller's extension-port payload.
WP-310 therefore prefers ordinary PS3 pad samples matched by that identity.
The normalized frame retains a GEM extension-port accessory fallback, so a
physical-console compatibility workaround will not leak into gameplay code or
change the chosen profile.

## Deterministic evidence

The `OMI3` record/replay stream has a 16-byte header and fixed 200-byte frames.
It is bounded to 36,000 frames, uses explicit little-endian scalar encoding,
rejects invalid samples and regressed timestamps, and never writes native C++
struct layout. Tests encode live frames, decode them, route both streams, and
compare every gameplay-intent field.

Release and ASan/UBSan suites pass 9/9, including both new input tests. The
router and trace codec also compile and link into the native probe with pinned
big-endian PS3 GCC 13.2.0 under warnings-as-errors.

This checkpoint does not claim camera/GEM acquisition, physical tracking,
motion-combat classification, ArcDash collision traversal, pre-game UI, or the
dual-Move plus frame-packed 30 fps release gate. Those remain subsequent input
and integration work packages. No local Quake II Move source was reused.
