# ADR 0024: Gameplay-intent input boundary

- Status: accepted
- Date: 2026-08-14
- Work package: WP-300

## Context

The three required control profiles have different devices and presentation
rules, but they must drive one OpenMW gameplay implementation. Gameplay code
must not poll DualShock, GEM, camera, or Navigation Controller APIs directly.
It also must not silently change profiles when a required device disconnects.

The Navigation Controller is a separate Bluetooth pad (Sony VID `0x054c`, PID
`0x042f`), not the payload represented by the Motion Controller's physical
extension port. The pinned PSL1GHT pad API exposes vendor/product identity and
ordinary pad data; `gemState::extportdata` remains a possible accessory input
fallback. The gameplay result must be identical whichever normalized source
supplies a sample. The local Quake II Move implementation remains
`do-not-reuse` under ADR 0007.

## Decision

Introduce an original, platform-independent input boundary in
`platform/ps3/input`.

The pre-game selection is captured by an immutable `InputConfiguration` when
`InputRouter::start` succeeds. Changing profile requires an explicit stop and
restart. Each profile has a compile-time contract:

1. `DualShock3` requires a gamepad, exposes no free-motion hands, uses stick
   locomotion, and keeps fixed UI panes.
2. `MoveNavigation` requires one calibrated Move, a PlayStation Eye, and a
   Navigation Controller. Move slot zero drives the selected left or right
   free-motion hand; the other hand remains fixed. The Navigation analog nub
   is the only locomotion axis.
3. `DualMove` requires two calibrated Moves and a PlayStation Eye. Move slot
   zero maps to the selected dominant hand and slot one to the other hand.
   Conventional locomotion-axis bindings are rejected. `ArcDashAim` is held
   while its binding is down and `ArcDashCommit` is emitted on release.

All three profiles explicitly use fixed UI panes and prohibit head tracking.
Dual Move additionally prohibits instant teleport and teleport blackout.

The router consumes normalized `RawInputFrame` records and produces only
`GameplayIntent`, two `HandPose` values, and presentation metadata. Bindings
are data rather than switch statements in gameplay code. Move gesture attacks
join the ordinary attack hold state only while optical/predicted tracking meets
the configured confidence threshold. Low-confidence gestures are suppressed,
but the bound trigger still drives the same attack-start/release pipeline.

Input capture uses a bounded, versioned `OMI3` trace: a 16-byte header followed
by fixed 200-byte frames. Every integer and float is encoded explicitly as
little endian, sizes and frame counts are bounded, timestamps must be
monotonic, and decoded frames pass the same semantic validation as live input.

## Consequences

Host tests now prove profile invariants, missing-device failures, hand
assignment, clutch and snap look behavior, gesture confidence degradation,
button fallback, attack edges, continuous-ArcDash aim/commit edges, the hard
absence of dual-Move stick locomotion, and byte-identical deterministic replay.
The same sources compile and link with pinned big-endian PS3 GCC 13 under
warnings-as-errors.

This boundary is not yet a GEM/camera implementation, an ArcDash collision
solver, motion-combat classifier, pre-game UI, or hardware result. WP-310 will
populate `RawInputFrame` from original camera/GEM lifecycle code. Pad discovery
by the Navigation Controller's Sony VID/PID is the preferred Navigation source;
GEM extension-port data is an accessory fallback and never a profile change.

## Revisit trigger

Revisit bindings after a controller usability pass, and add a class/profile
fallback only if physical-console traces show that a paired Navigation
Controller does not retain its VID/PID through the PS3 pad API.
