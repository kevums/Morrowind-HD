# WP-310 native Eye/GEM tracking pipeline

Status: `native_pipeline_complete_physical_tracking_gate_open`; evidence level:
`host_policy_tested_ps3_native_compiled_rpcs3_absence_path`.

## Outcome

The input layer now has an original native PS3 acquisition implementation for
one or two Motion Controllers. It owns CAMERA/GEM setup and teardown, runs the
Eye at VGA RAW8/60 Hz, advances GEM calibration and hue-selection states, maps
GEM millimetres to gameplay metres, and publishes normalized poses without
exposing GEM calls to gameplay.

Tracking and rendering are decoupled by a bounded 16-pose ring per controller.
The late render read is capped at 50 ms of velocity/angular-velocity prediction.
On optical loss, position predicts for 100 ms, confidence decays, then blends
to a shoulder anchor over 250 ms while inertial orientation remains available.
The resulting confidence/status feeds WP-300's existing gesture suppression
and button fallback.

The engine can inject its shared SPURS scheduler. The standalone capability
probe creates a five-worker SPURS instance for GEM, matching the platform's
intended job path while leaving full-engine scheduling as an integration task.

## Navigation Controller correction

The Navigation Controller is a separate Bluetooth pad, not a GEM extension
payload. The native path initializes pad input and looks for Sony VID `0x054c`,
PID `0x042f`, then reads its nub and buttons through the pad API. GEM external
port state remains an accessory fallback only. Both become the same normalized
WP-300 sample, so gameplay never branches on transport.

## RPCS3 boundary

Pinned RPCS3 imports CAMERA and GEM and executes `cameraInit`, then returns
`CAMERA_ERRO_NO_DEVICE_FOUND` (`0x80140807`) at `cameraGetType`. The final v0.53
probe records `move_result=unavailable`, zero frames, zero routed frames, and
zero guest failures, then unwinds the pad, memory container, camera/GEM modules,
and exits cleanly. This is the correct emulator limit, not optical evidence.

## Verification and artifact

Release and ASan/UBSan suites pass 10/10. The reusable pipeline and dedicated
native probe compile and link with pinned PS3 GCC 13.2.0 under
warnings-as-errors. The finalized two-file package is 121,264 bytes with
SHA-256
`01ba2f72cf72aebe57aec1fa82a7a09d93c4c770476bebbeed7325358089b2b6`.
It contains no game data.

Physical Eye frames, GEM updates, SPURS jobs, calibration, optical poses, the
paired Navigation pad, and measured latency remain unproven. Follow
`docs/wp310-hardware-move-check.md` only after completing the v0.51
frame-packed display check, because both are rolling updates of the same probe
application.
