# ADR 0025: Native Eye/GEM tracking pipeline

- Status: accepted for physical-console validation
- Date: 2026-08-14
- Work package: WP-310

## Context

Move tracking must be independent from gameplay and render cadence, support one
or two Motion Controllers, retain usable orientation during short optical
occlusion, and feed the WP-300 input contract without direct GEM calls from
gameplay code. RPCS3 can execute the imported APIs but cannot establish a
physical Eye/Move result for this project.

The Navigation Controller is a separate Bluetooth pad identified by Sony VID
`0x054c` and product ID `0x042f`. GEM `extportdata` represents the Motion
Controller's physical extension port and must not be assumed to be the Nav.

## Decision

Add an injected `IMoveHardware` boundary and a platform-neutral
`MoveTrackingPipeline`. The native `Ps3MoveHardware` implementation performs
this ordered lifecycle:

1. initialize PS3 pad input for Navigation discovery;
2. load CAMERA and GEM sysmodules;
3. create a bounded 2 MiB camera memory container;
4. initialize the camera library and require a PlayStation Eye;
5. open VGA RAW8 at 60 Hz;
6. allocate aligned GEM memory for one or two Moves;
7. use the engine's shared SPURS instance when supplied, or create a five-SPU
   probe scheduler;
8. initialize GEM, prepare the camera, and start capture;
9. run camera read, GEM update start/finish, and per-Move state acquisition;
10. automatically request calibration and hue selection for their explicit GEM
    states;
11. close in reverse order on every success or failure path.

GEM position and velocity values are converted from millimetres to metres.
Tracking bits map to `optical_tracked`, `optical_predicted`, or
`inertial_only`; calibration state remains separate. Motion buttons are mapped
into the WP-300 physical-control vocabulary. A paired Navigation Controller is
located through the pad API's VID/PID and its analog nub/buttons become the
preferred Nav sample. GEM extension-port data is retained only as an accessory
fallback.

Each Move publishes normalized poses into a bounded, mutex-protected 16-sample
ring so the tracking producer and render consumer can run at different rates.
The render side may apply at most 50 ms of velocity/angular-velocity late-pose
prediction. During occlusion, position is predicted for 100 ms, confidence
decays, then position blends to the configured shoulder anchor over 250 ms.
Inertial orientation remains live; after the blend the status is `lost` and
gesture attacks are disabled by WP-300's confidence gate.

## Consequences

The tracking pipeline is deterministic under an injected fake hardware layer.
Tests cover open/close ownership, one/two-Move selection, calibration and hue
requests, pad Nav mapping, optical prediction, confidence decay, shoulder
blend, loss, monotonic bounded pose storage, and capped late-pose prediction.
Release and sanitizer host suites pass, and both the reusable sources and the
native CAMERA/GEM executable compile and link under pinned PS3 GCC 13 with
warnings-as-errors.

Pinned RPCS3 imports CAMERA and GEM, initializes the camera library, then
returns `CAMERA_ERRO_NO_DEVICE_FOUND` (`0x80140807`) from the Eye type query.
The probe records that exact boundary, unwinds cleanly, and reports zero guest
failures. This does not prove camera buffers, GEM initialization, SPURS GEM
jobs, calibration, optical poses, a paired Navigation Controller, or latency
on a physical console.

The v0.53 two-file rolling update is the hardware gate. Because it uses the
same probe title ID as earlier rolling updates, it should be installed only
after completing the v0.51 frame-packed display check.

## Revisit trigger

After physical evidence, tune camera exposure/quality, validate whether paired
Nav VID/PID persists over Bluetooth, measure tracking-to-render latency, and
replace the probe-owned SPURS scheduler with the full engine's shared scheduler.
